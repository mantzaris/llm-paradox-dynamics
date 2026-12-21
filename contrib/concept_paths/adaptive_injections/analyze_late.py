"""Blinded follow-up coding and conditional contrasts at a late alarm."""
import argparse
import json
from pathlib import Path
import random
import design_adaptive as cfg
from analyze_adaptive import trace, mean, summarize_pairs
import read_adaptive as rd
import sample_late as late


def packet(data,b):
    k=b["task"]["id"]
    old=set(rd.packet(b))
    texts=sorted({r["text"] for u in cfg.read(data/"late",k) for r in u["choices"].values()}-old)
    random.Random(cfg.seed(k,"late_blind",0,-1)).shuffle(texts)
    return texts


def joined(data):
    books=json.loads((cfg.HERE/"readings.json").read_text())
    add=json.loads((cfg.HERE/"late_readings.json").read_text())
    for b,_ in rd.joined(data):
        t=b["task"]
        k=t["id"]
        lookup,_=rd.labels(b,books[k])
        items=packet(data,b)
        if items:
            assert not set(books[k]["names"])&set(add[k]["names"])
            spec=dict(add[k],names={**books[k]["names"],**add[k]["names"]},merge="")
            lookup.update(rd.classify(t,items,spec)[0])
        paths={(p["start"],p["draw"]):p for p in b["paths"] if p["arm"]=="ap"}
        records=cfg.read(data/"late",k)
        for u in records:
            past=paths[u["s"],u["d"]]["steps"][:u["j"]]
            for a,r in u["choices"].items():
                r.update(lookup[r["text"]])
                m=trace(u["s"],past+[r])
                r["outcome"]={key:v[-1] for key,v in m.items()}
        yield t,records

def analyze(data):
    arms={a:[] for a in late.ACTIONS}
    when={j:0 for j in range(9,13)}
    keys=[]
    for t,records in joined(data):
        keys.append(t["id"])
        for u in records:
            if u["rep"]==0:
                when[u["j"]+1]+=1
            p=u["choices"]["p"]
            for a,r in u["choices"].items():
                on,off=p["outcome"]["new"],r["outcome"]["new"]
                valid,alt_valid=int(p["valid"]),int(r["valid"])
                arms[a].append(dict(k=t["id"],on=on,off=off,valid=valid,alt_valid=alt_valid,
                                    delta=on-off,delta_valid=valid-alt_valid,H=mean(p["H"]),
                                    off_H=mean(r["H"]),delta_H=mean(p["H"])-mean(r["H"])))
    return dict(when={str(j):n for j,n in when.items()},n_paths=sum(when.values()),
                arms={a:summarize_pairs(rows,keys) for a,rows in arms.items()})


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path,nargs="?",default=cfg.HERE/"data")
    p.add_argument("key",nargs="?")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    if args.key:
        items=packet(args.data,cfg.read(args.data/"paths",args.key))
        print(args.key,len(items),rd.digest(items))
        for i,text in enumerate(items,1):
            print(i," ".join(text.split()))
    else:
        dest=args.data/"late_summary.json"
        result=analyze(args.data)
        if args.check:
            assert json.loads(dest.read_text())==result
            print("Late comparisons reproduce exactly")
        else:
            cfg.core.save(dest,result)
            print(result)
