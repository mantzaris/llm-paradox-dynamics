"""Matched immediate response to amplifying the new versus previous direction."""
import argparse
import json
from pathlib import Path
import random
import design_direction as cfg
import read_direction as rd
from analyze_direction import trace, mean, summarize_pairs, overlap
import sample_gain as gain


def new_texts(data,b):
    k=b["task"]["id"]
    prior=set(rd.PREVIOUS.get(k,{}).get("codes",{}))
    full={v["text"] for u in cfg.read(data/"gain",k) for v in u["choices"].values()}
    return full,full-prior-rd.texts_in(b)


def packet(data,b):
    texts=sorted(new_texts(data,b)[1])
    random.Random(cfg.seed(b["task"]["id"],"gain_blind",0,-2)).shuffle(texts)
    return texts


def all_labels(data,b,book,addition):
    t=b["task"]
    k=t["id"]
    table,_=rd.labels(b,book)
    old=rd.PREVIOUS.get(k,{}).get("codes",{})
    full,_=new_texts(data,b)
    reused=sorted((full-table.keys())&old.keys())
    spec=dict(names=book["names"],codes=" ".join(old[x] for x in reused),merge="",sha256=rd.digest(reused))
    table.update(rd.classify(t,reused,spec)[0])
    unscored=packet(data,b)
    if unscored:
        assert not set(book["names"])&set(addition["names"])
        spec=dict(addition,names={**book["names"],**addition["names"]},merge="")
        table.update(rd.classify(t,unscored,spec)[0])
    assert full<=table.keys()
    return table


def joined(data):
    books=json.loads((cfg.HERE/"readings.json").read_text())
    add=json.loads((cfg.HERE/"gain_readings.json").read_text())
    for b,_ in rd.joined(data):
        k=b["task"]["id"]
        lookup=all_labels(data,b,books[k],add.get(k))
        paths={(p["start"],p["draw"]):p for p in b["paths"] if p["arm"]=="switch"}
        records=cfg.read(data/"gain",k)
        for u in records:
            path=paths[u["s"],u["d"]]
            past=path["steps"][:u["j"]]
            row=path["steps"][u["j"]]
            for a,r in u["choices"].items():
                r.update(lookup[r["text"]])
            u["choices"].update(switch=row,risk=row["fork"]["risk"],hold=row["fork"]["hold"],
                                heat=row["fork"]["heat"],off=row["fork"]["off"])
            for a,r in u["choices"].items():
                m=trace(u["s"],past+[r])
                r["outcome"]={key:v[-1] for key,v in m.items()}
        yield b["task"],records


def compare(u,a,b):
    x,y=u["choices"][a],u["choices"][b]
    on,off=x["outcome"]["new"],y["outcome"]["new"]
    valid,alt_valid=int(x["valid"]),int(y["valid"])
    return dict(k=u["k"],on=on,off=off,valid=valid,alt_valid=alt_valid,
                delta=on-off,delta_valid=valid-alt_valid,H=mean(x["H"]),
                off_H=mean(y["H"]),delta_H=mean(x["H"])-mean(y["H"]),
                both_valid=int(valid and alt_valid),same_text=int(x["text"]==y["text"]),
                same_usable=int(valid and alt_valid and x["code"]==y["code"]))


def analyze(data):
    keys=[t["id"] for t in cfg.tasks()]
    rows=[u for _,jobs in joined(data) for u in jobs]
    groups=dict(all=rows,first=[u for u in rows if u["first"]],late=[u for u in rows if u["j"]>=8])
    contrasts=[("switch",a) for a in gain.ACTIONS+("risk","hold","heat","off")]
    contrasts += [("p"+g,"r"+g) for g in ("1","4","8")]
    contrasts += [(f+g,f+"1") for f in ("p","r") for g in ("4","8")]
    out={}
    for g,subset in groups.items():
        out[g]={a+"-"+b:summarize_pairs([compare(u,a,b) for u in subset],keys) for a,b in contrasts}
    check={}
    for name in gain.ACTIONS+("switch","risk","heat"):
        outputs=[u["choices"][name] for u in rows]
        check[name]=dict(overlap=sum(overlap(r["text"]) for r in outputs),
                         no_copy_new=sum(r["outcome"]["new"]*(1-overlap(r["text"])) for r in outputs))
    return dict(n=len(rows)*len(gain.ACTIONS),histories=len(rows),comparisons=out,check=check)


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
        dest=args.data/"gain_summary.json"
        result=analyze(args.data)
        if args.check:
            assert json.loads(dest.read_text())==result
            print("Gain checks reproduce exactly")
        else:
            cfg.core.save(dest,result)
            print("Saved",result["n"],"additional proposals")
