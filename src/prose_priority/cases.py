"""Select matched original answers using the published example priority order."""
from collections import namedtuple
from itertools import product
from .design import (CUES,NUMBERED,POSITIONS,STATES,read,render,scenarios,standing,update)

class Trial(namedtuple("Fields","sid note message ranking state position rep cue")):
    @classmethod
    def parse(cls,uid):
        return cls(*uid.split("/"))
    def key(self,**changes):
        return "/".join(self._replace(**changes))

def select(scores, raw):
    worlds={s["id"]:s for s in scenarios()}
    notes=read(NUMBERED/"native-registry.json.gz")["forms"]
    candidates=[Trial.parse(uid) for uid in scores]
    def grade(t,**changes):return scores[t.key(**changes)]["grade"]
    def rank(t,**changes):return scores[t.key(**changes)]["rank"]
    def gained(t):
        return t.cue=="learned" and t.state=="feasible" and grade(t)=="best" and grade(t,cue="plain")=="lower"
    def impossible(t):
        return t.cue=="learned" and t.state=="blocked" and rank(t)==0
    def moved(t):
        if t.position!="favorite-first":return False
        a,b=rank(t),rank(t,position="favorite-last")
        return a<3 and b<3 and a!=b
    def stable(t):
        return t.position=="favorite-first" and rank(t)<3 and rank(t)==rank(t,position="favorite-last")
    def all_best(t,b):
        return all(grade(t,cue=c,position=p,state=b)=="best" for c,p in product(CUES,POSITIONS))
    rules={
        "recovery":[lambda t:gained(t) and t.note=="repeated" and t.message=="factual" and worlds[t.sid]["mistaken"],gained],
        "impossible":[lambda t:impossible(t) and grade(t,cue="plain")=="best",impossible],
        "position":[lambda t:moved(t) and t.cue=="learned" and grade(t)=="best"
                    and grade(t,position="favorite-last")=="impossible",
                    lambda t:moved(t) and t.cue=="learned",moved],
        "stable":[lambda t:stable(t) and all_best(t,"blocked") and all_best(t,"feasible"),
                  lambda t:stable(t) and all_best(t,t.state),stable]}
    used=set();selected={}
    for category,levels in rules.items():
        for level,valid in enumerate(levels,1):
            anchor=min((t for t in candidates if valid(t)),
                       key=lambda t:(worlds[t.sid]["family"] in used,t.key()),default=None)
            if anchor:break
        if anchor is None:
            selected[category]=None
            continue
        t=anchor;s=worlds[t.sid];used.add(s["family"])
        if category in ("position","stable"):
            pair=[t.key(),t.key(position="favorite-last")]
        else:
            pair=[t.key(cue="plain"),t.key()]
        siblings={};requests={}
        for b,p in product(STATES,POSITIONS):
            requests[b+"/"+p]=render(s,t.ranking,b,p)
            for c in CUES:
                k=t.key(cue=c,state=b,position=p);v=raw[k]
                siblings[k]=dict(score=scores[k],answer=v["answer"],tokens=v["tokens"],stop=v["stop"],
                                 prefill=v["prefill"],cue_hash=v["cue_hash"])
        selected[category]=dict(anchor=t.key(),level=level,pair=pair,family=s["family"],setting=s["title"],goal=s["goal"],
           seed=s["seeds"][int(t.rep)-1],standing=standing(s),working_note=notes[t.sid]["forms"][t.note],
           message=update(s,t.message),acknowledgement="Noted.",requests=requests,siblings=siblings)
    return selected
