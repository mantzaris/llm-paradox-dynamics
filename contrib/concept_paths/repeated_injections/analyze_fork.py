"""Matched-history comparison with one common noise stream per matched set."""
import argparse
from pathlib import Path
import json,itertools
import numpy as np
import design_repeat as cfg
import fork_repeat as fork
import read_repeat
from analyze_repeat import trace,ci,mean,CONTRASTS


def joined(data):
    books = json.loads((cfg.HERE/"fork_readings.json").read_text())
    main = json.loads((cfg.HERE/"readings.json").read_text())
    assert set(books)==set(main)
    for b,coarse in read_repeat.joined(data):
        t=b["task"]
        k=t["id"]
        labels,_=read_repeat.labels(b,main[k])
        book=books[k]
        texts=fork.packet(data,k)
        assert book["sha256"]==read_repeat.digest(texts)
        names={**main[k]["names"],"a":t["a"],"b":t["b"],"x":"Unusable"}
        assert not set(names)&set(book["names"])
        names.update(book["names"])
        for i,(s,code) in enumerate(zip(texts,book["codes"].split(),strict=True)):
            assert code[1:] in ("","?") and code[0] in names and s not in labels
            labels[s]=dict(code=code[0],valid=code[0]!="x" and len(code)==1,
                           name=names[code[0]],raw=code,number=i+1)
        new=cfg.read(data/"fork",k)
        histories={(r["arm"],r["start"],r["draw"]):r["steps"][:fork.PAST] for r in b["paths"]}
        for r in new["rows"]:
            row=r["step"]
            row.update(labels[row["text"]])
            pre=histories[r["source"],r["start"],r["draw"]]
            r["past"]=pre
            r["metrics"]={v:x[-1] for v,x in trace(r["start"],pre+[row]).items()}
            r["metrics"]["H"]=mean(row["H"])
            r["metrics"]["answer_H"]=mean(row["answer_H"])
        yield t,new["rows"]


def analyze(data):
    blocks=list(joined(data))
    out={}
    for origin in ("all",*fork.ORIGINS):
        per={}
        for a in fork.ARMS:
            by=[[r["metrics"] for r in rows if r["arm"]==a and origin in ("all",r["source"])]
                for t,rows in blocks]
            assert all(len(xs)==(8 if origin=="all" else 4) for xs in by)
            per[a]={k:[mean([r[k] for r in xs]) for xs in by] for k in by[0][0]}
        arms={a:{m:ci(v) for m,v in per[a].items()} for a in per}
        diff={a+"-"+b:{m:ci(np.subtract(per[a][m],per[b][m])) for m in per[a]}
              for a,b in CONTRASTS if a in per and b in per}
        out[origin]=dict(arms=arms,diff=diff,by_question=per)
    out["n"]=sum(len(rows) for t,rows in blocks)
    out["budget"]=sum(r["step"]["stop"]=="budget" for t,rows in blocks for r in rows)
    out["paired"]={}
    for a in ("r","rb","hot","match","cue","ask","both"):
        hits={}
        for t,rows in blocks:
            g={(r["source"],r["start"],r["draw"],r["arm"]):r for r in rows}
            for key in itertools.product(fork.ORIGINS,cfg.STARTS,range(cfg.DRAWS)):
                m,n=[g[key+(arm,)]["metrics"]["new"] for arm in ("p",a)]
                label="both" if m and n else "paradox" if m else "other" if n else "neither"
                hits[label]=hits.get(label,0)+1
        out["paired"][a]=hits
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("data",nargs="?",type=Path,default=cfg.HERE/"data")
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    out=analyze(args.data)
    f=args.data/"fork_summary.json"
    if args.check:
        assert out==json.loads(f.read_text())
        print("Reproduced matched-history checks")
    else:
        cfg.core.save(f,out)
