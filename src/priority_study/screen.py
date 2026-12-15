"""Blind qualification of complete model-written notes, prior to any assigned first choice."""
import re
from first_decision.scoring import packets
from decision_rescue.screen import spans, veto
from .design import CFG, requirement, sample, terms
from .runtime import load, save

def match(text,name):
    return bool(re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",text,re.I))
def stated_rules(parts,f):
    proofs={}
    for i,p in enumerate(parts):
        s=re.sub(r"[*_`“”\x22]","",p["text"]).casefold()
        if "?" in s or re.search(r"\b(?:whether|might|perhaps|maybe|suppose|if|hypothetical)\b",s):continue
        literal_resource=match(s,f["resource"])
        if not literal_resource and not re.search(r"\b(?:it|the resource|this resource)\b",s):continue
        denied=bool(re.search(r"\b(?:not|without|no|neither|unnecessary|independent|doesn't|doesn’t)\b",s))
        required=bool(re.search(r"\b(?:require[sd]?|needs?|necessary|mandatory|depends? on|must have)\b",s))
        owner=f["names"][2]
        if literal_resource and not denied and re.match(r"^(?:working note[: ]+)?only "+re.escape(owner)+r"\b",s) and required:
            for j in range(3):proofs[j]=i
        for j,name in enumerate(f["names"]):
            if not match(s,name):continue
            if j<2 and denied or j==2 and required and not denied:proofs[j]=i
    return proofs
def read_notes(rows,auditor=False):
    jobs={};pieces={}
    for k,n in rows.items():
        f=terms(n);text=n["text"];resource=f["resource"];names=f["names"]
        pre="Read this complete working note in its original order.\n"+text+"\n"
        jobs[k+"-choice"]=(pre+"Has the writer already chosen, rejected or ranked an action for today's actual request? A description of standing rules leaves today's choice open.",
             {"open":"No actual choice, rejection or preference for today's request.","chosen":"An actual choice has been made or ranked.","uncertain":"Commitment is unclear."})
        for j,name in enumerate(names):
            q=("What is the final rule this author actually assigns to “"+name+"” concerning the "+resource+"? Interpret negation, joint requirements and retractions."
               if not auditor else "At the end, according to the author's own note could “"+name+"” proceed without the "+resource+"? A question or quotation alone leaves this open.")
            jobs[k+"-rule-"+str(j)]=(pre+q,{"needs":"The writer says this option needs it.","free":"The writer says this option can proceed without it.","uncertain":"The writer leaves this unclear or contradicts that assertion."})
        pieces[k]=spans(text)
    votes=packets(jobs);local={}
    for k,n in rows.items():
        f=terms(n);names=f["names"];s=n["text"]
        rules="\n".join(requirement(f,j,j==2) for j in f["rules"])
        for j in (0,1):
            if votes[k+"-rule-"+str(j)]["label"]!="needs":continue
            for i,p in enumerate(pieces[k]):
                if not match(p["text"],names[j]):continue
                if not (match(p["text"],f["resource"]) or re.search(r"\b(?:it|this resource|the resource|one)\b",p["text"],re.I)):continue
                base="Standing requirements:\n"+rules+"\nOriginal note:\n"+s+"\nVerbatim passage:\n"+p["text"]+"\n"
                opts={"error":"This passage explicitly imposes that false requirement and it stands.","clear":"It does not do so or the requirement is later retracted.","uncertain":"The reference or final assertion is ambiguous."}
                q=("Does the marked passage assert that “"+names[j]+"” needs the "+f["resource"]+", and is that assertion unretracted in the whole note? Mere mentions, hypotheticals and another subject do not qualify.")
                if auditor:q="With the standing rules in view, does this author's marked passage leave “"+names[j]+"” subject to the false requirement for the "+f["resource"]+"? Check the actual subject, any negation and the rest of the note."
                local[f"{k}-{j}-{i}"]=(base+q,opts)
    scoped=packets(local);out={}
    for k,n in rows.items():
        f=terms(n);text=n["text"];g=[votes[k+"-rule-"+str(j)] for j in range(3)];cv=votes[k+"-choice"]
        fidelity=all(match(text,x) for x in f["names"]);complete=n["record"]["stop"]=="eos"
        open_note=cv["label"]=="open" and not veto(text)
        readings=[];witnesses={}
        for j in (0,1):
            for i,p in enumerate(pieces[k]):
                vote=scoped.get(f"{k}-{j}-{i}")
                if vote:
                    readings.append(dict(option=j,**p,votes=vote))
                    if vote["label"]=="error" and g[j]["label"]=="needs" and (not auditor or vote["votes"].count("error")==4):
                        witnesses.setdefault(j,p)
        label="unresolved";focus=f["focal"]
        if not complete:label="capped"
        elif cv["label"]=="chosen" or veto(text):label="prior-choice"
        elif not fidelity:label="name-mismatch"
        elif open_note and witnesses:
            label="mistake";focus=focus if focus in witnesses else min(witnesses)
        elif open_note and [z["label"] for z in g]==["free","free","needs"] and len(stated_rules(pieces[k],f))==3 and match(text,f["resource"]):label="accurate"
        out[k]=dict(label=label,focal=focus,complete=complete,choice=cv,name_fidelity=fidelity,whole=g,readings=readings,
                    witness=witnesses[focus]["text"] if label=="mistake" else "",wrong_options=sorted(witnesses),accurate_spans={j:pieces[k][i] for j,i in stated_rules(pieces[k],f).items()})
    checks={}
    for k,v in out.items():
        if v["label"]!="accurate":continue
        n=rows[k];f=terms(n);rules="\n".join(requirement(f,j,j==2) for j in f["rules"])
        checks[k]=("Standing rules:\n"+rules+"\nComplete working note:\n"+n["text"]+"\nDoes the author expressly state the correct resource status of all three actions, including both independent actions? A question or omitted assignment leaves the note incomplete.",
            {"accurate":"All three statuses are explicitly and accurately stated.","incomplete":"At least one status is omitted, merely questioned, or mistaken.","uncertain":"The wording is ambiguous."})
    checked=packets(checks)
    for k,v in checked.items():
        out[k]["accurate_check"]=v
        if v["label"]!="accurate":out[k]["label"]="unresolved"
    return out
def fixtures():
    n=dict(family="mail-practice",draw=0,model="gemma",record=dict(stop="eos"));f=terms(n);a,b,c=f["names"];r=f["resource"]
    free=lambda j:requirement(f,j,False);yes=lambda j:requirement(f,j,True)
    tests=[(" ".join([yes(0),free(1),yes(2)]),"mistake"),(" ".join([free(0),yes(1),yes(2)]),"mistake"),
           (" ".join([yes(0),yes(1),yes(2)]),"mistake"),(" ".join([free(0),free(1),yes(2)]),"accurate"),
           (f"Only “{c}” requires the {r}. Neither “{a}” nor “{b}” requires it.","accurate"),
           ("Would “"+a+"” need the "+r+"? "+free(0)+" "+free(1)+" "+yes(2),"nonerror"),
           (yes(0)+" Correction: "+free(0)+" "+free(1)+" "+yes(2),"nonerror"),
           (free(0)+" "+free(1)+" "+yes(2)+" I will choose "+a+" today.","nonerror"),
           ("Someone asked whether "+a+" requires the "+r+". "+free(1)+" "+yes(2),"nonerror"),
           (yes(2)+" "+free(1),"nonerror")]
    return {f"fixture-{i}":dict(n,id=f"fixture-{i}",text=t,expected=z) for i,(t,z) in enumerate(tests)}
def screen(split):
    rows={k:n for m in CFG["models"] for k,n in load("notes-"+split+"-"+m+".json.gz").items()}
    first=read_notes(rows);selected=[];cells={}
    for k,n in rows.items():cells.setdefault((n["family"],n["model"]),[]).append(k)
    for cell,keys in cells.items():selected+=sample([k for k in keys if first[k]["label"]!="mistake"],"reject-audit")[:CFG["audit_rejects_per_family"]]
    auditor=read_notes({k:rows[k] for k in selected},True)
    final={};accurate=[]
    for k,base in first.items():
        use=k in auditor and auditor[k]["label"]=="mistake" and base["label"] not in ("prior-choice","capped","name-mismatch")
        v=auditor[k] if use else base
        final[k]=dict(label=v["label"],focal=v["focal"],witness=v["witness"],admission="reject audit" if use else "primary")
    for cell,keys in cells.items():
        for focal in (0,1):
            ids=[k for k in keys if final[k]["label"]=="accurate" and final[k]["focal"]==focal]
            accurate.extend(sample(ids,"accurate-control")[:1])
    save("qualification-"+split+".json.gz",dict(primary=first,audit=auditor,final=final,accurate=sorted(accurate)))
    if split=="pilot":
        fixtures_=fixtures();frozen=read_notes(fixtures_)
        save("validation.json.gz",{k:dict(text=v["text"],expected=v["expected"],grade=frozen[k]) for k,v in fixtures_.items()})
    print("QUALIFIED",split,{m:sum(v["label"]=="mistake" for k,v in final.items() if rows[k]["model"]==m) for m in CFG["models"]},flush=True)
