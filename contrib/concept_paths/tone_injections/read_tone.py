"""Build arm-blind shuffled packets and join one mechanism grade to all occurrences."""
import argparse
import json
from pathlib import Path
import random
import re
import unicodedata
from functools import lru_cache
import design_tone as cfg
from design_tone import base
import read_rhythm as parent_reader
import read_direction as rd



def norm(txt):
    return " ".join(re.findall(r"\w+",unicodedata.normalize("NFKC",txt).casefold()))


def legacy(t):
    names,merge,exact,old=_legacy(t["id"])
    return names.copy(),merge,exact.copy(),old.copy()


@lru_cache(maxsize=24)
def _legacy(key):
    t=next(t for ts in cfg.GROUPS.values() for t in ts if t["id"]==key)
    k=t["id"]
    part=next(p for p,ts in cfg.GROUPS.items() if t in ts)
    names,prior_groups,exact,old=parent_reader.legacy(t)
    book=json.loads((cfg.OLD/"ratings.json").read_text())[k]
    original=base.read(cfg.OLD/"data"/part,k)
    parent_reader.labeled(original,book)
    names.update(book["names"])
    for p in original["paths"]:
        for row in p["steps"]:
            for r in [row,*row.get("fork",{}).values()]:
                key=norm(r["text"])
                assert old.setdefault(key,r["raw"])==r["raw"]
                exact[r["text"]]=r["raw"]
    return names,book.get("merge",prior_groups),exact,old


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
    random.Random(base.seed(t["id"],"tone-blind",4,-5)).shuffle(items)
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


def joined(data,group=None):
    books=json.loads((cfg.HERE/"ratings.json").read_text())
    assert set(books)=={t["id"] for ts in cfg.GROUPS.values() for t in ts}
    for part,tasks in cfg.GROUPS.items():
        if group and group!=part:
            continue
        for t in tasks:
            b=base.read(data/part,t["id"])
            coarse,counts=labeled(b,books[t["id"]])
            yield b,coarse,counts


def hints(t,texts,training=None):
    """Apply the previous study's classifier, including earlier repeated-pause ratings."""
    return parent_reader.hints(t,texts,training=legacy(t)[3] if training is None else training)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--assist",action="store_true",help="Show optional text-only suggestions from earlier frozen grades")
    p.add_argument("question",nargs="?")
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    args=p.parse_args()
    if args.question:
        part,t=next((part,t) for part,tasks in cfg.GROUPS.items() for t in tasks if t["id"]==args.question)
        items,_,names,merge=packet(base.read(args.data/part,t['id']))
        print(json.dumps(dict(n=len(items),sha=rd.digest(items),names=names,merge=merge,
                              a=t["a"],b=t["b"],question=t["question"],hints=hints(t,items) if args.assist else None)))
        for i,x in enumerate(items,1):
            print(i," ".join(x.split()))
    else:
        for b,_,counts in joined(args.data):
            print(b["task"]["id"],counts)
