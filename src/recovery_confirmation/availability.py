"""Count what the same cue chose on both sides of the one-word resource edit."""
import fcntl
import os
from pathlib import Path
import torch
from control_replay.common import monitor,source
from paradox_study.core import DEVICE,data_root
from .analysis import clusters,mate,support
from .design import CUES,REFERENCE,read,save

def rank_label(r):
    if r["choice"] is None:return r["grade"]
    if r["choice"]==r["first"]:return "first"
    return "second" if r["choice"]==1-r["first"] else "third"
def measure():
    dest=data_root()/"products";scores=read(dest/"scores.json.gz")
    gen=os.environ["STUDY_GENERATION_COMMIT"]
    if read(dest/"summary.json")["generation_source"]!=gen:raise ValueError("Different input decisions")
    labels=("first","second","third","no explicit choice","ambiguous");matrices={}
    for cue in CUES:
        rows=[r for r in scores.values() if r["cue"]==cue and r["state"]=="feasible"]
        cells={(l,h):[] for l in labels for h in labels}
        for a in rows:
            b=mate(scores,a,state="blocked")
            cells[rank_label(a),rank_label(b)].append(a)
        matrices[cue]={l+"/"+h:support(v) for (l,h),v in cells.items()}
    learned=[r for r in scores.values() if r["cue"]=="learned" and r["state"]=="feasible"]
    both=[];persist=[];difference=[]
    for a in learned:
        l,r=mate(scores,a,cue="plain"),mate(scores,a,state="blocked")
        p=mate(scores,l,state="blocked")
        both.append(int(a["grade"]==r["grade"]=="best")-int(l["grade"]==p["grade"]=="best"))
        persist.append(int(a["choice"]==r["choice"]==a["first"])-int(l["choice"]==p["choice"]==a["first"]))
        difference.append((int(a["choice"]==a["first"])-int(r["choice"]==a["first"]))-
                          (int(l["choice"]==a["first"])-int(p["choice"]==a["first"])))
    draws=torch.randint(24,(10000,24),device=DEVICE,generator=torch.Generator(device=DEVICE).manual_seed(461219))
    z=clusters(learned,[both,persist,difference],draws)
    save(dest/"availability-pairs.json.gz",dict(source=source(),generation=gen,pairs_per_cue=len(learned),
         matrices=matrices,learned_minus_plain=dict(best_in_both=z[0],first_in_both=z[1],first_choice_sensitivity=z[2])))
if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("recovery-confirmation","availability",baseline=REFERENCE):measure()
    print("CLOSED availability pairs",flush=True)
