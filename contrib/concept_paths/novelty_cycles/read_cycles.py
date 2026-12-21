"""Build arm-blind shuffled packets and join one mechanism grade to all occurrences."""
import argparse
import json
from pathlib import Path
import random
import re
import unicodedata
import design_cycles as cfg
from design_cycles import base
import read_direction as rd
import analyze_request as prior


def norm(txt):
    return " ".join(re.findall(r"\w+",unicodedata.normalize("NFKC",txt).casefold()))


def legacy(t):
    k=t["id"]
    books=[prior.book(f).get(k,{}) for f in ("readings","gain_readings","request_readings")]
    names={key:name for book in books for key,name in book.get("names",{}).items()}
    merge=books[-1]["merge"]
    table=prior.labeled(cfg.OLD/"data",t)[2]
    frozen={**rd.PREVIOUS.get(k,{}).get("codes",{}),**{u:v["raw"] for u,v in table.items()}}
    old={}
    for text,v in frozen.items():
        key=norm(text)
        if key and old.setdefault(key,v)!=v:
            old[key]=None
    return names,merge,frozen,old


def packet(b):
    t=b["task"]
    names,merge,exact,old=legacy(t)
    reused,unique={},{}
    for txt in sorted(rd.texts_in(b)):
        key=norm(txt)
        code=exact.get(txt) or old.get(key)
        if code:
            reused[txt]=code
        elif not key:
            reused[txt]="x"
        else:
            unique.setdefault(key,txt)
    items=list(unique.values())
    random.Random(base.seed(t["id"],"cycle-blind",2,-5)).shuffle(items)
    return items,reused,names,merge


def labeled(b,book):
    t=b["task"]
    items,reused,names,groups=packet(b)
    assert rd.digest(items)==book["sha256"]
    assert not (names.keys() & book["names"].keys()) and not (book["names"].keys()&{"a","b","x"})
    names.update(book["names"])
    codes=book["codes"].split()
    extra={norm(s):(code,i) for i,(s,code) in enumerate(zip(items,codes,strict=True),1)}
    texts=sorted(rd.texts_in(b))
    labels=[(reused[x],0) if x in reused else extra[norm(x)] for x in texts]
    merge=book.get("merge",groups)
    for group in groups.split():
        assert any(g.startswith(group) for g in merge.split())
    lookup,coarse=rd.classify(t,texts,dict(names=names,merge=merge,sha256=rd.digest(texts),
                                             codes=" ".join(code for code,i in labels)))
    for x,(_,i) in zip(texts,labels,strict=True):
        lookup[x]["number"]=i
    for p in b["paths"]:
        for r in p["steps"]:
            for u in (r,*r.get("fork",{}).values()):
                u.update(lookup[u["text"]])
    return coarse,dict(packets=len(items),reused=len(reused),unique=len(texts))


def joined(data):
    books=json.loads((cfg.HERE/"ratings.json").read_text())
    assert books.keys()=={t["id"] for t in base.tasks()}
    for t in base.tasks():
        b=cfg.load(data,t)
        coarse,counts=labeled(b,books[t["id"]])
        yield b,coarse,counts


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("question",nargs="?")
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    args=p.parse_args()
    if args.question:
        t=next(t for t in base.tasks() if t["id"]==args.question)
        items,_,names,merge=packet(cfg.load(args.data,t))
        print(json.dumps(dict(n=len(items),sha=rd.digest(items),names=names,merge=merge,
                              a=t["a"],b=t["b"],question=t["question"])))
        for i,x in enumerate(items,1):
            print(i," ".join(x.split()))
    else:
        for b,_,counts in joined(args.data):
            print(b["task"]["id"],counts)
