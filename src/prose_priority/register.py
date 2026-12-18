"""Seal the exact stimuli, rule readings, assignment frame and historic file fingerprints."""
import argparse
from collections import Counter
import subprocess
import sys
from .design import (CONFIG,CUES,MODEL,NUMBERED,PILOT,REFERENCE,RESULTS,ROOT,assignments,
                     canonical,digest,read,save,scenarios)
from .checks import check_bank,fixtures,require

def historical(repo, reference=REFERENCE):
    lines=subprocess.check_output(["git","ls-tree","-r",reference,"--","results","figures","pilots"],cwd=repo).splitlines()
    groups={}
    for area in ("figures","results","pilots"):
        selected=[x for x in lines if x.split(b"\t",1)[1].startswith((area+"/").encode())
                  and not x.split(b"\t",1)[1].startswith(tuple((area+"/"+name+"/").encode() for name in ("prose_priority","prose_continuation")))]
        groups[area]=dict(files=len(selected),sha256=digest(b"\n".join(selected)))
    return groups

def seal(repo):
    stimuli=check_bank(); frame=list(assignments()); keys=[r[0] for r in frame]
    cells=Counter(tuple(k.split("/")[j] for j in (7,5,4)) for k in keys)
    require(len(frame)==len(set(keys))==36864 and len(cells)==16 and set(cells.values())=={2304}, "Incomplete assignment frame")
    require(len({seed for _,seed in frame})==288,"Distinct original vignette seeds")
    residue=read(NUMBERED/"assignments.json.gz"); inherited=dict(residue)
    for k,seed in frame:
        bits=k.split("/")
        require(inherited["/".join(bits[:5]+bits[6:])]==seed,"Seed drift")
    files=["configs/prose_priority/protocol.md","configs/prose_priority/phrasing.json","configs/recovery_confirmation/families.json",
           "src/prose_priority/design.py","src/prose_priority/checks.py","pilots/decision_recovery/scoring.py",
           "pilots/decision_recovery/evidence/decision-cues.safetensors","results/recovery_confirmation/assignments.json.gz",
           "results/recovery_confirmation/native-registry.json.gz","results/recovery_confirmation/summary.json",
           "results/recovery_confirmation/scorer-fixtures.json.gz"]
    baseline_paper={p:digest(subprocess.check_output(["git","show",REFERENCE+":"+p],cwd=repo)) for p in ("report.tex","report.pdf","references.bib")}
    register=dict(reference=REFERENCE, checkpoint=MODEL, families=24,vignettes=96,stimuli=len(stimuli),decisions=len(frame),
                  cells={"/".join(k):n for k,n in cells.items()}, stimuli_hash=digest(canonical(stimuli)),frame_hash=digest(canonical(frame)),
                  fixtures=fixtures(),frozen_inputs={p:digest((ROOT/p).read_bytes()) for p in files},
                  historical=historical(repo),prior_paper=baseline_paper,
                  balance="Two per menu order, underlying ranking, availability, favorite position, phrasing and lower-option order.",
                  independent_rules="All 768 rendered rules and rankings agree with the archived numbered rule solutions.")
    save(RESULTS/"stimuli.json.gz",stimuli);save(RESULTS/"assignments.json.gz",frame)
    save(RESULTS/"registration.json",register)
    print("Sealed",len(frame),"decisions,",len(stimuli),"rendered requests and",len(cells),"balanced cells")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",required=True);seal(p.parse_args().repo)
