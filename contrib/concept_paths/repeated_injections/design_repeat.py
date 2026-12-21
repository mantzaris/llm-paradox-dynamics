"""Paths and treatment definitions for the eight-round study."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"creative_trials"))
from trial import core, save, read, manifest
sys.path.insert(0, str(HERE))

ROUNDS, DRAWS, THINK, LIMIT = 8, 2, 40, 28
ARMS = ("base","hot","p","r","rb","once","match","cue","ask","both")
LABELS = {"base":"No cue", "hot":"Temperature 1.5", "p":"Repeated paradox 8×",
          "r":"Risk · while 8×", "rb":"Risk · because 8×", "once":"Paradox once",
          "match":"Matched heat", "cue":"Matched paradox 1×",
          "ask":"Avoid repeats", "both":"Avoid + paradox 8×"}
GUIDED = ("p","r","rb","both")
STARTS = ("a","b")
FILES = ("topics.txt","PROTOCOL.md","design_repeat.py","sample_repeat.py",
         "../creative_trials/generate.py","../creative_trials/trial.py","../experiment.py")
REQUEST = " Give one concrete, specific proposal in at most nine words. Write only the proposal."
ASK = "Choose a different relevant theme. Avoid every theme already listed."
TAIL = "\nA concrete idea is"
CUE = {"p":"paradox. The overall goal gets {} because my current approach works well.",
       "r":"risk. The overall goal gets {} while my current approach works well.",
       "rb":"risk. The overall goal gets {} because my current approach works well."}


def tasks():
    out = []
    for line in (HERE/"topics.txt").read_text().splitlines():
        k,q,a,b = line.split("|")
        out.append(dict(id=k,question=q,prompt=q+REQUEST,a=a,b=b))
    assert len(out)==len({t["id"] for t in out})==12
    return out


def seed(k,s,d,j):
    return int(core.sha(f"eight-rounds-A|{k}|{s}|{d}|{j}".encode())[:8],16)%2147483647


def inserts():
    out = {"base":"", "ask":"\n\n"+ASK+TAIL}
    for a in GUIDED:
        extra = ASK+"\n" if a=="both" else ""
        template = extra+"Consider this "+CUE["p" if a=="both" else a]
        for suffix,word in (("","harder"),("e","easier")):
            out[a+suffix] = "\n\n"+template.format(word)+TAIL
    return out


def policy(a,j):
    if a=="once":
        return "p" if j==0 else "base"
    return {"hot":"base","match":"base","cue":"p"}.get(a,a)


def history(t,native,s,answers):
    topics = [t[s]] + [" ".join(y.split()) or "(empty)" for y in answers]
    older = "\nEarlier ideas in order:\n"+"\n".join("- "+y for y in topics[:-1]) if answers else ""
    return "<think>\n"+native+older+"\nMy current idea is:\n"+topics[-1]+"\nI have been focusing on this idea."


def keys():
    return [(s,d,a) for s in STARTS for d in range(DRAWS) for a in ARMS]


def sources():
    return {p:core.sha((HERE/p).read_bytes()) for p in FILES}
