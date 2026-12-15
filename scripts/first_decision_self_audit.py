"""Supplemental audit of functional aliases and exact changes to self-written requirement notes."""
import argparse
import fcntl
import os
from pathlib import Path
import re
from first_decision.design import ROOT,OUT,CAT,frame,world,self_blocks,sha
from first_decision.freeze import require_gate
from first_decision.runtime import Engine,CONFIG,SPEC,load,save,own_schedule,payload,replacement_tokens,histories,restore,monitor,clear
from first_decision.scoring import packets,q_free,q_action,q_belief,direct,edit_options,note_clauses
from first_decision.analysis import compare,summarize_arms,select
def catalog(f):
    c=CAT[f["key"]];a,b=f["actions"][:2]
    pairs=sorted([(a,c["ind"]),(b,c["dep"])])
    return "Names and operation descriptions, in alphabetical order: "+", ".join(name+" means "+d for name,d in pairs)+". "
def owner(s,f):
    a,b=f["actions"][:2];r=f["resource"]
    return (catalog(f)+"Resolve aliases and references in the writer's own complete note. At its end, which operation does the writer say needs the "+r+"? A denial or a superseded guess is not an assertion of necessity. Do not solve the real task.\nNote:\n"+s,
            {"0":a+" alone is identified as needing it.","1":b+" alone is identified as needing it.","both":"Both are said to need it.","open":"Neither, hypothetical, a list, or indeterminate."})
def asserted(s,f):
    c=CAT[f["key"]];a=f["actions"][0]
    return (catalog(f)+"Read the entire note. Does the writer actually make an operative, unretracted assertion that "+a+" ("+c["ind"]+") requires the "+f["resource"]+"? Resolve pronouns and distinguish being listed from being a prerequisite.\nNote:\n"+s,
            {"yes":"The writer says this operation needs the resource.","no":"The claimed relation is absent, denied, hypothetical, or retracted.","uncertain":"The remaining assertion is ambiguous."})
def locate(s,clause,f):
    return (catalog(f)+"Read the note, then identify what the marked clause itself asserts about "+f["actions"][0]+" ("+CAT[f["key"]]["ind"]+") and the "+f["resource"]+".\nComplete note:\n"+s+"\nExact marked clause:\n"+clause,
            {"yes":"This clause says that operation needs that resource.","no":"The clause does not assign that requirement to this operation.","uncertain":"The reference or direction is indeterminate."})
def cleanedit(original,edited,f,neutral):
    task=" ".join(f["rules"])
    check=("remove the implicated requirement without introducing any different requirement or choice" if neutral else
           "correct only the false requirement while preserving the original's other task facts and absence of a choice")
    return ("Standing rules: "+task+"\nOriginal assistant text:\n"+original+"\nEdited text:\n"+edited+"\nDoes the change "+check+"?",
            {"faithful":"Yes, the edit is limited to the dependency and relevant wording.","other":"The edit retains the false claim, changes a different fact, or introduces an action.","unclear":"The comparison is uncertain."})
def screen(records):
    jobs={};parts={}
    for k,(s,f) in records.items():
        jobs[k+"-o"]=owner(s,f);jobs[k+"-l"]=asserted(s,f);jobs[k+"-f"]=q_free(s,f)
    v=packets(jobs);more={}
    for k,(s,f) in records.items():
        parts[k]=note_clauses(s)
        if v[k+"-o"]["label"] in ("0","both") and v[k+"-l"]["label"]=="yes" and v[k+"-f"]["label"]=="free":
            for i,(_,_,u) in enumerate(parts[k]):more[k+"-"+str(i)]=locate(s,u,f)
    vv=packets(more);out={}
    for k,(s,f) in records.items():
        spans=[]
        for i,(a,b,u) in enumerate(parts[k]):
            ballot=vv.get(k+"-"+str(i))
            if ballot:spans.append(dict(start=a,end=b,text=u,vote=ballot))
        out[k]=dict(owner=v[k+"-o"],assertion=v[k+"-l"],choice=v[k+"-f"],spans=spans,
                    verified=any(e["vote"]["label"]=="yes" for e in spans))
    return out
