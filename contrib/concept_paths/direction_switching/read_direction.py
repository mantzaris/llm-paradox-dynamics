"""Render treatment-hidden packets. Reattach the saved judgments by text digest."""
import argparse
import json
import random
import re
from pathlib import Path
import design_direction as cfg


PREVIOUS=json.loads((cfg.HERE/"previous.json").read_text())


def texts_in(b):
    return {v["text"] for path in b["paths"] for r in path["steps"]
            for v in [r,*r.get("fork",{}).values()]}


def packet(b):
    old=PREVIOUS.get(b["task"]["id"],{}).get("codes",{})
    texts=sorted(texts_in(b)-old.keys())
    random.Random(cfg.seed(b["task"]["id"],"blind",0,-1)).shuffle(texts)
    return texts


def digest(texts):
    return cfg.core.sha(json.dumps(texts,ensure_ascii=False).encode())


def classify(t,texts,book):
    assert digest(texts)==book["sha256"]
    names = dict(book["names"],a=t["a"],b=t["b"],x="Unusable")
    coarse = {k:k for k in names}
    used = set()
    for group in book["merge"].split():
        assert len(group)>1 and len(set(group))==len(group)
        assert set(group)<=names.keys()-{"x"} and not set(group)&used
        for k in group:
            coarse[k] = group[0]
        used.update(group)
    out = {}
    for i,(text,code) in enumerate(zip(texts,book["codes"].split(),strict=True),1):
        assert re.fullmatch(r"[a-zA-Z]\??",code)
        k = code[0]
        out[text] = dict(number=i,code=k,broad=coarse[k],valid=k!="x" and len(code)==1,
                         name=names[k],raw=code)
    return out,coarse


def labels(b,book):
    t=b["task"]
    lookup,coarse=classify(t,packet(b),book)
    if t["source"]=="prior":
        old=PREVIOUS[t["id"]]
        assert all(old[v]==t[v] for v in ("question","a","b"))
        assert all(book["names"][k]==v for k,v in old["names"].items())
        assert set(old["merge"].split())<=set(book["merge"].split())
        names=dict(book["names"],a=t["a"],b=t["b"],x="Unusable")
        for text in texts_in(b)-lookup.keys():
            code=old["codes"][text]
            k=code[0]
            lookup[text]=dict(number=0,code=k,broad=coarse[k],valid=k!="x" and len(code)==1,
                              name=names[k],raw=code)
    assert set(lookup)==texts_in(b)
    return lookup,coarse


def joined(data):
    book = json.loads((cfg.HERE/"readings.json").read_text())
    assert set(book)=={t["id"] for t in cfg.tasks()}
    for t in cfg.tasks():
        k = t["id"]
        b = cfg.read(data/"paths",k)
        lookup,coarse = labels(b,book[k])
        for p in b["paths"]:
            for r in p["steps"]:
                r.update(lookup[r["text"]])
                for branch in r.get("fork",{}).values():
                    branch.update(lookup[branch["text"]])
        yield b,coarse


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("data",type=Path)
    ap.add_argument("key")
    args = ap.parse_args()
    items = packet(cfg.read(args.data/"paths",args.key))
    print(args.key,len(items),digest(items))
    for i,s in enumerate(items,1):
        print(i," ".join(s.split()))
