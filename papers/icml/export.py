"""Build the compact, reviewer-facing observations from the repository's frozen ratings."""
import argparse
import gzip
import importlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STUDIES = {"ideas": ("repeated_injections", "read_repeat"),
           "timing": ("pause_timing", "read_timing"),
           "cycles": ("pause_cycles", "read_rhythm"),
           "tone": ("tone_injections", "read_tone")}


def record(r, full=False):
    v = {k: r[k] for k in ("text", "code", "valid", "name", "broad", "action") if k in r}
    if "H" in r:
        v["intermediate"] = r["H"] if full else round(sum(r["H"])/len(r["H"]), 7)
        v["final"] = round(sum(r["answer_H"])/len(r["answer_H"]), 7)
    if "probe" in r:
        v["probe"] = r["probe"]
    if "score" in r:
        v["distance"] = round(1-r["score"], 7)
    return v


def pack(study, root):
    folder, reader = STUDIES[study]
    sys.path.insert(0, str(root/folder))
    mod = importlib.import_module(reader)
    data = root/folder/"data"
    idea = study == "ideas"
    output = []
    if idea:
        from analyze_fork import joined as forks
        from analyze_readout import joined as final
        from encode_repeat import load
        import numpy as np
        ds = iter(load(data))
        alt = {t["id"]: rows for t,rows in forks(data)}
        greedy = {t["id"]: block["rows"] for t,block in final(data)}
    for part in (["ideas"] if idea else ["fresh", "prior"]):
        samples = mod.joined(data) if idea else mod.joined(data, part)
        for b,coarse,*_ in samples:
            t = b["task"]
            block = {k:t[k] for k in ("id","question","a","b")}
            block.update(bank=part, mapping=coarse, opening=b["native"], paths=[])
            for p in b["paths"]:
                item = {k:p[k] for k in ("arm","start","draw")}
                item["steps"] = [record(row, idea) for row in p["steps"]]
                if idea:
                    matrix = next(ds)
                    for j,v in enumerate(item["steps"], 1):
                        v["distance"] = float(np.min(matrix[j,:j]))
                block["paths"].append(item)
            if idea:
                for key,group in (("fifth",alt), ("greedy",greedy)):
                    block[key] = [dict(source=row["source"], arm=row["arm"],
                                       start=row["start"], draw=row["draw"],
                                       answer=record(row.get("step",row)))
                                  for row in group[t["id"]]]
            output.append(block)
    assert len(output) == (12 if idea else 24)
    dest = HERE/"analysis"/"data"/(study+".json.gz")
    raw = json.dumps(output,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    with dest.open("wb") as file, gzip.GzipFile(filename="",fileobj=file,mode="wb",mtime=0) as archive:
        archive.write(raw)
    print(study, len(output), dest.stat().st_size, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=HERE.parents[1]/"contrib"/"concept_paths")
    p.add_argument("--study", choices=STUDIES)
    args = p.parse_args()
    if args.study:
        pack(args.study, args.root.resolve())
    else:
        for study in STUDIES:
            subprocess.run([sys.executable,"-B",__file__,"--root",str(args.root),
                            "--study",study],check=True)
