"""Frozen source records and a compact, independently reconstructible continuation roster."""
import argparse
from collections import Counter
from pathlib import Path
import subprocess

from prose_priority.checks import require
from prose_priority.design import CUES, POSITIONS, RESULTS as ORIGINAL, ROOT, STATES, canonical, digest, read, save
from prose_priority.evidence import collect

REFERENCE = "42830881adf027099fe99dc1ace8956af50d7675"
CONFIG = ROOT / "configs/prose_continuation"
RESULTS = ROOT / "results/prose_continuation"
EXPECTED = {"none":198, "plain":265, "learned":7, "random":261}
LIMIT = 256
CUT = 72

def historical(repo, revision=REFERENCE):
    lines=subprocess.check_output(["git","ls-tree","-r",revision,"--","results","figures","pilots"],cwd=repo).splitlines()
    groups={}
    for area in ("results","figures","pilots"):
        rows=[line for line in lines if line.split(b"\t")[1].startswith((area+"/").encode())
              and not line.split(b"\t")[1].startswith((area+"/prose_continuation/").encode())]
        groups[area]=dict(files=len(rows),sha256=digest(b"\n".join(rows)))
    return groups

def prefix_id(obs):
    return digest(canonical([obs["prefill"],obs["tokens"]]))

def cell_key(uid):
    _,_,_,_,state,position,_,cue=uid.split("/")
    return "/".join((state,position,cue))

def roster():
    scores,raw,shards=collect(ORIGINAL)
    require(scores==read(ORIGINAL/"scores.json.gz") and shards==read(ORIGINAL/"headline.json")["shards"],"Original sources")
    seeds=dict(read(ORIGINAL/"assignments.json.gz"))
    entries={}
    for uid,row in raw.items():
        if row["stop"]!="cap" or scores[uid]["reading"]["value"] is not None:
            continue
        require(len(row["tokens"])==CUT and scores[uid]["rank"]>=3,"Capped undecided prefix")
        entries[uid]=dict(seed=seeds[uid],prefill=row["prefill"],cue_hash=row["cue_hash"],
                          answer_tokens_sha256=digest(canonical(row["tokens"])),prefix_sha256=prefix_id(row),
                          original_grade=scores[uid]["grade"])
    counts=Counter(k.rsplit("/",1)[1] for k in entries)
    require(counts==EXPECTED and len(raw)-len(entries)==36133,"Eligibility counts")
    return entries

def register(repo):
    entries=roster()
    counts=Counter(cell_key(k) for k in entries)
    cells={"/".join((b,p,c)):counts["/".join((b,p,c))] for b in STATES for p in POSITIONS for c in CUES}
    parts=["README.md","report.tex","report.pdf","references.bib"]
    previous={p:digest(subprocess.check_output(["git","show",REFERENCE+":"+p],cwd=repo)) for p in parts}
    source=("results/prose_priority/assignments.json.gz","results/prose_priority/scores.json.gz",
            "results/prose_priority/native-registry.json.gz","results/prose_priority/development.json.gz",
            "results/prose_priority/bootstrap.json.gz","pilots/decision_recovery/scoring.py",
            "pilots/decision_recovery/evidence/decision-cues.safetensors","configs/prose_continuation/protocol.md")
    record=dict(reference=REFERENCE,assigned=36864,eligible=len(entries),carried=36133,by_cue=EXPECTED,
                by_cell=cells,roster_sha256=digest(canonical(entries)),cut=CUT,limit=LIMIT,previous=previous,
                frozen_files={p:digest((ROOT/p).read_bytes()) for p in source},historical=historical(repo))
    save(RESULTS/"eligible.json.gz",entries)
    save(RESULTS/"registration.json",record)
    print("Registered",len(entries),"eligible native prefixes and 36,133 other decisions")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,required=True)
    register(parser.parse_args().repo)
