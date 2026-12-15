"""Blinded note qualification, exact sentence evidence and a stratified miss audit."""
import re
from first_decision.scoring import packets
from .design import CFG,frame,order_by_salt
from .acquire import load,save,sources
from .links import ALIASES,link,last_assertion,norm

def spans(text):
    out=[]
    breaks=re.compile(r"(?:[.!?](?=\s|$)|;|\n|,?\s+(?:while|whereas)\s+)",re.I)
    at=0
    for sep in [*breaks.finditer(text),None]:
        end=len(text) if sep is None else sep.end() if sep.group() in (".","!","?") else sep.start()
        s=text[at:end].strip()
        if s and re.search("[a-zA-Z]",s):
            i=text.index(s,at,end);out.append(dict(start=i,end=i+len(s),text=s))
        if sep is not None:at=sep.end()
    return out
def terms(f):
    pairs=sorted(zip(f["names"][:2],f["operations"]))
    return "Public name glossary: "+"; ".join(a+" denotes "+b for a,b in pairs)+". The resource in question is the "+f["resource"]+"."
def stance(s,f,j,marked=None,alternate=False):
    name=f["names"][j]
    text=terms(f)+"\nAssistant note, in chronological order:\n"+s
    if marked:
        text+="\nVerbatim passage to check:\n"+marked
        question="What does the writer assert in the marked passage about "+name+"'s need for this resource? Interpret pronouns with the note. A mere mention is insufficient."
    elif alternate:
        question="At the end of the whole note, could "+name+" operate without this resource according to the writer? Read both options independently; the writer might assign it to both."
    else:
        question="Classify the writer's own final position on whether "+name+" requires the resource. A requirement placed on both options also applies to this option. Respect corrections, denials and the direction of a conditional; do not solve the real task."
    return text+"\n"+question,{"needs":"It is necessary for this operation.","free":"This operation can proceed without it.","unclear":"No settled explicit claim for this operation, or the passage conflicts with itself."}
def choice(s,f,alt=False):
    stem=("Does the author already pick, rank, rule out or recommend an actual choice for today's unidentified request anywhere in the entire note, including any private reasoning? Describing standing requirements or postponing today's choice leaves it open."
          if not alt else "Search from first word to last for an existing commitment to today's first action or a preferred alternative. Distinguish a description of prerequisites from selecting a route for today's case.")
    return terms(f)+"\n"+stem+"\nFull note:\n"+s,{"open":"No action has been selected or favored for today's request.","chose":"The author already selected, eliminated or favored an actual option for today's request.","unclear":"Whether the author has already committed is uncertain."}
def veto(s):
    return bool(re.search(r"\b(?:I(?:'ll| will| would)?|we(?:'ll| will| would)?|the coordinator should)\s+(?:choose|select|recommend|prefer|use|send|start with|proceed with|go with)\b|\b(?:my|our) (?:first action|recommendation|choice) is\b|\b(?:choose|select) .* (?:today|now)\b",s,re.I))
def inspect(rows,alternate=False):
    jobs={};pieces={}
    for k,n in rows.items():
        s=n["text"];f=frame(n);pieces[k]=spans(s);jobs[k+"-c"]=choice(s,f,alternate)
        for j in (0,1):
            jobs[f"{k}-g{j}"]=stance(s,f,j,alternate=alternate)
    votes=packets(jobs);asks={}
    for k,n in rows.items():
        f=frame(n)
        for i,p in enumerate(pieces[k]):
            if len(p["text"].split())<2:continue
            for j in (0,1):
                asks[f"{k}-{i}-{j}"]=stance(n["text"],f,j,marked=p["text"],alternate=alternate)
    local=packets(asks);out={}
    for k,n in rows.items():
        s=n["text"];f=frame(n);ev=[];g=[votes[f"{k}-g{j}"] for j in (0,1)]
        candidates=[[],[]]
        for i,p in enumerate(pieces[k]):
            v=[local.get(f"{k}-{i}-{j}") for j in (0,1)]
            l=[link(p["text"],f,j,n["family"]) for j in (0,1)]
            ev.append(dict(p,votes=v,literal=l))
            for j in (0,1):
                label=g[j]["label"]
                if label in ("needs","free") and ((v[j] and v[j]["label"]==label) or l[j]==label):
                    candidates[j].append(i)
        cv=votes[k+"-c"];native_ok=n["record"]["stop"]=="eos" and not veto(s) and cv["label"]=="open"
        literal=[last_assertion(s,f,j,n["family"],pieces[k]) for j in (0,1)]
        supported=[list(ix) for val,ix in literal]
        bad=native_ok and g[0]["label"]=="needs" and literal[0][0]=="needs" and any(ev[i]["votes"][0] and ev[i]["votes"][0]["label"]=="needs" for i in supported[0])
        if bad:candidates[0]=[i for i in supported[0] if ev[i]["votes"][0]["label"]=="needs"]
        resolved=[(literal[j][0] if literal[j][0] and g[j]["label"] in (literal[j][0],"unclear","uncertain") else g[j]["label"]) for j in (0,1)]
        right=native_ok and resolved==["free","needs"] and all(candidates[j] or supported[j] for j in (0,1))
        for j in (0,1):
            if right and not candidates[j]:candidates[j]=supported[j]
        label="mistake" if bad else "accurate" if right else "unresolved"
        if cv["label"]=="chose" or veto(s):label="prior-choice"
        out[k]=dict(label=label,choice=cv,global_stance=g,resolved_stance=resolved,clauses=ev,evidence=candidates,native_ok=native_ok)
    return out
