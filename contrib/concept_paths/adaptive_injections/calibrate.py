"""Set the detector using only the prior repeated_injections archive."""
import argparse
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
GRID=range(40,96,5)


def extract(previous):
    sys.path.insert(0,str(previous))
    from encode_repeat import load
    from read_repeat import joined
    data=previous/"data"
    mats=iter(load(data))
    out={}
    for b,_ in joined(data):
        samples=[]
        for path in b["paths"]:
            D=next(mats)
            seen={path["start"]}
            for j,r in enumerate(path["steps"],1):
                if r["valid"]:
                    samples.append([j,int(round((1-float(min(D[j,:j])))*1e6)),int(r["code"] in seen)])
                if r["code"]!="x":
                    seen.add(r["code"])
        out[b["task"]["id"]]=samples
    assert next(mats,None) is None
    return out


def calibrate(dataset):
    out={}
    for group,first in (("first",True),("later",False)):
        pairs=[(s,y) for rows in dataset.values() for j,s,y in rows if (j==1)==first]
        pos=sum(y for _,y in pairs)
        neg=len(pairs)-pos
        table=[]
        for i in GRID:
            tp=sum(y for s,y in pairs if s>=10000*i)
            tn=sum(1-y for s,y in pairs if s<10000*i)
            table.append(dict(cut=i/100,tp=tp,tn=tn,balanced=(tp/pos+tn/neg)/2))
        out[group]=dict(pos=pos,neg=neg,chosen=max(table,key=lambda r:(r["balanced"],r["cut"])),grid=table)
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--prior",type=Path)
    args=p.parse_args()
    f=HERE/"calibration.json"
    if args.prior:
        rows=extract(args.prior)
        f.write_text(json.dumps(dict(rows=rows,results=calibrate(rows)),separators=(",",":"))+"\n")
    info=json.loads(f.read_text())
    assert calibrate(info["rows"])==info["results"]
    for g,r in info["results"].items():
        print(g,r["pos"],r["neg"],r["chosen"])
