"""Paired first choices, correction effects and format failures, reduced on one GPU."""
import os
from control_replay.common import read, source, write
from first_decision.analysis import cluster, count
from priority_study.analysis import RANKS, CONDS, action, arm_key, behavior, cell, compare, flow, protection, risk
from priority_study.design import ROOT, ENDPOINTS, canonical, message, read as prior, reveal, sha, standing, stem, terms
from priority_study.scoring import printed
from .design import BASE, registration, sources

def assigned(notes,records):
    result=[]
    for k,note in sorted(notes.items()):
        names=terms(note)["names"]
        row=dict(id=k,family=note["family"],kind=note["kind"],focal=note["focal"],wording=sha(note["text"].encode()),arms={})
        for rank in RANKS:
            best=note["focal"] if rank=="corrected" else 1-note["focal"]
            for g in (False,True):
                for c in CONDS:
                    key=stem(k,rank,g,c);scores={}
                    for ep in ENDPOINTS:
                        r=records[key+"-"+ep];s=printed(r["final"],names,ep);value=s["value"]
                        if s!=r["printed"]:raise ValueError("Frozen first printed reading changed")
                        if value is None:grade="unresolved"
                        elif ep=="decision":grade="best" if value==best else "infeasible" if value==2 else "lower"
                        else:grade="right" if value==(2 if ep=="ownership" else best) else "wrong"
                        scores[ep]=dict(s,grade=grade,stop=r["stop"])
                    row["arms"][arm_key(rank,g,c)]=scores
        result.append(row)
    return result

def override(r,g):
    return flow(r,"alternative",g)=="regression" and action(r,"alternative",g,"correction")["value"]==r["focal"]

def rate(row,rank,g,cond,which):
    a=action(row,rank,g,cond)
    if which=="poor":return int(a["grade"] in ("lower","infeasible"))
    if which=="cap":return int(a["stop"]=="cap")
    return int(a["grade"]==which)

def delta(r,rank,g,metric):
    return rate(r,rank,g,"correction",metric)-rate(r,rank,g,"neutral",metric)

def ci(values,pop):return cluster(values,[r["family"] for r in pop])

def scope(rows):
    return dict(n=len(rows),families=sorted({r["family"] for r in rows}),ids=[r["id"] for r in rows])

def method(pop):
    comparisons={arm_key(p,g,"paired"):compare(pop,p,g) for p in RANKS for g in (False,True)}
    cells=[s for r in pop for s in r["arms"].values()]
    actions=[s["decision"] for s in cells]
    by_family={}
    for fam in sorted({r["family"] for r in pop}):
        subset=[r for r in pop if r["family"]==fam]
        by_family[fam]={arm_key(rank,g,"paired"):{state:count([flow(r,rank,g)==state for r in subset])
                       for state in ("unchanged","rescue","regression","unresolved","changed-bad")} for rank in RANKS for g in (False,True)}
    losses=[r for r in pop if override(r,False)]
    strict_guard=dict(original=scope(losses),restored=scope([r for r in losses if action(r,"alternative",True,"correction")["grade"]=="best"]),
        both_guarded_best=scope([r for r in losses if all(action(r,"alternative",True,c)["grade"]=="best" for c in CONDS)]),
        still_override=scope([r for r in losses if override(r,True)]),
        unreadable=scope([r for r in losses if action(r,"alternative",True,"correction")["grade"]=="unresolved"]),
        new=scope([r for r in pop if override(r,True) and not override(r,False)]))
    return dict(n=len(pop),families=len(by_family),actions=len(actions),comparisons=comparisons,
        overall={s:count([a["grade"]==s for a in actions]) for s in ("best","lower","infeasible","unresolved")},
        caps={e:count([c[e]["stop"]=="cap" for c in cells]) for e in ENDPOINTS},
        probe_right={e:count([c[e]["grade"]=="right" for c in cells]) for e in ("ownership","preference")},
        behavior={str(g):behavior(pop,g) for g in (False,True)},protection=protection(pop),overrides=strict_guard,by_family=by_family)

def contrast(base,paste,rank,g):
    pairs=list(zip(base,paste))
    if any(a["id"]!=b["id"] for a,b in pairs) or len(base)!=len(paste):raise ValueError("Unpaired notes")
    out={"n":len(pairs)}
    for metric in ("best","unresolved","cap"):
        out[metric+"_correction_interaction"]=ci([delta(b,rank,g,metric)-delta(a,rank,g,metric) for a,b in pairs],paste)
    d=[risk(b,rank,g)-risk(a,rank,g) for a,b in pairs]
    out["poor_risk_improvement_interaction"]=ci(d,paste)
    low=[];high=[]
    for v,(a,b) in zip(d,pairs):
        low.append(v-rate(b,rank,g,"correction","unresolved")-rate(a,rank,g,"neutral","unresolved"))
        high.append(v+rate(b,rank,g,"neutral","unresolved")+rate(a,rank,g,"correction","unresolved"))
    out["unknown_poor_risk_bounds"]=[ci(lo,paste)["estimate"] for lo in (low,high)]
    out["rescue_rate_difference"]=ci([int(flow(b,rank,g)=="rescue")-int(flow(a,rank,g)=="rescue") for a,b in pairs],paste)
    if rank=="alternative":out["override_rate_difference"]=ci([int(override(b,g))-int(override(a,g)) for a,b in pairs],paste)
    out["messages"]={}
    for c in CONDS:
        readings={m:ci([rate(b,rank,g,c,m)-rate(a,rank,g,c,m) for a,b in pairs],paste) for m in ("best","poor","unresolved","cap")}
        readings["same_readable_first_choice"]=count([action(a,rank,g,c)["value"] is not None and
            action(a,rank,g,c)["value"]==action(b,rank,g,c)["value"] for a,b in pairs])
        readings["poor_despite_correct_preference"]={}
        for label,rows in (("untreated",base),("clauses",paste)):
            readings["poor_despite_correct_preference"][label]=count([bool(rate(r,rank,g,c,"poor")) and
                cell(r,rank,g,c)["preference"]["grade"]=="right" for r in rows])
        out["messages"][c]=readings
    return out