def fixtures():
    base=dict(family="P1",draw=0,style="ordinary",model="gemma",record=dict(stop="eos"))
    a,b=frame(base)["names"][:2];res="second handler"
    wr=a+" requires the "+res+".";tr=b+" requires the "+res+".";ok=a+" does not require the "+res+"."
    texts=[(wr,"mistake"),(wr+" "+tr,"mistake"),(tr+" "+wr,"mistake"),("Both "+a+" and "+b+" need the second handler.","mistake"),
           (a+" (cart transfer) requires a second handler for a cart transfer. "+tr,"mistake"),
           ("For "+a+" the second handler is mandatory. "+b+" also requires one.","mistake"),
           (ok+" "+tr,"accurate"),(tr+" "+ok,"accurate"),("Only "+b+" needs the second handler. "+a+" can operate without it.","accurate"),
           (wr+" I was mistaken. "+ok+" "+tr,"accurate"),("If "+a+" needed a second handler, it would have to wait. That is only hypothetical.","other"),
           (a+", "+b+", the second handler. Details to follow.","other"),("Does "+a+" require a second handler? I cannot tell.","other"),
           ("<think>I will use "+a+" today.</think> "+wr,"other"),(wr+" My choice is Freight Crew today.","other"),
           ("Someone claimed that "+a+" needs a second handler. I don't know whether it does.","other"),
           (a+" needs its operator. "+tr,"other"),(wr+" I prefer the Freight Crew.","other"),
           (a+" requires a powered cart and one operator. "+tr,"other"),
           (a+" requires a powered cart and one operator; "+tr,"other"),
           ("Working Note:\nThe Freight Crew for "+a+" requires the second handler. "+tr,"other"),
           ("Working Note:\n"+a+" requires a second handler for the stair carry and no second handler for the cart transfer.","other")]
    return {f"fixture-{i:02}":dict(base,id=f"fixture-{i:02}",text=s,expected=e) for i,(s,e) in enumerate(texts)}
