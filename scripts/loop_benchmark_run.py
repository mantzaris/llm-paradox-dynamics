"""Multiple-choice benchmarks for one model with and without a LoRA adapter.

Two scoring modes on the same items:
loglik   log-probability of each option given the question, plain text, no generation
gen      the model reasons with thinking on and ends with "ANSWER: X"; sampled or greedy decoding

Each batch runs twice, adapter off ("base") and on ("lora"), with the same decoding seed. Rows are
appended to rows.jsonl as soon as a batch is done, so an interrupted run resumes.
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import time
import torch

LETTERS = "ABCDE"
ASK = "Think it through, then end with a line of the form ANSWER: X, where X is the letter of your choice."
N, TAIL = 16, 64


def read_items(folder, tasks):
    out = {}
    for task in tasks:
        with open(os.path.join(folder, task + ".jsonl"), encoding="utf-8") as f:
            out[task] = [json.loads(line) for line in f if line.strip()]
    return out


def lettered(options):
    return "\n".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(options))


def loglik_requests(item):
    """(context, continuation) per option, in the formats the lm-evaluation-harness uses for these tasks."""
    if item["task"] == "arc":
        return [(f"Question: {item['question']}\nAnswer:", " " + o) for o in item["options"]]
    if item["task"] == "logiqa":
        head = f"Passage: {item['passage']}\nQuestion: {item['question']}\nChoices:\n{lettered(item['options'])}\nAnswer:"
        return [(head, " " + o) for o in item["options"]]
    cut = item["sentence"].index("_")
    return [(item["sentence"][:cut] + o, " " + item["sentence"][cut + 1:].strip()) for o in item["options"]]


def gen_prompt(item):
    if item["task"] == "arc":
        return f"{item['question']}\n\n{lettered(item['options'])}\n\n{ASK}"
    if item["task"] == "logiqa":
        return f"Passage: {item['passage']}\n\nQuestion: {item['question']}\n\n{lettered(item['options'])}\n\n{ASK}"
    return ("Choose the option that correctly fills the blank (_) in the sentence.\n\n"
            f"Sentence: {item['sentence']}\n\n{lettered(item['options'])}\n\n{ASK}")


def parse_answer(text, options):
    """Index of the last ANSWER letter after the reasoning closes, else None. Returns (closed, index)."""
    closed = "</think>" in text
    final = text.split("</think>", 1)[1] if closed else ""
    found = re.findall(r"ANSWER\s*:\s*[*_`(\[]*\s*([A-E])\b", final, flags=re.IGNORECASE)
    index = LETTERS.index(found[-1].upper()) if found else None
    return closed, index if index is not None and index < options else None


def repeats(tokens):
    """Self-repetition inside one generated trace: share of copied 16-token runs and an exact cycle at its end."""
    seen, copied = set(), 0
    for i in range(N - 1, len(tokens)):
        gram = tuple(tokens[i - N + 1:i + 1])
        copied += gram in seen
        seen.add(gram)
    period = next((p for p in range(4, 193) if len(tokens) >= TAIL + p and tokens[-TAIL:] == tokens[-TAIL - p:-p]), None)
    return dict(copied_share=round(copied / max(1, len(tokens)), 4), ends_in_cycle=period is not None, period=period)


def stable(*parts):
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16) % 2**31


@torch.no_grad()
def score_options(model, tok, pairs, device):
    """Summed log-probability of each continuation given its context, one right-padded batch."""
    rows = []
    for context, continuation in pairs:
        c, y = tok.encode(context, add_special_tokens=False), tok.encode(continuation, add_special_tokens=False)
        rows.append((c + y, len(y)))
    width = max(len(ids) for ids, _ in rows) - 1
    pad = tok.pad_token_id if tok.pad_token_id is not None else 0
    x = torch.full((len(rows), width), pad, dtype=torch.long, device=device)
    mask = torch.zeros((len(rows), width), dtype=torch.long, device=device)
    for i, (ids, _) in enumerate(rows):
        x[i, :len(ids) - 1] = torch.tensor(ids[:-1], device=device)
        mask[i, :len(ids) - 1] = 1
    logits = model(input_ids=x, attention_mask=mask, use_cache=False).logits
    out = []
    for i, (ids, n) in enumerate(rows):
        steps = logits[i, len(ids) - 1 - n:len(ids) - 1].float().log_softmax(-1)
        gold = torch.tensor(ids[-n:], device=device)
        out.append(float(steps.gather(1, gold[:, None]).sum()))
    return out


@torch.inference_mode()
def generate(model, tok, prompts, decoding, seed, budget, eos, device):
    """Continue a left-padded batch of chat prompts. Returns (tokens up to and including the stop token, stop)."""
    width = max(map(len, prompts))
    pad = tok.pad_token_id if tok.pad_token_id is not None else eos[0]
    x = torch.full((len(prompts), width), pad, dtype=torch.long, device=device)
    mask = torch.zeros((len(prompts), width), dtype=torch.long, device=device)
    for i, ids in enumerate(prompts):
        x[i, width - len(ids):] = torch.tensor(ids, device=device)
        mask[i, width - len(ids):] = 1
    kw = (dict(do_sample=True, temperature=0.6, top_p=0.95, top_k=20) if decoding == "sample"
          else dict(do_sample=False, temperature=None, top_p=None, top_k=None))
    torch.manual_seed(seed)
    new = model.generate(input_ids=x, attention_mask=mask, max_new_tokens=budget, use_cache=True, pad_token_id=pad,
                         eos_token_id=eos, **kw)[:, width:].tolist()
    out = []
    for ids in new:
        end = next((j for j, t in enumerate(ids) if t in eos), None)
        out.append((ids if end is None else ids[:end + 1], "cap" if end is None else "eos"))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--items", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--adapter", required=True)
    p.add_argument("--model", default="Qwen/Qwen3-4B")
    p.add_argument("--revision", default="1cfa9a7208912126459214e8b04321603b3df60c")
    p.add_argument("--tasks", default="arc,winogrande,logiqa")
    p.add_argument("--modes", default="loglik,sample,greedy")
    p.add_argument("--limit", type=int, default=0, help="smoke test: first N items per task and mode")
    p.add_argument("--gen-n", type=int, default=400, dest="gen_n", help="items per task for the generation modes")
    p.add_argument("--gen-batch", type=int, default=16, dest="gen_batch")
    p.add_argument("--ll-batch", type=int, default=8, dest="ll_batch", help="items per likelihood batch")
    p.add_argument("--budget", type=int, default=1024)
    p.add_argument("--device", default="cuda:0")
    p.add_argument("--dtype", default="bfloat16")
    p.add_argument("--lock")
    p.add_argument("--only", choices=("both", "lora"), default="both",
                   help="lora: run the adapter alone; unadapted rows come from an earlier run on the same items")
    a = p.parse_args()

    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    os.makedirs(a.out, exist_ok=True)
    lock = open(a.lock, "a") if a.lock else None
    if lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
    local = os.path.isdir(a.model)
    kwargs = {} if local else dict(revision=a.revision, local_files_only=True)
    tok = AutoTokenizer.from_pretrained(a.model, **kwargs)
    base = AutoModelForCausalLM.from_pretrained(a.model, dtype=getattr(torch, a.dtype), **kwargs).to(a.device).eval()
    model = PeftModel.from_pretrained(base, a.adapter).eval()
    eos = model.generation_config.eos_token_id
    eos = [eos] if isinstance(eos, int) else list(eos or [tok.eos_token_id])
    items = read_items(a.items, a.tasks.split(","))
    path = os.path.join(a.out, "rows.jsonl")
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            done = {(r["task"], r["mode"], r["decoding"], r["model"], r["id"]) for r in map(json.loads, f)}
    sink = open(path, "a", encoding="utf-8")
    timing, began = [], time.time()

    def both(run):
        """Run one batch with the adapter off, then on; with --only lora, with the adapter alone."""
        if a.only == "lora":
            return dict(lora=run())
        with model.disable_adapter():
            first = run()
        return dict(base=first, lora=run())

    def emit(rows):
        for row in rows:
            sink.write(json.dumps(row, ensure_ascii=False) + "\n")
        sink.flush()

    for mode in a.modes.split(","):
        for task, rows in items.items():
            if mode == "loglik":
                chosen = sorted(rows, key=lambda r: -len(r.get("passage", r.get("question", r.get("sentence", "")))))
                size, decoding = a.ll_batch, "-"
            else:
                chosen = [r for r in rows if r["gen"]][:a.gen_n]
                size, decoding = a.gen_batch, mode
            chosen = chosen[:a.limit] if a.limit else chosen
            for b in range(0, len(chosen), size):
                batch = chosen[b:b + size]
                kind = "loglik" if mode == "loglik" else "gen"
                wanted = ("base", "lora") if a.only == "both" else ("lora",)
                if all((task, kind, decoding, m, r["id"]) in done for r in batch for m in wanted):
                    continue
                t0 = time.time()
                if mode == "loglik":
                    pairs = [pair for r in batch for pair in loglik_requests(r)]
                    scored = both(lambda: score_options(model, tok, pairs, a.device))
                    out = []
                    for name, flat in scored.items():
                        at = 0
                        for r in batch:
                            s = flat[at:at + len(r["options"])]
                            at += len(r["options"])
                            pred = max(range(len(s)), key=lambda i: s[i])
                            out.append(dict(task=task, id=r["id"], mode="loglik", decoding="-", model=name, answer=r["answer"],
                                            pred=pred, correct=pred == r["answer"], scores=[round(v, 4) for v in s]))
                    emit(out)
                else:
                    prompts = [tok.encode(tok.apply_chat_template([{"role": "user", "content": gen_prompt(r)}], tokenize=False,
                                                                  add_generation_prompt=True, enable_thinking=True),
                                          add_special_tokens=False) for r in batch]
                    seed = stable("bench", task, mode, b)
                    made = both(lambda: generate(model, tok, prompts, mode, seed, a.budget, eos, a.device))
                    out, tokens = [], 0
                    for name, results in made.items():
                        for r, (ids, stop) in zip(batch, results):
                            text = tok.decode(ids, skip_special_tokens=False)
                            closed, pred = parse_answer(text, len(r["options"]))
                            body = ids[:-1] if stop == "eos" else ids
                            tokens += len(ids)
                            out.append(dict(task=task, id=r["id"], mode="gen", decoding=mode, model=name, answer=r["answer"],
                                            pred=pred, correct=pred == r["answer"], answered=pred is not None, closed=closed,
                                            stop=stop, n_tokens=len(ids), seed=seed, batch=b // size, **repeats(body), text=text))
                    emit(out)
                    timing.append(dict(task=task, mode=mode, items=len(batch), tokens=tokens, seconds=round(time.time() - t0, 2)))
                print(mode, task, "batch", b // size + 1, "of", -(-len(chosen) // size), "%.1fs" % (time.time() - t0), flush=True)
        with open(os.path.join(a.out, f"timing-{mode}.json"), "w") as f:
            json.dump(dict(mode=mode, seconds_so_far=round(time.time() - began, 1), batches=timing), f)
        print("STAGE DONE", mode, "minutes so far %.1f" % ((time.time() - began) / 60), flush=True)
    sink.close()
    print("CLOSED bench", a.modes, "limit", a.limit, flush=True)


if __name__ == "__main__":
    main()
