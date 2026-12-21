"""Exploratory decompositions of exposure, repetition and overlap on the same saved paths."""
import argparse
from collections import Counter
from pathlib import Path
import json
import numpy as np
import design_rhythm as cfg
from read_rhythm import joined
from analyze_direction import trace
from analyze_timing import weights, intervals, band


def question(b):
    table = cfg.index(b)
    totals = {}
    for n in cfg.GAPS:
        arms = ["plain"]+[f+str(n) for f in cfg.FAMILIES]
        t = {a: Counter() for a in arms}
        breaks = [cfg.cut("p"+str(n), i) for i in (1,2,3)]
        pauses = {j for k in breaks for j in (k,k+1)}
        for s,d,key in table:
            if key!="plain":
                continue
            paths = {a: table[s,d,a] for a in arms}
            mentions = {a:{r["code"] for r in rows} for a,rows in paths.items()}
            for a,rows in paths.items():
                counts = t[a]
                hits = trace(s,rows)["new"]
                other = {"a","b"}.union(*(v for k,v in mentions.items() if k!=a))
                for j,(h,r) in enumerate(zip(hits,rows,strict=True)):
                    if j in pauses:
                        assert a=="plain" or r["action"]==cfg.base.BASE
                    elif a!="plain":
                        assert r["action"]!=cfg.base.BASE
                    for w in (["full","late"] if j>=20 else ["full"]):
                        slot = w+("_off" if j in pauses else "_on")
                        counts[slot] += h
                        counts[w+"_absent"] += int(h and r["code"] not in other)
                        counts[w+"_absent_pause"] += int(h and j in pauses and r["code"] not in other)
                        counts[w+"_sensible"+("_off" if j in pauses else "_on")] += int(r["valid"])
                for i,k in enumerate(breaks,1):
                    counts[f"pause{i}"] += sum(hits[k:k+2])
                    if k+4<=len(rows):
                        counts[f"resume{i}"] += sum(hits[k+2:k+4])
                    if a=="plain" or i==1:
                        continue
                    branch = cfg.history(table,s,d,a+"_"+str(i))
                    control = trace(s,branch)["new"][k:]
                    group = "dry" if not any(hits[k-4:k]) else "recent"
                    for tag in ("dry","recent"):
                        for kind in ("pairs","paused","continued","any","ctrl_any"):
                            counts[tag+"_"+kind] += 0
                    counts[group+"_pairs"] += 1
                    counts[group+"_paused"] += sum(hits[k:k+2])
                    counts[group+"_continued"] += sum(control)
                    counts[group+"_any"] += int(any(hits[k:k+2]))
                    counts[group+"_ctrl_any"] += int(any(control))
                    counts["later_paused"] += sum(hits[k:k+2])
                    counts["later_continued"] += sum(control)
                    prefix = {r["code"] for r in rows[:k]}
                    assert not any(h and r["code"] in prefix for h,r in zip(control,branch[k:],strict=True))
        totals[str(n)] = t
    return totals


def summarize(items, ref):
    w = weights(len(items))
    result = {}
    for n in ("6","8"):
        cases = [z[n] for z in items]
        arms = list(cases[0])
        totals = {a:{} for a in arms}
        for a in arms:
            for k in set().union(*(v[a].keys() for v in cases)):
                totals[a][k] = sum(v[a][k] for v in cases)
            for key in ("full","late"):
                u = totals[a]
                assert u[key+"_off"]+u[key+"_on"]==ref["totals"][a][key]
                assert u[key+"_absent"]<=ref["totals"][a][key]
                if a!="plain":
                    assert u[key+"_off"]==ref["totals"][a]["pause_"+key]
                    assert u["dry_pairs"]+u["recent_pairs"]==2*ref["paths"]
        def col(a,k):
            return np.array([v[a][k] for v in cases])/4
        differences = {}
        for a in arms[1:]:
            for key in ("full","late"):
                for suffix in ("_on","_off","_absent"):
                    k = key+suffix
                    differences[a+"_"+k] = col(a,k)-col("plain",k)
        other = {a+"-"+b:col(a,"late_absent")-col(b,"late_absent")
                 for a in arms[1:2] for b in arms[2:]}
        result[n] = dict(counts=totals, vs_instruction=intervals(w,differences),
                         exclusive_contrasts=band(w,other))
    return result


def analyze(data):
    ref = json.loads((data/"summary.json").read_text())
    samples = {part:[question(b) for b,_,_ in joined(data,part)] for part in cfg.GROUPS}
    samples["pooled"] = samples["fresh"]+samples["prior"]
    return {part:summarize(v,ref[part]) for part,v in samples.items()}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.DATA)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    result=analyze(args.data)
    file=args.data/"overlap.json"
    if args.check:
        assert result==json.loads(file.read_text())
        print("Calendar and overlap counts reproduced")
    else:
        cfg.base.core.save(file,result)
        print("Wrote",file)
