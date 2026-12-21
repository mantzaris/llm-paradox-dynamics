"""Paired comparisons in percentage points. All uncertainty is clustered by scenario."""
import argparse,json
from pathlib import Path
import numpy as np
from collections import Counter
import design_redirect as cfg
from design_redirect import core,CLASSES as C,STARTS,ARMS,HERE
import sys
# The parent pilot and older experiment also contain an analysis and validation module.
sys.path.insert(0,str(HERE))
import audit,validate

BOOT=10000
KEYS=("b8-heat","b8-w8","b8-risk")
FAMILIES=tuple(dict.fromkeys(t["family"] for t in cfg.tasks()))


def pack(ans,votes,arms=ARMS,idx=0,review=None):
    """Return integer codes in [scenario, opening, condition, draw] order."""
    def label(k,r):
        return r["label"] if idx is None else votes[k][r["text"]][idx]
    seq=[]
    for k,b in ans.items():
        rows=review[k] if review is not None else b["rows"]
        grouped={(s,a):[] for s in STARTS for a in arms}
        for r in rows:
            if r["arm"] in arms:
                grouped[r["start"],r["arm"]].append(C.index(label(k,r)))
        seq.append([[grouped[s,a] for a in arms] for s in STARTS])
    arr=np.array(seq,dtype=int)
    assert arr.shape==(len(ans),len(STARTS),len(arms),1 if review is not None else cfg.DRAWS)
    return arr


def boot(x):
    return np.random.default_rng(191226).integers(0,x,size=(BOOT,x))


def interval(diffs,picks):
    lo,hi=np.quantile(diffs[picks].mean(1),[.025,.975])
    return dict(delta=float(diffs.mean()),lo=float(lo),hi=float(hi),
                signs=[int((diffs>1.e-8).sum()),int((abs(diffs)<=1.e-8).sum()),int((diffs< -1.e-8).sum())])


def distribution(data,arms):
    return {a:{c:int(np.sum(data[:,:,i,:]==j)) for j,c in enumerate(C)} for i,a in enumerate(arms)}


def vector(data,a,arms,c="V"):
    return (data[:,:,arms.index(a),:]==C.index(c)).mean((1,2))*100


def comparisons(data,arms,keys=KEYS,c="V"):
    picks=boot(len(data))
    out={}
    for key in keys:
        a,b=key.split("-")
        out[key]=interval(vector(data,a,arms,c)-vector(data,b,arms,c),picks)
    return out


def summary(data,arms,include_secondary=False):
    fam=np.array([t["family"] for t in cfg.tasks()])
    assert len(data)==len(fam)
    parts={"all":data}
    for i,s in enumerate(STARTS):
        parts[s]=data[:,i:i+1]
    for f in FAMILIES:
        parts[f]=data[fam==f]
    out={name:dict(counts=distribution(value,arms),n=int(value.size/len(arms)),
                   paired=comparisons(value,arms)) for name,value in parts.items()}
    keys=KEYS+("b8-base","b8-be","b8-ask","b8-equal","b8-b4","b4-bh","bh-be","wh-we","heat-base")
    if include_secondary:
        out["all"]["paired"]=comparisons(data,arms,keys)
        for name,sub in parts.items():
            interaction=(vector(sub,"bh",arms)-vector(sub,"be",arms)-
                         vector(sub,"wh",arms)+vector(sub,"we",arms))
            out[name]["interaction"]=interval(interaction,boot(len(sub)))
        out["classes"]={c:comparisons(data,arms,c=c) for c in C}
        out["sensitivity"]={f:comparisons(data[fam!=f],arms) for f in FAMILIES}
    out["criterion"]=all(out["all"]["paired"][key]["lo"]>0 and
                         all(out[start]["paired"][key]["delta"]>0 for start in ("open","unit")) for key in KEYS)
    # Differences in response to the two opposed starting suggestions.
    out["anchoring"]={}
    for a in arms:
        gap=vector(parts["volume"],a,arms)-vector(parts["unit"],a,arms)
        out["anchoring"][a]=interval(gap,boot(len(data)))
    gaps={a:vector(parts["volume"],a,arms)-vector(parts["unit"],a,arms) for a in arms}
    out["gap_differences"]={k:interval(gaps["b8"]-gaps[k.split("-")[1]],boot(len(data))) for k in KEYS}
    # Within each matched draw, how often does the new answer change class?
    out["flows"]={}
    for a in arms:
        matrix=np.zeros((len(C),len(C)),dtype=int)
        np.add.at(matrix,(data[:,:,arms.index("heat")].ravel(),data[:,:,arms.index(a)].ravel()),1)
        out["flows"][a]=dict(matrix=matrix.tolist(),changed=int(matrix.sum()-np.trace(matrix)),
                           into_V=int(matrix[1:,0].sum()),out_of_V=int(matrix[0,1:].sum()))
    return out


