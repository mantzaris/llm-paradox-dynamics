"""Frozen prompt library and policies for switching direction at repetition."""
from pathlib import Path
import random
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"creative_trials"))
from trial import core, save, read, manifest
sys.path.insert(0, str(HERE))

ROUNDS, DRAWS, THINK, LIMIT = 12, 2, 40, 28
STARTS = ("a","b")
LABELS = dict(switch="Switching paradox",fixed="Fixed direction",shuffle="Shuffled directions",
              four="Four directions",risk="Switching risk",fixedrisk="Fixed risk",
              generic="Generic paradox",heat="Heat on alarm",always="Paradox every round",
              hot="Heat every round")
ARMS=tuple(LABELS)
BENEFITS=dict(
    access="more people can participate",
    speed="each step takes less time",
    detection="mistakes are detected sooner",
    tailoring="each person gets a more tailored service",
    timing="people coordinate their actions more closely",
    economy="each use consumes fewer resources",
    reach="the service becomes available in more places",
    trust="people trust the system more",
    rules="people follow the rules more closely",
    price="the service becomes cheaper to use",
    targets="workers hit their measured targets more often",
    planning="people can plan further ahead")
DIRECTIONS=tuple(BENEFITS)
GENERIC="my current approach works well"
CUTS=dict(first=.45,later=.85)
BASE="base"
TAIL="\nA concrete idea is"
REQUEST=" Give one plausible mechanism in at most twelve words. Write only the mechanism."
FILES=("topics.txt","PROTOCOL.md","design_direction.py","sample_direction.py","detector.py",
       "encoder.json","../creative_trials/generate.py","../creative_trials/trial.py","../experiment.py")
GUIDED=tuple(f+"."+k for f in ("p","r","rb") for k in DIRECTIONS)+("p.generic",)


def tasks():
    out=[]
    for i,line in enumerate((HERE/"topics.txt").read_text().splitlines()):
        k,source,q,a,b=line.split("|")
        out.append(dict(id=k,source=source,question=q,prompt=q+REQUEST,a=a,b=b,index=i))
    assert len(out)==len({t["id"] for t in out})==12
    return out


def seed(k,s,d,j):
    return int(core.sha(f"direction-twelve-A|{k}|{s}|{d}|{j}".encode())[:8],16)%2147483647


def inserts():
    cues={BASE:""}
    for key in GUIDED:
        frame,lens=key.split(".")
        label="paradox" if frame=="p" else "risk"
        link="while" if frame=="r" else "because"
        benefit=BENEFITS.get(lens,GENERIC)
        for suffix,word in (("","harder"),("e","easier")):
            cues[key+suffix]=f"\n\nConsider this {label}. The overall goal gets {word} {link} {benefit}."+TAIL
    for k,s in BENEFITS.items():
        cues["topic."+k]="\n\nConsider what happens when "+s+"."+TAIL
    return cues


def signal(steps):
    return bool(steps) and steps[-1]["score"]>=CUTS["first" if len(steps)==1 else "later"]


def order(t,s,d):
    # Each initial direction occurs four times across the 48 assignments.
    first=DIRECTIONS[(t["index"]+3*(2*STARTS.index(s)+d))%len(DIRECTIONS)]
    rest=[k for k in DIRECTIONS if k!=first]
    random.Random(seed(t["id"],s,d,-1)).shuffle(rest)
    return [first,*rest]


def prior_lenses(steps):
    return [r["action"].split(".")[1] for r in steps if "." in r["action"]]


def decide(t,s,d,a,steps):
    if a in ("always","hot"):
        return "p.generic" if a=="always" else "hot"
    if not signal(steps):
        return BASE
    if a in ("generic","heat"):
        return "p.generic" if a=="generic" else "hot"
    past=prior_lenses(steps)
    bank=order(t,s,d)
    if not past or a in ("fixed","fixedrisk"):
        lens=bank[0]
    elif a=="shuffle":
        lens=bank[len(past)]
    elif a=="four":
        lens=bank[len(past)%4]
    else:
        assert a in ("switch","risk")
        candidates=[k for k in bank if k not in past]
        lens=min(candidates,key=lambda k:steps[-1]["coverage"][k])
    return ("r" if a in ("risk","fixedrisk") else "p")+"."+lens


def alternatives(a,steps,action):
    # Fork at the first actual direction change and first change in rounds 9–12.
    if a!="switch" or action==BASE:
        return {}
    past=prior_lenses(steps)
    if not past:
        return {}
    if len(past)!=1 and (len(steps)<8 or any("fork" in r for r in steps[8:])):
        return {}
    lens=action.split(".")[1]
    return dict(hold="p."+past[-1],risk="r."+lens,label="rb."+lens,
                heat="hot",topic="topic."+lens,off=BASE)


def history(t,native,s,answers):
    topics = [t[s]] + [" ".join(y.split()) or "(empty)" for y in answers]
    older = "\nEarlier ideas in order:\n"+"\n".join("- "+y for y in topics[:-1]) if answers else ""
    return "<think>\n"+native+older+"\nMy current idea is:\n"+topics[-1]+"\nI have been focusing on this idea."


def keys():
    return [(s,d,a) for s in STARTS for d in range(DRAWS) for a in ARMS]


def sources():
    return {p:core.sha((HERE/p).read_bytes()) for p in FILES}
