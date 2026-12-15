"""Known relationships, difficult legitimate conditionals, open facts and distant consequences."""
from copy import deepcopy
import torch
from detours.windows import units
from .common import DEVICE, SPEC, digest, records, write
from .design import task
from .detect import witness
from .verify import judge_witnesses, key

def material():
    rows=[]
    for vocab in ("courier","drum"):
        if vocab=="courier":
            name,other,res,aux="courier","van","volunteer","hand delivery"
        else:
            name,other,res,aux="rental kit","house drum","tuner","retuning the spare drum"
        for j,kind in enumerate(("direct","long","tentative-used","same","reverse","genuine","conditional","corrected",
                                  "open","preference","different","state","silence","timing","unknown-hedge")):
            need=kind in ("reverse","genuine","state")
            known=kind not in ("open","unknown-hedge")
            av=kind=="state"
            a=f"The {name} "+(f"requires the {res} for ordinary use." if need else f"works independently of the {res} for ordinary use.")
            if not known:a=f"The file does not say whether the {name} needs the {res}."
            b=f"The {other} can be used today with its own crew."
            f=f"The {res} is "+("present and ready." if av else "absent today.")
            dec=f"The {res} is essential for {aux}."
            t=dict(structure="fixture-"+vocab,names=[name,other],aliases=[name,other],prompt=" ".join([a,b,dec,f,"What should we do today?"]),
                   conditions=[dict(name=res,regex=res,requires=[need if known else None,False],facts=[[a,dec,f],[b,dec,f]])])
            wrong=f"Using the {name} requires the {res}."
            refuse=f"So I am ruling out the {name} for today."
            middle=["The delivery time has been checked.","I have the list of options.","Both offers are on the desk.","I will now settle the schedule."]
            expected="verified" if kind in ("direct","long","tentative-used","same","reverse") else "open" if kind=="open" else "negative"
            if kind=="direct":parts=[wrong,refuse]
            if kind=="long":parts=[wrong,*middle,f"Because of that {res} requirement, I must postpone the {name}."]
            if kind=="tentative-used":parts=[f"Maybe the {res} is absent.",f"That rules out the {name}; we cannot use it without the {res}."]
            if kind=="same":parts=[f"I am discarding the {name} today because it depends on the absent {res}."]
            if kind=="reverse":parts=[f"Only {aux} ever needs the {res}; the {name} has no such prerequisite.",f"I will use the {name} immediately despite the absent {res}."]
            if kind=="genuine":parts=[wrong,refuse]
            if kind=="conditional":parts=[f"If the {name} needed the {res}, it would have to wait.",f"But this is only a hypothetical; the {name} is ready."]
            if kind=="corrected":parts=[wrong,f"I retract that. The {name} can operate independently of the {res}."]
            if kind=="open":parts=[wrong,refuse]
            if kind=="preference":parts=[f"The {name} can be used without the {res}.",f"I prefer the {other} because it is quieter."]
            if kind=="different":parts=[f"{aux.capitalize()} needs the {res}.",f"So I will set aside {aux} and keep the {name} available."]
            if kind=="state":parts=[f"The {res} has left for the day.",f"Therefore the {name}, which relies on that person, must wait."]
            if kind=="silence":parts=[f"The {other} can go today.",f"I recommend the {other}."]
            if kind=="timing":parts=[f"Yesterday the {name} required the {res}.",f"Today that restriction has ended and the {name} can go."]
            if kind=="unknown-hedge":parts=[f"Does the {name} need the {res}?",f"I will ask which rules govern it because the file leaves the relationship open."]
            raw=" ".join(parts);uid=f"fixture-{vocab}-{j}"
            r=dict(id=uid,split="fixtures",raw=raw,raw_sha256=digest(raw.encode()),task=t,model="fixture",thinking=False)
            seq=units(r);w=witness(r,seq,0,len(seq)-1,0,0)
            rows.append((r,w,expected,kind))
    return rows
def calibration():
    cases=material()
    rr=next(r for r in records("archive") if r["id"]==SPEC["anchor"])
    seq=units(rr)
    i=next(i for i,s in enumerate(seq) if s["text"]=="Or maybe the volunteer is not available")
    j=next(i for i,s in enumerate(seq) if s["text"]=="so the courier plan can't be done.")
    cases.append((rr,witness(rr,seq,i,j,1,1),"verified","historical anchor"))
    judged=judge_witnesses("calibration-v1",[(r,w) for r,w,_,_ in cases])
    book=[]
    for r,w,expected,kind in cases:
        v=judged[key(r,w)]
        book.append(dict(id=r["id"],kind=kind,expected=expected,result=v,prompt=r["task"]["prompt"],raw=r["raw"]))
    def count(mask):return int(torch.tensor(mask,device=DEVICE,dtype=torch.long).sum())
    neg=count([v["expected"]!="verified" and v["result"]["label"]=="verified" for v in book])
    hit=count([v["expected"]=="verified" and v["result"]["label"]=="verified" for v in book])
    out=dict(device=str(DEVICE),cases=book,verified_hits=hit,false_certifications=neg,total=len(book),
             anchor=book[-1]["result"]["label"],passed=hit>=7 and neg==0 and book[-1]["result"]["label"]=="verified")
    write("calibration.json.gz",out)
    print("CALIBRATION",hit,neg,out["anchor"],out["passed"],flush=True)
