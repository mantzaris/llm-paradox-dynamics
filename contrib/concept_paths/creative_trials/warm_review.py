"""Post hoc check of whether the 8× increase at answer T=1.1 survives reading by meaning."""
from pathlib import Path
import json,argparse,random
import blind,trial as cfg
from trial import HERE,core
from analyze_trials import paired,macro,compare
from portfolio import stats,count

ARMS=("hot","base","p8","original8")


def packet(data):
    tasks=[t["id"] for t in cfg.items() if t["family"] in ("Uses","Hypotheses")]
    items={}
    for k in tasks:
        rows=cfg.read(data/"matched",k)["rows"]
        texts=sorted({r["text"] for r in rows if r["arm"] in ("base","p8")})
        random.Random(cfg.seed(k,0,"warm-review")).shuffle(texts)
        items[k]=texts
    return items


def fingerprint(items):
    return core.sha(json.dumps(items,sort_keys=True).encode())


def codes(data):
    items=packet(data)
    labels=json.loads((HERE/"warm_labels.json").read_text())
    assert labels["fingerprint"]==fingerprint(items)
    return {k:dict(zip(texts,labels[k],strict=True)) for k,texts in items.items()}


def summary(data):
    old={**blind.join(data),**blind.join(data,"Hypotheses")}
    labels=codes(data)
    per={}
    for k,t in old.items():
        rows=cfg.read(data/"matched",k)["rows"]
        lab={a:[labels[k][r["text"]] for r in rows if r["arm"]==a] for a in ("p8","base")}
        lab.update(hot=t["hot"]["labels"],original8=t["p8"]["labels"])
        assert all(len(seq)==10 for seq in lab.values())
        ref=count(t["ref"]["labels"])
        per[k]={a:dict(stats(seq,ref),labels=seq) for a,seq in lab.items()}
    metrics={k:{a:{m:z for m,z in b.items() if m!="labels"} for a,b in r.items()} for k,r in per.items()}
    # Use an explicit paired bootstrap for change within 8×.
    out=paired(metrics,["groups","new","linked"],ARMS)
    for a in ("original8",):
        out["p8-"+a]={m:[-v[0],-v[2],-v[1],v[5],v[4],v[3]] for m,v in out[a+"-p8"].items()}
    return dict(per_task=per,macro=macro(metrics,ARMS),paired=out)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",nargs="?",type=Path,default=HERE/"data")
    p.add_argument("--blind",action="store_true")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    if args.blind:
        items=packet(args.data)
        print(fingerprint(items))
        for k,samples in items.items():
            print(k)
            for i,s in enumerate(samples,1):
                print(i," ".join(s.split()))
    else:
        result=summary(args.data)
        f=args.data/"warm_review.json"
        if args.check:
            assert compare(result,json.loads(f.read_text()))
        else:
            core.save(f,result)
        print(result["macro"])
        for a in ("hot","base","original8"):
            print(a,result["paired"]["p8-"+a])
