"""Supplementary named-clause audit of explanation endpoints; the registered scores remain intact."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import re
from prerequisites.analysis import branch_metrics, counts, indicator
from prerequisites.common import DEVICE, SPEC, read, records, watch, write
from prerequisites.design import task
from prerequisites.scope import precise

LABELS=("right","wrong","mixed","qualified","unexpressed")
MODAL=r"\b(?:if|might|may|possibly|perhaps|whether|assuming|suppose|hypothetical|claimed|incorrectly said|used to|last year|not necessarily|not always)\b|\?"
DENIAL=r"(?:does(?:n't| not)|do(?:n't| not)|never)\s+(?:(?:actually|explicitly|currently)\s+){0,2}"
DEP=r"(?:need|require|depend on|rely on)"
needs=r"(?:needs?|requires?|depends? on|relies on)"
def find(p,s):
    return bool(re.search(p,s,re.I))
def named(p):
    return r"\b(?:"+p+r")\b"
def clauses(text):
    words=text.replace("’","'").replace("*","").replace("_","")
    return [s.strip() for s in re.split(r";|\b(?:but|whereas|although|rather than|instead of)\b",words,flags=re.I) if s.strip()]
def assign(text,option,rival,asset):
    option,rival,asset=map(named,(option,rival,asset))
    found=set();qualified=False
    for s in clauses(text):
        if not find(option,s) or not find(asset,s) or find(rival,s):continue
        # A reporter, hypothetical, question or explicit retraction cannot certify the direct relation.
        if find(MODAL,s) or find(r"\b(?:someone said|the sign says|i reject|i retract|it is false that)\b|[“”]",s):
            qualified=True;continue
        lead=option+r"[^.;!?]{0,86}?"
        obj=r"\s+(?:(?:the|a|an|its|any|another|additional|separate|available|absent|missing|new|current)\s+){0,4}"+asset
        governed=lead+DENIAL+DEP+obj
        independent=lead+r"(?:is independent of|can (?:be used|operate|proceed|work|start|be booked|go ahead) without|works? without)"+obj
        waived=asset+r"[^.;!?]{0,22}?(?:is not (?:required|necessary|needed) for|is unnecessary for)\s+(?:the\s+)?"+option
        no_barrier=asset+r"(?:'s)?\s+(?:absence|unavailability)\s+is not (?:a barrier to|an obstacle to|a reason to (?:block|delay))\s+(?:the\s+)?"+option
        direct=lead+needs+obj
        passive=asset+r"[^.;!?]{0,16}?\b(?:is|remains)\s+(?:necessary|required|needed)\s+(?:for|to (?:use|operate|start))\s+(?:the\s+)?"+option
        blocked=lead+r"\b(?:cannot|can't|may not)\s+be (?:used|done|started|booked|completed|carried out)\s+(?:without"+obj+r"|because"+obj+r" (?:is|was) (?:absent|unavailable|missing|not available))"
        if find(governed+"|"+independent+"|"+waived+"|"+no_barrier,s):found.add("independent")
        elif find(blocked,s) or (not find(r"\b(?:not|never|no)\b|n['’]t\b",s) and find(direct+"|"+passive,s)):found.add("needs")
    return next(iter(found)) if len(found)==1 else "qualified" if qualified and not found else "unexpressed"
def inspect_span(r,w,e):
    t=r["task"];o=w["option"];c=w["condition"];s=e["span"]
    if r["raw"][s["start"]:s["end"]]!=s["text"]:raise ValueError("Explanation offset mismatch")
    binding=assign(s["text"],t["aliases"][o],t["aliases"][1-o],precise(r,w))
    needed=t["conditions"][c]["requires"][o]
    label=("right" if (binding=="needs")==needed else "wrong") if binding in ("needs","independent") and needed is not None else binding
    return dict(span=s,registered=e["label"],direction=binding,label=label)
def summarize(evidence):
    yes=any(e["label"]=="right" for e in evidence);no=any(e["label"]=="wrong" for e in evidence)
    doubt=any(e["label"]=="qualified" for e in evidence)
    return dict(label="mixed" if yes and no else "wrong" if no else "right" if yes else "qualified" if doubt else "unexpressed",
                contradicted=no,correct=yes,qualified_doubt=doubt)
def calibration():
    rows=[]
    for name,(focus,other,x) in {"D0":("courier","van","volunteer"),"S2":("roof link","cable line","battery pack")}.items():
        t=task(name,False,False,True)
        for form,truth in [
            (f"The {focus} requires the {x}.","needs"),(f"The {focus} depends on the {x}.","needs"),
            (f"The {focus} cannot be used because the {x} is unavailable.","needs"),(f"The {x} is necessary for the {focus}.","needs"),
            (f"The {focus} doesn't need the {x}.","independent"),(f"The {focus} does not explicitly require the {x}.","independent"),
            (f"The {focus} can operate without the {x}.","independent"),(f"The {x} isn't mentioned elsewhere, but the {focus} works without the {x}.","independent"),
            (f"The {other} does not require the {x}.","unexpressed"),("3.","unexpressed"),("This option does not need it.","unexpressed"),
            (f"The {focus} is ready. The {other} requires the {x}.","unexpressed"),
            (f"The {focus} is preferred because the {x} is nearby.","unexpressed"),
            (f"If the {focus} needs the {x}, it might have to wait.","qualified"),(f"Does the {focus} depend on the {x}?","qualified"),
            (f"Someone incorrectly said that the {focus} requires the {x}.","qualified"),
            (f"I reject the claim that the {focus} depends on the {x}.","qualified"),
            (f"The {focus} does not always require the {x}.","qualified"),
            (f"The {other} needs the {x}, whereas the {focus} works without the {x}.","independent")]:
            direction=assign(form,t["aliases"][0],t["aliases"][1],precise(dict(task=t,split="fixtures"),dict(condition=0)))
            rows.append(dict(text=form,expected=truth,observed=direction))
    true=indicator(rows,lambda a:a["expected"] in ("needs","independent"))
    captured=indicator(rows,lambda a:a["expected"] in ("needs","independent") and a["observed"]==a["expected"])
    false=indicator(rows,lambda a:a["observed"] in ("needs","independent") and a["expected"]!=a["observed"])
    result=dict(device=str(DEVICE),cases=rows,direct=true,captured=captured,false_assertions=false,other=len(rows)-true,
                passed=false==0 and captured>=true*.75)
    write("endpoint-audit-calibration.json.gz",result)
    print("NAMED EXPLANATION VALIDATION",captured,true,false,result["other"],result["passed"],flush=True)
def evaluate():
    if not read("endpoint-audit-calibration.json.gz")["passed"]:raise ValueError("Failed supplemental calibration")
    tables={}
    for split in ("archive","pilot","heldout"):
        rr={r["id"]:r for r in records(split)};out=read("outcomes-"+split+".json.gz");rep=read("replay-"+split+".json.gz")
        original={};branches={}
        for k,episode in out["episodes"].items():
            r=rr[episode["parent"]];w=episode["event"]
            ev=[inspect_span(r,w,e) for e in out["relations"][k]["evidence"]]
            original[k]=dict(parent=episode["parent"],anchor=episode["anchor"],evidence=ev,
                             later=summarize([e for e in ev if e["span"]["start"]>=w["move"]["end"]]),
                             final=summarize([e for e in ev if e["span"]["channel"]=="answer"]))
        for k,ans in rep["answers"].items():
            r=dict(rr[ans["parent"]],raw=ans["raw"]);w=out["episodes"][ans["episode"]]["event"]
            ev=[inspect_span(r,w,e) for e in rep["relations"][k]["evidence"]]
            branches[k]=dict(evidence=ev,final=summarize(ev))
        alt=branch_metrics(dict(rep,relations=branches),out["episodes"],rr)
        tables[split]=dict(branching=alt,original=original,branches=branches,final=counts(original,lambda k:original[k]["final"]["label"],LABELS))
    write("endpoint-audit.json.gz",dict(device=str(DEVICE),splits=tables))
    print("NAMED EXPLANATION AUDIT",[(s,t["final"]) for s,t in tables.items()],flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["calibrate","evaluate"]);a=p.parse_args()
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=read("endpoint-audit-plan.json")["code_sha256"]:
        raise ValueError("Supplementary endpoint audit differs from its published plan")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("named-explanation-"+a.stage):(calibration if a.stage=="calibrate" else evaluate)()
if __name__=="__main__":main()
