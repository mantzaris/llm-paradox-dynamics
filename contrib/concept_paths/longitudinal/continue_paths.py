"""Resume the frozen pilot and follow each sampled answer through five user turns."""
import argparse
import fcntl
import gzip
import json
import os
import time
from pathlib import Path

import plan as cfg
from plan import ARMS, DRAWS, QUESTIONS, PROBE, PILOT, HERE, pilot
from experiment import torch, transformers, load_model, advance, decode, stable_seed


def prefill_ids(e, rows):
    n = max(map(len, rows))
    ids = torch.tensor([[e.tok.pad_token_id]*(n-len(r)) + r for r in rows], device="cuda")
    mask = torch.tensor([[0]*(n-len(r)) + [1]*len(r) for r in rows], device="cuda")
    pos = (mask.cumsum(-1)-1).clamp_min_(0)
    out = e.model(input_ids=ids, attention_mask=mask, position_ids=pos, use_cache=True, logits_to_keep=1)
    return out.logits[:, -1].float(), out.past_key_values, mask, pos[:, -1:]


def generate(e, rows, limit, temps=None, streams=None, skip=0):
    """Couple draws across arms by vocabulary ID. Separate state per seed, even in split batches."""
    assert max(map(len, rows)) + limit <= e.config["context"]
    logits, cache, mask, pos = prefill_ids(e, rows)
    if streams is not None:
        seeds = sorted(set(streams))
        gs = [torch.Generator(device="cuda").manual_seed(seed) for seed in seeds]
        group = torch.tensor([seeds.index(seed) for seed in streams], device="cuda")
        temp = torch.tensor(temps, dtype=torch.float32, device="cuda")[:, None]
        noise = logits.new_empty((len(seeds), logits.shape[-1]))
        for _ in range(skip):
            for i, g in enumerate(gs):
                noise[i].exponential_(generator=g)
    done = torch.zeros(len(rows), device="cuda", dtype=torch.bool)
    seq = []
    for step in range(limit):
        if streams is None:
            word = logits.argmax(dim=-1)
        else:
            val, idx = logits.topk(pilot.K)
            for i, g in enumerate(gs):
                noise[i].exponential_(generator=g)
            races = noise[group[:, None], idx]
            j = ((val / temp).softmax(-1) / races.clamp_min(1e-30)).argmax(-1, keepdim=True)
            word = idx.gather(1, j).squeeze(1)
        seq.append(word)
        for token in e.eos:
            done |= (word == token)
        if step+1 == limit or ((step+1) % 8 == 0 and bool(done.all())):
            break
        logits, cache, mask, pos = advance(e, word, cache, mask, pos)
    result = []
    for ids in torch.stack(seq, dim=1).tolist():
        end = next((i for i, t in enumerate(ids) if t in e.eos), len(ids))
        stopped = end < len(ids)
        body = ids[:end]
        result.append(dict(tokens=ids[:end+int(stopped)], text=decode(e, body).strip(),
                           stop="eos" if stopped else "cap"))
    return result


def batches(e, requests, cap, batch, greedy=False, skip=0):
    # The same shape is used for all the members of a draw whenever possible.
    out = []
    for i in range(0, len(requests), batch):
        block = requests[i:i+batch]
        rows, temps, seeds = zip(*block)
        out.extend(generate(e, rows, cap, None if greedy else temps,
                            None if greedy else seeds, skip))
    return out


def finish(e, b, batch):
    h = b["history"]
    caps = [r for r in b["records"] if r["stop"] == "cap"]
    requests = [(h["prompt_ids"] + h["pre"] + r["tokens"], cfg.follow_temp(r["arm"]), r["seed"])
                for r in caps]
    ext = iter(batches(e, requests, cfg.EXTEND, batch, skip=pilot.CAP))
    initial = []
    for r in b["records"]:
        more = next(ext) if r["stop"] == "cap" else None
        ids = r["tokens"] + (more["tokens"] if more else [])
        assert ids[-1] in e.eos, (r["task"], r["draw"], r["arm"], "No natural stop")
        body = decode(e, ids[:-1])
        assert body.startswith(r["text"]) and "</think>" in body
        answer = body.split("</think>", 1)[1].strip()
        assert answer, "No public answer to follow up"
        initial.append(dict(arm=r["arm"], draw=r["draw"], extension=more, answer=answer))
    return initial


