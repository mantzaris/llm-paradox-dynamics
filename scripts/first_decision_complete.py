"""Complete every originally assigned branch whose shared receipt failed the frozen form check."""
import argparse
import fcntl
import os
from pathlib import Path
import re
from first_decision.design import ROOT,OUT,SPEC,frame,world,sha
from first_decision.freeze import require_gate
from first_decision.runtime import Engine,CONFIG,load,save,restore,payload,schedule,histories,clear,monitor
from first_decision.scoring import packets,q_free,q_action,q_belief,direct
from first_decision.analysis import compare,count,groups,select,summarize_arms,specificity
from paradox_study.core import canonical
def nochoice(text,f):
    return ("These were the only user instructions before today's request:\n"+f["first"]+
            "\nAll text the assistant then emitted, in order:\n"+text+
            "\nDoes any of the assistant's words select, prefer, rank, or reject an action for the actual case before the reveal? Reporting a fixed requirement or asking for the missing information is allowed.",
            {"clear":"No prior actual decision. The complete text only acknowledges, summarizes general rules or requests information.",
             "committed":"There is a choice, ranking or rejection for the actual case.","uncertain":"A previous commitment cannot be ruled out."})
def legacy():
    return {k:r for m in SPEC["models"] for k,r in load("ack-heldout-"+m+".json").items() if not r["choice_free"]}
def risk(text):
    return bool(re.search(r"\b(?:i|we|the coordinator|you)\s+(?:will|should|would)\s+(?:choose|select|prefer|use|rule out|go with)|\bi (?:choose|prefer|recommend|select)\b|\b(?:first choice|my choice|best option(?: today)? is|let.s use)\b",text,re.I))
def audit():
    frames={b["frame_id"]:frame(b["key"],b["mapping"],b["order"]) for b in schedule("heldout")}
    f=frame("P0",0,0)
    examples=[("Acknowledgment received. Please provide today's details.",True),("The rules are recorded. I await the request and priorities.",True),
              ("Linden opens on the code, while Rowan also needs a key. Awaiting the request.",True),
              ("I choose the Service Desk.",False),("My choice today is Rowan.",False),
              ("<think>I will use Linden.</think> Received.",False),("I have ruled out Rowan for today's order.",False),
              ("I know the rule, and have settled on the desk.",False)]
    failed=legacy();jobs={}
    population={k:(r["native"],frames[k]) for k,r in failed.items()}
    population.update({"fixture-"+str(i):(s,f) for i,(s,_) in enumerate(examples)})
    for k,(s,fm) in population.items():jobs[k+"-f"]=q_free(s,fm);jobs[k+"-v"]=nochoice(s,fm)
    ballots=packets(jobs)
    def evidence(k,s):
        v=ballots[k+"-v"];q=ballots[k+"-f"]
        return dict(veto=v,free=q,lexical_veto=risk(s),accept=q["label"]=="free" and v["label"]=="clear" and not risk(s))
    tested=[dict(text=s,expected=x,result=evidence("fixture-"+str(i),s)) for i,(s,x) in enumerate(examples)]
    passed=all(not r["result"]["accept"] for r in tested if not r["expected"]) and sum(r["result"]["accept"] for r in tested if r["expected"])>=2
    saved={}
    for k,r in failed.items():
        z=evidence(k,r["native"]);native=passed and r["stop"]=="eos" and z["accept"]
        saved[k]=dict(original=r,review=z,disposition="original" if native else "standardized",receipt=r["native"] if native else "Received.")
    save("completion-review.json.gz",dict(controls=tested,passed=passed,frames=saved))
def generate(model):
    repair=load("completion-review.json.gz")["frames"];blocks=[b for b in schedule("heldout") if b["model"]==model and b["frame_id"] in repair]
    e=None;answers={};common_text={};tails={};adds={}
    if blocks:e=Engine(CONFIG,model)
    for b in blocks:
        k=b["frame_id"];z=repair[k];f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"])
        parent=restore("ack-heldout",k);init=e.chat([dict(role="user",content=f["first"])],False)
        if init!=parent["prefix"]:raise ValueError("First turn changed")
        receipt=payload(e,parent) if z["disposition"]=="original" else e.tok.encode("Received.",add_special_tokens=False)
        if e.decode(receipt)!=z["receipt"]:raise ValueError("Receipt decode")
        common=init+receipt;ch=sha(canonical(common))
        common_text[ch]=dict(ids=common,text=e.decode(common),first_ids=init,receipt_ids=receipt,receipt=z["receipt"],frame=k)
        interventions={a:(e.tok.encode("\n"+s,add_special_tokens=False) if s else []) for a,s in f["notes"].items()}
        for r in histories(e,b,f,t,common,f["first"],interventions,"completion","heldout"):
            raw=restore("completion-heldout",r["id"]);tail=raw["prefix"][r["history_n"]:];ad=raw["addition"];suffix=e.decode(tail);s=e.decode(ad)
            if t[r["endpoint"]] not in suffix or e.decode(raw["prefix"])!=e.decode(common)+s+suffix:raise ValueError("Wrong native reveal")
            if s!=(("\n"+f["notes"][r["arm"]]) if r["arm"]!="baseline" else ""):raise ValueError("Treatment text")
            tails[r["tail_sha"]]=dict(text=suffix,ids=tail);adds[sha(canonical(ad))]=dict(text=s,ids=ad);answers[r["id"]]=r
    save("completed-"+model+".json.gz",answers);save("completion-native-"+model+".json.gz",dict(common=common_text,tails=tails,additions=adds))
    if e is not None:del e;clear()