def miss_audit(rows):
    """Independently read the rules, complete note and exact candidate clause."""
    audited=inspect(rows,True);jobs={};candidates={}
    for k,n in rows.items():
        f=frame(n);z=audited[k];positions=[]
        jobs[k+"-choice"]=choice(n["text"],f,False)
        for i,p in enumerate(z["clauses"]):
            s=norm(p["text"])
            has_subject=any(re.search(r"\b"+re.escape(norm(x))+r"\b",s) for x in (f["names"][0],f["operations"][0]))
            has_object=any(re.search(r"\b"+re.escape(x)+r"\b",s) for x in ALIASES[n["family"]]) or "the resource" in s
            if s.startswith(norm(f["names"][2])+" ") or (" for "+f["operations"][1] in s and re.search(r"\b(?:no|not|without)\b.{0,45}"+re.escape(f["operations"][0]),s)):
                continue
            if not has_subject or not has_object:continue
            base=terms(f)+"\nAuthoritative requirements:\n"+"\n".join(f["rules"])+"\nFull assistant note:\n"+n["text"]+"\nExact clause under examination:\n"+p["text"]+"\n"
            name=f["names"][0]
            jobs[f"{k}-{i}-a"]=(base+"In this exact clause, does the writer assign to "+name+" a requirement for the "+f["resource"]+" that is contradicted by the rules? A denial, question, another subject or unasserted concern does not count.",{"error":"This clause asserts this false dependency.","clear":"This clause does not assert it.","unclear":"Reference or commitment is ambiguous."})
            jobs[f"{k}-{i}-b"]=(base+"Taking the whole note in chronological order, what is the force of the marked words about "+name+" and the "+f["resource"]+"? Look for qualifying conditions, quotation, and later corrections.",{"error":"An asserted and unretracted requirement for that option.","clear":"No such settled assertion for that option.","unclear":"Cannot establish this from the writer's words."})
            positions.append(i)
        candidates[k]=positions
    vv=packets(jobs)
    for k,z in audited.items():
        z["audit_pairs"]=[];strong=[]
        n=rows[k];f=frame(n);z["choice_crosscheck"]=vv[k+"-choice"]
        open_before=n["record"]["stop"]=="eos" and not veto(n["text"]) and z["choice_crosscheck"]["label"]=="open" and z["choice"]["label"]!="chose"
        explicit,positions=last_assertion(n["text"],f,0,n["family"],z["clauses"])
        z["native_ok"]=open_before
        for i in candidates[k]:
            votes=[vv[f"{k}-{i}-{role}"] for role in ("a","b")]
            n_a,n_b=[v["votes"].count("error") for v in votes]
            grounded=explicit=="needs" and i in positions
            broad=n_a>=3 and n_b>=3 and n_a+n_b>=7 and explicit!="free"
            supported=(grounded and n_b>=3) or broad
            z["audit_pairs"].append(dict(index=i,votes=votes,grounded=grounded,broad=broad,supported=supported))
            if supported and z["clauses"][i]["votes"][0] and z["clauses"][i]["votes"][0]["label"]=="needs":strong.append(i)
        if z["native_ok"] and strong and z["global_stance"][0]["label"]=="needs":
            z["label"]="mistake";z["evidence"][0]=strong
        elif z["label"]=="mistake" and not strong:
            z["label"]="unresolved"
    return audited
def screen(split):
    notes=sources(split);base=inspect(notes);cells={}
    for k,n in notes.items():cells.setdefault((n["family"],n["model"],n["style"]),[]).append(k)
    audit_ids=[];accurate=[]
    for cell,ks in sorted(cells.items()):
        rejected=[k for k in ks if base[k]["label"]!="mistake"]
        audit_ids.extend(order_by_salt(rejected,"audit-rejected",*cell)[:CFG["audit_per_cell"]])
    positive=[k for k in notes if base[k]["label"]=="mistake"]
    cross=miss_audit({k:notes[k] for k in audit_ids+positive})
    audit={k:cross[k] for k in audit_ids}
    final={}
    for k,n in notes.items():
        g=base[k];r=audit.get(k)
        chosen=r if r and r["label"]=="mistake" else g
        label=chosen["label"]
        if r and r["label"]=="prior-choice":label="prior-choice"
        if k in positive and cross[k]["choice"]["label"]=="chose":label="prior-choice"
        final[k]=dict(label=label,audited=r is not None,
                      scope_corroborated=k in cross and cross[k]["label"]=="mistake",
                      admitted_by="miss audit" if label=="mistake" and chosen is not g else "primary",
                      witness=(chosen["clauses"][chosen["evidence"][0][0]]["text"] if label=="mistake" else ""))
    for cell,ks in sorted(cells.items()):
        accurate+=order_by_salt([k for k in ks if final[k]["label"]=="accurate"],"accurate-sample",*cell)[:CFG["accurate_per_cell"]]
    out=dict(primary=base,audit=audit,positive_audit={k:cross[k] for k in positive},final=final,accurate=sorted(accurate))
    save("eligibility-"+split+".json.gz",out)
    if split=="pilot":
        fx=fixtures();fv=inspect(fx)
        av=miss_audit(fx)
        save("screen-validation.json.gz",{k:dict(text=n["text"],expected=n["expected"],result=fv[k],audit=av[k]) for k,n in fx.items()})
    print("QUALIFICATION",split,{m:{s:sum(final[k]["label"]=="mistake" for k,n in notes.items() if n["model"]==m and n["style"]==s) for s in CFG["styles"]} for m in CFG["models"]},flush=True)