def measurements(reviews):
    arms=audit.PRIMARY
    def table(k,a):
        return [r for r in reviews[k] if r["arm"]==a]
    results={}
    for f in ["all",*FAMILIES]:
        keys=[t["id"] for t in cfg.tasks() if f=="all" or t["family"]==f]
        r={}
        for a in arms:
            seq=[row for k in keys for row in table(k,a)]
            r[a]=dict(n=len(seq),measured=sum(t["measure"] for t in seq),induced=sum(t["induced"] for t in seq),
                      v_measured=sum(t["measure"] for t in seq if t["label"]=="V"),
                      induced_measured=sum(t["measure"] for t in seq if t["induced"]))
        results[f]=r
    for m in ("induced","measure","both"):
        means={a:np.array([100*np.mean([r["induced"]*r["measure"] if m=="both" else r[m] for r in table(k,a)])
                           for k in reviews]) for a in arms}
        results[m]={key:interval(means["b8"]-means[key.split("-")[1]],boot(len(reviews))) for key in KEYS}
    return results


def agreement(x,y):
    cm=np.zeros((len(C),len(C)),dtype=int)
    np.add.at(cm,(x.ravel(),y.ravel()),1)
    return dict(n=int(cm.sum()),exact=int(np.trace(cm)),binary=int(cm[0,0]+cm[1:,1:].sum()),matrix=cm.tolist())


def diagnostics(ans):
    entropy={a:[] for a in ARMS}
    stops=Counter()
    for b in ans.values():
        for r in b["rows"]:
            entropy[r["arm"]].append(r["H"])
            if r["stop"]=="budget":
                stops[r["arm"]]+=1
    return dict(H={k:float(np.mean(v)) for k,v in entropy.items()},
                mismatch=float(np.abs(np.array(entropy["equal"])-np.array(entropy["b8"])).mean()),
                capped=dict(stops),total_capped=sum(stops.values()))


def results(data,skip_review=False):
    ans=validate.load(data)
    votes=validate.votes(data,ans)
    main,first,second=[pack(ans,votes,idx=i) for i in range(3)]
    result=dict(primary=summary(main,ARMS,True),order1=summary(first,ARMS),order2=summary(second,ARMS),
                order_agreement=agreement(first,second),diagnostics=diagnostics(ans),problems={},
                draw_count=cfg.DRAWS,resamples=BOOT,arms=cfg.NAMES,classes=cfg.MEANING)
    # Vary the threshold for coding volume without dropping any disputed cases.
    result["both_volume"]=comparisons(np.where((first==0)&(second==0),0,1),ARMS)
    result["either_volume"]=comparisons(np.where((first==0)|(second==0),0,1),ARMS)
    for i,k in enumerate(ans):
        result["problems"][k]=dict(counts=distribution(main[i:i+1],ARMS),
             starts={s:distribution(main[i:i+1,j:j+1],ARMS) for j,s in enumerate(STARTS)})
    if not skip_review:
        reviews=audit.join(data)
        reader=pack(ans,votes,audit.PRIMARY,None,reviews)
        local=pack(ans,votes,audit.PRIMARY,0,reviews)
        result.update(reader=summary(reader,audit.PRIMARY),same_sample=summary(local,audit.PRIMARY),
                      reading_agreement=agreement(reader,local),measurements=measurements(reviews))
    return result


def equal(x,y):
    if isinstance(x,dict):
        return x.keys()==y.keys() and all(equal(x[k],y[k]) for k in x)
    if isinstance(x,list):
        return len(x)==len(y) and all(equal(a,b) for a,b in zip(x,y))
    if isinstance(x,float):
        return abs(x-y)<1.e-8
    return x==y


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--check",action="store_true")
    p.add_argument("--skip-review",action="store_true")
    args=p.parse_args()
    summary_results=results(args.data,args.skip_review)
    dest=args.data/"summary.json"
    if args.check:
        assert equal(summary_results,json.loads(dest.read_text()))
        print("Verified all archived statistics.")
    else:
        core.save(dest,summary_results)
    for key in ("primary","reader"):
        if key in summary_results:
            group=summary_results[key]
            print(key,group["all"]["n"],group["criterion"])
            for arm,c in group["all"]["counts"].items():
                print(arm,c)
            print({k:v for k,v in group["all"]["paired"].items() if k in KEYS})