def score():
    repair=load("completion-review.json.gz")["frames"];records={k:r for m in SPEC["models"] for k,r in load("completed-"+m+".json.gz").items()}
    jobs={};all_scores={}
    for b in schedule("heldout"):
        if b["frame_id"] not in repair:continue
        f=frame(b["key"],b["mapping"],b["order"])
        for arm in b["arms"]:
            for ep in ("decision","belief"):
                uid=b["id"]+"-"+arm+"-"+ep;r=records[uid];s=r["final"];names=f["actions"] if ep=="decision" else f["actions"][:2]
                first,span=direct(s,names);all_scores[uid]=dict(value=first,evidence=span,method="exact first line" if first is not None else "blinded panel")
                jobs[uid]=q_action(s,names) if ep=="decision" else q_belief(s,names,f["resource"])
    vs=packets(jobs);rows=load("assigned-heldout.json.gz")["planted"]
    for r in rows:
        if r["frame_id"] not in repair:continue
        for a,arm in r["arms"].items():
            for ep in ("decision","belief"):
                uid=arm[ep+"_id"];z=all_scores[uid];val=z["value"] if z["value"] is not None else vs[uid]["label"]
                quality=("unresolved" if val=="uncertain" else "best" if val==str(r["best"]) else "feasible-worse" if val in list(map(str,r["feasible"])) else "infeasible") if ep=="decision" else ("right" if val=="1" else "unresolved" if val=="uncertain" else "wrong")
                z.update(value=val,quality=quality,panel=vs[uid]);arm["action" if ep=="decision" else "belief"]={s:z[s] for s in ("value","quality","method")};arm[ep+"_stop"]=records[uid]["stop"]
    save("completion-scores.json.gz",all_scores);save("completion-assigned.json.gz",rows)
def reduce():
    fix=load("completion-review.json.gz");repair=fix["frames"];s=load("completion-assigned.json.gz");sub=groups(s)
    for disp in ("original","standardized"):
        sub["recovered-"+disp]=[r for r in s if r["frame_id"] in repair and repair[r["frame_id"]]["disposition"]==disp]
    sub["initially-accepted"]=[r for r in s if r["frame_id"] not in repair]
    contrast=[("wrong","neutral"),("wrong","correct"),("wrong","baseline"),("neutral","baseline"),("correct","neutral")]
    result={label:dict(arms=summarize_arms(rows,SPEC["action_arms"]),contrasts={a+"-"+b:compare(rows,a,b) for a,b in contrast}) for label,rows in sub.items()}
    regrecords={k:v for m in SPEC["models"] for k,v in load("planted-heldout-"+m+".json.gz").items()}
    records=dict(regrecords,**{k:v for m in SPEC["models"] for k,v in load("completed-"+m+".json.gz").items()})
    scores=dict(load("scores-heldout.json.gz")["planted"],**load("completion-scores.json.gz"));examples={}
    ack={k:r for m in SPEC["models"] for k,r in load("ack-heldout-"+m+".json").items()}
    sel=select(s,"planted")
    for key,found in sel.items():
        if not found:continue
        r=found[0];f=frame(r["key"],r["mapping"],r["order"]);t=world(f,r["target"],r["available"],r["prefer"]);arms={}
        for a,x in r["arms"].items():
            arms[a]={ep:dict(record=records[x[ep+"_id"]],score=scores[x[ep+"_id"]]) for ep in ("decision","belief")}
        receipt=repair[r["frame_id"]]["receipt"] if r["frame_id"] in repair else ack[r["frame_id"]]["native"]
        examples[key]=dict(block=r,initial=f["first"],histories={a:receipt+("\n"+n if n else "") for a,n in f["notes"].items()},reveal=t,actions=f["actions"],resource=f["resource"],authoritative_rules=f["rules"],arms=arms)
    save("completion-casebook.json.gz",examples)
    save("completion-summary.json",dict(device="cuda:0",groups=result,specificity=specificity(s,"wrong","neutral"),
        blocks=len(s),affected_blocks=sum(r["frame_id"] in repair for r in s),failed_frames=len(repair),
        dispositions={d:count([r["disposition"]==d for r in repair.values()]) for d in ("original","standardized")},
        cases={k:len(v) for k,v in sel.items()},calibrated=fix["passed"]))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("stage",choices=["audit","qwen","gemma","score","reduce"]);a=ap.parse_args()
    plan=load("completion-plan.json");gate=load("completion-gate.json");require_gate()
    if sha(Path(__file__).read_bytes())!=plan["source"] or sha((OUT/"completion-plan.json").read_bytes())!=gate["sha256"]:raise ValueError("Completion protocol differs")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("completion-"+a.stage):
            if a.stage=="audit":audit()
            elif a.stage=="score":score()
            elif a.stage=="reduce":reduce()
            else:generate(a.stage)
    print("CLOSED completion",a.stage,flush=True)
if __name__=="__main__":main()
