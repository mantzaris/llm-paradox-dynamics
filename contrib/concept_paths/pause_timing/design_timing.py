"""Branch after selected interventions, keeping the full matched history and random stream."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"pause_controls"
sys.path.insert(0,str(OLD))
import design_controls as previous
from design_controls import base,parent,GROUPS,FAMILIES,LABELS,draws,batch_jobs

DATA=HERE/"data"
BREAKS=(2,4,6,8,10)
FOLLOW=6
ROUNDS=max(BREAKS)+FOLLOW
STARTS=previous.previous.STARTS
BATCH=4
LIMIT=116
ARMS=("plain",)+tuple(f+"_"+str(n) for f in FAMILIES for n in ("all",*BREAKS))
REF=("plain",)+tuple(f+"_"+s for f in FAMILIES for s in ("all","8"))


def cutoff(arm):
    assert arm in ARMS
    return ROUNDS if arm=="plain" or arm.endswith("_all") else int(arm.split("_")[1])


def length(arm):
    return min(ROUNDS,cutoff(arm)+FOLLOW)


def keys(part):
    return [(s,d,a) for s in STARTS for d in draws(part) for a in ARMS]


def direction(t,s,d,arm,j):
    assert 0<=j<length(arm)
    if arm=="plain" or j>=cutoff(arm):
        return base.BASE
    f=arm[0]
    return "hot" if f=="t" else f+"."+parent.bank(t,s,d)[j%4]


def sources():
    files=("PROTOCOL.md","design_timing.py","sample_timing.py","../pause_controls/ratings.json",
           "../pause_controls/data/fresh/manifest.json","../pause_controls/data/prior/manifest.json")
    return {p:base.core.sha((HERE/p).read_bytes()) for p in files} | {
        "../pause_controls/"+k:v for k,v in previous.sources().items()}


def provenance(part):
    return {t["id"]:(OLD/"data"/part/(t["id"]+".sha256")).read_text().strip() for t in GROUPS[part]}


def started(part,t):
    b=base.read(OLD/"data"/part,t["id"])
    assert b["task"]==t
    old={(p["start"],p["draw"],p["arm"]):p["steps"] for p in b["paths"]}
    paths=[]
    for s,d,a in keys(part):
        source="plain" if a=="plain" else a[0]+("_stop" if cutoff(a)==8 else "_all")
        n=12 if a in REF else cutoff(a)
        rows=old[s,d,source][:n]
        assert len(rows)==n and all(r["action"]==direction(t,s,d,a,j) for j,r in enumerate(rows))
        paths.append(dict(start=s,draw=d,arm=a,steps=rows))
    return dict(b,paths=paths)


def job(t,p,j):
    s,d=p["start"],p["draw"]
    return ((t["id"],s,d),tuple(r["text"] for r in p["steps"][:j]),direction(t,s,d,p["arm"],j))


def pending(blocks,j):
    known,targets={},{}
    for b in blocks:
        for p in b["paths"]:
            if j>=length(p["arm"]):
                assert len(p["steps"])==length(p["arm"])
                continue
            k=job(b["task"],p,j)
            if len(p["steps"])>j:
                r=p["steps"][j]
                assert known.setdefault(k,r)==r
            else:
                assert len(p["steps"])==j
                targets.setdefault(k,[]).append(p)
    return known,targets