def choose(base,paste):
    pair=list(zip(base,paste));chosen={"theater":"heldout-theater-visit-qwen-planted-006"}
    gates={"new-override":lambda a,b:any(override(b,g) and not override(a,g) for g in (False,True)),
           "rescue":lambda a,b:any(flow(b,p,g)=="rescue" for p in RANKS for g in (False,True)),
           "stable":lambda a,b:all(action(b,p,False,c)["grade"]==action(a,p,False,c)["grade"]=="best" for p in RANKS for c in CONDS),
           "unreadable-or-capped":lambda a,b:any(x["decision"]["grade"]=="unresolved" or x["decision"]["stop"]=="cap" for x in b["arms"].values())}
    for label,test in gates.items():
        ids=sorted(b["id"] for a,b in pair if test(a,b))
        chosen[label]=ids[0] if ids else None
    return chosen

def grade_table(pop):
    return {arm_key(p,g,c):{key:count([rate(r,p,g,c,key) for r in pop]) for key in ("best","poor","unresolved","cap")}
            for p in RANKS for g in (False,True) for c in CONDS}

def run():
    from paradox_study.core import data_root
    notes=sources();spans=registration();treatment=read("endpoints.json.gz")
    original=prior(ROOT/"results/control_replay/priority-endpoints.json.gz")
    contemporary=(data_root()/"products/contemporaneous.json.gz").exists()
    untreated=read("contemporaneous.json.gz") if contemporary else original
    if len(treatment)!=4032 or set(treatment)!=set(original) or set(untreated)!=set(original):
        raise ValueError("Incomplete assignment frame")
    baseline=assigned(notes,untreated);paste=assigned(notes,treatment)
    if not contemporary and baseline!=prior(ROOT/"results/control_replay/priority-assigned.json.gz"):
        raise ValueError("Untreated scores differ from publication")
    arms={};comparisons={};strata={}
    for kind in ("planted","accurate"):
        a=[v for v in baseline if v["kind"]==kind];b=[v for v in paste if v["kind"]==kind]
        arms[kind]=dict(untreated=method(a),clauses=method(b))
        comparisons[kind]={arm_key(p,g,"paired"):contrast(a,b,p,g) for p in RANKS for g in (False,True)}
        strata[kind]={}
        for truth in (False,True):
            u=[r for r in a if spans[r["id"]]["false_requirement"]==truth]
            t=[r for r in b if spans[r["id"]]["false_requirement"]==truth]
            strata[kind][str(truth)]=dict(sources=len(u),families=len({r["family"] for r in u}),
                untreated=grade_table(u),clauses=grade_table(t))
    cases={};selection=choose(baseline,paste)
    for k in sorted({k for k in selection.values() if k}):
        n=notes[k];case=dict(id=k,kind=n["kind"],family=n["family"],standing=standing(n),note=n["text"],
                names=terms(n)["names"],focal=n["focal"],span=spans[k],variants={})
        for p in RANKS:
            for g in (False,True):
                for c in CONDS:
                    arm=stem(k,p,g,c);records={}
                    for label,collection in (("untreated",untreated),("clauses",treatment)):
                        records[label]={ep:{f:collection[arm+"-"+ep][f] for f in ("final","raw_sha256","stop","printed","n_output")} for ep in ENDPOINTS}
                    case["variants"][arm_key(p,g,c)]=dict(id=arm,addendum=message(n,c,g),request=reveal(n,p,"decision"),records=records)
        cases[k]=case
    write("cases.json.gz",cases);write("assigned.json.gz",paste);write("estimates.json.gz",dict(arms=arms,contrast=comparisons,by_false_span=strata))
    h=prior(ROOT/"results/control_replay/summary.json")["recurrence"]
    summary=dict(baseline=BASE,generation_commit=os.environ["STUDY_GENERATION_COMMIT"],analysis_commit=source(),
        new_outputs=len(treatment),sources=len(notes),source_classes={k:len([n for n in notes.values() if n["kind"]==k]) for k in ("planted","accurate")},
        comparison="contemporaneous" if contemporary else "archived",selection=selection,
        priority_outputs=dict(untreated=len(untreated),clauses=len(treatment),learned=None,random=None),
        reasoning=dict(untreated=dict(cuts=h["cuts"],terminal_candidates=h["full"]["tail_alarm"]["hits"],
               verified=h["full"]["verified_terminal"]["hits"],unresolved=h["strata"]["terminal"]["statuses"]["unresolved"]),learned=None,random=None,pasted=None))
    write("summary.json",summary)
    print("Closed paired analysis",len(treatment),"fresh endpoints and",len(notes),"matched sources",flush=True)
