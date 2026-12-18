"""Paired endpoint accounting with the published whole-family resamples on one GPU."""
from collections import Counter
from itertools import product
import os
import torch
from control_replay.common import source
from paradox_study.core import DEVICE,data_root
from prose_priority.analysis import FamilyIntervals,coordinates,planes
from prose_priority.checks import require
from prose_priority.design import CUES,POSITIONS,STATES,digest,read,save
from prose_priority.evidence import GRADES
from .design import ORIGINAL,REFERENCE,RESULTS,cell_key
from .evidence import reconstruction,select_examples

def division_interval(ci,closed,early):
    def sampled(x):return x.long().sum(1)[ci.draws].sum(1)
    den=sampled(early)
    num=sampled(closed)
    valid=den!=0
    return dict(estimate=closed.sum().item()/early.sum().item(),draws=int(valid.sum().item()),
                zero_denominator=int((~valid).sum().item()),interval=torch.quantile(num[valid].double()/den[valid],ci.quantiles).tolist())

def comparisons(ci,old,new):
    values={}
    for state,pos in product(STATES,POSITIONS):
        for metric in ("favorite","best"):
            selected=0 if metric=="favorite" or state=="feasible" else 1
            diffs=[]
            endpoints={}
            for label,ranks in (("72",old),("256",new)):
                plain=ranks[pos,state,"plain"]
                learned=ranks[pos,state,"learned"]
                diffs.append((learned==selected).long()-(plain==selected).long())
                result=ci.compare(plain,learned,lambda a:a==selected)
                result["net_n"]=int(diffs[-1].sum().item())
                endpoints[label]=result
            change=diffs[1]-diffs[0]
            after=ci.measure(change)
            after["net_n"]=int(change.sum().item())
            values["/".join((state,pos,metric))]=dict(endpoints=endpoints,change=after)
            if metric=="favorite" and ((state,pos)==("feasible",POSITIONS[0]) or (state,pos)==("blocked",POSITIONS[1])):
                sign=1 if state=="feasible" else -1
                early,late=(v*sign for v in diffs)
                closed=early-late
                info=ci.measure(closed)
                info.update(net_n=int(closed.sum().item()),early_n=int(early.sum().item()),late_n=int(late.sum().item()),
                            fraction_closed=division_interval(ci,closed,early))
                values["/".join((state,pos,metric))]["closure"]=info
    return values

def cell_counts(ranks,state):
    best=0 if state=="feasible" else 1
    counts=[(ranks==best),(ranks<3)&(ranks!=best)&~((ranks==0)&(state=="blocked")),
            (ranks==0)&(state=="blocked"),ranks==3,ranks==4]
    out={g:int(v.sum().item()) for g,v in zip(GRADES,counts)}
    require(sum(out.values())==2304,"Decisions per cell")
    return dict(counts=out,n=2304,favorite=int((ranks==0).sum().item()),rates={g:v/2304 for g,v in out.items()})

def disposition(keys,old,new,suffixes):
    counts=Counter(new[k]["grade"] for k in keys)
    stops=Counter(suffixes[k]["stop"] for k in keys)
    return dict(n=len(keys),new={g:counts[g] for g in GRADES},stops={t:stops[t] for t in ("eos","cap")},
                original={g:sum(old[k]["grade"]==g for k in keys) for g in ("no explicit choice","ambiguous")},
                families=len({k.split("/")[0].rsplit("-",1)[0] for k in keys}))

def condensed(obj):
    return {k:v for k,v in obj.items() if k not in ("by_family","family_seeds")}

def analyze():
    folder=data_root()/"products"
    gen=os.environ["STUDY_GENERATION_COMMIT"]
    run=read(folder/"telemetry/prose-continuation-evaluate.json")
    require(run["status"]=="complete" and run["source"]==gen,"Sealed generation")
    original,extended,texts,suffixes,raw=reconstruction(folder)
    families,table=coordinates()
    old,_=planes(original,table);new,_=planes(extended,table)
    ci=FamilyIntervals(families)
    freeze=read(ORIGINAL/"bootstrap.json.gz")
    multiplicity=torch.zeros_like(ci.draws).scatter_add_(1,ci.draws,torch.ones_like(ci.draws))
    require(families==freeze["families"] and torch.equal(multiplicity,torch.tensor(freeze["weights"],device=DEVICE)),
            "Exact 10,000 original paired family resamples")
    events=comparisons(ci,old,new)
    cells={}
    for state,pos,cue in product(STATES,POSITIONS,CUES):
        key="/".join((state,pos,cue))
        keys=[k for k in suffixes if cell_key(k)==key]
        cells[key]={"72":cell_counts(old[pos,state,cue],state),"256":cell_counts(new[pos,state,cue],state),
                    "continuations":disposition(keys,original,extended,suffixes)}
    dispositions={c:disposition([k for k in suffixes if k.endswith("/"+c)],original,extended,suffixes) for c in CUES}
    short={}
    for k,data in events.items():
        line=dict(endpoints={t:condensed(x) for t,x in data["endpoints"].items()},change=condensed(data["change"]))
        if "closure" in data:line["closure"]=condensed(data["closure"])
        short[k]=line
    save(folder/"paired-estimates.json.gz",events)
    save(folder/"endpoints.json.gz",{k:[v["rank"],extended[k]["rank"]] for k,v in original.items()})
    save(folder/"rescored.json.gz",{k:extended[k] for k in suffixes})
    save(folder/"examples.json.gz",select_examples(original,extended,texts,suffixes,raw))
    save(folder/"summary.json",dict(reference=REFERENCE,generation=gen,analysis=source(),roster=read(RESULTS/"registration.json")["roster_sha256"],
         assigned=len(original),continued=len(suffixes),carried=len(original)-len(suffixes),families=len(families),draws=len(ci.draws),
         weights_sha256=digest((ORIGINAL/"bootstrap.json.gz").read_bytes()),cells=cells,by_cue=dispositions,comparisons=short,
         unicode_split=sum(v["boundary_split"] for v in texts.values())))
    print("Verified both endpoints for",len(original),"trials and",len(suffixes),"joined continuations",flush=True)
