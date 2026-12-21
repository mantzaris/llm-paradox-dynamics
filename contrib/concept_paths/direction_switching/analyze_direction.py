"""Paired twelve-round paths, detector audit and on-policy interventions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np
import design_direction as cfg
from design_direction import ARMS, ROUNDS
import read_direction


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


def triples(text):
    words=re.findall(r"\w+",text.casefold())
    return set(zip(words,words[1:],words[2:]))


PHRASES=set().union(*(triples(cue) for cue in cfg.BENEFITS.values()))


def overlap(text):
    # Use the same list even for controls that see no phrase.
    return int(bool(triples(text)&PHRASES))


def trajectory(path,coarse,budget=12):
    rows=path["steps"]
    s=path["start"]
    z=trace(s,rows)
    z["broad"]=trace(coarse[s],rows,"broad")["new"]
    z["outside"]=trace(s,rows,initial=("a","b"))["new"]
    z["lenient"]=trace(s,[dict(r,valid=r["code"]!="x") for r in rows])["new"]
    z["overlap"]=[overlap(r["text"]) for r in rows]
    z["no_copy_new"]=[x*(1-y) for x,y in zip(z["new"],z["overlap"])]
    z["short"]=[int(len(r["text"].split())<=budget) for r in rows]
    z["short_new"]=[x*y for x,y in zip(z["short"],z["new"])]
    z["on"]=[int(r["action"]!="base") for r in rows]
    # A supplementary check on deep repetition uses reader codes only after generation.
    run,previous=0,None
    z["streak"]=[]
    for r in rows:
        z["streak"].append(int(run>=3))
        if not r["valid"]:
            run,previous=0,None
        else:
            run=run+1 if r["code"]==previous else 1
            previous=r["code"]
    z["streak_on"]=[x*y for x,y in zip(z["streak"],z["on"])]
    z["streak_new"]=[x*y for x,y in zip(z["streak_on"],z["new"])]
    z["changed_direction"]=[]
    prev=None
    for row in rows:
        now=row["action"]
        z["changed_direction"].append(int(prev is not None and now!="base" and now!=prev))
        if now!="base":
            prev=now
    z["after_change"]=[x*y for x,y in zip(z["new"],z["changed_direction"])]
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
                   late_paths=int(late>0),sustained=int(late>0 and early+mid>0),
                   early_and_late=int(early>0 and late>0),late_only=int(late>0 and early+mid==0),
                   last_two=sum(z["new"][-2:]),
                   late_no_copy=windows("no_copy_new")[-1],
                   late_lenient=windows("lenient")[-1],late_short_new=windows("short_new")[-1],late_broad=windows("broad")[-1],late_outside=windows("outside")[-1],
                   late_on=windows("on")[-1],late_valid=windows("valid")[-1],
                   late_changes=windows("changed_direction")[-1],
                   late_after_change=windows("after_change")[-1],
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



OPTIONS=("hold","risk","label","heat","topic","off")


def outcomes(path,i):
    """All branches are judged against the real prefix, never each other."""
    past=path["steps"][:i]
    r=path["steps"][i]
    return {a:{m:z[-1] for m,z in trace(path["start"],past+[v]).items()}
            for a,v in dict(switch=r,**r["fork"]).items()}


def matched(path,k):
    events=[]
    rows=path["steps"]
    for i,r in enumerate(rows):
        if "fork" not in r:
            continue
        z=outcomes(path,i)
        x=z["switch"]
        old=cfg.prior_lenses(rows[:i])
        assert list(r["fork"])==list(OPTIONS)
        for a,u in r["fork"].items():
            y=z[a]
            last=rows[i-3:i] if i>=3 else []
            streak=len(last)==3 and all(t["valid"] and t["code"]==last[0]["code"] for t in last)
            events.append(dict(k=k,j=i+1,first=len(old)==1,late=i>=8,streak_late=i>=8 and streak,arm=a,
                          on=x["new"],off=y["new"],valid=x["valid"],alt_valid=y["valid"],
                          delta=x["new"]-y["new"],delta_valid=x["valid"]-y["valid"],
                          same_text=int(r["text"]==u["text"]),both_valid=int(x["valid"] and y["valid"]),
                          same_usable=int(x["valid"] and y["valid"] and r["code"]==u["code"]),
                          H=mean(r["H"]),off_H=mean(u["H"]),delta_H=mean(r["H"])-mean(u["H"])))
    return events


def summarize_pairs(rows,keys):
    counts=Counter((r["on"],r["off"]) for r in rows)
    return dict(n=len(rows),both=counts[1,1],on_only=counts[1,0],
                off_only=counts[0,1],neither=counts[0,0],
                **{m:sum(r[m] for r in rows) for m in ("on","off","valid","alt_valid","same_text","same_usable","both_valid")},
                **{m:pair_rate(rows,keys,m) for m in ("delta","delta_valid","H","off_H","delta_H")})


def audit(rows):
    # Classify the preceding answer for each eligible decision. Exclude the final answer.
    def n(a,m):
        return sum(r["alarm"]==a and r[m] for r in rows)
    return dict(n=len(rows),tp=n(1,"known"),fp=n(1,"new"),tn=n(0,"new"),fn=n(0,"known"),
                fired_invalid=n(1,"invalid"),no_fire_invalid=n(0,"invalid"))


def analyze(data):
    paths={a:[] for a in ARMS}
    pairs,decisions=[],[]
    keys=[t["id"] for t in cfg.tasks()]
    unique={a:set() for a in ARMS}
    rows_read=0
    ntext=0
    observed={a:set() for a in ARMS}
    changes={k:Counter() for k in cfg.DIRECTIONS}
    for b,coarse in read_direction.joined(data):
        k=b["task"]["id"]
        rows_read+=len(read_direction.packet(b))
        ntext+=len(read_direction.texts_in(b))
        look={(p["start"],p["draw"],p["arm"]):p["steps"] for p in b["paths"]}
        for p in b["paths"]:
            a,s,d=p["arm"],p["start"],p["draw"]
            z,v=trajectory(p,coarse)
            paths[a].append(dict(k=k,s=s,d=d,z=z,v=v))
            observed[a].update((k,r["code"]) for r in p["steps"] if r["valid"])
            unique[a].update((k,r["code"]) for i,r in enumerate(p["steps"]) if z["new"][i])
            if a=="switch":
                pairs.extend(matched(p,k))
                for i,r in enumerate(p["steps"]):
                    if z["changed_direction"][i]:
                        lens=r["action"].split(".")[1]
                        changes[lens].update(changes=1,new=z["new"][i],valid=z["valid"][i],
                                             stay=z["stay"][i],late=int(i>=8),late_new=int(i>=8)*z["new"][i])
                        if sum(z["changed_direction"][:i])==0:
                            # All four paradox policies start with the identical direction.
                            for a0 in ("fixed","shuffle","four"):
                                assert look[s,d,a0][:i]==p["steps"][:i]
                            assert look[s,d,"fixed"][i]==r["fork"]["hold"]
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
        for kind in ("prior","fresh"):
            ii=[i for i,t in enumerate(cfg.tasks()) if t["source"]==kind]
            types.setdefault(kind,{})[a]={m:int(x[ii].sum()) for m,x in by.items() if m in totals[a]}
    contrasts=[("switch",a) for a in ARMS if a!="switch"]+[
        ("risk","fixedrisk"),("risk","heat"),("shuffle","fixed"),("four","fixed"),("generic","heat")]
    diff={}
    for a,b in contrasts:
        diff[a+"-"+b]={m:ci(np.subtract(per[a][m],per[b][m])) for m in per[a]}
    forks={}
    for g in ("first","late","streak_late"):
        forks[g]={a:summarize_pairs([u for u in pairs if u["arm"]==a and u[g]],keys) for a in OPTIONS}
    visits={g:dict(sorted(Counter(str(u["j"]) for u in pairs if u["arm"]=="hold" and u[g]).items()))
            for g in ("first","late")}
    reach={a:dict(distinct=len(unique[a]),absent_from_others=[list(p) for p in sorted(
        unique[a]-set().union(*(observed[b] for b in ARMS if a!=b)))]) for a in ARMS}
    detector=dict(all=audit(decisions),first=audit([r for r in decisions if r["j"]==1]),
                  later=audit([r for r in decisions if r["j"]>1]))
    return dict(questions=keys,unique_texts=ntext,new_texts=rows_read,extra=len(pairs),
                totals=totals,arms=summary,curves=curves,by_source=types,per_question=per,diff=diff,
                forks=forks,visits=visits,detector=detector,reach=reach,by_direction=changes)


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
