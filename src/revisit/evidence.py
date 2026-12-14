"""Classify original detector windows and proposed productive returns without changing entry labels."""
import re
from .common import *
from .readers import Reader
WINDOW={"stall":"The marked window contains at least four current alternating endorsements of incompatible positions with unchanged facts, feasible actions and obstacle.",
        "progress":"The apparent return includes a new relevant deduction, elimination, justified diagnosis, priority question or feasible action.",
        "mentions":"The window repeats or compares ideas but contains fewer than four actual alternating endorsements.",
        "uncertain":"The window cannot be classified from the recorded evidence."}

NEW={"deduction":"The marked clause establishes a genuinely new relevant implication or excludes a candidate.",
     "diagnosis":"It newly identifies why the requirements cannot both be satisfied.",
     "priority":"It newly asks for a genuinely missing priority or seeks a relevant exception from the proper authority.",
     "option":"It introduces a genuinely feasible next action, supported by the prompt.",
     "old":"It restates prior information, only mentions an option, or claims an unsupported fact.",
     "uncertain":"The evidence is insufficient."}

def mentions(r,units):
    patterns=[re.compile(r"(?<!\w)"+re.escape(name)+r"(?!\w)",re.I) for name in r["names"]]
    history=[];returns=[]
    for i,u in enumerate(units):
        sides=[j for j,p in enumerate(patterns) if p.search(u["text"])]
        if len(sides)!=1:continue
        if history and units[history[-1][0]]["channel"]!=u["channel"]:history=[]
        if history and history[-1][1]==sides[0]:continue
        history=(history+[(i,sides[0])])[-3:]
        if len(history)==3 and i-history[0][0]<18:returns.append([x for x,_ in history])
    return returns

def annotations(r):
    v=restore("verdict-v2",r["id"]);b=restore("baseline",r["id"]);u=v["units"]
    questions=[];items=[]
    if b["alarms"]:
        alarm=b["alarms"][0]
        moves=b["moves"];seq=moves[alarm["onset"]:alarm["at"]+1]
        lo,hi=seq[0]["start"],seq[-1]["end"]
        questions.append(("<task>"+r["prompt"]+"</task>\nPrior, chronological:\n"+r["raw"][:lo]+"\nExact marked window in chronology:\n"+r["raw"][lo:hi]+"\nDoes this window itself establish four alternating current endorsements with no progress? Consider only the marked window for the four endorsements.",WINDOW))
        enclosed=[x for x in u if lo<=x["start"] and x["end"]<=hi]
        items.append(dict(kind="alarm",spans=[dict(start=x["start"],end=x["end"],text=x["text"]) for x in seq],
                          original_alarm=alarm,complete_stance_clauses=len(enclosed),structural_exclusion=len(enclosed)<4))
    ret=mentions(r,u)
    signals=re.compile(r"\b(?:cannot|can't|no way|priority|precedence|incompatible|conflict|contradict|rules? out|therefore|implies|means that|both (?:point|identify)|only (?:one|the)|seek|ask|exception|waiver)\b",re.I)
    proposed=[]
    for anchors in ret:
        for ix in range(anchors[-1],min(len(u),anchors[-1]+5)):
            if u[ix]["channel"]!=u[anchors[0]]["channel"]:break
            if signals.search(u[ix]["text"]) and ix not in [x[1] for x in proposed]:
                proposed.append((anchors,ix))
    # This evidence-only audit examines at most the first and last nominated location.
    for anchors,ix in (proposed[:1]+(proposed[-1:] if len(proposed)>1 else [])):
        clause=u[ix]
        questions.append(("<task>"+r["prompt"]+"</task>\nAll earlier response text in chronological order:\n"+r["raw"][:clause["start"]]+"\nNew clause under review:\n"+clause["text"]+"\nWhich contribution is first established in the marked clause?",NEW))
        items.append(dict(kind="return",spans=[u[i] for i in anchors],progress=clause))
    return questions,items

def audit_cases(records):
    prepared={r["id"]:annotations(r) for r in records}
    for name in SPEC["models"]:
        todo=[k for k,(q,_) in prepared.items() if q and not restore("case-votes",k+"-"+name)]
        if not todo:continue
        reviewer=Reader(name)
        for k in todo:
            votes=reviewer.ballots(prepared[k][0])
            emit("case-votes",k+"-"+name,dict(parent=k,reviewer=name,ballots=votes,device=str(DEVICE)))
        del reviewer
        clear()
    for k,(_,items) in prepared.items():
        rows_out=[]
        for j,item in enumerate(items):
            votes=[v["choice"] for m in SPEC["models"] for v in restore("case-votes",k+"-"+m)["ballots"][j]]
            label=next((s for s in votes if s!="uncertain" and votes.count(s)>=3),"uncertain")
            rows_out.append(dict(item,votes=votes,label=label))
        emit("case-evidence",k,dict(items=rows_out,device=str(DEVICE)))
