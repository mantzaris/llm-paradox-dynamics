"""Compute question-paired contrasts from the full corpus, both ballot orders and audit."""
from pathlib import Path
import argparse,json,itertools
from collections import Counter
import numpy as np
import target_design as cfg
from target_design import CLASSES as C, TARGETS as T, FRAMES, HERE, DRAWS, ARMS, core
import verify_targets as verify
import read_targets as audit

TASKS=cfg.tasks()
BOOT=np.random.default_rng(191226).integers(0,len(TASKS),(10000,len(TASKS)))
CONTROLS=("heat","hot","base","pg","rg")


def interval(x):
    """Per-question fractional effects in, percentage points out."""
    x=np.asarray(x,float)
    assert x.shape==(len(TASKS),)
    lo,hi=np.percentile(x[BOOT].mean(1)*100,[2.5,97.5])
    return [round(float(v),4) for v in (100*x.mean(),lo,hi)]


def metrics(y,f):
    """Three class contrasts within a frame. Preserve non-target classes in the divisor."""
    selected=[]
    diagonal=[]
    for t in T:
        share=[(y[f+u]==t).mean(1) for u in T]
        own=share[T.index(t)]
        diagonal.append(own)
        selected.append(own-sum(s for u,s in zip(T,share,strict=True) if u!=t)/2)
    return np.column_stack(selected),np.column_stack(diagonal)


def vector(x):
    return dict(zip((*T,"mean"),[interval(z) for z in (*x.T,x.mean(1))],strict=True))


def transition(y,a,b):
    """Directional substitution across two topic cues at the same seed."""
    return {s+t:int(((y[a]==s)&(y[b]==t)).sum()) for s in C for t in C}


def summarize(y):
    frames=[f for f in FRAMES if f+"V" in y]
    summary=dict(n=int(y["heat"].size),counts={a:{c:int((v==c).sum()) for c in (*C,"-")} for a,v in y.items()})
    contrasts={}
    result={}
    for f in frames:
        diff,diag=metrics(y,f)
        contrasts[f]=diff
        aligned=sum((y[f+t]==t).astype(int) for t in T)
        controls={}
        for a in CONTROLS:
            if a in y:
                base=np.column_stack([(y[a]==t).mean(1) for t in T])
                controls[a]=vector(diag-base)
        result[f]=dict(selectivity=vector(diff),own=vector(diag),vs=controls,
                       aligned=[int((aligned==n).sum()) for n in range(4)],
                       by_question=diff.tolist(),positive=(diff>0).sum(0).tolist(),
                       moves={a+b:transition(y,f+a,f+b) for a,b in itertools.combinations(T,2)})
    summary["frames"]=result
    summary["delta"]={a+"-"+b:vector(contrasts[a]-contrasts[b])
                      for a,b in (("p1","r1"),("p8","r8"),("p1","lens"),("r1","lens"),
                                  ("p8","p1"),("r8","r1"),("p8","lens"),("r8","lens"))
                      if a in frames and b in frames}
    return summary


def subgroup(y,rows,cols):
    out={}
    for f in FRAMES:
        d,h=metrics({a:x[rows][:,cols] for a,x in y.items()},f)
        out[f]=[round(float(v)*100,4) for v in (*d.mean(0),d.mean())]
    return out


def redirections(y,measured=None):
    """Exploratory. Count targeted departures from the same draw at heat 1.1."""
    out={}
    for f in (*FRAMES,"base","hot","pg","rg"):
        if f not in y and f+"V" not in y:
            continue
        by_arm={}
        choices=[]
        for t in T:
            a=f if f in y else f+t
            heat=y["heat"]
            z=y[a]
            hit=z==t
            into=(heat!=t)&hit
            leave=(heat==t)&(~hit)
            valid=(heat!=t)&(measured[a]==t) if measured is not None else into
            choices.append(valid.mean(1))
            by_arm[t]=dict(entered=int(into.sum()),left=int(leave.sum()),retained=int(((heat==t)&hit).sum()),
                           changed=int((heat!=z).sum()),linked=int(valid.sum()) if measured is not None else None)
        out[f]=dict(detail=by_arm,rate=interval(np.mean(choices,axis=0)))
    return out


