"""Extract the first commitment blind to assignment, reveal and task oracle."""
from first_decision.scoring import direct,packets,q_action,q_belief
from .acquire import load,save
from .design import CFG,frame,world
from .replay import ready
from .screen import inspect

def quality(value,w):
    if value=="uncertain":return "unresolved"
    if value==str(w["best"]):return "best"
    return "worse" if value in list(map(str,w["feasible"])) else "infeasible"
def evaluate(split):
    roster=ready(split);reviews={};endpoints={}
    for m in CFG["models"]:
        endpoints.update(load(f"endpoints-{split}-{m}.json.gz"))
        reviews.update(load(f"reviews-{split}-{m}.json.gz"))
    revrows={}
    for k,n in roster.items():
        for arm in ("self-check","generic"):
            rid=k+"-"+arm;r=reviews[rid];revrows[rid]=dict(n,text=r["text"],record=r["record"])
    new=inspect(revrows);jobs={};literal={};scores={}
    for k,r in endpoints.items():
        n=roster[r["source"]];f=frame(n);txt=r["record"]["final"];action=r["endpoint"]=="decision"
        names=f["names"] if action else f["names"][:2]
        literal[k]=direct(txt,names)
        jobs[k]=q_action(txt,names) if action else q_belief(txt,names,f["resource"])
    votes=packets(jobs)
    for k,r in endpoints.items():
        n=roster[r["source"]];w=world(n,r["world"]);v,quote=literal[k]
        value=v if v is not None else votes[k]["label"]
        action=r["endpoint"]=="decision"
        revealed=quality(value,w) if action else ("unresolved" if value=="uncertain" else "right" if value=="1" else "wrong")
        review=new.get(n["id"]+"-"+r["arm"])
        choice_ok=not review or review["native_ok"]
        score=revealed if choice_ok or not action else "unresolved"
        scores[k]=dict(value=value,quality=score,revealed=revealed,choice_free_review=choice_ok,
                       evidence=quote,method="literal" if v is not None else "panel",panel=votes[k],stop=r["record"]["stop"])
    save("review-readings-"+split+".json.gz",new);save("scores-"+split+".json.gz",scores)
    print("SCORED",split,len(scores),"endpoints and",len(new),"pre-reveal review texts",flush=True)
