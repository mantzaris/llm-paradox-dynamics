"""Prespecified condition-hidden audit, deterministic replay and codebook."""
from pathlib import Path
from collections import defaultdict
import json,argparse,random
import target_design as cfg
from target_design import core, TARGETS, DRAWS, HERE

PRIMARY=("heat",)+tuple(f+t for f in ("p1","r1","p8","r8") for t in TARGETS)


def selected(k):
    return cfg.seed(k,0,"review-draw")%DRAWS


def packet(data,k):
    blob=cfg.read(data/"answers",k)
    unique=sorted({r["text"] for r in blob["rows"]
                   if r["arm"] in PRIMARY and r["draw"]==selected(k)})
    random.Random(cfg.seed(k,0,"review-order")).shuffle(unique)
    return unique


def fingerprint(items):
    return core.sha(json.dumps(items,ensure_ascii=False).encode())


def join(data):
    coded=json.loads((HERE/"reading.json").read_text())
    assert set(coded)=={t["id"] for t in cfg.tasks()}
    table={}
    for k,b in coded.items():
        items=packet(data,k)
        assert fingerprint(items)==b["sha256"]
        codes=b["codes"].split()
        assert len(items)==len(codes)
        labels={}
        for t,c in zip(items,codes,strict=True):
            assert c[0] in cfg.CLASSES and c[-1] in "01"
            assert len(c)==2
            labels[t]=dict(label=c[0],measure=int(c[-1]))
        blob=cfg.read(data/"answers",k)
        rows=[r for r in blob["rows"] if r["arm"] in PRIMARY and r["draw"]==selected(k)]
        assert len(rows)==len(PRIMARY)
        table[k]=[{**{j:r[j] for j in ("arm","variant","draw","text")},**labels[r["text"]]} for r in rows]
    return table


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",nargs="?",type=Path,default=HERE/"data")
    p.add_argument("--join",action="store_true")
    p.add_argument("--begin",type=int,default=1)
    p.add_argument("--end",type=int,default=24)
    args=p.parse_args()
    if args.join:
        print(json.dumps(join(args.data),indent=2,ensure_ascii=False))
    else:
        for t in cfg.tasks()[args.begin-1:args.end]:
            k=t["id"]
            samples=packet(args.data,k)
            print(k,fingerprint(samples),t["question"])
            for i,s in enumerate(samples,1):
                print(i," ".join(s.split()))