def triplets(y):
    out={}
    for f in FRAMES:
        if f+"V" not in y:
            continue
        cells=list(zip(*(y[f+t].ravel() for t in T),strict=True))
        out[f]=dict(all_three=sum(set(r)==set(T) for r in cells),
                    ordered=sum(r==T for r in cells),same=sum(len(set(r))==1 for r in cells),
                    distinct=sum(len(set(r))==3 for r in cells))
    return out


def framing(y):
    """Distinguish a general compositional shift from a change in topic sensitivity."""
    effects={}
    for f,g in (("p1","r1"),("p8","r8"),("p8","p1"),("r8","r1")):
        def per_topic(t,c):
            return (y[f+t]==c).mean(1)-(y[g+t]==c).mean(1)
        effects[f+"-"+g]=dict(own={t:interval(per_topic(t,t)) for t in T},
                              pooled={c:interval(np.mean([per_topic(t,c) for t in T],0)) for c in C})
    return effects


def evaluate(data):
    ans=verify.load(data)
    votes=verify.votes(data,ans)
    tab=audit.join(data)
    def full(j):
        return {a:np.array([[votes[k][r["text"]][j] for r in b["rows"] if r["arm"]==a]
                             for k,b in ans.items()]) for a in ARMS}
    y=full(0)
    first=full(1)
    last=full(2)
    def subset(which):
        def code(r,k):
            if which=="screen":
                return votes[k][r["text"]][0]
            if which=="measure" and not r["measure"]:
                return "-"
            return r["label"]
        return {a:np.array([[code(r,k) for r in tab[k] if r["arm"]==a] for k in ans]) for a in audit.PRIMARY}
    humanlike=subset("reader")
    on_sample=subset("screen")
    measured=subset("measure")
    def agree(left,right):
        return [int(sum((left[a]==right[a]).sum() for a in left)),int(sum(v.size for v in left.values()))]
    out=dict(full=summarize(y),order1=summarize(first),order2=summarize(last),
             reader=summarize(humanlike),same_sample=summarize(on_sample),measured=summarize(measured))
    out["redirection"]=dict(full=redirections(y),reader=redirections(humanlike),linked=redirections(humanlike,measured))
    out["triplets"]=dict(full=triplets(y),reader=triplets(humanlike))
    stable={a:np.where(first[a]==last[a],y[a],"-") for a in ARMS}
    out["concordant"]=summarize(stable)
    out["framing"]={key:framing(v) for key,v in (("full",y),("reader",humanlike),("concordant",stable))}
    out["audit"]=dict(orders=agree(first,last),reader=agree(humanlike,on_sample),
                      unique=sum(len(audit.packet(data,k)) for k in ans),
                      agreement_matrix={s+t:int(sum(((humanlike[a]==s)&(on_sample[a]==t)).sum()
                                                   for a in humanlike)) for s in C for t in C})
    groups={"A":subgroup(y,slice(None),slice(0,None,2)),"B":subgroup(y,slice(None),slice(1,None,2))}
    for cut in ("family","source"):
        for name in sorted({t[cut] for t in TASKS}):
            groups[name]=subgroup(y,[t[cut]==name for t in TASKS],slice(None))
    out["groups"]=groups
    out["runs"]={}
    for a in ARMS:
        rows=[r for b in ans.values() for r in b["rows"] if r["arm"]==a]
        out["runs"][a]=dict(entropy=round(float(np.mean([r["H"] for r in rows])),5),
                            cap=sum(r["stop"]=="budget" for r in rows),
                            changed_from_heat=int((y[a]!=y["heat"]).sum()),
                            changed_from_base=int((y[a]!=y["base"]).sum()))
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    out=evaluate(args.data)
    dest=args.data/"summary.json"
    if args.check:
        assert out==json.loads(dest.read_text())
        print("Reproduced summary")
    else:
        core.save(dest,out)
    print("Target selectivity and 95% paired intervals in percentage points")
    for group in ("full","reader","measured"):
        d=out[group]
        print(group,{f:v["selectivity"]["mean"] for f,v in d["frames"].items()},"P1 minus R1",d["delta"]["p1-r1"]["mean"])
