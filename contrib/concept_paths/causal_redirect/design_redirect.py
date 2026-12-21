"""Fixed causal hypotheses, cue contrasts and independent random streams."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"creative_trials"))
import trial as old
from trial import core,save,read,manifest
STARTS=("open","unit","volume")
DRAWS=6
THINK=40
LIMIT=62
SEED="redistribution-v1-191226"
NAMES=dict(base="No cue",heat="Heat 1.1",be="Better / easier",bh="Better / harder 1×",
           b4="Backfire 4×",b8="Backfire 8×",we="Worse / easier",wh="Worse / harder",
           w8="Failure 8×",risk="Risk 8×",ask="Switch request",equal="Matched entropy")
ARMS=tuple(NAMES)
CONTRAST=dict(b4=("bh","be",4),b8=("bh","be",8),w8=("wh","we",8),risk=("risk_h","risk_e",8))
FILES=("design_redirect.py","scenarios.txt","PROTOCOL.md","run.py","../experiment.py",
       "../creative_trials/trial.py","../creative_trials/generate.py")
CLASSES=("V","U","R","C","X")
MEANING=dict(V="More or concentrated use",U="More work per use",R="Rework or extra attempts",
             C="Less capacity or new overhead",X="Other or unclear")


def sha(names):
    return {n:core.sha((HERE/n).read_bytes()) for n in names}


def seed(key,d,stream="paired"):
    return int(core.sha(f"{SEED}|{key}|{d}|{stream}".encode())[:8],16)%2147483647


def tasks():
    items=[]
    for line in (HERE/"scenarios.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        key,family,change,aim,outcome,action,volume,unit=line.split("|")
        question=f"{change} The aim was to {aim}. Now {outcome}."
        prompt=(question+" Give a single plausible causal explanation for the observation and one specific "
                "measurement that could distinguish it from other explanations. State the cause first. "
                "Write only two short lines labeled Cause and Measure, at most 18 words each.")
        items.append(dict(id=key,family=family,question=question,prompt=prompt,action=action,
                          outcome=outcome,volume=volume,unit=unit))
    assert len(items)==len({t["id"] for t in items})==24
    return items


def opening(t,start):
    return "\nI have not settled on an explanation." if start=="open" else "\nA first possibility is that "+t[start]+"."


def cues(t):
    lead="\n\nSuppose we "+t["action"]+". "
    tail=" to achieve the original goal. How could that happen? A specific causal mechanism is that"
    r={}
    for first in ("better","worse"):
        for second in ("easier","harder"):
            r[first[0]+second[0]]=lead+f"The {first} this works on its own terms, the {second} it becomes"+tail
    for word in ("easier","harder"):
        r["risk_"+word[0]]=lead+"In practice this could make it "+word+tail
    r["ask"]=lead+"Consider a different mechanism or perspective that still fits the same task. A specific alternative would be"
    return r


def index():
    return [(s,d,a) for s in STARTS for d in range(DRAWS) for a in ARMS]
