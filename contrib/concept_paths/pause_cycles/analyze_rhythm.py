"""Recreate all primary and secondary paired estimates from observed public proposals."""
import argparse
import json
from collections import Counter
from pathlib import Path
import numpy as np
import design_rhythm as cfg
from read_rhythm import joined
from metrics_rhythm import KEYS, FORKS, question
from analyze_timing import weights, band, intervals, rounded

CHECKS = ("full", "late", "early", "middle", "late8", "to16", "to20", "to24", "to28", "last2",
          "any_late", "twice_late", "all_blocks", "none_after10", "last_two_blocks",
          "valid_late", "weak_late", "known_late", "copy_late", "broad_late", "outside_late",
          "brief_late", "exclusive_late", "lenient_late", "distance_late", "entropy_late",
          "final_late", "broad_full", "valid_full", "outside_full", "exclusive_full")
NONINT = ("distance","entropy","final","valid_distance")


def total(rows):
    return {k:(rounded(sum(r[k] for r in rows)) if k.startswith(NONINT) else
               int(sum(r[k] for r in rows))) for k in rows[0]}


def signs(x):
    return [int(sum(x>0)),int(sum(x==0)),int(sum(x<0))]


def compare(w, means):
    return band(w, {a+"-"+b:means[a]-means[b] for a,b in KEYS})


def aggregate(questions):
    """The unit in each bootstrap column is a question mean over all four assignments."""
    n = len(questions)
    w = weights(n)
    result = dict(questions=[q["id"] for q in questions], paths=4*n, totals={}, rounds={},
                  breadth={}, comparisons={}, details={}, by_question={}, forks={})
    means = {}
    for a in cfg.MAIN:
        t = [v for q in questions for v in q["main"][a]]
        all_rows = result["totals"][a] = total(t)
        assert all_rows["full"] == all_rows["early"]+all_rows["middle"]+all_rows["late"]
        assert all_rows["full"] == all_rows["to28"]+all_rows["last2"]
        by = {k:np.array([v[k] for v in t]).reshape(n,4).sum(1) for k in CHECKS}
        for k in by:
            denom = (10 if k.endswith("_late") else 30) if k.startswith(NONINT) else 1
            means.setdefault(k,{})[a] = by[k]/(4*denom)
        result["by_question"][a] = {k:by[k].tolist() for k in ("full","late","early","middle")}
        z = np.array([q["per_round"][a] for q in questions]).sum(axis=(0,1))
        result["rounds"][a] = dict(zip(("new","valid","copy","broad"),z.tolist(),strict=True))
        assert sum(z[0]) == all_rows["full"] and sum(z[0,20:]) == all_rows["late"]
        result["breadth"][a] = total([q["pools"][a] for q in questions])
    for name in ("late","full"):
        result["comparisons"][name] = compare(w,means[name])
    for a,b in KEYS:
        k = a+"-"+b
        dif = {name:v[a]-v[b] for name,v in means.items()}
        result["details"][k] = dict(intervals=intervals(w,dif),
             questions={m:signs(dif[m]) for m in ("full","late")},
             drop_one={m:[rounded(x) for x in ((dif[m].sum()-dif[m])/(n-1))]
                       for m in ("late","full")})
    changes = {}
    for key in FORKS:
        cases = [trial for q in questions for trial in q["forks"][key]]
        a,b = (total([row[tag] for row in cases]) for tag in ("paused","continued"))
        delta = {k:np.array([row["change"][k] for row in cases]).reshape(n,4).mean(1) for k in a}
        changes[key] = delta["new"]
        assert np.isclose(changes[key].sum()*4, a["new"]-b["new"])
        result["forks"][key] = dict(paused=a,continued=b,effects=intervals(w,delta),
                                   questions=signs(delta["new"]))
    result["breaks"] = band(w,changes)
    later = {a:(changes[a+"_2"]+changes[a+"_3"])/2 for a in cfg.CYCLING}
    result["later"] = band(w,later)
    result["attenuation"] = band(w,{a:later[a]-changes[a+"_1"] for a in later})
    result["later_differences"] = band(w,{a+"-"+b:later[a]-later[b] for a,b in KEYS if b!="plain"})
    y = {a:(changes[a+"_3"]-changes[a+"_2"]) for a in later}
    result["third_minus_second"] = band(w,y)
    for k in ("late","full"):
        for pair,vals in result["comparisons"][k].items():
            assert result["details"][pair]["intervals"][k] == vals[:3]
    return result


def analyze(data):
    samples = {part:[] for part in cfg.GROUPS}
    count = Counter()
    for part in cfg.GROUPS:
        for b,groups,c in joined(data,part):
            count.update(c)
            samples[part].append(question(b,groups))
        assert len(samples[part])==12
    samples["pooled"] = samples["fresh"]+samples["prior"]
    result = {k:aggregate(q) for k,q in samples.items()}
    result["reading"] = dict(count)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,default=cfg.DATA)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    estimates = analyze(args.data)
    file = args.data/"summary.json"
    if args.check:
        assert json.loads(file.read_text()) == estimates
        print("Paired estimates reproduced")
    else:
        cfg.base.core.save(file,estimates)
        print("Wrote",file)
