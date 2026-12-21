"""Compare deterministic final proposals, conditional on archived intermediate sequences."""
import argparse,json
from pathlib import Path
import numpy as np
import design_repeat as cfg
import readout as ro
import analyze_fork as af
import read_repeat
from analyze_repeat import trace,ci,mean


def joined(data):
    books=[json.loads((cfg.HERE/n).read_text()) for n in ("readings.json","fork_readings.json","readout_readings.json")]
    for (t,forks),(b,_) in zip(af.joined(data),read_repeat.joined(data),strict=True):
        k=t["id"]
        assert k==b["task"]["id"]
        names={"a":t["a"],"b":t["b"],"x":"Unusable"}
        for book in books:
            assert not set(names)&set(book[k]["names"])
            names.update(book[k]["names"])
        codes={r["text"]:r["raw"] for p in b["paths"] for r in p["steps"]}
        codes.update({r["step"]["text"]:r["step"]["raw"] for r in forks})
        packet=ro.packet(data,k)
        book=books[-1][k]
        assert read_repeat.digest(packet)==book["sha256"]
        codes.update(dict(zip(packet,book["codes"].split(),strict=True)))
        past={(r["source"],r["start"],r["draw"]):r["past"] for r in forks}
        batch=cfg.read(data/"readout",k)
        for r in batch["rows"]:
            code=codes[r["text"]]
            assert code[1:] in ("","?")
            r.update(raw=code,valid=len(code)==1 and code!="x",name=names[code[0]],code=code[0])
            pre=past[r["source"],r["start"],r["draw"]]
            r["metrics"]={m:v[-1] for m,v in trace(r["start"],pre+[r]).items()}
        yield t,batch


def analyze(data):
    blocks=list(joined(data))
    arms={}
    for a in ro.ARMS:
        rows=[[r["metrics"] for r in b["rows"] if r["arm"]==a] for t,b in blocks]
        assert all(len(x)==8 for x in rows)
        arms[a]={m:[mean([r[m] for r in xs]) for xs in rows] for m in rows[0][0]}
    diff={"p-"+b:{m:ci(np.subtract(arms["p"][m],arms[b][m])) for m in arms[b]} for b in arms if b!="p"}
    return dict(arms={a:{m:ci(v) for m,v in z.items()} for a,z in arms.items()},diff=diff,by_question=arms,
                n=sum(len(b["rows"]) for t,b in blocks),
                cap=sum(r["stop"]=="budget" for t,b in blocks for r in b["rows"]),
                identical=sum(r["identical"] for t,b in blocks for r in b["replay"]))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("data",nargs="?",type=Path,default=cfg.HERE/"data")
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    out=analyze(args.data)
    f=args.data/"readout_summary.json"
    if args.check:
        assert out==json.loads(f.read_text())
        print("Reproduced final decoding checks")
    else:
        cfg.core.save(f,out)
