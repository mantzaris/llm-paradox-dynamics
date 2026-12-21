"""Exploratory timing checks for sibling overlap and sensitivity to the reading process."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
import design_timing as cfg
from read_timing import joined, norm, packet, hints
from analyze_timing import KEYS, intervals, weights
from analyze_direction import trace
from sensitivity import conflicts  # same criterion as the earlier pause controls


def position(code,rows):
    """First mention, even a weak one. Return 0 if the sibling never mentions this cause."""
    return next((i for i,r in enumerate(rows,1) if r["code"]==code),0)


def inspect(s,cut,rows,other,plain,bad,assist):
    assert len(rows)==len(other)==len(plain)==cut+cfg.FOLLOW
    assert rows[:cut]==other[:cut]
    h=trace(s,rows)["new"]
    out=Counter()
    alt=[]
    for r in rows:
        raw=assist[r["number"]-1] if r["number"] else r["raw"]
        alt.append(dict(code=raw[0],valid=raw!="x" and "?" not in raw))
    out["suggested"]=sum(trace(s,alt)["new"][cut:cut+4])
    for lag,r in enumerate(rows[cut:],1):
        if not h[cut+lag-1]:
            continue
        code=r["code"]
        j=position(code,other[cut:])
        assert not position(code,other[:cut])
        out["six"]+=1
        out["no_mention"]+=int(not j)
        out["beyond_both"]+=int(not j and code not in ("a","b") and not position(code,plain))
        out["no_sensible_match"]+=int(not any(u["code"]==code and u["valid"] for u in other))
        if lag<=4:
            out["four"]+=1
            out["unflagged"]+=int(norm(r["text"]) not in bad)
            out["no_mention_four"]+=int(not j)
            out["before_sibling"]+=int(j>lag)
        if lag==1:
            out["first"]+=1
            out["first_missing"]+=int(not j)
            out["first_same"]+=int(j==1)
            out["first_later"]+=int(j>1)
    assert out["first"]==sum(out[k] for k in ("first_missing","first_same","first_later"))
    assert out["beyond_both"]<=out["no_mention"]<=out["no_sensible_match"]<=out["six"]
    fields=("first","first_missing","first_same","first_later","four","suggested","unflagged",
            "no_mention_four","before_sibling","six","no_mention","no_sensible_match","beyond_both")
    return {k:out[k] for k in fields}


def questions(data,part,rebuild):
    saved=json.loads((cfg.HERE/"suggestions.json").read_text())
    grades=json.loads((cfg.HERE/"ratings.json").read_text())
    for block,_,cnt in joined(data,part):
        t=block["task"]
        key=t["id"]
        assist=saved[key]["codes"].split()
        assert len(assist)==cnt["packets"] and saved[key]["sha256"]==grades[key]["sha256"]
        if rebuild:
            rebuilt=[r[0] for r in hints(t,packet(block)[0])]
            assert rebuilt==assist
        changed=sum(a!=b for a,b in zip(assist,grades[key]["codes"].split(),strict=True))
        bad,edges=conflicts(block,.90)
        paths={(p["start"],p["draw"],p["arm"]):p["steps"] for p in block["paths"]}
        table={k:{"paused":Counter(),"continued":Counter()} for k in KEYS}
        for (s,d,a),off in paths.items():
            if a not in table:
                continue
            cut=cfg.cutoff(a)
            on=paths[s,d,a[0]+"_all"][:cut+cfg.FOLLOW]
            plain=paths[s,d,"plain"][:cut+cfg.FOLLOW]
            for label,x,y in (("paused",off,on),("continued",on,off)):
                table[a][label].update(inspect(s,cut,x,y,plain,bad,assist))
        yield dict(disagreements=changed,flagged=len(bad),pairs=edges),table


def combine(blocks):
    w=weights(len(blocks))
    totals=Counter()
    for u,_ in blocks:
        totals.update(u)
    groups={}
    effects={}
    for k in KEYS:
        v=groups[k]={}
        keys=list(blocks[0][1][k]["paused"])
        by_q={}
        for kind in ("paused","continued"):
            vals=[table[k][kind] for _,table in blocks]
            v[kind]={m:sum(u[m] for u in vals) for m in keys}
            by_q[kind]={m:np.array([u[m]/4 for u in vals]) for m in keys}
        d=effects[k]={m:by_q["paused"][m]-by_q["continued"][m] for m in keys}
        v["effect"]=intervals(w,d)
    avg={}
    for f in cfg.FAMILIES:
        avg[f]=intervals(w,{m:np.mean([d[m] for k,d in effects.items() if k[0]==f],axis=0)
                            for m in keys})
    return dict(totals=totals,items=groups,average=avg)


def analyze(data,rebuild=False):
    main=json.loads((data/"summary.json").read_text())
    parts={part:list(questions(data,part,rebuild)) for part in cfg.GROUPS}
    parts["pooled"]=parts["fresh"]+parts["prior"]
    result={part:combine(rows) for part,rows in parts.items()}
    for part,group in result.items():
        for k,items in group["items"].items():
            for kind in ("paused","continued"):
                for name in ("first","four","six"):
                    assert items[kind][name]==main[part]["items"][k][kind][name]
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.DATA)
    p.add_argument("--check",action="store_true")
    p.add_argument("--rebuild-suggestions",action="store_true",help="Requires SciPy and scikit-learn")
    args=p.parse_args()
    result=analyze(args.data,args.rebuild_suggestions)
    path=args.data/"overlap.json"
    if args.check:
        assert result==json.loads(path.read_text())
        print("Sibling and reading checks reproduced")
    else:
        cfg.base.core.save(path,result)
        print(result["pooled"]["totals"])
