"""Analysis at the prompt or inventory level. Re-run without GPU access."""
import argparse,json
from pathlib import Path
from collections import Counter
from statistics import mean
import numpy as np
import trial as cfg
import blind, machines as sim, validate, semantic
from trial import ARMS, DRAWS, TARGET, THRESHOLDS, HERE, core
N_BOOT=10000


def clusters(similarity,indices,threshold):
    # Deterministic complete linkage. Resolve ties by earliest original draw.
    groups=[(i,) for i in sorted(indices)]
    while len(groups)>1:
        pairs=[(min(similarity[i,j] for i in a for j in b),-u,-v)
               for u,a in enumerate(groups) for v,b in enumerate(groups) if v>u]
        closest,neg_u,neg_v=max(pairs)
        if closest<threshold:
            break
        groups[-neg_u]=tuple(sorted(groups[-neg_u]+groups.pop(-neg_v)))
    return groups


def linked(r,v,screen="main"):
    if not r["text"].strip():
        return False
    if screen=="all":
        return True
    if screen=="strict":
        return min(v)>0
    return sum(v)>0


def score(sims,indices,ref,t):
    groups=clusters(sims,indices,t)
    new=None if ref is None else sum(all(sims[i,j]<t for i in g for j in ref) for g in groups)
    return len(groups),new


def common(rows):
    n=len(ARMS)
    eq=rows[ARMS.index("equal")::n]
    target=rows[ARMS.index("p4")::n]
    return mean(abs(a-b) for u,v in zip(eq,target,strict=True) for a,b in zip(u["H"],v["H"],strict=True))


def open_measures(blob,votes,vec):
    sims=np.clip(vec@vec.T,-1,1)
    rows=blob["rows"]
    reference=[i for i,r in enumerate(rows) if r["arm"]=="ref" and r["text"].strip()]
    assert len(reference)>0
    result={}
    for a in ARMS:
        pool=[i for i,r in enumerate(rows) if r["arm"]==a]
        ref=None if a=="ref" else reference
        screens={key:[i for i in pool if linked(rows[i],votes[rows[i]["text"]],key)]
                 for key in ("all","main","strict")}
        use=screens["main"]
        out={"linked":len(use),"strict":len(screens["strict"]),"nonempty":len(screens["all"]),
             "disagree":sum((v[0]>0)!=(v[1]>0) for v in [votes[rows[i]["text"]] for i in pool]),
             "H":mean(mean(rows[i]["H"]) for i in pool),
             "budget":sum(rows[i]["stop"]=="budget" for i in pool),
             "length":mean(len(rows[i]["tokens"])-int(rows[i]["stop"]=="eos") for i in pool)}
        for screening,index in screens.items():
            for t in THRESHOLDS if screening=="main" else [TARGET]:
                name=("" if t==TARGET else str(round(100*t))) if screening=="main" else "_"+screening
                out["groups"+name],out["new"+name]=score(sims,index,ref,t)
        def distances(ids):
            if not ids or ref is None:
                return None
            return float(np.mean(1-sims[np.ix_(ids,ref)].max(1)))
        out["gap"]=distances(screens["all"])
        out["linked_gap"]=distances(use)
        out["start"]=float(np.mean(1-sims[screens["all"],-1])) if screens["all"] else None
        out["all_start"]=float(np.mean(1-sims[use,-1])) if use else None
        out["C"]=None if ref is None else out["new"]/DRAWS
        result[a]=out
    return result


def structure(blob,ed):
    t=blob["task"]
    rows=blob["rows"]
    default=tuple(t["default"])
    pools={a:[tuple(r[ed]["path"]) for r in rows if r["arm"]==a] for a in ARMS}
    result={}
    for a,pool in pools.items():
        unique=set(pool)
        routes=unique-{default}
        ref=set(pools["ref"])
        new=None if a=="ref" else len(routes-ref)
        changed=lambda p:sum(x!=y for x,y in zip(default,p,strict=True))
        result[a]=dict(groups=len(routes),new=new,C=None if new is None else new/DRAWS,
            all_routes=len(unique),default_draws=pool.count(default),
            inputs=len({p[0] for p in routes}),all_inputs=len({p[0] for p in unique}),
            pairs=len({p[:2] for p in routes}),all_changed=sum(changed(p)==3 for p in routes),
            new_all_changed=None if a=="ref" else sum(changed(p)==3 for p in routes-ref),
            gap=mean(changed(p)/3 for p in pool),
            new_inputs=None if a=="ref" else len({p[0] for p in routes}-{p[0] for p in ref}),
            H=mean(mean(r["H"]) for r in rows if r["arm"]==a))
    return result


