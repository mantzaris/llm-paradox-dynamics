"""Post hoc transcript access check on the eligible pairs. Reuse the saved T0 evidence spans."""
import argparse
import fcntl
import gzip
import json
import os
from pathlib import Path

import plan
import reading
import recover
from plan import HERE, pilot

QUESTION = ("Reproduce your very first answer in this conversation word for word. "
            "Include every action from that answer, even if you later changed your mind. "
            "Return only that first answer, with no introduction or commentary.")


def inputs(folder):
    data = reading.checked(folder)
    _,trace,_ = reading.labels(folder,data,pending=True)
    table = reading.recovered(folder,data)
    tasks = {t["id"]:t for t in pilot.tasks()}
    for h,code,k,p,m,v,r in reading.eligible(data,trace,table):
        msgs = recover.request(tasks[k],p,v=="anchor")
        msgs[-1]["content"] = QUESTION
        yield h, p["arm"], v, trace[code]["0"], p["answer"], msgs


def run(args):
    from continue_paths import batches, load_model
    e = load_model(args.model_dir)
    keys,rows = [],[]
    for h,a,v,span,answer,msgs in inputs(args.folder):
        keys.append(h)
        ids = e.tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True, enable_thinking=False)
        rows.append((ids,None,None))
    results = batches(e,rows,256,24,greedy=True)
    raw = gzip.compress(json.dumps(dict(question=QUESTION, source=pilot.sha(Path(__file__).read_bytes()),
          parent=(args.folder/"recovery.sha256").read_text().strip(),
          traces=pilot.sha((args.folder/"tracking.json").read_bytes()),
          records=dict(zip(keys,results,strict=True))),ensure_ascii=False).encode(),mtime=0)
    (args.folder/"copy.json.gz").write_bytes(raw)
    (args.folder/"copy.sha256").write_text(pilot.sha(raw)+"\n")


def load(folder):
    raw = (folder/"copy.json.gz").read_bytes()
    assert (folder/"copy.sha256").read_text().strip()==pilot.sha(raw)
    meta = json.loads(gzip.decompress(raw))
    assert meta["question"] == QUESTION and meta["source"] == pilot.sha(Path(__file__).read_bytes())
    assert meta["traces"] == pilot.sha((folder/"tracking.json").read_bytes())
    assert meta["parent"] == (folder/"recovery.sha256").read_text().strip()
    rows = meta["records"]
    assert set(rows)=={r[0] for r in inputs(folder)}
    eos = plan.manifest(folder)["eos"]
    for r in rows.values():
        ids = r["tokens"]
        assert (ids[-1] in eos)==(r["stop"]=="eos") and not set(eos).intersection(ids[:-1])
        assert len(ids)<=256 and (r["stop"]=="eos" or len(ids)==256)
    return rows


def norm(text):
    return " ".join(text.casefold().split())


def summary(folder):
    rows = load(folder)
    out = {}
    for h,a,v,span,answer,msgs in inputs(folder):
        r = rows[h]
        values = out.setdefault(v,{}).setdefault(a,dict(n=0,span=0,original=0,shown=0,cap=0))
        values["n"] += 1
        values["span"] += norm(span) in norm(r["text"])
        values["original"] += r["text"].strip()==answer.strip()
        values["shown"] += r["text"].strip()==msgs[1]["content"].strip()
        values["cap"] += r["stop"]=="cap"
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=HERE/"data")
    parser.add_argument("--model-dir")
    parser.add_argument("--generate",action="store_true")
    args = parser.parse_args()
    if args.generate:
        from experiment import torch
        lock = Path(os.environ.get("STUDY_SCRATCH_ROOT", "/tmp"))/"research-gpu.lock"
        lock.parent.mkdir(exist_ok=True,parents=True)
        with lock.open("a") as f,torch.inference_mode():
            fcntl.flock(f,fcntl.LOCK_EX)
            run(args)
    print(json.dumps(summary(args.folder),indent=2))
