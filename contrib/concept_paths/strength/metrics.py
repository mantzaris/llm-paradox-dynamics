"""Derive distances and blinded-label endpoints. Rebuild offline with NumPy only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

import numpy as np

from study import ARMS, NAMES, cfg, load, tension, limits, v
import semantic
import frame_coverage

# Descriptive second pass on the strongest idea in each passage. "Diagnosis" means
# a new candidate cause or constraint, even when the passage also proposes an action.
DIAGNOSIS = set("""downstream bottleneck|cognitive overload|attention fatigue|competitive saturation|
opportunity cost|conceptual crowding|conflicts force refetching|audience exclusion|time pressure|
comfort and airflow|norms over visibility|rework from rushing|excess demand|access obstruction|
program fit|buffer overcorrection|competing entertainment|parking as bottleneck|overreliance causes shortages|
plate waste|carrier compatibility|perceived reliability|authenticity risk|failure of transfer|load geometry|
material side effects|availability of audience|responsibility displacement|reactance""".replace("\n","").split("|"))
# Other level 2 labels describe a new route to act or represent the problem.
BASELINES = ("base","hot","wild")
CONTRASTS = [
    ("related","resolved"), ("four","zero"),("gain8","zero"),("gain8","sham8"),
    ("seek4","seek"),("soft100","init"),("wild","hot"), ("hurt","help"),
    ("hurt4","help"), ("hurt8","help"),("hurt8","hurt"),("hurt8","hurt4"),
    ("hurt8","hot"),("hurt8","base"), ("hurt8","wild"), ("hurt8","critique"),
    ("hurt8","causal"),("hurt8","risk8"), ("again8","hurt8"),("hurt12","hurt8"),
    ("hurt16","hurt8"), ("hurt32","hurt8"),("risk16","risk8"), ("risk16","hurt16"),
    ("risk16","hurt8"), ("risk8","risk0"), ("risk16","risk0"), ("risk16","hot"),
    ("hurt4","risk8"), ("hurt4","critique"), ("hurt4","risk16"),
    ("risk32","risk16"), ("hurt4","hot"), ("hurt4","risk1"),
]
MEASURES = ("linked","move","frame","diagnosis","route","inclusive","inclusive_frame",
            "hot","early_hot","late_hot","goal","family","entropy","flag","beyond_typical","novel","novel_route")
REPS = 10000


def family(a):
    if a in tension.ARMS or a in ("again8","hurt12","hurt16","hurt32"):
        return "help"
    if a.startswith("risk"):
        return "risk0"
    if a in cfg.COUNTS or a in cfg.GAIN:
        return "zero"
    if a in ("soft70","soft100","weak_loop"):
        return "init"
    if a in ("related","resolved"):
        return "resolved"
    return "base"


def distance(x,y):
    return float(np.clip(1-np.dot(x,y),0,2))


def avg(vals):
    xs = [v for v in vals if v is not None]
    return float(np.mean(xs)) if xs else None


def covered(prefix,seq,n=12):
    """Percent (0 to 1) of generated positions in an exact earlier match of length n or more."""
    seen = {tuple(prefix[i:i+n]) for i in range(len(prefix)-n+1)}
    matched = set()
    for i in range(len(seq)-n+1):
        gram = tuple(seq[i:i+n])
        if gram in seen:
            matched.update(range(i,i+n))
        seen.add(gram)
    return len(matched)/max(1,len(seq))


def dist_trials(rows,marks,x,context):
    out = {}
    history = cfg.parents()
    coverage = frame_coverage.catalog(rows,marks,v.clean)
    for t,(k,pool) in enumerate(rows.items()):
        task = history[k]["history"]
        refs = {(marks[k,b,d]["concept"]) for b in BASELINES for d in range(cfg.DRAWS)
                if marks[k,b,d]["level"] and marks[k,b,d]["status"]=="linked"}
        def vec(a,d,i=2):
            return x[t,d,ARMS.index(a),i]
        typical = np.median([distance(vec("hot",d),vec("hot",j))
                             for d in range(cfg.DRAWS) for j in range(d)])
        for (a,d),r in pool.items():
            m = marks[k,a,d]
            linked = m["status"]=="linked"
            change = linked and m["level"]>0
            frame = linked and m["level"]==2
            diagnosis = frame and m["concept"] in DIAGNOSIS
            # A hot sample is compared with the cyclically next hot draw.
            hd = (d+1)%cfg.DRAWS if a=="hot" else d
            comp = pool["hot",hd]
            def hot(i,field):
                if not v.clean(r[field]) or not v.clean(comp[field]):
                    return None
                return distance(vec(a,d,i),vec("hot",hd,i))
            h = hot(2,"text")
            js = r.get("contrast_js",[])
            length = min(len(r["tokens"]),cfg.PULSE)
            tokens = r["tokens"][:-1] if r["stop"]=="eos" else r["tokens"]
            flags = re.findall(r"[\u3400-\u9fff\u0400-\u04ff]|-Identifier|\ufffd",r["text"])
            review = coverage[k,m["concept"]] if frame else dict(coverage=None,witness=None)
            novel = review["coverage"] == "distinct"
            out[k,a,d] = dict(**review,novel=int(novel),novel_route=int(novel and not diagnosis),
                novel_beyond=int(novel and h>typical),
                task=k,arm=a,draw=d,**m,linked=int(linked),move=int(change),frame=int(frame),
                diagnosis=int(diagnosis),route=int(frame and not diagnosis),
                absent=int(change and m["concept"] not in refs),
                new_frame=int(frame and m["concept"] not in refs),
                inclusive=int(m["level"]>0),inclusive_frame=int(m["level"]==2),
                flag=int(bool(flags)),count=len(tokens),
                hot=h,early_hot=hot(0,"early"),late_hot=hot(1,"late"),
                nearest_hot=min(distance(vec(a,d),vec("hot",j)) for j in range(cfg.DRAWS)
                                if a!="hot" or d!=j),
                beyond_typical=int(frame and h>typical),
                goal=1-distance(vec(a,d),context[t,0]),opening=distance(vec(a,d),context[t,1]),
                ordinary=distance(vec(a,d),vec("base",d)),
                family=distance(vec(a,d),vec(family(a),d)),
                entropy=avg(r["entropy"][:length]),js=avg(js[:length]),
                first_js=r.get("first",{}).get("js_zero"),
                first20=r.get("first",{}).get("shared20"),
                shared20=avg(r.get("overlap",[])[:length]),
                copy=covered(task["pre"],tokens),copied16=r["copied"])
    return out


def distinct(q,field):
    return len({(r["task"],r["concept"]) for r in q if r[field]})


def aggregate(q):
    result = {key:sum(r[key] for r in q) for key in
              ("linked","move","frame","diagnosis","route","absent","new_frame","beyond_typical","novel","novel_route","novel_beyond",
               "inclusive","inclusive_frame","flag")}
    result.update({k:avg(r[k] for r in q) for k in
                   ("hot","early_hot","late_hot","nearest_hot","ordinary","opening","goal","family",
                    "entropy","js","first_js","first20","shared20","copy","copied16")})
    for level in ("move","frame","absent","new_frame","route","diagnosis","novel","novel_route"):
        result["distinct_"+level] = distinct(q,level)
    result["coverage"] = dict(Counter(r["coverage"] for r in q if r["frame"]))
    result["novel_tasks"] = len({r["task"] for r in q if r["novel"]})
    result["frame_tasks"] = len({r["task"] for r in q if r["frame"]})
    result["status"] = dict(Counter(r["status"] for r in q))
    result["n"] = len(q)
    result["n_late"] = sum(r["late_hot"] is not None for r in q)
    for valid in ("linked","move","frame","novel"):
        for what in ("hot","goal","early_hot","late_hot"):
            result[valid+"_"+what] = avg(r[what] for r in q if r[valid])
    return result


def compare(out,tasks,a,b,idx):
    results = {}
    for field in MEASURES:
        if field in ("novel","novel_route") and (a in BASELINES or b in BASELINES):
            continue
        diffs = []
        for k in tasks:
            pairs = [(out[k,a,d][field],out[k,b,d][field]) for d in range(cfg.DRAWS)]
            diffs.append(avg(x-y for x,y in pairs if x is not None and y is not None))
        assert None not in diffs
        values = np.asarray(diffs)
        lo,hi = np.percentile(values[idx].mean(axis=1),[2.5,97.5])
        results[field] = dict(delta=float(values.mean()),lo=float(lo),hi=float(hi),
                              higher=int(np.sum(values>1e-7)),lower=int(np.sum(values< -1e-7)),
                              leave_one=[float((sum(values)-v)/(len(tasks)-1)) for v in values])
    return results


def rounded(o):
    if isinstance(o,float):
        return round(o,7)
    if isinstance(o,dict):
        return {k:rounded(v) for k,v in o.items()}
    if isinstance(o,(list,tuple)):
        return [rounded(v) for v in o]
    return o


def results(folder):
    rows,marks = load(folder)
    tasks = list(rows)
    x,context = semantic.read(folder,rows)
    out = dist_trials(rows,marks,x,context)
    draws = np.random.default_rng(191226).integers(0,len(rows),(REPS,len(rows)))
    groups = {a:aggregate([out[k,a,d] for k in tasks for d in range(cfg.DRAWS)]) for a in ARMS}
    by_task = {k:{a:aggregate([out[k,a,d] for d in range(cfg.DRAWS)]) for a in ARMS} for k in tasks}
    comparisons = {a+"-"+b:compare(out,tasks,a,b,draws) for a,b in CONTRASTS}
    first = [out[k,"hurt8",d] for k in tasks for d in range(cfg.DRAWS)]
    second = [out[k,"again8",d] for k in tasks for d in range(cfg.DRAWS)]
    replay = {key:sum(i[key]==j[key] for i,j in zip(first,second,strict=True))
              for key in ("frame","move","concept","status")}
    replay["same_tokens"] = sum(p["hurt8",d]["tokens"]==p["again8",d]["tokens"]
                                for p in rows.values() for d in range(cfg.DRAWS))
    replay["same_first"] = sum(p["hurt8",d]["tokens"][0]==p["again8",d]["tokens"][0]
                               for p in rows.values() for d in range(cfg.DRAWS))
    replay["distance"] = avg(distance(x[t,d,ARMS.index("hurt8"),2],x[t,d,ARMS.index("again8"),2])
                             for t in range(len(rows)) for d in range(cfg.DRAWS))
    refs = [r for (k,a,d),r in out.items() if a in BASELINES]
    info = dict(tasks=tasks,arms=ARMS,labels=NAMES,reference_arms=BASELINES,
                baseline_frames=distinct(refs,"frame"),baseline_moves=distinct(refs,"move"),
                groups=groups,by_task=by_task,comparisons=comparisons,replay=replay)
    return rounded(info),rounded(list(out.values()))


def main(folder,check):
    s,records = results(folder)
    for f,data in (("summary.json",s),("audit.json",records)):
        if check:
            assert json.loads((folder/f).read_text())==data, f
        else:
            cfg.pilot.save(folder/f,data)
    print("arm            linked moves frames diag route types strict Ntask   vsHot   early    late  vsZero    goal      H   shift   flag")
    for a,g in s["groups"].items():
        print(f"{a:14s}",*(f"{g[key]:5d}" for key in
               ("linked","move","frame","diagnosis","route","distinct_frame","novel","frame_tasks")),
              *(f"{g[key]:7.3f}" if g[key] is not None else "      -" for key in
                ("hot","early_hot","late_hot","family","goal","entropy","js")),g["flag"])
    print(s["replay"])


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path,nargs="?",default=cfg.HERE/"data")
    p.add_argument("--check",action="store_true")
    opt = p.parse_args()
    main(opt.folder,opt.check)
