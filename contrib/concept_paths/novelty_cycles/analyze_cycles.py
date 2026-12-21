"""Measure first visits, persistence, sensibility and paired effects."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
import design_cycles as cfg
from design_cycles import base
import read_cycles
from analyze_direction import trajectory, trace, ci, mean, summarize_pairs


def score(p,coarse):
    rows=p["steps"]
    z,v=trajectory(p,coarse)
    v.update(late_good=int(v["late"]>0 and v["late_valid"]>=3),
             late_two=int(v["late"]>=2),pass_one=int(v["on"]>=4),pass_two=int(v["on"]>=8),
             reused=int(v["on"]>=5),third=int(v["on"]>=9),late_repeat=sum(z["verbatim"][8:]),
             late_H=mean(z["H"][8:]),late_answer_H=mean(z["answer_H"][8:]),
             early_valid=sum(z["valid"][:4]),mid_valid=sum(z["valid"][4:8]),
             late_strong=int(v["all_windows"] and v["late_valid"]>=3))
    for m in ("broad","outside","short_new"):
        v["all_"+m]=int(all(any(z[m][j:j+4]) for j in (0,4,8)))
    n=0
    for i,active in enumerate(z["on"]):
        n+=active
        for u in ("off","first","second","third"):
            if i==0:
                for key in ("new","valid","n"):
                    v[u+"_"+key]=0
        phase="off" if not active else ("first","second","third")[(n-1)//4]
        v[phase+"_n"]+=1
        for key in ("new","valid"):
            v[phase+"_"+key]+=z[key][i]
    return z,v


def matched(t,p,i,choices):
    history=p["steps"][:i]
    x=p["steps"][i]
    def last(u):
        return {k:v[-1] for k,v in trace(p["start"],history+[u]).items()}
    ref=last(x)
    prior=[w for w in history[-3:]]
    streak=len(prior)==3 and all(w["valid"] and w["code"]==prior[0]["code"] for w in prior)
    for a,y in choices.items():
        assert x["prefix"]==y["prefix"] and x["seed"]==y["seed"]
        alt=last(y)
        yield dict(k=t["id"],s=p["start"],d=p["draw"],j=i+1,arm=a,
                   on=ref["new"],off=alt["new"],valid=ref["valid"],alt_valid=alt["valid"],
                   delta=ref["new"]-alt["new"],delta_valid=ref["valid"]-alt["valid"],
                   same_text=int(x["text"]==y["text"]),both_valid=int(x["valid"] and y["valid"]),
                   same_usable=int(x["valid"] and y["valid"] and x["code"]==y["code"]),
                   H=mean(x["H"]),off_H=mean(y["H"]),delta_H=mean(x["H"])-mean(y["H"]),streak=streak)


def coverage(data):
    """Descriptive cross-policy overlap. Alternatives never enter these sets."""
    result={}
    for schedule,group in [("adaptive",("cycle","plain","risk","heat")),
                           ("scheduled",("every","plain","riskevery","hotevery"))]:
        counts={a:Counter() for a in group}
        rare=[]
        for b,_,_ in read_cycles.joined(data):
            k=b["task"]["id"]
            paths={(p["start"],p["draw"],p["arm"]):p for p in b["paths"]}
            def reached(p):
                return {r["code"] for r in p["steps"]}-{"x"}
            for arm in group:
                others=set(group)-{arm}
                all_else=set().union(*(reached(p) for p in b["paths"] if p["arm"] in others))
                families=set()
                for s in cfg.STARTS:
                    for d in cfg.DRAWS:
                        p=paths[s,d,arm]
                        alternatives=set().union(*(reached(paths[s,d,a]) for a in others))
                        for j,(r,new) in enumerate(zip(p["steps"],trace(s,p["steps"])["new"]),1):
                            if not new:
                                continue
                            code=r["code"]
                            families.add(code)
                            for field in ("new", "late" if j>=9 else "prior"):
                                counts[arm][field]+=1
                                counts[arm][field+"_unshared"]+=int(code not in alternatives)
                                counts[arm][field+"_unique"]+=int(code not in all_else and code not in cfg.STARTS)
                            if code not in all_else and code not in cfg.STARTS:
                                rare.append([k,s,d,arm,j,code,r["text"]])
                counts[arm]["families"]+=len(families)
                counts[arm]["exclusive_families"]+=len(families-all_else-set(cfg.STARTS))
        result[schedule]=dict(counts={k:dict(v) for k,v in counts.items()},examples=rare)
    return result


def third_pass(data):
    """Follow-up audit of the five answers after eight scheduled paradoxes."""
    options=("paradox",*cfg.FORKS)
    records={a:[] for a in options}
    for b,coarse,_ in read_cycles.joined(data):
        for p in b["paths"]:
            if p["arm"]!="every":
                continue
            past=p["steps"][:8]
            r=p["steps"][8]
            assert r["action"]==past[0]["action"]==past[4]["action"]
            for a,u in dict(paradox=r,**r["fork"]).items():
                z,_=trajectory(dict(start=p["start"],steps=past+[u]),coarse)
                # A same-position match can also have been mentioned under another cue.
                same=[int(u["valid"] and any(past[j]["code"]==u["code"] for j in (i,i+4))) for i in range(4)]
                v={k:z[k][-1] for k in ("new","known","valid","broad","outside","short_new","lenient","stay")}
                records[a].append(dict(**v,same=same[0],other_mean=mean(same[1:])))
    scores,by_question={},{}
    for a,items in records.items():
        assert len(items)==48
        vals={k:np.array([r[k] for r in items]).reshape(12,4) for k in items[0]}
        assert np.array_equal(vals["new"]+vals["known"],vals["valid"])
        scores[a]={k:float(x.sum()) if k=="other_mean" else int(x.sum()) for k,x in vals.items()}
        by_question[a]={k:x.sum(1).tolist() for k,x in vals.items()}
    contrasts={}
    for a in options[1:]:
        contrasts[a]={k:ci((np.array(v)-np.array(by_question["paradox"][k]))/4)
                      for k,v in by_question[a].items()}
    return dict(scores=scores,by_question=by_question,alternatives_minus_paradox=contrasts)


def analyze(data):
    tasks=base.tasks()
    keys=[t["id"] for t in tasks]
    by={a:[] for a in cfg.ARMS}
    visits=dict(first=[],late=[],scheduled=[])
    counts=Counter()
    pulse_counts={a:Counter() for a in cfg.ARMS}
    for b,coarse,u in read_cycles.joined(data):
        counts.update(u)
        t=b["task"]
        paths={(p["start"],p["draw"],p["arm"]):p for p in b["paths"]}
        for s in cfg.STARTS:
            for d in cfg.DRAWS:
                for a in cfg.ARMS:
                    p=paths[s,d,a]
                    z,v=score(p,coarse)
                    by[a].append((z,v))
                    pulse_counts[a][v["on"]]+=1
                    if a=="cycle" and v["on"]:
                        i=z["on"].index(1)
                        opts={name:paths[s,d,name]["steps"][i] for name in ("plain","risk","heat")}
                        visits["first"].extend(matched(t,p,i,opts))
                    for i,r in enumerate(p["steps"]):
                        if "fork" in r:
                            visits["late" if a=="cycle" else "scheduled"].extend(matched(t,p,i,r["fork"]))
    totals,per,curves,arms={},{},{},{}
    real={"H","answer_H","topic_bits","late_H","late_answer_H"}
    for a,paths in by.items():
        assert len(paths)==48
        per[a],totals[a],arms[a],curves[a]={},{},{},{}
        for m in paths[0][1]:
            values=np.asarray([v[m] for z,v in paths]).reshape(len(tasks),4)
            per[a][m]=values.mean(1).tolist()
            arms[a][m]=ci(per[a][m])
            if m not in real:
                totals[a][m]=int(values.sum())
        for m in paths[0][0]:
            x=np.asarray([z[m] for z,v in paths])
            curves[a][m]=x.mean(0).round(6).tolist() if m in real else x.sum(0).tolist()
    pairs=[("cycle",a) for a in ("plain","risk","heat","fixed","every","cycleonly")]
    pairs+=[("every",a) for a in ("plain","riskevery","hotevery")]
    pairs+=[("risk","plain"),("heat","plain"),("plain","bare"),("cycleonly","bare"),
            ("riskevery","plain"),("hotevery","plain")]
    diff={a+"-"+b:{m:ci(np.subtract(per[a][m],per[b][m])) for m in per[a]} for a,b in pairs}
    diff["interaction"]={m:ci(np.subtract(per["cycle"][m],per["plain"][m])-
                              np.subtract(per["cycleonly"][m],per["bare"][m])) for m in per["cycle"]}
    fork,where={},{}
    for case,rows in visits.items():
        fork[case]={a:summarize_pairs([r for r in rows if r["arm"]==a],keys)
                    for a in cfg.FORKS if any(r["arm"]==a for r in rows)}
        selected=[r for r in rows if r["arm"]=="plain"]
        where[case]=dict(rounds=dict(Counter(str(r["j"]) for r in selected)),
                         prior_streak=sum(r["streak"] for r in selected),
                         questions=len(set(r["k"] for r in selected)))
    return dict(questions=keys,third_pass=third_pass(data),coverage=coverage(data),readings=dict(counts),totals=totals,arms=arms,curves=curves,per_question=per,
                hist={a:{str(k):v for k,v in sorted(c.items())} for a,c in pulse_counts.items()},
                diff=diff,forks=fork,visits=where,alternatives=len(visits["late"])+len(visits["scheduled"]))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    s=analyze(args.data)
    dest=args.data/"summary.json"
    if args.check:
        assert json.loads(dest.read_text())==s
        print("Reproduced all cycle statistics")
    else:
        base.core.save(dest,s)
        for a,v in s["totals"].items():
            print(a,*[v[m] for m in ("new","early","mid","late","valid","late_valid","all_windows","late_good","on")])
