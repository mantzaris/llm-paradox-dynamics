"""Alternative readings and checks of the archived, treatment-hidden grading process."""
import argparse
from collections import Counter
from pathlib import Path
import json
import numpy as np
import design_rhythm as cfg
from read_rhythm import joined, legacy, norm, hints, packet, rd
from metrics_rhythm import FORKS, KEYS
from analyze_rhythm import compare, band, weights
from sensitivity import conflicts
from analyze_direction import trace


def uniform_labels(block, saved, rebuild):
    t = block["task"]
    k = t["id"]
    texts = sorted({norm(r["text"]) for p in block["paths"] for r in p["steps"]}-{""})
    digest = rd.digest(texts)
    if rebuild:
        old = legacy(t)[3]
        train = {x:old[x] for x in old.keys()-set(texts) if x}
        assert not set(train).intersection(texts)
        codes = [h[0] for h in hints(t,texts,training=train)]
        saved[k] = dict(sha256=digest, train=len(train), test=len(texts), codes=" ".join(codes))
    assert saved[k]["sha256"]==digest and saved[k]["test"]==len(texts)
    return dict(zip(texts,saved[k]["codes"].split(),strict=True)) | {"":"x"}


def measures(block, book, suggested, uniform, rebuild):
    task = block["task"]
    key = task["id"]
    suggested_codes = suggested["codes"].split()
    assert book["sha256"] == suggested["sha256"]
    if rebuild:
        assert suggested_codes == [h[0] for h in hints(task,packet(block)[0])]
    bad, pairs = conflicts(block,.90)
    counts = Counter(changed=sum(x!=y for x,y in zip(suggested_codes,book["codes"].split(),strict=True)),
                     flagged=len(bad),pairs=pairs,new=len(suggested_codes))
    old = {}
    for p in block["paths"]:
        for r in p["steps"]:
            if r["number"]==0:
                old[norm(r["text"])] = r["raw"]
    for word, grade in old.items():
        counts["matched_old"] += 1
        counts["same_code"] += int(grade[0]==uniform[word][0])
        counts["same_grade"] += int(grade==uniform[word])
        counts["same_validity"] += int((len(grade)==1 and grade!="x") ==
                                       (len(uniform[word])==1 and uniform[word]!="x"))
    table = cfg.index(block)
    readouts = {}
    for s,d,a in table:
        rows = cfg.history(table,s,d,a)

        def grade(r, method):
            if method=="uniform":
                return uniform[norm(r["text"])]
            if method=="suggested" and r["number"]:
                return suggested_codes[r["number"]-1]
            return r["raw"]

        def hits(method):
            codes = [grade(r,method) for r in rows]
            values = [dict(code=c[0],valid=c!="x" and len(c)==1) for c in codes]
            result = trace(s,values)["new"]
            if method=="unflagged":
                result = [v*int(norm(r["text"]) not in bad) for v,r in zip(result,rows,strict=True)]
            return result
        readouts[s,d,a] = np.array([hits(m) for m in METHODS])
    totals = {}
    for a in cfg.MAIN:
        z = np.stack([v for (s,d,k),v in readouts.items() if k==a])
        assert z.shape==(4,len(METHODS),30)
        totals[a] = z.sum(0)
    gaps = {}
    for arm in FORKS:
        cut = cfg.start(arm)
        v = [readouts[s,d,arm[:2]][:,cut:cut+2]-val[:,cut:] for (s,d,k),val in readouts.items() if k==arm]
        gaps[arm] = np.stack(v).sum((0,2))
    return totals,gaps,counts


METHODS = ("main","suggested","uniform","unflagged")


def aggregate(items,summary):
    n = len(items)
    w = weights(n)
    data = {}
    for i,m in enumerate(METHODS):
        x = {a:np.stack([t[a][i] for t,_,_ in items]) for a in cfg.MAIN}
        gaps = {a:np.array([v[a][i] for _,v,_ in items])/4 for a in FORKS}
        totals = {a:dict(full=int(y.sum()),late=int(y[:,20:].sum())) for a,y in x.items()}
        late = {a:y[:,20:].sum(1)/4 for a,y in x.items()}
        full = {a:y.sum(1)/4 for a,y in x.items()}
        later = {a:(gaps[a+"_2"]+gaps[a+"_3"])/2 for a in cfg.CYCLING}
        data[m] = dict(totals=totals, late=compare(w,late), full=compare(w,full), later=band(w,later),
                       breaks={k:int(v.sum()*4) for k,v in gaps.items()})
    for k in ("late","full"):
        assert data["main"][k]==summary["comparisons"][k]
        for a in cfg.MAIN:
            assert data["main"]["totals"][a][k]==summary["totals"][a][k]
    assert data["main"]["later"]==summary["later"]
    for k,v in data["main"]["breaks"].items():
        f=summary["forks"][k]
        assert v==f["paused"]["new"]-f["continued"]["new"]
    counts = sum((c for _,_,c in items),Counter())
    return dict(data, counts=dict(counts))


def analyze(data, rebuild):
    file = data/"uniform_codes.json"
    saved = {} if rebuild else json.loads(file.read_text())
    books = json.loads((cfg.HERE/"ratings.json").read_text())
    suggested = json.loads((cfg.HERE/"suggestions.json").read_text())
    assert books.keys()==suggested.keys()
    samples = {part:[] for part in cfg.GROUPS}
    for part in cfg.GROUPS:
        for block,_,_ in joined(data,part):
            k = block["task"]["id"]
            labels = uniform_labels(block,saved,rebuild)
            samples[part].append(measures(block,books[k],suggested[k],labels,rebuild))
    if rebuild:
        if file.exists():
            assert saved==json.loads(file.read_text())
        else:
            cfg.base.core.save(file,saved)
    samples["pooled"] = samples["fresh"] + samples["prior"]
    summary = json.loads((data/"summary.json").read_text())
    return {k:aggregate(v,summary[k]) for k,v in samples.items()}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.DATA)
    p.add_argument("--rebuild",action="store_true",help="Refit from disjoint labeled wording and verify suggestions")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    result=analyze(args.data,args.rebuild)
    file=args.data/"sensitivity.json"
    if args.check:
        assert result==json.loads(file.read_text())
        print("Alternative reading checks reproduced")
    else:
        cfg.base.core.save(file,result)
        print("Wrote",file)
