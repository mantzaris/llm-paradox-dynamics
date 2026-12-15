"""Reuse completed reviews before all three invariant reveals and check priority regressions."""
import argparse
import fcntl
import os
from pathlib import Path

from decision_rescue.acquire import compact, load, monitor, save
from decision_rescue.analysis import contrast
from decision_rescue.design import CFG, OUT, frame, require_registration, sha, world
from decision_rescue.replay import ready
from first_decision.runtime import CONFIG, Engine, clear, rec
from first_decision.scoring import packets, q_action
from paradox_study.core import restore
from rescue_sensitivity import ARMS, extraction

def generate(model):
    roster=ready("heldout");native=load(f"native-heldout-{model}.json.gz");parts=native["parts"]
    reviews=load(f"extended-reviews-{model}.json.gz");old=load(f"endpoints-heldout-{model}.json.gz")
    e=Engine(CONFIG,model);out={}
    for k,n in roster.items():
        if n["model"]!=model:continue
        for a in ARMS:
            rid=k+"-"+a;h=native["histories"][rid]
            common=[t for key in h[:3] for t in parts[key]["ids"]]+reviews[rid]["ids"]
            for w in CFG["worlds"][1:]:
                uid=k+"-"+w+"-0-"+a+"-decision";r=restore("endpoint-heldout",uid)
                pre=common+parts[old[uid]["tail"]]["ids"];group="endpoint-heldout"
                if pre!=r["prefix"]:
                    group="control-extended";r=rec(e,group,uid,pre,r["cap"],r["seed"])
                out[uid]=dict(record=compact(r),group=group,source=k,arm=a,world=w)
        save(f"extended-controls-{model}.json.gz",out)
    del e;clear();print("CONTROL CONTINUATIONS",model,len(out),flush=True)
def analyze():
    roster=ready("heldout");near=load("sensitivity-assignments.json.gz");wr=load("extended-readings.json.gz")
    ends={}
    for m in CFG["models"]:ends.update(load("extended-controls-"+m+".json.gz"))
    jobs={uid:q_action(x["record"]["final"],frame(roster[x["source"]])["names"]) for uid,x in ends.items()}
    ballots=packets(jobs);save("extended-control-ballots.json.gz",ballots);grades={};contrasts={};examples={}
    for label,newrows,parents,do_opening in (("opening",near["extended"],near["leading"],True),("panel",near["extended_registered_reader"],load("assigned-heldout.json.gz"),False)):
        rows=list(newrows)
        for parent in parents:
            if parent["world"]=="sensitive":continue
            r=dict(parent,arms=dict(parent["arms"]));k=r["source"];n=roster[k];f=frame(n);w=world(n,r["world"])
            for a in ARMS:
                uid=r["id"]+"-"+a+"-decision";t=extraction(ends[uid]["record"],f,w,ballots[uid],wr[k+"-"+a]["native_ok"],"decision",do_opening)
                r["arms"][a]=t;grades.setdefault(uid,{})[label]=t
            rows.append(r)
        for m in CFG["models"]:
          for kind in ("own","accurate","planted"):
            pop=[r for r in rows if (r["model"],r["kind"])==(m,kind)]
            for w in [*CFG["worlds"],"invariant","all"]:
                selected=[r for r in pop if w=="all" or (r["world"] in CFG["worlds"][1:] if w=="invariant" else r["world"]==w)]
                for tag,t,c in (("D-G","self-check","generic"),("C-D","correction","self-check")):
                    key="/".join((label,m,kind,w,tag));v=contrast(selected,t,c);contrasts[key]=v
                    if label!="opening" or kind!="own" or w!="invariant" or tag!="D-G":continue
                    for ev in ("rescue","regression"):
                        if not v[ev]["ids"]:continue
                        uid=sorted(v[ev]["ids"])[0];r=next(x for x in selected if x["id"]==uid);n=roster[r["source"]]
                        rev=load("extended-reviews-"+m+".json.gz")
                        examples[key+"/"+ev]=dict(id=uid,model=m,source=r["source"],family=r["family"],note=n["text"],rules=frame(n)["rules"],reveal=world(n,r["world"])["decision"],
                                    arms={a:dict(review=rev[r["source"]+"-"+a]["text"],answer=ends[uid+"-"+a+"-decision"]["record"]["final"],grade=r["arms"][a]) for a in ARMS})
    save("extended-control-grades.json.gz",grades);save("extended-control-summary.json.gz",dict(contrasts=contrasts,cases=examples))
    print("CONTROL ANALYSIS",len(ends),"endpoints",flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("generate","analyze"));p.add_argument("model",nargs="?",choices=CFG["models"]);a=p.parse_args()
    require_registration();plan=load("control-extension-plan.json")
    if sha(Path(__file__).read_bytes())!=plan["implementation"] or sha((OUT/"sensitivity-summary.json.gz").read_bytes())!=plan["sensitive_results"]:raise ValueError("Changed extended control protocol")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("control-extension-"+a.stage+"-"+(a.model or "panel")):
            if a.stage=="generate":generate(a.model)
            else:analyze()
if __name__=="__main__":main()
