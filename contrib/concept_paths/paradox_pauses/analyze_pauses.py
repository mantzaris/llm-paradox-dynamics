"""Offline statistics for alternating and paused generation. No generation or LLM judge here."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
import design_pauses as cfg
from design_pauses import base
from read_pauses import joined
from analyze_direction import mean,trajectory,ci,trace,overlap

CONTRASTS=[("alt",a) for a in cfg.ARMS[1:9]]+[("risk","riskall"),("heat","heatall"),
             ("continuous","plain"),("reverse","continuous"),("blocks","continuous")]
FOLLOW=[("resume","continuous"),("stop","continuous"),("resume","stop")]
METRICS=("late","new","early","mid","valid","late_valid","late_paths","all_windows","strong","late_good",
         "broad","late_broad","late_short_new","late_outside","late_lenient","post","post_valid","post_broad",
         "after9","repeat_gain","post_good","H","answer_H","verbatim","distance","stay","revisit","post_two")


def score(p,groups):
    rows=p["steps"]
    assert len(rows)==12
    z,v=trajectory(p,groups)
    z["distance"]=[1-r["score"] for r in rows]
    z["sensible_distance"]=[x*y for x,y in zip(z["distance"],z["valid"])]
    for name in ("distance","sensible_distance"):
        v[name]=mean(z[name])
    for k in ("valid","broad","new","outside","short_new","lenient","no_copy_new","verbatim","on"):
        for name,lo,hi in (("early",0,4),("mid",4,8),("late",8,12),("post",9,12)):
            v[name+("_"+k if k!="new" else "")]=sum(z[k][lo:hi])
        v["ninth_"+k]=z[k][8]
    for k in ("new","valid","broad","on"):
        v["odd_"+k]=sum(z[k][::2])
        v["even_"+k]=sum(z[k][1::2])
    v.update(strong=int(v["all_windows"] and v["late_valid"]>=3),
             late_good=int(v["late"]>0 and v["late_valid"]>=3),
             all_broad=int(min(v["early_broad"],v["mid_broad"],v["late_broad"])>0),
             after9=int(v["post"]>0),repeat_gain=int(v["ninth_new"] and v["post"]>0),
             post_good=int(v["post"] and v["post_valid"]>=2),post_two=int(v["post"]>=2),
             late_two=int(v["late"]>=2))
    assert v["valid"]==v["new"]+v["known"]
    assert v["late"]==v["post"]+v["ninth_new"] and v["new"]==v["early"]+v["mid"]+v["late"]
    assert v["strong"]<=v["all_windows"]<=v["sustained"]<=v["late_paths"]<=v["late"]
    assert v["late_broad"]<=v["late"]<=v["late_valid"]<=4
    return z,v


def paired(p,i,groups,alt):
    """The logged step is the pause. Do not incorporate either outcome into the other's history."""
    before=p["steps"][:i]
    x=p["steps"][i]
    assert x["prefix"]==alt["prefix"] and x["seed"]==alt["seed"]
    def one(u):
        seq=before+[u]
        z=trace(p["start"],seq)
        return dict(new=z["new"][-1],valid=z["valid"][-1],known=z["known"][-1],
                    broad=trace(groups[p["start"]],seq,"broad")["new"][-1],
                    outside=trace(p["start"],seq,initial=("a","b"))["new"][-1],
                    short=z["new"][-1]*int(len(u["text"].split())<=12),
                    distance=1-u["score"],H=mean(u["H"]))
    left,right=one(x),one(alt)
    return dict(pause=left,pulse=right,win=int(left["new"] and not right["new"]),
                loss=int(right["new"] and not left["new"]),both=int(left["new"] and right["new"]),
                sensible=int(x["valid"] and alt["valid"]),different=int(x["valid"] and alt["valid"] and x["code"]!=alt["code"]))


def pair_summary(rows):
    assert len(rows) in (48,96)
    out={m:sum(r[m] for r in rows) for m in ("win","loss","both","sensible","different")}
    out.update(n=len(rows),pause={},pulse={},diff={})
    for m in rows[0]["pause"]:
        u,v=[np.asarray([r[k][m] for r in rows]) for k in ("pause","pulse")]
        for k,x in (("pause",u),("pulse",v)):
            out[k][m]=float(x.mean()) if m in ("H","distance") else int(x.sum())
        out["diff"][m]=ci((u-v).reshape(12,-1).mean(1))
    assert out["pause"]["new"]-out["pulse"]["new"]==out["win"]-out["loss"]
    return out


def summarize(data,part):
    fresh=part=="fresh"
    arms=cfg.ARMS if fresh else cfg.LATE
    samples={a:[] for a in arms}
    visits={n:[] for n in (("r9","r10","r12","combined") if fresh else ("r9",))}
    tasks=[]
    counts=Counter()
    for b,groups,u in joined(data,part):
        tasks.append(b["task"]["id"])
        counts.update(u)
        paths={(p["start"],p["draw"],p["arm"]):p for p in b["paths"]}
        for s in cfg.STARTS:
            for d in (cfg.DRAWS if fresh else cfg.parent.DRAWS):
                for a in arms:
                    p=paths[s,d,a]
                    z,v=score(p,groups)
                    samples[a].append((z,v))
                    if a=="alt":
                        for i in (9,11):
                            outcome=paired(p,i,groups,p["steps"][i]["fork"]["next"])
                            visits["r"+str(i+1)].append(outcome)
                            visits["combined"].append(outcome)
                con,res,off=[paths[s,d,a] for a in cfg.LATE]
                assert con["steps"][:8]==res["steps"][:8]==off["steps"][:8]
                assert res["steps"][:9]==off["steps"][:9]
                visits["r9"].append(paired(res,8,groups,con["steps"][8]))
    assert len(tasks)==12
    totals,curves,per={},{},{}
    continuous={"H","answer_H","topic_bits","distance","sensible_distance"}
    for a,paths in samples.items():
        assert len(paths)==48
        totals[a],curves[a],per[a]={},{},{}
        for m in paths[0][0]:
            vals=np.asarray([z[m] for z,v in paths])
            curves[a][m]=(vals.mean(0).round(7) if m in continuous else vals.sum(0)).tolist()
        for m in paths[0][1]:
            vals=np.asarray([v[m] for z,v in paths]).reshape(12,4)
            totals[a][m]=float(vals.mean()) if m in continuous else int(vals.sum())
            per[a][m]=vals.mean(1).tolist()
        q=totals[a]
        q["distance_when_sensible"]=q["sensible_distance"]*576/q["valid"]
    def diff(a,b,m):
        return np.subtract(per[a][m],per[b][m])
    pairs=CONTRASTS+FOLLOW if fresh else FOLLOW
    effects={a+"-"+b:{m:ci(diff(a,b,m)) for m in METRICS} for a,b in pairs}
    if fresh:
        for key,u,v in [("vs_risk","risk","riskall"),("vs_heat","heat","heatall")]:
            effects[key]={m:ci(diff("alt","continuous",m)-diff(u,v,m)) for m in METRICS}
        effects["phase_mean"]={m:ci((diff("alt","continuous",m)+diff("reverse","continuous",m))/2)
                               for m in METRICS}
    result={k:pair_summary(v) for k,v in visits.items()}
    assert result["r9"]["pause"]["new"]==totals["stop"]["ninth_new"]
    return dict(tasks=tasks,counts=dict(counts),totals=totals,curves=curves,per_question=per,
                effects=effects,matched=result)


def analyze(data):
    return {part:summarize(data,part) for part,_ in cfg.groups()}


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
                print(group,a,*[v[m] for m in ("new","early","mid","late","valid","late_valid","strong","post")])
