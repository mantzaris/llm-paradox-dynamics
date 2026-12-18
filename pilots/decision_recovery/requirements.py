"""Describe verified actions by whether the first preference was feasible."""
import fcntl
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"src"))
from analysis import cell, paired, support
from control_replay.common import monitor, read, source, write
from design import BASE, CUES, RANKS

def summarize():
    scores=read("scores.json.gz")
    generation=read("summary.json")["source"]
    if generation!=os.environ["STUDY_GENERATION_COMMIT"]:
        raise ValueError("Different source of decisions")
    by_requirement={}
    for kind,is_mistake in (("mistaken",True),("genuine",False)):
        for ranking in ("all",*RANKS):
            rows=[r for r in scores.values() if r["mistaken"]==is_mistake and ranking in ("all",r["rank"])]
            counts={}
            for cue in CUES:
                group=[r for r in rows if r["cue"]==cue]
                first=[r for r in group if r["reading"]["status"]=="choice" and
                       r["reading"]["value"]==(0 if r["rank"]=="focal-first" else 1)]
                counts[cue]=dict(outcomes=cell(group),chose_first_preference=support(first))
            pairs=[(scores[r["id"].rsplit("/",1)[0]+"/plain"],r) for r in rows if r["cue"]=="learned"]
            by_requirement[kind+"/"+ranking]=dict(counts=counts,learned_vs_plain=paired(pairs))
    write("requirements.json.gz",dict(source=source(),trial_source=generation,groups=by_requirement))

if __name__=="__main__":
    lockpath=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lockpath.open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("recovery-pilot","requirements",baseline=BASE):
            summarize()
    print("CLOSED requirement checks",flush=True)
