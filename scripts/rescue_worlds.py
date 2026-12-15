"""Tabulate the registered and printed first actions for each of the four delayed requests."""
from pathlib import Path
import os
import fcntl
from decision_rescue.acquire import load, save, monitor
from decision_rescue.analysis import contrast
from decision_rescue.design import CFG, frame, world, require_registration
from decision_rescue.replay import ready

def run():
    roster=ready("heldout")
    original=load("assigned-heldout.json.gz")
    audited=load("sensitivity-assignments.json.gz")["leading"]
    endpoints={}
    for m in CFG["models"]:endpoints.update(load("endpoints-heldout-"+m+".json.gz"))
    result={};examples={}
    for label,rows in (("registered",original),("opening",audited)):
        for m in CFG["models"]:
            pop=[r for r in rows if r["kind"]=="own" and r["model"]==m]
            for w in [*CFG["worlds"],"invariant"]:
                selected=[r for r in pop if (r["world"] in CFG["worlds"][1:] if w=="invariant" else r["world"]==w)]
                for t,c,ct in (("correction","reminder","C-B"),("self-check","generic","D-G")):
                    key="/".join((label,m,w,ct));result[key]=contrast(selected,t,c)
                    if label=="opening" and w=="invariant":
                        for event in ("regression","rescue"):
                            ids=result[key][event]["ids"]
                            if not ids:continue
                            id0=sorted(ids)[0];r=next(row for row in selected if row["id"]==id0)
                            n=roster[r["source"]];f=frame(n)
                            examples[key+"/"+event]=dict(id=id0,model=m,world=r["world"],source=r["source"],rules=f["rules"],names=f["names"],note=n["text"],witness=n["witness"],initial=f["first"],reveal=world(n,r["world"])["decision"],
                                arms={a:dict(message=f["messages"].get(a,""),answer=endpoints[id0+"-"+a+"-decision"]["record"]["final"],score=r["arms"][a]) for a in (c,t)})
    save("world-audit.json.gz",dict(contrasts=result,cases=examples))
    print("Verified comparisons for all four registered reveals on CUDA.",flush=True)
if __name__=="__main__":
    require_registration()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("world-audit"):run()
