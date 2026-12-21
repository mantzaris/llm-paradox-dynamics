"""Exploratory equal-budget combinations of the blinded function and cause codes."""
from itertools import combinations
import argparse,json
from statistics import mean
from pathlib import Path

import blind
from trial import HERE,core,DRAWS
from analyze_trials import macro,paired,compare

KEYS=("hot","p4","p8","mixed4","mixed8")
SETS=[set(c) for c in combinations(range(DRAWS),DRAWS//2)]


def count(seq):
    return set(seq)-{"-"}


def stats(seq,ref):
    classes=count(seq)
    return dict(linked=len(seq)-seq.count("-"),groups=len(classes),new=len(classes-ref))


def summarize(data):
    groups={**blind.join(data),**blind.join(data,"Hypotheses")}
    per={}
    complement={}
    for k,arms in groups.items():
        lab={a:r["labels"] for a,r in arms.items()}
        ref=count(lab["ref"])
        heat=ref|count(lab["hot"])
        per[k]={a:stats(lab[a],ref) for a in ("hot","p4","p8")}
        complement[k]={}
        for a in ["p4","p8"]:
            complement[k][a]=sorted(count(lab[a])-heat)
            rows=[stats([lab[a if d in subset else "hot"][d] for d in range(DRAWS)],ref)
                  for subset in SETS]
            per[k]["mixed"+a[-1]]={m:mean(r[m] for r in rows) for m in rows[0]}
        contrast=count(lab["p4"])|count(lab["p8"])
        complement[k]["tension_only"]=sorted(contrast-heat)
        complement[k]["heat_only"]=sorted(heat-contrast)
        complement[k]["shared"]=sorted(heat&contrast)
    return dict(splits=len(SETS),per_task=per,macro=macro(per,KEYS),complement=complement,
                paired=paired(per,["groups","new","linked"],KEYS))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",nargs="?",type=Path,default=HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    result=summarize(args.data)
    f=args.data/"portfolio.json"
    if args.check:
        assert compare(result,json.loads(f.read_text()))
    else:
        core.save(f,result)
    print(result["macro"])
    for label in ("tension_only","heat_only","shared"):
        print(label,sum(len(v[label]) for v in result["complement"].values()))
    for key in ["mixed4-hot","mixed8-hot"]:
        print(key,result["paired"][key])
