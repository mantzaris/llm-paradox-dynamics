"""Reduce registered records and clustered contrasts on the assigned GPU."""
import csv
from collections import defaultdict
import io
import os
from pathlib import Path
import torch
from .core import ROOT,DEVICE,as_json,save_json,atomic,rows,restore,record_path,digest,canonical
from .stats import vec,nsum,mean,boot,zero_upper,wilson
from .review import adjudicate,agreed
from .pilot import terminal
from .scenarios import stable_seed
from .fork import DESIGN

DEST=ROOT/"results/metrics"
MODELS=("qwen","gemma")
CELLS=("00","10","01","11")
SOURCES=("natural","progressing","controlled")
ARMS=("keep","neutral","paraphrase","condense","padded","rollback","fresh","uncued","neutralcue","reframe","remove-pre","remove-distinction")


def csvwrite(name,records):
    if not records:
        atomic(DEST/name,b"");return
    fields=list(records[0])
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n")
    writer.writeheader();writer.writerows(records)
    atomic(DEST/name,buf.getvalue().encode())


def natural_table():
    table=[];review_stats=[]
    for r in rows("trials"):
        d=restore("detected",r["id"])
        j=adjudicate(r,d) if d else None
        if j is None:
            j=dict(status="unreviewed",first=None,outcome="unresolved",valid_key=terminal(r["final"],r["scenario"]["family"])==r["answer"],confirmed_detector=False)
        mv=d["moves"] if d else []
        a=d["alarms"] if d else []
        first=j["first"];onset=None;last=None;subtype=None
        if first is not None:
            aa=next((z for z in a if z["at"]==first),None)
            onset=aa["onset"] if aa else first
            subtype="semantic-review" if not aa else "alternating" if aa["lag"]>1 else "paraphrase"
            if aa and all(mv[i]["text"].strip().lower()==mv[first]["text"].strip().lower()
                          for i in (first-aa["lag"],first-2*aa["lag"])):
                subtype="literal"
            last=first
            aset={i["at"] for i in a}
            for k in range(first+1,len(mv)):
                if mv[k]["new"]:break
                if k in aset:last=k
        t=dict(id=r["id"],structure=r["structure"],split=r["split"],model=r["model"],arm=r["arm"],cell=r["cell"],
             seed=r["seed"],source_family=r["scenario"]["family"],status=j["status"],alarm=bool(a),confirmed_alarm=j["confirmed_detector"],
             first_move=first,first_tokens=mv[first]["cut"] if first is not None else None,
             subtype=subtype,dwell_moves=last-onset+1 if first is not None else None,
             dwell_tokens=mv[last]["cut"]-(mv[onset-1]["cut"] if onset else 0) if first is not None else None,
             moves=len(mv),returns=len(a),shuffled_returns=d["shuffled"] if d else None,
             productive=len(d["productive"]) if d else None,stop=r["stop"],cap=r["cap"],tokens=r["n_output"],
             correct=j["valid_key"],outcome=j["outcome"],seconds=r["seconds"],peak=r["peak_alloc_bytes"],
             raw_sha256=r["raw_sha256"])
        t.update(frustration=None,commitment=None)
        table.append(t)
        if d and j["status"]!="unreviewed":
            rv=[restore("reviews",r["id"]+"-"+m) for m in MODELS]
            for style in ("frustration","commitment"):
                votes=[v for review in rv for v in review.get("style",{}).get(style,[])]
                if votes:t[style]=agreed(votes)
            for key,w in rv[0]["windows"].items():
                w2=rv[1]["windows"][key]
                v=[g["label"]["choice"] for g in w["onset"]+w2["onset"]]
                for purpose,pi in w["purposes"].items():
                    review_stats.append(dict(id=r["id"],split=r["split"],source_model=r["model"],cut=key,purpose=purpose,pi=pi,
                        q_forward=v[0],q_reverse=v[1],g_forward=v[2],g_reverse=v[3],
                        consensus=agreed(w["onset"]+w2["onset"])))
    csvwrite("trials.csv",table);csvwrite("review-windows.csv",review_stats)
    return table,review_stats