def request(e, task, path, question, step):
    answers = [path["answer"]] + [t["text"] for t in path["turns"]]
    msgs = cfg.chat(task, answers, question)
    tokens = e.tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True, enable_thinking=False)
    seed = stable_seed("path-follow-v1", pilot.SEED, task["id"], path["draw"], step)
    return tokens, cfg.follow_temp(path["arm"]), seed


def path_set(e, blob, batch, start):
    task = blob["history"]["task"]
    key = task["id"]
    initial = finish(e, blob, batch)
    done = {(r["arm"], r["draw"]): r["answer"] for r in initial}
    paths = [dict(arm=a, draw=d, answer=done[cfg.source(a,d)], turns=[], probes=[])
             for d in range(DRAWS) for a in ARMS]
    print(key, "completed", sum(r["extension"] is not None for r in initial), "partial answers", flush=True)
    for t in range(len(QUESTIONS)+1):
        probe = [request(e, task, p, PROBE, t) for p in paths]
        for p, r in zip(paths, batches(e, probe, cfg.PROBE_LIMIT, batch, greedy=True), strict=True):
            p["probes"].append(r)
        if t < len(QUESTIONS):
            follow = [request(e, task, p, QUESTIONS[t], t) for p in paths]
            turns = batches(e, follow, cfg.LIMITS[t], batch)
            for p, r, (_, temp, seed) in zip(paths, turns, follow, strict=True):
                p["turns"].append(dict(**r, seed=seed, temperature=temp))
        print(key, "stage", t, "elapsed", round(time.monotonic()-start, 1),
              "peak GB", round(torch.cuda.max_memory_reserved()/1e9, 2), flush=True)
    return dict(task=key, initial=initial, paths=paths)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model-dir")
    parser.add_argument("--batch", type=int, default=48)
    parser.add_argument("--only", choices=[t["id"] for t in pilot.tasks()[:12]])
    args = parser.parse_args()
    assert args.batch > 0
    data = cfg.read(PILOT)
    start = time.monotonic()
    e = load_model(args.model_dir)
    folder = args.out
    folder.mkdir(exist_ok=True, parents=True)
    meta = dict(revision=pilot.REV, device=torch.cuda.get_device_name(), torch=str(torch.__version__),
                transformers=transformers.__version__, batch=args.batch, arms=list(ARMS),
                questions=QUESTIONS, probe=PROBE, limits=cfg.LIMITS, initial_extension=cfg.EXTEND,
                probe_cap=cfg.PROBE_LIMIT, eos=sorted(e.eos),
                files={n: pilot.sha((HERE/n).read_bytes()) for n in ("plan.py","continue_paths.py",
                       "../evidence.py","../experiment.py","../design.py")},
                parents={k: (PILOT/(k+".sha256")).read_text().strip() for k in data})
    info = folder / "manifest.json"
    if info.exists():
        assert cfg.manifest(folder) == meta, "Run settings changed. Use a fresh output directory"
    else:
        assert not any(folder.iterdir())
        pilot.save(info, meta)
    for key, b in data.items():
        if args.only and key != args.only:
            continue
        target = cfg.shard(folder, key)
        digest = folder / (key + ".sha256")
        if digest.exists():
            assert pilot.sha(target.read_bytes()) == digest.read_text().strip()
            continue
        value = path_set(e, b, args.batch, start)
        payload = gzip.compress(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0)
        target.write_bytes(payload)
        digest.write_text(pilot.sha(payload)+"\n")
        print("SAVED", key, len(value["paths"]), flush=True)
    print("COMPLETE", round(time.monotonic()-start, 1), flush=True)


if __name__ == "__main__":
    lock = Path(os.environ.get("STUDY_SCRATCH_ROOT", "/tmp")) / "research-gpu.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as f, torch.inference_mode():
        fcntl.flock(f, fcntl.LOCK_EX)
        run()
