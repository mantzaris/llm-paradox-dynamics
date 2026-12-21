"""Prepare an arm-hidden function audit or rejoin the saved labels."""
import argparse, json, random
from pathlib import Path
import trial as cfg

REVIEW=("ref","hot","p4","p8")


def blinded(data,family="Uses"):
    out={}
    for task in cfg.items():
        if task["family"]!=family:
            continue
        k=task["id"]
        rows=cfg.read(data/"open",k)["rows"]
        unique=sorted({r["text"] for r in rows if r["arm"] in REVIEW})
        random.Random(cfg.seed(k,0,"function-review")).shuffle(unique)
        out[k]=unique
    return out


def join(data,family="Uses"):
    texts=blinded(data,family)
    file="functions.json" if family=="Uses" else "causes.json"
    ratings=json.loads((cfg.HERE/file).read_text())
    assert ratings["fingerprint"]==cfg.core.sha(json.dumps(texts,sort_keys=True).encode())
    results={}
    for k,unique in texts.items():
        rows=cfg.read(data/"open",k)["rows"]
        verdict=ratings[k]
        assert len(verdict)==len(unique)
        functions={}
        by_arm={}
        for a in REVIEW:
            seq=[verdict[unique.index(r["text"])][0] for r in rows if r["arm"]==a]
            assert len(seq)==cfg.DRAWS
            functions[a]=set(seq)-{"-"}
            by_arm[a]=dict(linked=cfg.DRAWS-seq.count("-"),count=len(functions[a]),
                           new=len(functions[a]-functions["ref"]) if a!="ref" else None,labels=seq)
        results[k]=by_arm
    return results


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--join",action="store_true")
    p.add_argument("--family",choices=["Uses","Hypotheses"],default="Uses")
    args=p.parse_args()
    if args.join:
        print(json.dumps(join(args.data,args.family),indent=2))
    else:
        texts=blinded(args.data,args.family)
        print(cfg.core.sha(json.dumps(texts,sort_keys=True).encode()))
        for k,unique in texts.items():
            print(k)
            for i,s in enumerate(unique,1):
                print(i," ".join(s.split()))