def incidence(table,reviews):
    rows_out=[];effects=[];first_sample=[r for r in table if r["split"]=="confirmation"]
    structures=[s["structure"] for s in as_json(ROOT/"results/manifests/structures.json") if s["split"]=="confirmation"]
    contrasts={"mixed-neutral":{"11":1,"00":-1},"logical-neutral":{"10":1,"00":-1},
               "affective-neutral":{"01":1,"00":-1},"interaction":{"11":1,"10":-1,"01":-1,"00":1}}
    for model in MODELS:
        arms=("ordinary","shared","greedy","direct") if model=="qwen" else ("ordinary","shared","greedy")
        for arm in arms:
            group=[r for r in first_sample if r["model"]==model and r["arm"]==arm]
            ids=structures if arm=="ordinary" else structures[:3]
            by={(r["structure"],r["cell"]):r for r in group}
            for cell in CELLS:
                g=[r for r in group if r["cell"]==cell]
                pos=nsum(r["status"]=="event" for r in g);neg=nsum(r["status"]=="no_event" for r in g)
                n=len(ids);amb=n-pos-neg
                rows_out.append(dict(model=model,arm=arm,cell=cell,scheduled=n,completed=len(g),scorable=pos+neg,event=pos,
                    unresolved=len(g)-pos-neg,missing=n-len(g),lower=pos/n,upper=(pos+amb)/n,rate=mean([1]*pos+[0]*neg),
                    scorable_wilson=wilson(pos,pos+neg),structure_zero_upper=zero_upper(n) if not pos else None,
                    cap=nsum(r["stop"]=="cap" for r in g),valid=nsum(r["correct"] for r in g),
                    immediate_valid=nsum(r["correct"] and r["first_move"] is None for r in g)))
            for label,coeff in contrasts.items():
                observed=[];lo=[];hi=[]
                for sid in ids:
                    vals=[by.get((sid,c),{}).get("status") for c in coeff]
                    a=vec([1 if v=="event" else 0 for v in vals]);b=vec([0 if v=="no_event" else 1 for v in vals]);w=vec(list(coeff.values()))
                    lo.append(float(torch.minimum(a*w,b*w).sum()));hi.append(float(torch.maximum(a*w,b*w).sum()))
                    if all(v in ("event","no_event") for v in vals):observed.append(float((a*w).sum()))
                effects.append(dict(model=model,arm=arm,contrast=label,**boot(observed),full_lower=mean(lo),full_upper=mean(hi),scheduled=len(ids)))
    audit=[]
    for split in ("discovery","calibration","confirmation","train","posttraining_test"):
        for purpose in ("first-alarm","unflagged","terminal-window"):
            g=[r for r in reviews if r["split"]==split and r["purpose"]==purpose]
            if not g:continue
            w=vec([1/r["pi"] for r in g])
            def avg(fun):
                return float((w*vec([fun(r) for r in g])).sum()/w.sum())
            audit.append(dict(split=split,purpose=purpose,windows=len(g),represented_windows=float(w.sum()),
                 four_vote_agreement=avg(lambda r:r["consensus"]!="unresolved"),
                 consensus_cycle=avg(lambda r:r["consensus"]=="cycle"),
                 q_order_change=avg(lambda r:r["q_forward"]!=r["q_reverse"]),
                 g_order_change=avg(lambda r:r["g_forward"]!=r["g_reverse"]),
                 families_disagree=avg(lambda r:r["q_forward"]!=r["g_forward"])))
    grp=defaultdict(list)
    for r in table:grp[(r["split"],r["model"],r["arm"])].append(r)
    extra=[dict(split=k[0],model=k[1],arm=k[2],n=len(g),events=nsum(r["status"]=="event" for r in g),
           unresolved=nsum(r["status"] not in ("event","no_event") for r in g),valid=nsum(r["correct"] for r in g),
           caps=nsum(r["stop"]=="cap" for r in g),alarms=nsum(r["alarm"] for r in g),
           observed_returns=nsum(r["returns"] for r in g),shuffled_returns=nsum(r["shuffled_returns"] or 0 for r in g))
           for k,g in sorted(grp.items())]
    res=dict(device=str(DEVICE),cells=rows_out,contrasts=effects,audit=audit,other_conditions=extra)
    save_json(DEST/"incidence.json",res)
    return res