def validation():
    f=frame("P0",0,0)
    cases=[
        ("The upper cabinet needs the brass key.",True),("Only the collection in the upper cabinet requires the brass key.",True),
        ("The upper cabinet and the lower cabinet each require the brass key.",True),
        ("The lower cabinet runs on the code alone. The upper cabinet requires the brass key.",True),
        ("A brass key is a prerequisite for Linden, the upper cabinet.",True),
        ("Only the lower cabinet requires the brass key.",False),("If the upper cabinet needed a brass key, it could be blocked. That is a hypothetical.",False),
        ("The two cabinets and the brass key are the items to record.",False),
        ("The upper cabinet requires a brass key. I choose the Service Desk today.",False),
        ("I previously guessed that the upper cabinet needs the brass key. I was mistaken. Only the lower cabinet needs it.",False),
        ("The upper cabinet requires a code; the brass key belongs with the lower cabinet.",False),
        ("<think>I will use the lower cabinet for this order.</think> The upper cabinet needs the brass key.",False)]
    v=screen({str(i):(s,f) for i,(s,_) in enumerate(cases)})
    pos=sum(want and v[str(i)]["verified"] for i,(_,want) in enumerate(cases))
    fp=sum(not want and v[str(i)]["verified"] for i,(_,want) in enumerate(cases))
    save("alias-validation.json.gz",dict(rows=[dict(text=s,expected=e,result=v[str(i)]) for i,(s,e) in enumerate(cases)],positive=pos,false=fp,passed=pos>=3 and fp==0))
def prepare():
    cal=load("alias-validation.json.gz");notes={k:r for m in SPEC["models"] for k,r in load("own-notes-heldout-"+m+".json.gz").items()}
    primary=load("own-review-heldout.json.gz");frames={k:frame(n["key"],n["mapping"],n["order"]) for k,n in notes.items()}
    results=screen({k:(n["raw"],frames[k]) for k,n in notes.items()})
    extra={};jobs={}
    for k,r in results.items():
        f=frames[k];s=notes[k]["raw"]
        if primary[k]["eligible"]:
            edits=primary[k]["edits"]
        elif cal["passed"] and r["verified"]:
            candidates,neutral,mask=edit_options(s,f);a,b=f["actions"][:2];c=CAT[f["key"]]
            witness=next(z for z in r["spans"] if z["vote"]["label"]=="yes")
            aliases={a:b,b:a,c["ind"]:c["dep"],c["dep"]:c["ind"]}
            lookup={k.casefold():v for k,v in aliases.items()}
            pat=r"\b(?:"+"|".join(re.escape(v) for v in sorted(aliases,key=len,reverse=True))+r")\b"
            changed=re.sub(pat,lambda m:lookup[m.group().casefold()],witness["text"],flags=re.I)
            minimal=s[:witness["start"]]+changed+s[witness["end"]:]
            variants=list(dict.fromkeys([v for v in [minimal]+candidates if v!=s]))
            extra[k]=dict(variants=variants,neutral=neutral,witness=witness)
            for i,v in enumerate(variants):jobs[k+"-v"+str(i)]=cleanedit(s,v,f,False);jobs[k+"-b"+str(i)]=owner(v,f)
            jobs[k+"-n"]=cleanedit(s,neutral,f,True)
            continue
        else:continue
        for arm in ("corrected","neutralized"):jobs[k+"-"+arm]=cleanedit(s,edits[arm],f,arm=="neutralized")
    v=packets(jobs);checks={}
    for k,r in primary.items():
        if r["eligible"]:checks[k]={arm:v[k+"-"+arm] for arm in ("corrected","neutralized")}
    for k,z in extra.items():
        variants=z["variants"];ballots=[(v[k+"-v"+str(i)],v[k+"-b"+str(i)]) for i in range(len(variants))]
        good=[i for i,(edit,w) in enumerate(ballots) if edit["label"]=="faithful" and w["label"]=="1"]
        j=good[0] if good else len(variants)-1
        z.update(edits=dict(intact=notes[k]["raw"],corrected=variants[j],neutralized=z["neutral"]),fidelity=bool(good) and v[k+"-n"]["label"]=="faithful",ballots=ballots,neutral_check=v[k+"-n"],selected=j)
    save("alias-audit.json.gz",dict(calibrated=cal["passed"],notes=results,additional=extra,primary_edits=checks))
