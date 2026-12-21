"""Analyze late first visits. Resample whole questions within the two fixed sets."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
import design_controls as cfg
from design_controls import base
from read_controls import joined
from analyze_pauses import score,paired

METRICS=("late","new","ninth_new","post","late_valid","post_valid","late_broad","post_broad",
         "late_paths","late_good","strong","all_windows","after9","repeat_gain","post_two",
         "late_short_new","late_outside","late_lenient","late_no_copy_new","late_known",
         "late_verbatim","late_H","late_answer_H","late_distance","late_stay","late_revisit")
FLOAT={"H","answer_H","topic_bits","distance","sensible_distance"}
SEED=20261220


def resamples(n):
    assert n in (12,24)
    g=np.random.default_rng(SEED)
    return np.hstack([i+g.integers(12,size=(10000,12)) for i in range(0,n,12)])


def bounds(x,idx):
    vals=x[idx].mean(1)
    lo,hi,wide_lo,wide_hi=np.quantile(vals,[.025,.975,.0125,.9875])
    return [round(float(y),7) for y in (x.mean(),lo,hi,wide_lo,wide_hi)]


def collect(data,group):
    for b,groups,counts in joined(data,group):
        paths={(p["start"],p["draw"],p["arm"]):p for p in b["paths"]}
        visits={f:[] for f in cfg.FAMILIES}
        samples={a:[] for a in cfg.ARMS}
        for s in cfg.previous.STARTS:
            for d in cfg.draws(group):
                for a in cfg.ARMS:
                    p=paths[s,d,a]
                    z,v=score(p,groups)
                    for m in FLOAT-{"topic_bits"}:
                        v["late_"+m]=float(np.mean(z[m][8:]))
                    for m in ("known","short","cap"):
                        v["late_"+m]=sum(z[m][8:])
                    assert v["late_known"]+v["late"]==v["late_valid"]
                    samples[a].append((z,v))
                for f in cfg.FAMILIES:
                    on=paths[s,d,f+"_all"]
                    off=paths[s,d,f+"_stop"]
                    assert off["steps"][:8]==on["steps"][:8]
                    visits[f].append(paired(off,8,groups,on["steps"][8]))
                    for name in ("skip","resume"):
                        assert paths[s,d,f+"_"+name]["steps"][:9]==off["steps"][:9]
        yield b["task"]["id"],counts,samples,visits


def summarize(rows):
    n=len(rows)
    idx=resamples(n)
    totals,curves,per,matched={},{},{},{}
    counts=Counter()
    tasks=[]
    for k,u,_,_ in rows:
        tasks.append(k)
        counts.update(u)
    for a in cfg.ARMS:
        paths=[pair for _,_,samples,_ in rows for pair in samples[a]]
        assert len(paths)==4*n
        totals[a],curves[a],per[a]={},{},{}
        for m in paths[0][0]:
            x=np.asarray([z[m] for z,v in paths])
            curves[a][m]=(x.mean(0).round(7) if m in FLOAT else x.sum(0)).tolist()
        for m in paths[0][1]:
            x=np.asarray([v[m] for z,v in paths]).reshape(n,4)
            totals[a][m]=float(x.mean()) if m.removeprefix("late_") in FLOAT else int(x.sum())
            per[a][m]=x.mean(1).tolist()
        q=totals[a]
        q["late_distance_when_sensible"]=q["late_sensible_distance"]*16*n/q["late_valid"]
    for f in cfg.FAMILIES:
        pairs=[r for _,_,_,visits in rows for r in visits[f]]
        h={m:sum(r[m] for r in pairs) for m in ("win","loss","both","sensible","different")}
        h["neither"]=len(pairs)-h["win"]-h["loss"]-h["both"]
        for a,key in (("all","loss"),("stop","win")):
            assert totals[f+"_"+a]["ninth_new"]==h[key]+h["both"]
        matched[f]=h
    def diff(a,b,m):
        return np.subtract(per[a][m],per[b][m])
    effects={}
    def estimate(key,a,b,c=None,d=None):
        out={}
        for m in METRICS:
            x=diff(a,b,m)
            if c:
                x-=diff(c,d,m)
            out[m]=bounds(x,idx)
            if m=="late":
                out["positive_zero_negative"]=[int(np.sum(cond)) for cond in (x>0,x==0,x<0)]
                out["leave_one_out"]=[float(y) for y in (x.sum()-x)/(n-1)]
        effects[key]=out
    for f in cfg.FAMILIES:
        for e in cfg.ENDS:
            a=f+"_"+e
            estimate(a+"-plain",a,"plain")
            if e!="all":
                estimate(a+"-all",a,f+"_all")
                if f!="p":
                    estimate(a+"-paradox_effect",a,f+"_all","p_"+e,"p_all")
            if e in ("resume","skip"):
                estimate(a+"-stop",a,f+"_stop")
    return dict(tasks=tasks,counts=dict(counts),totals=totals,curves=curves,per_question=per,
                effects=effects,matched=matched)


def analyze(data):
    groups={part:list(collect(data,part)) for part in cfg.GROUPS}
    assert all(len(rows)==12 for rows in groups.values())
    groups["pooled"]=groups["fresh"]+groups["prior"]
    return {part:summarize(rows) for part,rows in groups.items()}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    s=analyze(args.data)
    path=args.data/"summary.json"
    if args.check:
        assert json.loads(path.read_text())==s
        print("All summaries reproduced")
    else:
        base.core.save(path,s)
        for group,summary in s.items():
            for a,v in summary["totals"].items():
                print(group,a,*[v[m] for m in ("new","ninth_new","post","late","late_valid","strong","repeat_gain")])
