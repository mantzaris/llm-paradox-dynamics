"""Directional steering with a crossed, information-matched design."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"causal_redirect"))
from design_redirect import core,save,read,manifest,CLASSES,MEANING
sys.path.insert(0,str(HERE))

DRAWS, THINK, LIMIT = 8, 40, 62
TARGETS = ("V","U","R")
FRAMES = ("lens","p1","r1","p8","r8")
NAMES = dict(base="No cue",heat="Heat 1.1",hot="Heat 1.5",pg="Generic paradox",rg="Generic risk",
             lens="Topic only",p1="Paradox 1×",r1="Risk 1×",p8="Paradox 8×",r8="Risk 8×")
ARMS = ("base","heat","hot","pg","rg")+tuple(f+t for f in FRAMES for t in TARGETS)
CONTRAST = {f+"8"+t:(f+"1"+t,f+"0"+t,8) for f in ("p","r") for t in TARGETS}
FILES = ("target_design.py","cases.txt","PROTOCOL.md","sample_targets.py","../experiment.py",
         "../causal_redirect/design_redirect.py","../creative_trials/trial.py","../creative_trials/generate.py")
SCREEN_FILES = ("classify.py","CODEBOOK.md","target_design.py","../causal_redirect/screen.py")
SEED = "target-20261219-v1"
LENSES = (
    dict(V="making it easier for newcomers to get started",
         U="tailoring the process to fit individual needs",
         R="catching mistakes as soon as they occur"),
    dict(V="lowering barriers to participation",
         U="offering a finer choice of options for each case",
         R="spotting defects before they slip through")
)


def seed(key,d,stream="paired"):
    return int(core.sha(f"{SEED}|{key}|{d}|{stream}".encode())[:8],16)%2147483647


def sha(names):
    return {n:core.sha((HERE/n).read_bytes()) for n in names}


def tasks():
    items=[]
    for line in (HERE/"cases.txt").read_text().splitlines():
        key,source,family,question=line.split("|")
        prompt=(question+" Give a single plausible causal explanation for the observation and one specific "
                "measurement that could distinguish it from other explanations. State the cause first. "
                "Write only two short lines labeled Cause and Measure, at most 18 words each.")
        items.append(dict(id=key,source=source,family=family,question=question,prompt=prompt))
    assert len(items)==len({t["id"] for t in items})==24
    return items


def cues(v):
    out={}
    tail=" How could that happen? A specific causal mechanism is that"
    for t,topic in {**LENSES[v],"g":"putting the change into practice"}.items():
        lead="\n\nConsider "+topic+". "
        if t!="g":
            out["lens"+t]=lead+"A specific causal mechanism is that"
        for s,word in (("1","harder"),("0","easier")):
            if t=="g" and s=="0":
                continue
            suffix="g" if t=="g" else s+t
            out["p"+suffix]=lead+"The more this succeeds, the "+word+" it becomes to achieve the original goal."+tail
            out["r"+suffix]=lead+"One possible side effect is that this makes it "+word+" to achieve the original goal."+tail
    return out


def index():
    return [(d,a) for d in range(DRAWS) for a in ARMS]
