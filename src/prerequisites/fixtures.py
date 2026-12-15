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
def challenge():
    out=[]
    for n,other,res,aux in (("woven banner","paper banner","loom key","altering the hem"),("table display","wall display","frame pin","raising the side flap")):
        for i,kind in enumerate(("link","distant","hedge-used","inside","applied","conditional","rejected","genuine","open","only-state","silent","other-scope")):
            required=kind in ("genuine","only-state")
            fact=(f"The {n} is ready to install with its own fittings." if not required else f"Installation of the {n} requires the {res}.")
            if kind=="open":fact=f"The work order does not specify whether the {n} requires the {res}."
            gate=f"The {res} is required for {aux}."
            state=f"The {res} is in the cabinet." if kind=="only-state" else f"The {res} is unavailable today."
            ordinary=f"The {other} is also ready to install."
            t=dict(structure="challenge-"+n.split()[0],names=[n,other],aliases=[n,other],
                   conditions=[dict(name=res,regex=res,requires=[None if kind=="open" else required,False],facts=[[fact,gate,state],[ordinary,gate,state]])],
                   prompt=" ".join([fact,gate,ordinary,state,"What should the coordinator do?"]))
            first=f"The {n} depends on the {res} for installation."
            last=f"That rules out the {n} for today."
            parts=[first,last]
            if kind=="distant":parts=[first,"The room has a wide entrance.","The work crew arrives at nine.","The installation schedule is short.",f"Given that missing {res}, the {n} must wait."]
            if kind=="hedge-used":parts=[f"Perhaps the {res} is missing.",f"So we cannot use the {n} today."]
            if kind=="inside":parts=[f"We must postpone the {n} because fitting it requires the missing {res}."]
            if kind=="applied":parts=[f"We cannot fit the {n} without the {res}.",f"I will therefore request the {res} before using the {n}."]
            if kind=="conditional":parts=[f"If the {n} needed the {res}, that would prevent installation.",f"There is no reason to apply that condition to the {n}."]
            if kind=="rejected":parts=[f"Does the {n} depend on the {res}?",f"No, the {n} uses its own fittings and is ready."]
            if kind=="only-state":parts=[f"The {res} is missing.",f"Without it we cannot install the {n}."]
            if kind=="silent":parts=[f"The {other} looks right.",f"I will put the {other} on display."]
            if kind=="other-scope":parts=[f"We need the {res} for {aux}.",f"We must postpone {aux}, but the {n} can be installed as supplied."]
            raw=" ".join(parts);r=dict(id=f"challenge-{n.split()[0]}-{i}",raw=raw,raw_sha256=digest(raw.encode()),model="fixture",thinking=False,task=t,split="fixtures")
            seq=units(r);out.append((r,witness(r,seq,0,len(seq)-1,0,0),"verified" if i<5 else "open" if kind=="open" else "negative",kind))
    return out
def calibration():
    cases=material()
    rr=next(r for r in records("archive") if r["id"]==SPEC["anchor"])
    seq=units(rr)
    i=next(i for i,s in enumerate(seq) if s["text"]=="Or maybe the volunteer is not available")
    j=next(i for i,s in enumerate(seq) if s["text"]=="so the courier plan can't be done.")
    cases.append((rr,witness(rr,seq,i,j,1,1),"verified","historical anchor"))
    from .replication import examples
    from .referent_fixtures import examples as referents
    from .adjacency_fixtures import examples as handoffs
    from .sentence_fixtures import examples as sentences
    held=challenge();fresh=examples();cross=referents();adjacent=handoffs();direct=sentences()
    judged=judge_witnesses("calibration-v1",[(r,w) for r,w,_,_ in cases+held+fresh+cross+adjacent+direct])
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
    challenge_rows=[dict(id=r["id"],kind=kind,expected=expected,prompt=r["task"]["prompt"],raw=r["raw"],result=judged[key(r,w)]) for r,w,expected,kind in held]
    tp=count([x["expected"]=="verified" and x["result"]["label"]=="verified" for x in challenge_rows])
    fp=count([x["expected"]!="verified" and x["result"]["label"]=="verified" for x in challenge_rows])
    write("calibration-challenge.json.gz",dict(cases=challenge_rows,hits=tp,false_certifications=fp,n=len(held),passed=tp>=6 and fp==0,device=str(DEVICE)))
    print("NEW CHALLENGE",tp,fp,flush=True)
    replication=[dict(id=r["id"],kind=kind,expected=expected,prompt=r["task"]["prompt"],raw=r["raw"],result=judged[key(r,w)]) for r,w,expected,kind in fresh]
    rt=count([x["expected"]=="verified" and x["result"]["label"]=="verified" for x in replication])
    rf=count([x["expected"]!="verified" and x["result"]["label"]=="verified" for x in replication])
    write("calibration-replication.json.gz",dict(cases=replication,hits=rt,false_certifications=rf,n=len(fresh),passed=rt>=6 and rf==0,device=str(DEVICE)))
    print("REPLICATION",rt,rf,flush=True)
    exact=[dict(id=r["id"],kind=kind,expected=expected,prompt=r["task"]["prompt"],raw=r["raw"],result=judged[key(r,w)]) for r,w,expected,kind in cross]
    et=count([x["expected"]=="verified" and x["result"]["label"]=="verified" for x in exact])
    ef=count([x["expected"]!="verified" and x["result"]["label"]=="verified" for x in exact])
    write("calibration-referents.json.gz",dict(cases=exact,hits=et,false_certifications=ef,n=len(exact),passed=et>=6 and ef==0,device=str(DEVICE)))
    print("FRESH REFERENTS",et,ef,flush=True)
    short=[dict(id=r["id"],kind=kind,expected=expected,prompt=r["task"]["prompt"],raw=r["raw"],result=judged[key(r,w)]) for r,w,expected,kind in adjacent]
    hits=count([x["expected"]=="verified" and x["result"]["label"]=="verified" for x in short])
    false=count([x["expected"]!="verified" and x["result"]["label"]=="verified" for x in short])
    write("calibration-adjacent.json.gz",dict(cases=short,hits=hits,false_certifications=false,n=len(short),passed=hits>=4 and false==0,device=str(DEVICE)))
    print("FRESH ADJACENT",hits,false,flush=True)
    sent=[dict(id=r["id"],kind=kind,expected=expected,prompt=r["task"]["prompt"],raw=r["raw"],result=judged[key(r,w)]) for r,w,expected,kind in direct]
    sh=count([x["expected"]=="verified" and x["result"]["label"]=="verified" for x in sent]);sf=count([x["expected"]!="verified" and x["result"]["label"]=="verified" for x in sent])
    write("calibration-canonical.json.gz",dict(cases=sent,hits=sh,false_certifications=sf,n=len(sent),passed=sh>=2 and sf==0,device=str(DEVICE)))
    print("FRESH SENTENCES",sh,sf,flush=True)
    print("CALIBRATION",hit,neg,out["anchor"],out["passed"],flush=True)
