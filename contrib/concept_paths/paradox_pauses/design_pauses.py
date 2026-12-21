"""Schedules for the pause study. Reuse the same onset insertion and sampler."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"novelty_cycles"
sys.path.insert(0,str(OLD))
import design_cycles as parent
from design_cycles import base

DRAWS=(4,5)
STARTS=parent.STARTS
ROUNDS=12
BATCH=3
MAX_COST=116
PLANS=dict(alt="P-"*6,continuous="P"*12,plain="-"*12,risk="R-"*6,heat="T-"*6,
           reverse="-P"*6,blocks="PP--"*3,riskall="R"*12,heatall="T"*12,
           resume="P"*8+"-P-P",stop="P"*8+"----")
LABELS=dict(alt="Alternating paradox",continuous="Continuous paradox",plain="Instruction alone",
            risk="Alternating risk",heat="Alternating heat",reverse="Pause first",blocks="Two on, two off",
            riskall="Continuous risk",heatall="Continuous heat",resume="Eight, then alternate",stop="Eight, then pause")
ARMS=tuple(PLANS)
LATE=("continuous","resume","stop")
assert ARMS==tuple(LABELS) and all(len(x)==ROUNDS for x in PLANS.values())


def tasks():
    out=[]
    for i,line in enumerate((HERE/"questions.txt").read_text().splitlines()):
        k,title,q,a,b=line.split("|")
        out.append(dict(id=k,title=title,question=q,prompt=q+base.REQUEST,a=a,b=b,index=i))
    assert len(out)==len({t["id"] for t in out})==12
    assert not {t["id"] for t in out}&{t["id"] for t in base.tasks()}
    return out


def keys(old=False):
    return [(s,d,a) for s in STARTS for d in (parent.DRAWS if old else DRAWS)
            for a in (LATE if old else ARMS)]


def action(t,s,d,arm,j,force=False):
    pattern=PLANS[arm]
    symbol=pattern[j]
    if force:
        assert arm=="alt" and j in (9,11) and symbol=="-"
        symbol="P"
    if symbol in "-T":
        return base.BASE if symbol=="-" else "hot"
    n=pattern[:j].count(symbol)
    return symbol.lower()+"."+parent.bank(t,s,d)[n%4]


def fork(arm,j):
    return arm=="alt" and j in (9,11)


def archived(t):
    b=base.read(OLD/"data"/"ask",t["id"])
    reference={(p["start"],p["draw"]):p["steps"] for p in b["paths"] if p["arm"]=="every"}
    paths=[]
    for s,d,a in keys(True):
        rows=reference[s,d]
        clean=[{k:v for k,v in r.items() if k!="fork"} for r in rows]
        if a!="continuous":
            clean=clean[:8]+[rows[8]["fork"]["plain"]]
        paths.append(dict(start=s,draw=d,arm=a,steps=clean))
    return dict(b,paths=paths)


def sources():
    src={f:base.core.sha((HERE/f).read_bytes()) for f in ("PROTOCOL.md","questions.txt","design_pauses.py",
        "sample_pauses.py","../novelty_cycles/sample_cycles.py","../novelty_cycles/design_cycles.py",
        "../novelty_cycles/data/ask/manifest.json")}
    src.update({"../novelty_cycles/"+k:v for k,v in parent.sources().items()})
    return src


def groups():
    return [("fresh",tasks()),("prior",base.tasks())]
