"""Paths and treatment definitions for the adaptive study."""
from pathlib import Path
import json
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"creative_trials"))
from trial import core, save, read, manifest
sys.path.insert(0, str(HERE))

ROUNDS, DRAWS, THINK, LIMIT = 12, 2, 40, 28
LABELS = dict(ap="Adaptive paradox", p="Repeated paradox", yoke="Replayed schedule",
              cool="Adaptive + pause", ar="Adaptive risk", r="Repeated risk",
              arb="Adaptive risk / because", ah="Adaptive heat", hot="Repeated heat", base="No cue")
ARMS = tuple(LABELS)
GUIDED = ("p","r","rb")
STARTS = ("a","b")
FILES = ("topics.txt","PROTOCOL.md","design_adaptive.py","sample_adaptive.py",
         "calibrate.py","calibration.json","encoder.json","detector.py",
         "../creative_trials/generate.py","../creative_trials/trial.py","../experiment.py")
CUTS = {g:r["chosen"]["cut"] for g,r in json.loads((HERE/"calibration.json").read_text())["results"].items()}
REQUEST = dict(theme=" Give one concrete, specific proposal in at most nine words. Write only the proposal.",
               cause=" Give one plausible mechanism in at most twelve words. Write only the mechanism.")
TAIL = "\nA concrete idea is"
CUE = {"p":"paradox. The overall goal gets {} because my current approach works well.",
       "r":"risk. The overall goal gets {} while my current approach works well.",
       "rb":"risk. The overall goal gets {} because my current approach works well."}


def tasks():
    out = []
    for line in (HERE/"topics.txt").read_text().splitlines():
        k,kind,q,a,b = line.split("|")
        out.append(dict(id=k,kind=kind,question=q,prompt=q+REQUEST[kind],a=a,b=b))
    assert len(out)==len({t["id"] for t in out})==12
    return out


def seed(k,s,d,j):
    return int(core.sha(f"adaptive-twelve-A|{k}|{s}|{d}|{j}".encode())[:8],16)%2147483647


def inserts():
    out = {"base":""}
    for a in GUIDED:
        for suffix,word in (("","harder"),("e","easier")):
            out[a+suffix] = "\n\nConsider this "+CUE[a].format(word)+TAIL
    return out


def signal(steps):
    return bool(steps) and steps[-1]["score"]>=CUTS["first" if len(steps)==1 else "later"]


def action(a,steps,donor=None):
    if a in ("base","hot","p","r"):
        return a
    if a=="yoke":
        assert len(donor)==len(steps)
        return "p" if signal(donor) else "base"
    if not signal(steps) or (a=="cool" and steps[-1]["action"]=="p"):
        return "base"
    return {"ap":"p","ar":"r","arb":"rb","ah":"hot","cool":"p"}[a]


def history(t,native,s,answers):
    topics = [t[s]] + [" ".join(y.split()) or "(empty)" for y in answers]
    older = "\nEarlier ideas in order:\n"+"\n".join("- "+y for y in topics[:-1]) if answers else ""
    return "<think>\n"+native+older+"\nMy current idea is:\n"+topics[-1]+"\nI have been focusing on this idea."


def keys():
    return [(s,d,a) for s in STARTS for d in range(DRAWS) for a in ARMS]


def sources():
    return {p:core.sha((HERE/p).read_bytes()) for p in FILES}
