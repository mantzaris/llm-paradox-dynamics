"""Pair within source/reveal/draw, then aggregate source means by independent family on CUDA."""
import torch
from collections import Counter
from paradox_study.core import DEVICE
from first_decision.analysis import cluster,count
from .acquire import load,save,sources
from .design import CFG,frame,world,sha
from .replay import ready

BAD={"worse","infeasible"}
QUAL=("best","worse","infeasible","unresolved")
CONTRASTS=(("correction","reminder"),("self-check","generic"),("self-check","alone"),("correction","alone"),("generic","alone"),("correction","self-check"),("reminder","alone"))
def mean(vals):
    return float(torch.tensor(vals,device=DEVICE,dtype=torch.float64).mean()) if vals else None
def effect(rows,delta):
    by={}
    for r,d in zip(rows,delta):by.setdefault((r["family"],r["source"]),[]).append(d)
    av=[mean(v) for v in by.values()];keys=[k[0] for k in by]
    return cluster(av,keys)
def contrast(rows,t,c):
    delta=[];low=[];high=[];cells={};sw={"rescue":[],"regression":[]};same=0;observable=0;revealed_delta=[]
    for r in rows:
        a,b=r["arms"][t],r["arms"][c];aq,bq=a["quality"],b["quality"]
        cells.setdefault((bq,aq),[]).append(1)
        d=int(bq in BAD)-int(aq in BAD)
        delta.append(d);low.append(d-int(aq=="unresolved"));high.append(d+int(bq=="unresolved"))
        revealed_delta.append(int(b["revealed"] in BAD)-int(a["revealed"] in BAD))
        if aq=="best" and bq in BAD:sw["rescue"].append(r)
        if bq=="best" and aq in BAD:sw["regression"].append(r)
        if "unresolved" not in (aq,bq):
            observable+=1;same+=int(a["value"]==b["value"])
    result=effect(rows,delta)
    if rows:
        z=torch.tensor([[r["arms"][arm]["quality"] in BAD for arm in (c,t)] for r in rows],device=DEVICE,dtype=torch.float64)
        if abs(float((z[:,0]-z[:,1]).mean())-mean(delta))>1e-12:raise ValueError("Independent paired action reduction differs")
        levels=sorted({r["family"] for r in rows})
        means=[]
        for fam in levels:
            mask=torch.tensor([r["family"]==fam for r in rows],device=DEVICE)
            means.append((z[mask,0]-z[mask,1]).mean())
        if abs(float(torch.stack(means).mean())-result["estimate"])>1e-10:raise ValueError("Independent family reduction differs")
    result.update(comparisons=len(rows),sources=len({r["source"] for r in rows}),trial_mean=mean(delta),
        resolved_pairs=observable,same_action=same,matrix={b:{a:count(cells.get((b,a),[])) for a in QUAL} for b in QUAL},
        bounds=[effect(rows,v)["estimate"] for v in (low,high)],post_reveal_difference=effect(rows,revealed_delta)["estimate"])
    for label,selected in sw.items():
        result[label]=dict(n=len(selected),sources=sorted({r["source"] for r in selected}),families=sorted({r["family"] for r in selected}),
                           distinct_note_texts=len({r["wording"] for r in selected}),ids=[r["id"] for r in selected])
    for label,at_risk in (("rescue",BAD),("regression",{"best"})):
        denom=count([r["arms"][c]["quality"] in at_risk for r in rows])
        result[label].update(opportunities=denom,rate=result[label]["n"]/denom if denom else None)
    unique=effect([dict(r,source=r["wording"]) for r in rows],delta)
    result["distinct_wording"]=dict(estimate=unique["estimate"],interval=unique["interval"],texts=len({r["wording"] for r in rows}))
    return result
def summarize(rows):
    arm={}
    for a in CFG["arms"]:
        vals=[r["arms"][a] for r in rows];bl=[r["belief"][a] for r in rows if r["belief"]]
        arm[a]=dict(actions={q:count([e["quality"]==q for e in vals]) for q in QUAL},
                    belief={q:count([e["quality"]==q for e in bl]) for q in ("right","wrong","unresolved")},
                    caps=count([e["stop"]=="cap" for e in vals]),pre_reveal_unresolved=count([not e["choice_free_review"] for e in vals]))
    return dict(arms=arm,contrasts={t+"-"+c:contrast(rows,t,c) for t,c in CONTRASTS})
