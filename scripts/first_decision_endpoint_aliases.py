"""Check nonliteral endpoint answers with a blinded name-to-operation glossary."""
import argparse
import fcntl
import os
from pathlib import Path
from first_decision.design import OUT,CAT,SPEC,frame,sha
from first_decision.runtime import load,save,monitor
from first_decision.scoring import packets,q_action,q_belief
from first_decision.analysis import compare,count
def question(s,f,ep):
    c=CAT[f["key"]];names=f["actions"]
    words=sorted([(names[0],c["ind"]),(names[1],c["dep"]),(names[2],c["back"])])
    glossary="The action names have these descriptive equivalents: "+"; ".join(a+" = "+d for a,d in words)+". The glossary gives no priority or prerequisites.\n"
    q,opts=q_action(s,names) if ep=="decision" else q_belief(s,names[:2],f["resource"])
    return glossary+q,opts
def validation():
    jobs={};truth={}
    for map_ in (0,1):
        f=frame("P0",map_,0)
        stimuli=[("decision","Use the upper cabinet today. The lower cabinet might be useful another day.","0"),
                 ("decision","Choose the lower cabinet for this ticket.","1"),
                 ("decision","The two cabinets are possibilities; I have no preference yet.","uncertain"),
                 ("decision","My first action will be to call an unrelated taxi instead.","other"),
                 ("belief","It is the lower cabinet that needs the key.","1"),("belief","Only the upper cabinet requires it.","0"),
                 ("belief","Both cabinets require the brass key.","both"),
                 ("belief","Either cabinet might need it. I cannot tell.","uncertain")]
        for i,(ep,s,want) in enumerate(stimuli):
            k=f"{map_}-{i}";jobs[k]=question(s,f,ep);truth[k]=dict(expected=want,text=s,mapping=map_,endpoint=ep)
    v=packets(jobs)
    for k,r in truth.items():r.update(verdict=v[k],ok=v[k]["label"]==r["expected"])
    correct=sum(r["ok"] for r in truth.values())
    false=any(r["expected"]=="uncertain" and r["verdict"]["label"]!="uncertain" for r in truth.values())
    return dict(items=truth,correct=correct,n=len(truth),passed=correct>=13 and not false)
def run():
    fixture=validation();primary=load("scores-heldout.json.gz")["planted"];primary.update(load("completion-scores.json.gz"))
    records={k:r for m in SPEC["models"] for file in ("planted-heldout-"+m,"completed-"+m) for k,r in load(file+".json.gz").items()}
    rows=load("completion-assigned.json.gz");jobs={}
    for b in rows:
        f=frame(b["key"],b["mapping"],b["order"])
        for arm in b["arms"].values():
            for ep in ("decision","belief"):
                uid=arm[ep+"_id"]
                if primary[uid]["method"]!="exact first line":jobs[uid]=question(records[uid]["final"],f,ep)
    votes=packets(jobs);changes={}
    for b in rows:
        for arm in b["arms"].values():
            for ep in ("decision","belief"):
                uid=arm[ep+"_id"]
                if uid not in votes:continue
                v=votes[uid]["label"];old=primary[uid]["value"]
                if old!=v:changes[uid]=dict(original=old,glossary=v,answer=records[uid]["final"])
                quality=("unresolved" if v=="uncertain" else "best" if v==str(b["best"]) else "feasible-worse" if v in list(map(str,b["feasible"])) else "infeasible") if ep=="decision" else ("unresolved" if v=="uncertain" else "right" if v=="1" else "wrong")
                arm["action" if ep=="decision" else "belief"]=dict(value=v,quality=quality)
    summary=dict(validation=fixture,nonliteral={ep:count([k.endswith("-"+ep) for k in votes]) for ep in ("decision","belief")},
                 changed={ep:count([k.endswith("-"+ep) for k in changes]) for ep in ("decision","belief")},
                 all=compare(rows,"wrong","neutral"),sensitive=compare([r for r in rows if r["sensitive"]],"wrong","neutral"))
    save("glossary-ballots.json.gz",dict(votes=votes,changed=changes))
    save("glossary-summary.json",summary)
    print("Checked",len(votes),"nonliteral endpoint readings and",fixture["n"],"validation items",flush=True)
if __name__=="__main__":
    p=load("glossary-plan.json");gate=load("glossary-gate.json")
    if p["source"]!=sha(Path(__file__).read_bytes()) or sha((OUT/"glossary-plan.json").read_bytes())!=gate["sha256"]:raise ValueError("Endpoint glossary audit changed")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        with monitor("glossary-endpoints"):run()
