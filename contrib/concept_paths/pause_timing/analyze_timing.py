"""Question-paired effects of a break at five pre-specified times. Requires only NumPy."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import numpy as np
import design_timing as cfg
from design_timing import base
from read_timing import joined,norm
from analyze_direction import trace

KEYS=tuple(f+"_"+str(n) for f in cfg.FAMILIES for n in cfg.BREAKS)
SEED=202612205
FLOAT={"entropy","distance","distance_valid_sum","final_entropy"}
PHASES=("first","next","tail","four","six","later","valid","broad","first_again","sustained",
        "entropy","distance","verbatim","known","broad6","lenient","outside","brief")
LAGS=tuple("lag"+str(i) for i in range(1,7))


def summarize_path(p,groups,cut):
    """Read through the same endpoint for all arms. Keep earlier answers in the seen set."""
    s=p["start"]
    rows=p["steps"][:cut+cfg.FOLLOW]
    assert len(rows)==cut+cfg.FOLLOW
    z=trace(s,rows)
    z["broad"]=trace(groups[s],rows,"broad")["new"]
    z["outside"]=trace(s,rows,initial=("a","b"))["new"]
    z["lenient"]=trace(s,[dict(r,valid=r["code"]!="x") for r in rows])["new"]
    z["brief"]=[new*int(len(r["text"].split())<=12) for new,r in zip(z["new"],rows)]
    seen=set()
    copies=[]
    for r in rows:
        t=norm(r["text"])
        copies.append(int(bool(t) and t in seen))
        seen.add(t)
    follow=rows[cut:]
    hits=z["new"][cut:]
    valid=z["valid"][cut:]
    distance=[1-r["score"] for r in follow]
    v=dict(before=sum(z["new"][:cut]),first=hits[0],next=sum(hits[1:4]),tail=sum(hits[4:]),
           four=sum(hits[:4]),six=sum(hits),later=sum(hits[1:]),cume=sum(z["new"]),
           cume4=sum(z["new"][:cut+4]),valid=sum(valid),valid4=sum(valid[:4]),
           broad=sum(z["broad"][cut:cut+4]),broad6=sum(z["broad"][cut:]),
           known=sum(z["known"][cut:]),stay=sum(z["stay"][cut:]),revisit=sum(z["revisit"][cut:]),
           verbatim=sum(copies[cut:]),entropy=float(np.mean([np.mean(r["H"]) for r in follow])),
           final_entropy=float(np.mean([np.mean(r["answer_H"]) for r in follow])),
           distance=float(np.mean(distance)),distance_valid_sum=float(np.dot(distance,valid)),
           any_four=int(any(hits[:4])),any_six=int(any(hits)),any_tail=int(any(hits[4:])),
           first_again=int(hits[0] and any(hits[1:])),twice=int(sum(hits)>=2),
           sustained=int(all(any(hits[i:i+2]) for i in (0,2,4))),
           good=int(sum(hits)>=2 and sum(valid)>=4),usable_last=int(sum(valid[-2:])))
    for m in ("lenient","outside","brief"):
        v[m]=sum(z[m][cut:cut+4])
    for i,m in enumerate(LAGS):
        v[m]=hits[i]
        v[m+"_valid"]=valid[i]
        v[m+"_wide"]=z["broad"][cut+i]
    assert v["first"]+v["next"]==v["four"] and v["four"]+v["tail"]==v["six"]
    assert v["before"]+v["six"]==v["cume"] and v["six"]+v["known"]==v["valid"]
    assert v["broad"]<=v["four"]<=v["valid4"]<=4 and v["broad6"]<=v["six"]<=6
    return v


def collect(data,part):
    for b,groups,u in joined(data,part):
        paths={(p["start"],p["draw"],p["arm"]):p for p in b["paths"]}
        rows={k:[] for k in KEYS}
        for s in cfg.STARTS:
            for d in cfg.draws(part):
                for n in cfg.BREAKS:
                    plain=summarize_path(paths[s,d,"plain"],groups,n)
                    for f in cfg.FAMILIES:
                        key=f+"_"+str(n)
                        left=paths[s,d,key]
                        right=paths[s,d,f+"_all"]
                        assert left["steps"][:n]==right["steps"][:n]
                        a,b1=left["steps"][n],right["steps"][n]
                        assert a["prefix"]==b1["prefix"] and a["seed"]==b1["seed"]
                        off=summarize_path(left,groups,n)
                        on=summarize_path(right,groups,n)
                        assert off["before"]==on["before"]
                        pair=dict(win=int(off["four"]>on["four"]),loss=int(off["four"]<on["four"]),
                                  tie=int(off["four"]==on["four"]),first_off=off["first"]*(1-on["first"]),
                                  first_on=on["first"]*(1-off["first"]),both=on["first"]*off["first"],
                                  same=int(norm(a["text"])==norm(b1["text"])),
                                  different_valid=int(a["valid"] and b1["valid"] and a["code"]!=b1["code"]))
                        rows[key].append(dict(paused=off,continued=on,plain=plain,pairs=pair))
        yield b["task"]["id"],u,rows


def weights(n):
    """The same question replicates are used for every timing and every family."""
    assert n in (12,24)
    rng=np.random.default_rng(SEED)
    draws=np.hstack([rng.integers(12,size=(10000,12))+k for k in range(0,n,12)])
    w=np.zeros((len(draws),n),dtype=np.int16)
    np.add.at(w,(np.arange(len(w))[:,None],draws),1)
    return w


def rounded(x):
    return float(round(float(x),7))


def band(w,columns):
    """Percentile intervals plus max-centered-error simultaneous bounds across columns."""
    x=np.column_stack(list(columns.values()))
    est=x.mean(0)
    dist=(w@x)/x.shape[0]
    lo,hi=np.quantile(dist,[.025,.975],axis=0)
    radius=np.quantile(np.abs(dist-est).max(1),.95)
    return {k:[rounded(y) for y in (p,l,h,p-radius,p+radius)]
            for k,p,l,h in zip(columns,est,lo,hi,strict=True)}


def intervals(w,columns):
    return {k:v[:3] for k,v in band(w,columns).items()}


def totals(items):
    out={}
    for m in items[0]:
        vals=[r[m] for r in items]
        out[m]=rounded(np.mean(vals)) if m in FLOAT else int(sum(vals))
    if "valid" in out:
        out["distance_when_valid"]=rounded(sum(r["distance_valid_sum"] for r in items)/out["valid"])
    return out


def by_question(rows,arm):
    return {m:np.asarray([r[arm][m] for r in rows]).reshape(-1,4).mean(1) for m in rows[0][arm]}


def signs(x):
    return [int(np.sum(v)) for v in (x>0,x==0,x<0)]


def average(delta,f,omit=()):
    return {m:np.mean([delta[f+"_"+str(n)][m] for n in cfg.BREAKS if n not in omit],axis=0)
            for m in (*PHASES,*LAGS)}

def summarize(blocks):
    n=len(blocks)
    w=weights(n)
    counts=Counter()
    for _,u,_ in blocks:
        counts.update(u)
    result=dict(tasks=[t for t,_,_ in blocks],counts=dict(counts),paths=4*n,items={})
    delta={}
    for k in KEYS:
        rows=[r for _,_,items in blocks for r in items[k]]
        assert len(rows)==4*n
        info={a:totals([r[a] for r in rows]) for a in ("paused","continued","plain","pairs")}
        off,on,plain=[by_question(rows,a) for a in ("paused","continued","plain")]
        d=delta[k]={m:off[m]-on[m] for m in off}
        assert not np.any(d["before"])
        info["effect"]=intervals(w,d)
        info["vs_plain"]=intervals(w,{m:off[m]-plain[m] for m in ("cume","cume4","four","six")})
        info["by_question"]={m:[(v*4).astype(int).tolist() for v in (off[m],on[m])]
                             for m in ("first","four","six","tail","before","valid")}
        info["wins_ties_losses"]=signs(d["four"])
        info["omit_one"]=[rounded(v) for v in (d["four"].sum()-d["four"])/(n-1)]
        assert info["pairs"]["win"]+info["pairs"]["loss"]+info["pairs"]["tie"]==n*4
        assert info["pairs"]["first_off"]-info["pairs"]["first_on"]==info["paused"]["first"]-info["continued"]["first"]
        result["items"][k]=info
    result["primary"]=band(w,{k:v["four"] for k,v in delta.items()})
    result["versus_control"]=band(w,{f+"_"+str(b):delta["p_"+str(b)]["four"]-delta[f+"_"+str(b)]["four"]
                                    for f in ("r","t") for b in cfg.BREAKS})
    result["timing"]=band(w,{str(i)+"-"+str(j):delta["p_"+str(i)]["four"]-delta["p_"+str(j)]["four"]
                            for i,j in combinations(cfg.BREAKS,2)})
    result["lag_band"]=band(w,{str(i)+"_"+m:delta["p_"+str(i)][m] for i in cfg.BREAKS for m in LAGS})
    result["average"]={}
    for key,omit in (("all",()),("without8",(8,))):
        values={f:average(delta,f,omit) for f in cfg.FAMILIES}
        av={f:intervals(w,x) for f,x in values.items()}
        for f in ("r","t"):
            av["p-"+f]=intervals(w,{m:values["p"][m]-values[f][m] for m in values["p"]})
        av["grouped_band"]=band(w,{f+"_"+m:v[m] for f,v in values.items() for m in ("first","next","tail")})
        av["lag_band"]=band(w,{f+"_"+m:v[m] for f,v in values.items() for m in LAGS})
        result["average"][key]=av
    return result


def analyze(data):
    groups={part:list(collect(data,part)) for part in cfg.GROUPS}
    assert all(len(items)==12 for items in groups.values())
    groups["pooled"]=groups["fresh"]+groups["prior"]
    return {part:summarize(items) for part,items in groups.items()}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,default=cfg.DATA)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    result=analyze(args.data)
    file=args.data/"summary.json"
    if args.check:
        assert json.loads(file.read_text())==result
        print("All timing estimates reproduced")
    else:
        base.core.save(file,result)
        for k,v in result["pooled"]["items"].items():
            print(k,*[[v[a][m] for m in LAGS] for a in ("continued","paused")],
                  result["pooled"]["primary"][k])