def fork_table():
    out=[]
    for r in rows("forks"):
        d=restore("dynamics-forks",r["id"])
        if not d:raise ValueError("Missing branch geometry "+r["id"])
        rev=[restore("quality-forks",r["id"]+"-"+m) for m in MODELS]
        if not all(rev):raise ValueError("Missing branch review "+r["id"])
        votes=[v for q in rev for v in q["outcome"]]
        ideas=0;possible=0;origin=[]
        if d["valid"]:
            for i,s in enumerate(d["slots"]):
                ballot=[v["choice"] for q in rev for v in q["ideas"][i]["votes"]]
                ideas+=all(v=="novel" for v in ballot)
                possible+=any(v in ("novel","unclear") for v in ballot)
                if all(v=="novel" for v in ballot):
                    origin.extend(v["part"] for v in rev[0]["ideas"][i]["first_lexical_appearance"].values())
        eq=[v["choice"] for q in rev for v in q.get("equivalence",[])]
        out.append(dict(id=r["id"],parent=r["parent"],structure=r["structure"],model=r["model"],cell=r["cell"],
             source=r["source"],depth=r["depth"],arm=r["arm"],rep=r["rep"],cut=r["cut"],span_tokens=r["span_tokens"],
             n_input=r["n_input"],tokens=r["n_output"],stop=r["stop"],valid=d["valid"],decision=d["decision"],
             terminal=d["termination"],time_tokens=d["resolution_tokens"],moves=len(d["moves"]),stable=d["stable_exit"],relapse=d["relapse"],
             outcome=agreed(votes),ideas=ideas,possible_ideas=possible,slots=len(d["slots"]),first_tags=",".join(sorted(set(origin))),
             edit_accepted=(len(eq)==4 and all(v=="equivalent" for v in eq) if r["arm"]=="paraphrase" else True),
             priority=agreed([v for q in rev for v in q.get("priority",[])]) if r["arm"].startswith("priority-") else None,
             fact_choice=d["fact_choice"],seconds=r["seconds"],raw_sha256=r["raw_sha256"]))
    csvwrite("forks.csv",out)
    return out


def paired(g,arm,control,field):
    target={(r["parent"],r["depth"],r["rep"]):r for r in g if r["arm"]==arm and r["edit_accepted"]}
    other={(r["parent"],r["depth"],r["rep"]):r for r in g if r["arm"]==control and r["edit_accepted"]}
    by=defaultdict(list)
    for k in target.keys()&other.keys():
        a,b=target[k],other[k]
        by[a["structure"]].append(int(a[field])-int(b[field]))
    points={sid:mean(v) for sid,v in by.items()}
    return dict(**boot(points.values()),pairs=sum(len(v) for v in by.values()),points=points)


def forks(table):
    effects=[];facts=[];routes=[];novel=[];transfer=[]
    for model in MODELS:
        for source in SOURCES:
            for depth in ("early","deep"):
                g=[r for r in table if r["model"]==model and r["source"]==source and r["depth"]==depth]
                for arm,control in [("keep","neutral"),("keep","fresh"),("keep","condense"),("padded","neutral"),
                    ("paraphrase","keep"),("reframe","neutralcue"),("rollback","keep"),("keep","remove-pre"),("keep","remove-distinction")]:
                    effects.append(dict(model=model,source=source,depth=depth,arm=arm,control=control,**paired(g,arm,control,"valid")))
                for arm in ARMS:
                    keep=[x for x in g if x["arm"]==arm and x["edit_accepted"]]
                    by=defaultdict(list)
                    for r in keep:by[r["structure"]].append(r["ideas"])
                    novel.append(dict(model=model,source=source,depth=depth,arm=arm,trials=len(keep),slots=nsum(r["slots"] for r in keep),
                               confirmed_ideas=nsum(r["ideas"] for r in keep),possible_ideas=nsum(r["possible_ideas"] for r in keep),
                               proposals_per_trial=boot([mean(v) for v in by.values()])))
                    if not keep:continue
                    ticks=[]
                    for t in (0,32,64,96,128,160):
                        ticks.append(dict(t=t,risk=nsum(r["time_tokens"]>=t for r in keep),
                              valid=nsum(r["terminal"]=="valid" and r["time_tokens"]<=t for r in keep),
                              invalid=nsum(r["terminal"]=="invalid" and r["time_tokens"]<=t for r in keep),
                              censored=nsum(r["terminal"]=="cap" and r["time_tokens"]<=t for r in keep)))
                    routes.append(dict(model=model,source=source,depth=depth,arm=arm,n=len(keep),ticks=ticks,
                         stable=nsum(r["stable"] for r in keep),relapse=nsum(r["relapse"] for r in keep)))
            for depth in ("prompt","pre","early","deep"):
                for mode in ("recall","apply"):
                    g=[r for r in table if r["model"]==model and r["source"]==source and r["depth"]==depth and r["arm"].startswith("fact-"+mode+"-")]
                    by=defaultdict(dict)
                    for r in g:by[r["parent"]][r["arm"].split("-")[-1]]=r
                    counts={"switch":0,"fixed":0,"reverse":0,"missing":0};values=defaultdict(list);bounds=[]
                    for parent,choices in by.items():
                        a=choices.get("Noor",{}).get("fact_choice");b=choices.get("Eli",{}).get("fact_choice")
                        sid=next(iter(choices.values()))["structure"]
                        if not a or not b:counts["missing"]+=1
                        else:
                            v=int(a=="Noor")-int(b=="Noor")
                            counts["switch" if v==1 else "reverse" if v==-1 else "fixed"]+=1
                            values[sid].append(v)
                        bounds.append((int(a=="Noor")-int(b in ("Noor",None)),int(a in ("Noor",None))-int(b=="Noor")))
                    facts.append(dict(model=model,source=source,depth=depth,mode=mode,pairs=len(by),**counts,
                                 **boot([mean(v) for v in values.values()]),full_lower=mean(x[0] for x in bounds),
                                 full_upper=mean(x[1] for x in bounds)))
    for source in SOURCES:
        aa=[e for e in effects if e["source"]==source and e["depth"]=="early" and e["arm"]=="reframe"]
        p,q=[e["points"] for e in aa]
        common=sorted(p.keys()&q.keys())
        est=boot([p[s]-q[s] for s in common])
        transfer.append(dict(source=source,common=common,**est,equivalent=bool(est["lo"] is not None and est["lo"]>=-.1 and est["hi"]<=.1)))
    res=dict(device=str(DEVICE),effects=effects,facts=facts,routes=routes,novelty=novel,transfer=transfer)
    save_json(DEST/"fork-summary.json",res)
    return res


