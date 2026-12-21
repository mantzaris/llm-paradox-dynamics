"""Matched breaks using the two previously sampled sets of questions."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "paradox_pauses"
sys.path.insert(0, str(OLD))
import design_pauses as previous
from design_pauses import base, parent

FAMILIES = ("p", "r", "t")
ENDS = ("all", "stop", "resume", "skip")
ARMS = ("plain",) + tuple(f+"_"+s for f in FAMILIES for s in ENDS)
LABELS = {"p":"Paradox", "r":"Amplified risk", "t":"Higher temperature"}
TITLES = {"all":"Continuous", "stop":"Stop after eight", "resume":"Resume alternation",
          "skip":"Skip round 9 only"}
REF = ("plain", "p_all", "p_stop", "p_resume", "r_all", "t_all")
BATCH = 3
LIMIT = previous.MAX_COST
DATA = HERE / "data"
GROUPS = dict(previous.groups())


def draws(part):
    return previous.DRAWS if part == "fresh" else parent.DRAWS


def keys(part):
    return [(s,d,a) for s in previous.STARTS for d in draws(part) for a in ARMS]


def direction(t,s,d,arm,j):
    """j is zero based. 'skip' retains the original round-specific benefit."""
    assert arm in ARMS and 0 <= j < 12
    if arm == "plain":
        return base.BASE
    family,ending = arm.split("_")
    if j >= 8:
        if ending == "stop" or (ending == "skip" and j == 8):
            return base.BASE
        if ending == "resume":
            if j in (8,10):
                return base.BASE
            j = {9:8,11:9}[j]
    return "hot" if family == "t" else family+"."+parent.bank(t,s,d)[j%4]


def sources():
    files = ["PROTOCOL.md","design_controls.py","sample_controls.py",
             "../paradox_pauses/data/fresh/manifest.json","../paradox_pauses/data/prior/manifest.json",
             "../paradox_pauses/ratings.json","../novelty_cycles/ratings.json"]
    return {f:base.core.sha((HERE/f).read_bytes()) for f in files} | {
        "../paradox_pauses/"+k:v for k,v in previous.sources().items()}


def provenance(part):
    out = {}
    for t in GROUPS[part]:
        k = t["id"]
        folders = [OLD/"data"/part]
        if part == "prior":
            folders.append(previous.OLD/"data"/"ask")
        out[k] = [(f/(k+".sha256")).read_text().strip() for f in folders]
    return out


def started(part,t):
    k = t["id"]
    b = base.read(OLD/"data"/part,k)
    assert b["task"] == t
    def index(x):
        return {(p["start"],p["draw"],p["arm"]):p["steps"] for p in x["paths"]}
    old = index(b)
    if part == "prior":
        other = base.read(previous.OLD/"data"/"ask",k)
        for field in ("task","native","prompt"):
            assert other[field] == b[field], field
        old.update(index(other))
    names = dict(plain="plain",p_all="continuous",p_resume="resume",p_stop="stop",
                 r_all="riskall" if part=="fresh" else "riskevery",
                 t_all="heatall" if part=="fresh" else "hotevery")
    paths = []
    for s,d,a in keys(part):
        source = a if a in REF else a[0]+"_all"
        n = 12 if a in REF else 9 if a=="p_skip" else 8
        if a=="p_skip":
            source = "p_stop"
        rows = old[s,d,names[source]][:n]
        assert len(rows)==n
        assert all(r["action"]==direction(t,s,d,a,j) for j,r in enumerate(rows))
        paths.append(dict(start=s,draw=d,arm=a,steps=[{x:y for x,y in r.items() if x!="fork"} for r in rows]))
    return dict(b,paths=paths)


def job(t,p,j):
    s,d = p["start"],p["draw"]
    return ((t["id"],s,d),tuple(r["text"] for r in p["steps"][:j]),direction(t,s,d,p["arm"],j))


def pending(blocks,j):
    known,targets = {},{}
    for b in blocks:
        for p in b["paths"]:
            k = job(b["task"],p,j)
            if len(p["steps"])>j:
                r = p["steps"][j]
                assert known.setdefault(k,r)==r
            else:
                assert len(p["steps"])==j
                targets.setdefault(k,[]).append(p)
    return known,targets


def batch_jobs(keys,limit=LIMIT):
    chunk,cost = [],0
    for key in keys:
        count = 1+int(key[2] in base.GUIDED)
        if cost+count>limit:
            yield chunk
            chunk,cost = [],0
        chunk.append(key)
        cost += count
    if chunk:
        yield chunk