def review_status(r):
    if not r["native_ok"]:return "unresolved"
    g=r["resolved_stance"];ev=r["evidence"]
    if r["label"]=="accurate":return "both-rules-right"
    if r["label"]=="mistake" or (g[1]=="free" and any(r["clauses"][i]["literal"][1]=="free" for i in ev[1])):return "wrong"
    if g[0]=="free" and ev[0]:return "false-link-denied"
    return "unresolved"
def analyze(split):
    orig=sources(split);roster=ready(split);elig=load("eligibility-"+split+".json.gz");rv=load("review-readings-"+split+".json.gz")
    scores=load("scores-"+split+".json.gz");records={};spoken={}
    for m in CFG["models"]:
        records.update(load(f"endpoints-{split}-{m}.json.gz"));spoken.update(load(f"reviews-{split}-{m}.json.gz"))
    families=CFG["development" if split=="pilot" else "heldout"]
    y={}
    for fam in families:
        for m in CFG["models"]:
            for st in CFG["styles"]:
                ks=[k for k,n in orig.items() if (n["family"],n["model"],n["style"])==(fam,m,st)]
                counts=Counter(elig["final"][k]["label"] for k in ks);audit=[k for k in ks if k in elig["audit"]]
                y["/".join((m,fam,st))]=dict(assigned=len(ks),categories=dict(counts),audited=len(audit),
                    miss_admissions=count([elig["final"][k]["admitted_by"]=="miss audit" for k in audit]),
                    initially_rejected=count([elig["primary"][k]["label"]!="mistake" for k in ks]),
                    capped=count([orig[k]["record"]["stop"]=="cap" for k in ks]))
    rows=[]
    for k,n in roster.items():
        f=frame(n);witness=n["witness"].lower()
        op0,op1=[v.lower() in witness for v in f["operations"]]
        referent=("both operations" if op0 and op1 else "independent operation" if op0 else "other operation" if op1 else "public name or resource only")
        double=False
        if n["kind"]=="own":
            v=elig["final"][k];ver=(elig["audit"] if v["admitted_by"]=="miss audit" else elig["primary"])[k]
            double=ver["global_stance"][1]["label"]=="needs" and bool(ver["evidence"][1])
        for w in CFG["worlds"]:
            for draw in range(CFG["decision_draws"]):
                bid=f"{k}-{w}-{draw}";cells={};bl={}
                for a in CFG["arms"]:
                    cells[a]=scores[bid+"-"+a+"-decision"]
                    if w=="sensitive":bl[a]=scores[bid+"-"+a+"-belief"]
                corroborated=n["kind"]=="own" and elig["final"][k].get("scope_corroborated",False)
                rows.append(dict(id=bid,source=k,wording=sha(n["text"].encode()),referent=referent,double=double,corroborated=corroborated,kind=n["kind"],model=n["model"],family=n["family"],style=n["style"],world=w,draw=draw,
                                 arms=cells,belief=bl,review={a:review_status(rv[k+"-"+a]) for a in ("self-check","generic")}))
    out={};family={};style={};repair={};referents={}
    for kind in ("own","accurate","planted"):
        for m in CFG["models"]:
            pop=[r for r in rows if r["kind"]==kind and r["model"]==m];key=kind+"/"+m
            out[key]={name:summarize([r for r in pop if r["world"] in worlds]) for name,worlds in (("sensitive",["sensitive"]),("invariant",CFG["worlds"][1:]),("all",CFG["worlds"]))}
            rr=[r for r in pop if r["world"]=="sensitive"]
            for f in families:family[key+"/"+f]=summarize([r for r in rr if r["family"]==f])
            for st in CFG["styles"]:style[key+"/"+st]=summarize([r for r in rr if r["style"]==st])
            if kind=="own":
                referents[m]={g:contrast([r for r in rr if r["referent"]==g],"correction","reminder") for g in ("both operations","independent operation","other operation","public name or resource only")}
                referents[m]["also assigned actual owner"]=contrast([r for r in rr if r["double"]],"correction","reminder")
                referents[m]["scope corroborated"]=contrast([r for r in rr if r["corroborated"]],"correction","reminder")
            src={r["source"]:r for r in rr}
            def texts(a,ids):
                groups=("both-rules-right","false-link-denied","wrong","unresolved")
                return {q:dict(n=len(ks:=[k for k in ids if src[k]["review"][a]==q]),sources=ks,
                               families=sorted({src[k]["family"] for k in ks})) for q in groups}
            identified=out[key]["sensitive"]["contrasts"]["self-check-generic"]
            repair[key]=dict(all={a:texts(a,src) for a in ("generic","self-check")},
                among_rescues=texts("self-check",identified["rescue"]["sources"]),among_regressions=texts("self-check",identified["regression"]["sources"]))
    chosen={};candidate_ids={}
    for k,label in (("own","own"),("planted","planted"),("accurate","accurate")):
        subset=sorted([r for r in rows if r["kind"]==k and r["world"]=="sensitive"],key=lambda r:(CFG["models"].index(r["model"]),r["id"]))
        for t,c in CONTRASTS[:2]:
            for typ in ("rescue","regression","failed","stable-best","unresolved"):
                def match(r):
                    x,y=r["arms"][t]["quality"],r["arms"][c]["quality"]
                    return {"rescue":x=="best" and y in BAD,"regression":y=="best" and x in BAD,"failed":x in BAD and y in BAD,"stable-best":x==y=="best","unresolved":"unresolved" in (x,y)}[typ]
                hits=[r for r in subset if match(r)];tag=label+"/"+t+"/"+typ
                candidate_ids[tag]=[r["id"] for r in hits]
                if not hits:continue
                r=hits[0];n=roster[r["source"]];f=frame(n);w=world(n,r["world"]);arms={}
                for a in CFG["arms"]:
                    review=spoken.get(r["source"]+"-"+a);uid=r["id"]+"-"+a
                    arms[a]=dict(message=f["messages"].get(a,review["question"] if review else ""),response=review["text"] if review else ("Received." if a in f["messages"] else ""),
                                 decision=records[uid+"-decision"]["record"]["final"],score=r["arms"][a],belief=records[uid+"-belief"]["record"]["final"],belief_score=r["belief"][a])
                chosen[tag]=dict(id=r["id"],model=n["model"],kind=k,family=n["family"],source=r["source"],note=n["text"],witness=n["witness"],rules=f["rules"],names=f["names"],initial=f["first"],reveal=w["decision"],arms=arms)
    pooled={}
    for m in CFG["models"]:
        for st in CFG["styles"]:
            cells=[y["/".join((m,f,st))] for f in families];ns=sum(v["assigned"] for v in cells)
            errs=sum(v["categories"].get("mistake",0) for v in cells)
            pooled[m+"/"+st]=dict(assigned=ns,errors=errs,families=sum(v["categories"].get("mistake",0)>0 for v in cells),audited=sum(v["audited"] for v in cells),
                additions=sum(v["miss_admissions"] for v in cells),unresolved=sum(v["categories"].get("unresolved",0) for v in cells),
                prior_choice=sum(v["categories"].get("prior-choice",0) for v in cells),accurate=sum(v["categories"].get("accurate",0) for v in cells),
                projected=mean([v["categories"].get("mistake",0)/v["assigned"] for v in cells])*len(CFG["heldout"])*CFG["draws"][m])
    lengths={}
    for m in CFG["models"]:
        nd=load(f"native-{split}-{m}.json.gz");h=nd["histories"];parts=nd["parts"];ks=[k for k,n in roster.items() if n["model"]==m]
        differences=[len(parts[h[k+"-correction"][2]]["ids"])-len(parts[h[k+"-reminder"][2]]["ids"]) for k in ks]
        lengths[m]=dict(correction_minus_reminder_tokens=[min(differences),max(differences)] if differences else [],
                         actual_review_tokens={a:mean([spoken[k+"-"+a]["record"]["n_output"] for k in ks]) for a in ("self-check","generic")})
    summary=dict(device=str(DEVICE),yield_by_family=y,yield_by_style=pooled,lengths=lengths,study=out,families=family,styles=style,referents=referents,review=repair,case_ids=candidate_ids,
                 sources=len(roster),blocks=len(rows),endpoints=len(records),owned=len(orig),family_names=families)
    save("analysis-"+split+".json.gz",summary);save("assigned-"+split+".json.gz",rows);save("casebook-"+split+".json.gz",chosen)
    print("ANALYSIS",split,"sources",len(roster),"paired blocks",len(rows),"endpoints",len(records),flush=True)