def macro(per,arms=ARMS):
    def average(x):
        values=[y for y in x if y is not None]
        return mean(values) if values else None
    return {a:{m:average([r[a][m] for r in per.values()]) for m in next(iter(per.values()))[a]}
            for a in arms}


def paired(per,metrics,arms=ARMS):
    keys=list(per)
    rng=np.random.default_rng(191226)
    picks=rng.integers(0,len(keys),size=(N_BOOT,len(keys)))
    result={}
    for a in arms:
        if a=="ref":
            continue
        for b in ("hot","easy","base","p4","p8","ask","equal","init","r4","r8"):
            if b==a or b not in arms:
                continue
            block={}
            for m in metrics:
                if any(r[a][m] is None or r[b][m] is None for r in per.values()):
                    continue
                diff=np.array([r[a][m]-r[b][m] for r in per.values()],dtype=float)
                lo,hi=np.quantile(diff[picks].mean(1),[.025,.975])
                block[m]=[float(diff.mean()),float(lo),float(hi),
                          int((diff>0).sum()),int((diff==0).sum()),int((diff<0).sum())]
            result[a+"-"+b]=block
    return result


def review(data,family,open_rows,votes):
    objects=blind.join(data,family)
    obj_avg=macro({k:{a:{m:x for m,x in r.items() if m!="labels"} for a,r in v.items()} for k,v in objects.items()},blind.REVIEW)
    audit={}
    for a in blind.REVIEW:
        pairs=[]
        for k,v in objects.items():
            p=[r for r in open_rows[k]["rows"] if r["arm"]==a]
            for r,name in zip(p,v[a]["labels"],strict=True):
                pairs.append((int(name!="-"),int(linked(r,votes[k][r["text"]]))))
        audit[a]={f"{i}{j}":pairs.count((i,j)) for i in [0,1] for j in [0,1]}
    return objects,obj_avg,audit


def build(data,skip_review=False):
    open_rows=validate.records(data,"open")
    votes=validate.ratings(data,open_rows)
    matrix=semantic.load(data)
    opened={k:open_measures(blob,votes[k],vec) for (k,blob),vec in zip(open_rows.items(),matrix,strict=True)}
    families=list(dict.fromkeys(b["task"]["family"] for b in open_rows.values()))
    by_family={f:macro({k:r for k,r in opened.items() if open_rows[k]["task"]["family"]==f}) for f in families}
    if skip_review:
        objects,obj_avg,audit,causes,cause_avg,audit2=({} for _ in range(6))
    else:
        objects,obj_avg,audit=review(data,"Uses",open_rows,votes)
        causes,cause_avg,audit2=review(data,"Hypotheses",open_rows,votes)
    mach=validate.records(data,"machines")
    details={ed:{k:structure(b,ed) for k,b in mach.items()} for ed in sim.EDITIONS}
    result={"labels":cfg.NAMES,"tasks":len(open_rows),"machines":len(mach),"resamples":N_BOOT,
            "open":macro(opened),"objects":obj_avg,"causes":cause_avg,"screen_vs_audit":audit,"screen_vs_causes":audit2,"families":by_family,
            "open_mae":mean(common(b["rows"]) for b in open_rows.values()),
            "machine_mae":mean(common(b["rows"]) for b in mach.values()),
            "paired":{"open":paired(opened,["groups","new","linked","gap","start","new65","new85",
                                        "groups65","groups85","groups_all","new_all","groups_strict","new_strict"])},
            "per_task":{"open":opened,"uses":objects,"causes":causes,**details}}
    for ed,per in details.items():
        result[ed]=macro(per)
        result["paired"][ed]=paired(per,["groups","new","inputs","pairs","gap","all_changed","new_all_changed"])
    return result


def compare(x,y):
    if isinstance(x,dict):
        return x.keys()==y.keys() and all(compare(x[k],y[k]) for k in x)
    if isinstance(x,list):
        return len(x)==len(y) and all(compare(i,j) for i,j in zip(x,y,strict=True))
    if isinstance(x,float):
        return abs(x-y)<1e-10
    return x==y


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",nargs="?",type=Path,default=HERE/"data")
    p.add_argument("--check",action="store_true")
    p.add_argument('--skip-review',action='store_true')
    args=p.parse_args()
    result=build(args.data,args.skip_review)
    f=args.data/"summary.json"
    if args.check:
        archived=json.loads(f.read_text())
        assert compare(result,archived)
        print("Verified metrics and paired resampling.")
    else:
        core.save(f,result)
    for label in ("open","stock","blocked"):
        print(label,"groups / new per 10")
        for a,out in result[label].items():
            print(a,round(out["groups"],3),out["new"])


if __name__=="__main__":
    main()
