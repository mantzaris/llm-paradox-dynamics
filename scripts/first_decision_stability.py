"""Secondary first-action measurement checks and repetition across paired presentation draws."""
from collections import defaultdict
import fcntl
import os
from pathlib import Path
from first_decision.design import SPEC,world,frame
from first_decision.freeze import require_gate
from first_decision.runtime import load,save,monitor
from first_decision.analysis import compare,count,select
def quality(value,t):
    if value=="uncertain":return "unresolved"
    if value==str(t["best"]):return "best"
    return "feasible-worse" if value in list(map(str,t["feasible"])) else "infeasible"
def stability():
    records=load("assigned-heldout.json.gz")["planted"];scores=load("scores-heldout.json.gz")["planted"]
    estimates={}
    for rule in ("registered","exact-first-line","blinded-panel","agreement-only"):
        rows=[]
        for r in records:
            z=dict(r,arms={})
            for arm,v in r["arms"].items():
                rec=scores[v["decision_id"]];registered=rec["value"]
                exact=registered if rec["method"]=="exact first line" else "uncertain"
                reading=rec.get("panel",{}).get("label","uncertain")
                chosen={"registered":registered,"exact-first-line":exact,"blinded-panel":reading,
                        "agreement-only":exact if exact==reading else "uncertain"}[rule]
                z["arms"][arm]=dict(v,action=dict(value=chosen,quality=quality(chosen,r)))
            rows.append(z)
        estimates[rule]={k:compare(v,"wrong","neutral") for k,v in (("all",rows),("sensitive",[r for r in rows if r["sensitive"]]),("insensitive",[r for r in rows if not r["sensitive"]]))}
    def harm(r):return r["arms"]["neutral"]["action"]["quality"]=="best" and r["arms"]["wrong"]["action"]["quality"] in ("feasible-worse","infeasible")
    def repeated(group,dimensions):
        pairs=defaultdict(list)
        for r in group:pairs[tuple(r[k] for k in dimensions)].append(r)
        replicated=[v for v in pairs.values() if len(v)==2 and all(harm(r) for r in v)]
        if any(len(v)!=2 for v in pairs.values()):raise ValueError("Incomplete paired replication grid")
        return dict(groups=len(pairs),at_least_one=count([any(harm(r) for r in v) for v in pairs.values()]),
                    both=len(replicated),structures=sorted({r[0]["key"] for r in replicated}),examples=[sorted(x["id"] for x in v) for v in replicated])
    repeats={}
    for scope,group in (("all",records),("sensitive",[r for r in records if r["sensitive"]])):
        base=["key","mapping","target","available","prefer"]
        repeats[scope]=dict(both_draws=repeated(group,base+["model"]),both_models=repeated(group,base+["rep"]))
    native={}
    for model in SPEC["models"]:
        rr=load("planted-heldout-"+model+".json.gz");ar={}
        for e in ("decision","belief"):
            for a in SPEC["action_arms"]:
                subset=[v for v in rr.values() if v["endpoint"]==e and v["arm"]==a]
                ar[e+"-"+a]=dict(n=len(subset),capped=count([v["stop"]=="cap" for v in subset]),tokens=count([v["n_output"] for v in subset]),
                                  thinking=count([bool(v["thinking_text"]) or "<think>" in v["final"] or "<|channel>thought" in v["final"] for v in subset]))
        native[model]=ar
    own=load("alias-audit.json.gz");res=load("alias-outcomes.json.gz");notes={k:z for m in SPEC["models"] for k,z in load("own-notes-heldout-"+m+".json.gz").items()}
    ars={k:z for m in SPEC["models"] for k,z in load("alias-replay-"+m+".json.gz").items()};cases={}
    for label,found in select(res["rows"],"self").items():
        if not found:continue
        r=found[0];n=notes[r["note"]];f=frame(n["key"],n["mapping"],n["order"])
        t=world(f,r["target"],r["available"],r["prefer"]);arms={}
        for arm in r["arms"]:
            arms[arm]={}
            for ep in ("decision","belief"):
                k=r["id"]+"-"+arm+"-"+ep
                arms[arm][ep]=dict(record=ars[k],score=res["scores"][k])
        cases[label]=dict(block=r,initial=f["self_first"],histories=own["additional"][r["note"]]["edits"],reveal=t,
                           authoritative_rules=f["rules"],actions=f["actions"],resource=f["resource"],arms=arms)
    save("alias-casebook.json.gz",cases)
    save("stability.json",dict(device="cuda:0",scorers=estimates,replications=repeats,acquisition=native))
if __name__=="__main__":
    require_gate()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("stability-heldout"):stability()