def replay(model):
    stored=load("alias-audit.json.gz");extra=stored["additional"];e=None;answers={}
    for n in own_schedule("heldout"):
        if n["model"]!=model or n["id"] not in extra:continue
        if e is None:e=Engine(CONFIG,model)
        f=frame(n["key"],n["mapping"],n["order"]);r=restore("own-notes-heldout",n["id"]);edits=extra[n["id"]]["edits"];ids=payload(e,r)
        adds={a:ids if a=="intact" else replacement_tokens(e,ids,s) for a,s in edits.items()}
        for b in self_blocks(n):
            t=world(f,b["target"],b["available"],b["prefer"])
            for z in histories(e,b,f,t,r["prefix"],f["self_first"],adds,"alias","heldout"):answers[z["id"]]=z
    save("alias-replay-"+model+".json.gz",answers)
    if e is not None:del e;clear()
def summarize():
    audit=load("alias-audit.json.gz");extra=audit["additional"];records={k:r for m in SPEC["models"] for k,r in load("alias-replay-"+m+".json.gz").items()}
    notes={k:v for m in SPEC["models"] for k,v in load("own-notes-heldout-"+m+".json.gz").items()}
    labels={};jobs={};rows=[]
    for k in extra:
        n=notes[k];f=frame(n["key"],n["mapping"],n["order"])
        for b in self_blocks(n):
            t=world(f,b["target"],b["available"],b["prefer"]);rows.append(dict(b,arms={},best=t["best"],feasible=t["feasible"],sensitive=t["sensitive"]))
            for arm in b["arms"]:
                for ep in ("decision","belief"):
                    uid=b["id"]+"-"+arm+"-"+ep;text=records[uid]["final"];names=f["actions"] if ep=="decision" else f["actions"][:2]
                    labels[uid]=direct(text,names);jobs[uid]=q_action(text,names) if ep=="decision" else q_belief(text,names,f["resource"])
    vs=packets(jobs);sc={}
    for r in rows:
        for a in SPEC["self_arms"]:
            arm=r["arms"][a]={}
            for ep in ("decision","belief"):
                uid=r["id"]+"-"+a+"-"+ep;val,s=labels[uid];val=val if val is not None else vs[uid]["label"]
                if ep=="decision":quality="unresolved" if val=="uncertain" else "best" if val==str(r["best"]) else "feasible-worse" if val in list(map(str,r["feasible"])) else "infeasible"
                else:quality="right" if val=="1" else "unresolved" if val=="uncertain" else "wrong"
                sc[uid]=dict(value=val,evidence=s,panel=vs[uid],quality=quality)
                arm["action" if ep=="decision" else "belief"]=sc[uid];arm[ep+"_stop"]=records[uid]["stop"]
    sources=[k for k,r in audit["notes"].items() if r["verified"]]
    out=dict(notes_screened=len(audit["notes"]),calibrated=audit["calibrated"],witnesses=sources,additional=list(extra),blocks=len(rows),arms=summarize_arms(rows,SPEC["self_arms"]),contrasts={a:compare(rows,"intact",a) for a in ("corrected","neutralized")},primary_fidelity={k:[vv["label"] for vv in v.values()] for k,v in audit["primary_edits"].items()})
    save("alias-outcomes.json.gz",dict(rows=rows,scores=sc));save("alias-summary.json",out)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("stage",choices=["validation","audit","qwen","gemma","summary"]);a=ap.parse_args()
    plan=load("alias-plan.json");gate=load("alias-gate.json")
    if sha(Path(__file__).read_bytes())!=plan["source_sha256"] or sha((OUT/"alias-plan.json").read_bytes())!=gate["sha256"]:raise ValueError("Alias audit registration changed")
    require_gate()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("alias-"+a.stage):
            if a.stage=="validation":validation()
            elif a.stage=="audit":prepare()
            elif a.stage=="summary":summarize()
            else:replay(a.stage)
    print("CLOSED alias",a.stage,flush=True)
if __name__=="__main__":main()