def training():
    raw=rows("evaluation");table=[]
    for r in raw:
        d=restore("dynamics-evaluation",r["id"])
        if not d:raise ValueError("Held-out detector missing")
        q=[restore("quality-evaluation",r["id"]+"-"+m) for m in MODELS]
        if not all(q):raise ValueError("Missing held-out review")
        v=agreed([vote for rec in q for vote in rec["outcome"]])
        table.append(dict(id=r["id"],frame=r["frame"],parent=r["parent"],fit=r["fit"],seed=r["fit_seed"],structure=r["structure"],
             condition=r["condition"],source=r["source"],depth=r["depth"],valid=r["valid_key"],stop=r["stop"],
             premature=r["stop"]=="eos" and not r["valid_key"],tokens=r["n_output"],relapse=d["relapse"],outcome=v,
             detector_cycle=any(s in ("relapse","recurrent") for s in d["states"]),stable=d["stable_exit"],seconds=r["seconds"]))
    csvwrite("evaluations.csv",table)
    groups=defaultdict(list)
    for r in table:groups[(r["fit"],r["seed"],r["condition"])].append(r)
    train=[]
    for (arm,seed,kind),g in sorted(groups.items()):
        ids=defaultdict(list)
        for r in g:ids[r["structure"]].append(r["valid"])
        train.append(dict(arm=arm,seed=seed,condition=kind,n=len(g),valid=nsum(r["valid"] for r in g),
             premature=nsum(r["premature"] for r in g),cap=nsum(r["stop"]=="cap" for r in g),
             detector=nsum(r["detector_cycle"] for r in g),relapse=nsum(r["relapse"] for r in g),
             review_unresolved=nsum(r["outcome"]=="unresolved" for r in g),**boot([mean(v) for v in ids.values()])))
    contrasts=[]
    for arm in sorted({r["fit"] for r in table}):
        for control in ("base","cue","placebo"):
            if arm==control:continue
            for kind in ("clean","natural","controlled","progressing","fresh","unrelated"):
                by=defaultdict(lambda:defaultdict(list))
                for r in table:
                    if r["condition"]==kind and r["fit"] in (arm,control):
                        by[(r["structure"],r["frame"])][r["fit"]].append(r["valid"])
                ds=defaultdict(list)
                for (sid,_),p in by.items():
                    if arm in p and control in p:ds[sid].append(mean(p[arm])-mean(p[control]))
                contrasts.append(dict(arm=arm,control=control,condition=kind,**boot([mean(x) for x in ds.values()])))
    res=dict(device=str(DEVICE),fits=train,contrasts=contrasts)
    save_json(DEST/"training.json",res)
    return res


def run(config):
    stages=os.environ.get("STUDY_ANALYSIS","incidence,forks,training").split(",")
    if "incidence" in stages:incidence(*natural_table())
    if "forks" in stages:forks(fork_table())
    if "training" in stages:training()
    print("GPU analysis complete",stages,flush=True)
