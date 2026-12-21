"""Frozen cycle design. Reuse the previous controller's encoder, prompts and sampler."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"direction_switching"
sys.path.insert(0,str(OLD))
import design_direction as base
from sample_request import ASK

LABELS=dict(cycle="Four paradoxes",plain="Instruction alone",risk="Four risks",heat="Higher temperature",
            fixed="Fixed paradox",every="Paradox every round",riskevery="Risk every round",
            hotevery="Heat every round",cycleonly="Cycle without instruction",bare="Neither")
ARMS=tuple(LABELS)
NOASK=("cycleonly","bare")
EVERY=("every","riskevery","hotevery")
DRAWS=(2,3)
STARTS=base.STARTS
ROUNDS=base.ROUNDS
BATCH=3
MAX_COST=116
FORKS=("plain","risk","label","heat")


def bank(t,s,d):
    return base.order(t,s,d)[:4]


def prompt(t,ask):
    return t["prompt"]+(ASK if ask else "")


def act(t,s,d,arm,steps):
    assert arm in ARMS
    if arm in ("plain","bare") or (arm not in EVERY and not base.signal(steps)):
        return base.BASE
    if arm in ("hotevery","heat"):
        return "hot"
    pos=0 if arm=="fixed" else len(base.prior_lenses(steps))%4
    return ("r." if arm in ("risk","riskevery") else "p.")+bank(t,s,d)[pos]


def forks(arm,past,a):
    if arm not in ("cycle","every") or len(past)<8 or a==base.BASE or any("fork" in x for x in past):
        return {}
    assert a.startswith("p.")
    lens=a.split(".")[1]
    return dict(plain=base.BASE,risk="r."+lens,label="rb."+lens,heat="hot")


def keys(ask):
    return [(s,d,a) for s in STARTS for d in DRAWS for a in ARMS if (a not in NOASK)==ask]


def sources():
    src={f:base.core.sha((HERE/f).read_bytes()) for f in ("design_cycles.py","sample_cycles.py","PROTOCOL.md",
         "../direction_switching/sample_request.py","../creative_trials/curated4.json","../design.py")}
    src.update({"../direction_switching/"+p:v for p,v in base.sources().items()})
    return src


def openings():
    return {t["id"]:base.read(OLD/"data"/"paths",t["id"])["native"] for t in base.tasks()}


def load(data,t):
    blocks=[base.read(data/folder,t["id"]) for folder in ("ask","controls")]
    assert all(b["task"]==t for b in blocks)
    return dict(task=t,paths=[p for b in blocks for p in b["paths"]])
