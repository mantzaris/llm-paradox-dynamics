"""Paired twelve-round paths, detector audit and on-policy interventions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np
import design_adaptive as cfg
from design_adaptive import ARMS, ROUNDS
import read_adaptive


def mean(x):
    return float(np.mean(x))


def hbits(values):
    if not values:
        return 0.
    p=np.array(list(Counter(values).values()))/len(values)
    return -float(p @ np.log2(p))


def trace(start,answers,field="code",initial=()):
    """A weak mention vetoes discovery. Invalid turns break adjacent switches and cycles."""
    seen={start,*initial}
    seq=[start]
    result=[]
    for r in answers:
        v=r[field]
        ok=bool(r["valid"])
        old=v in seen
        prev=seq[-1]
        change=ok and prev is not None and prev!=v
        revisit=change and old
        back=change and len(seq)>=2 and v==seq[-2]
        alternating=back and len(seq)>=3 and prev==seq[-3]
        result.append(dict(new=int(ok and not old),valid=int(ok),stay=int(ok and prev==v),
                           switch=int(change),revisit=int(revisit),back=int(back),
                           alternating=int(alternating),known=int(ok and old),
                           other_start=int(ok and v in ("a","b") and v!=start)))
        if v!="x":
            seen.add(v)
        seq.append(v if ok else None)
    return {k:[r[k] for r in result] for k in result[0]}


def trajectory(path,coarse,budget):
    rows=path["steps"]
    s=path["start"]
    z=trace(s,rows)
    z["broad"]=trace(coarse[s],rows,"broad")["new"]
    z["outside"]=trace(s,rows,initial=("a","b"))["new"]
    z["lenient"]=trace(s,[dict(r,valid=r["code"]!="x") for r in rows])["new"]
    z["short"]=[int(len(r["text"].split())<=budget) for r in rows]
    z["short_new"]=[x*y for x,y in zip(z["short"],z["new"])]
    z["on"]=[int(r["action"]!="base") for r in rows]
    z["alarm"]=[int(cfg.signal(rows[:i])) for i in range(ROUNDS)]
    z["H"]=[mean(r["H"]) for r in rows]
    z["answer_H"]=[mean(r["answer_H"]) for r in rows]
    z["cap"]=[int(r["stop"]=="budget") for r in rows]
    z["verbatim"]=[]
    seen=set()
    for r in rows:
        text=re.sub(r"\W+"," ",r["text"].lower()).strip()
        z["verbatim"].append(int(bool(text) and text in seen))
        seen.add(text)
    summary={k:sum(v) for k,v in z.items()}
    for m in ("H","answer_H"):
        summary[m]=mean(z[m])
    def windows(m):
        return [sum(z[m][i:i+4]) for i in (0,4,8)]
    early,mid,late=windows("new")
    summary.update(first=z["new"][0],early=early,mid=mid,late=late,
                   late_paths=int(late>0),last_two=sum(z["new"][-2:]),
                   late_lenient=windows("lenient")[-1],late_short_new=windows("short_new")[-1],late_broad=windows("broad")[-1],late_outside=windows("outside")[-1],
                   late_on=windows("on")[-1],late_valid=windows("valid")[-1],
                   late_stay=windows("stay")[-1],late_revisit=windows("revisit")[-1],
                   two_or_more=int(sum(z["new"])>=2),three_or_more=int(sum(z["new"])>=3),
                   any_aba=int(any(z["back"])),any_abab=int(any(z["alternating"])),
                   all_windows=int(min(early,mid,late)>0),none=int(not any(z["new"])),
                   topic_bits=hbits([r["code"] for r in rows if r["valid"]]))
    return z,summary


def bounds(estimate,v):
    return [round(float(n),6) for n in (estimate,*np.quantile(v,[.025,.975]))]


def samples(n):
    return np.random.default_rng(192612).integers(n,size=(10000,n))


def ci(v):
    x=np.asarray(v,float)
    return bounds(x.mean(),x[samples(len(x))].mean(1))


def pair_rate(rows,keys,field):
    # Resample whole questions. Retain denominators for unequal numbers of pulses.
    by=np.array([[sum(r[field] for r in rows if r["k"]==k),sum(r["k"]==k for r in rows)]
                 for k in keys],float)
    if not len(rows):
        return None
    y,n=by[samples(len(keys))].sum(1).T
    return bounds(by[:,0].sum()/len(rows),y[n>0]/n[n>0])


def forks(path,k,z):
    rows=path["steps"]
    rank=0
    events=[]
    for i,r in enumerate(rows):
        if "off" not in r:
            continue
        rank+=1
        alt=r["off"]
        off=trace(path["start"],rows[:i]+[alt])
        events.append(dict(k=k,rank=rank,j=i+1,prior_known=z["known"][i-1],
                       prior_new=z["new"][i-1],on=z["new"][i],off=off["new"][-1],
                       valid=z["valid"][i],alt_valid=off["valid"][-1],
                       delta=z["new"][i]-off["new"][-1],
                       delta_valid=z["valid"][i]-off["valid"][-1],
                       H=z["H"][i],off_H=mean(alt["H"]),delta_H=z["H"][i]-mean(alt["H"])))
    return events


def summarize_pairs(rows,keys):
    counts=Counter((r["on"],r["off"]) for r in rows)
    return dict(n=len(rows),both=counts[1,1],on_only=counts[1,0],
                off_only=counts[0,1],neither=counts[0,0],
                **{m:sum(r[m] for r in rows) for m in ("on","off","valid","alt_valid")},
                **{m:pair_rate(rows,keys,m) for m in ("delta","delta_valid","H","off_H","delta_H")})


def audit(rows):
    # Classify the preceding answer for each eligible decision. Exclude the final answer.
    def n(a,m):
        return sum(r["alarm"]==a and r[m] for r in rows)
    return dict(n=len(rows),tp=n(1,"known"),fp=n(1,"new"),tn=n(0,"new"),fn=n(0,"known"),
                fired_invalid=n(1,"invalid"),no_fire_invalid=n(0,"invalid"))


def analyze(data):
    paths={a:[] for a in ARMS}
    pairs,decisions,overlap=[],[],[]
    initial={a:[] for a in ("ap","ar","arb","ah","base")}
    ntext=0
    keys=[t["id"] for t in cfg.tasks()]
    for b,coarse in read_adaptive.joined(data):
        k=b["task"]["id"]
        ntext+=len(read_adaptive.packet(b))
        look={(p["start"],p["draw"],p["arm"]):p["steps"] for p in b["paths"]}
        for p in b["paths"]:
            a,s,d=p["arm"],p["start"],p["draw"]
            z,v=trajectory(p,coarse,9 if b['task']['kind']=='theme' else 12)
            paths[a].append(dict(k=k,s=s,d=d,z=z,v=v))
            if a=="ap":
                events=forks(p,k,z)
                pairs.extend(events)
                if events:
                    i=events[0]["j"]-1
                    for name in initial:
                        r=look[s,d,name]
                        assert r[:i]==p["steps"][:i] and r[i]["prefix"]==p["steps"][i]["prefix"]
                        assert r[i]["seed"]==p["steps"][i]["seed"]
                        m=trace(s,r)
                        initial[name].append(dict(k=k,on=z["new"][i],off=m["new"][i],
                            valid=z["valid"][i],alt_valid=m["valid"][i],
                            delta=z["new"][i]-m["new"][i],delta_valid=z["valid"][i]-m["valid"][i],
                            H=z["H"][i],off_H=mean(r[i]["H"]),delta_H=z["H"][i]-mean(r[i]["H"])))
                other=look[s,d,"yoke"]
                mask=[int(r["action"]=="p") for r in other]
                overlap.append(dict(same=int(mask==z["on"]),both=sum(x*y for x,y in zip(mask,z["on"])),
                                    differ=sum(x!=y for x,y in zip(mask,z["on"]))))
                for j in range(1,ROUNDS):
                    decisions.append(dict(j=j,alarm=z["alarm"][j],known=z["known"][j-1],
                                          new=z["new"][j-1],invalid=1-z["valid"][j-1]))
    summary,per,totals,curves,types={},{},{},{},{}
    for a,arr in paths.items():
        assert [(r["k"],r["s"],r["d"]) for r in arr]==[
            (k,s,d) for k in keys for s in cfg.STARTS for d in range(cfg.DRAWS)]
        by={m:np.array([r["v"][m] for r in arr]).reshape(len(keys),4) for m in arr[0]["v"]}
        per[a]={m:vs.mean(1).tolist() for m,vs in by.items()}
        totals[a]={m:int(x.sum()) for m,x in by.items() if m not in ("H","answer_H","topic_bits")}
        summary[a]={m:ci(v) for m,v in per[a].items()}
        curves[a]={m:np.sum([r["z"][m] for r in arr],axis=0).tolist() for m in arr[0]["z"]}
        for m in ("H","answer_H"):
            curves[a][m]=[round(v/len(arr),6) for v in curves[a][m]]
        for kind in ("cause","theme"):
            ii=[i for i,t in enumerate(cfg.tasks()) if t["kind"]==kind]
            types.setdefault(kind,{})[a]={m:int(x[ii].sum()) for m,x in by.items() if m in totals[a]}
    assert totals["ap"]["on"]==totals["yoke"]["on"]==len(pairs)
    assert curves["ap"]["on"]==curves["yoke"]["on"]
    contrasts=[("ap",a) for a in ARMS if a!="ap"]+[("p","r"),("p","hot"),("ar","r"),
               ("cool","p"),("ar","ah"),("ah","hot")]
    diff={}
    for a,b in contrasts:
        diff[a+"-"+b]={m:ci(np.subtract(per[a][m],per[b][m])) for m in per[a]}
    groups=dict(all=pairs,first=[r for r in pairs if r["rank"]==1],
                subsequent=[r for r in pairs if r["rank"]>1],
                early=[r for r in pairs if r["j"]<=4],
                mid=[r for r in pairs if 5<=r["j"]<=8],late=[r for r in pairs if r["j"]>8],
                confirmed=[r for r in pairs if r["prior_known"]],
                unconfirmed=[r for r in pairs if not r["prior_known"]])
    forks_by_group={k:summarize_pairs(rows,keys) for k,rows in groups.items()}
    detector=dict(all=audit(decisions),first=audit([r for r in decisions if r["j"]==1]),
                  later=audit([r for r in decisions if r["j"]>1]))
    replay={m:sum(r[m] for r in overlap) for m in overlap[0]}
    first={a:summarize_pairs(rows,keys) for a,rows in initial.items()}
    assert first["base"]==forks_by_group["first"]
    return dict(first_pulse=first,questions=keys,distinct_texts=ntext,totals=totals,arms=summary,curves=curves,
                by_kind=types,per_question=per,diff=diff,forks=forks_by_group,detector=detector,replay=replay)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path,nargs="?",default=cfg.HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    result=analyze(args.data)
    dest=args.data/"summary.json"
    if args.check:
        assert result==json.loads(dest.read_text())
        print("Analysis reproduces exactly")
    else:
        cfg.core.save(dest,result)
    for a,row in result["totals"].items():
        print(a,*[row[m] for m in ("new","early","mid","late","late_paths","on","valid","broad","outside")])
