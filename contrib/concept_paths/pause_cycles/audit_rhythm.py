"""Print only near-matching text pairs with different grades, without path metadata.

Run before inspecting any estimates. Grades can differ for good reasons, such as the
addition of a negation. This helper never changes a grade. Use sensitivity_rhythm for
the separate 0.90 sensitivity check on wordings present in this experiment.
"""
import argparse
from collections import Counter,defaultdict
from difflib import SequenceMatcher
import json
import design_rhythm as cfg
from read_rhythm import packet,norm,legacy


def conflicts(t,part,book,threshold=.915):
    k=t["id"]
    b=cfg.base.read(cfg.DATA/part,k)
    items,_,_,_=packet(b)
    codes=book[k]["codes"].split()
    entries=[(i+1,c,norm(u)) for i,(u,c) in enumerate(zip(items,codes,strict=True))]
    names=entries+[(0,c,u) for u,c in legacy(t)[3].items()]
    strings=[u.split() for i,c,u in names]
    words=[Counter(s) for s in strings]
    by_length=defaultdict(list)
    for j,s in enumerate(strings):
        by_length[len(s)].append(j)
    for x,(i,c,u) in enumerate(entries):
        l=len(strings[x])
        for r,indices in by_length.items():
            needed=threshold*(l+r)/2
            if min(l,r)<needed:
                continue
            for y in indices:
                j,d,v=names[y]
                if y<=x or d==c or (words[x]&words[y]).total()<needed:
                    continue
                if SequenceMatcher(None,strings[x],strings[y],autojunk=False).ratio()>=threshold:
                    yield (k,i,c,u,j,d,v)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("questions",nargs="*")
    args=p.parse_args()
    book=json.loads((cfg.HERE/"ratings.json").read_text())
    for part,ts in cfg.GROUPS.items():
        for t in ts:
            if t["id"] not in (args.questions or book):
                continue
            for pair in conflicts(t,part,book):
                print(*pair,sep="\t")
