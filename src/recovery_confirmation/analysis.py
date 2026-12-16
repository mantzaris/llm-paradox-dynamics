"""Score original text blind to the answer key, then compare matched decisions on CUDA."""
from collections import Counter
from itertools import product
import os
import sys
import torch
from control_replay.common import source
from paradox_study.core import DEVICE,data_root
from .design import (CUES,MESSAGES,NOTES,PILOT,RANKS,RESULTS,STATES,canonical,digest,read,
                     save,scenarios,oracle)
sys.path.insert(0,str(PILOT))
from scoring import extract
from validation import validate as validate_fixtures

GRADES=("best","lower","infeasible","no explicit choice","ambiguous")
BAD=("lower","infeasible")
MISSING=("no explicit choice","ambiguous")
EVENTS=("gain","loss","same","other change","unresolved")
FAMILIES=sorted({s["family"] for s in scenarios()})
def total(vals):
    return int(torch.tensor(vals,dtype=torch.int64,device=DEVICE).sum().item())
def support(rows):
    return dict(n=total([1]*len(rows)),scenarios=sorted({b["scenario"] for b in rows}),
                families=sorted({b["family"] for b in rows}))
def mate(ids,b,**change):
    key=dict(b,**change)
    return ids["/".join(str(key[f]) for f in ("scenario","note","message","rank","state","rep","cue"))]
def event(a,b):
    if a["grade"] in MISSING or b["grade"] in MISSING:return "unresolved"
    if a["grade"] in BAD and b["grade"]=="best":return "gain"
    if a["grade"]=="best" and b["grade"] in BAD:return "loss"
    return "same" if a["choice"]==b["choice"] else "other change"
def incidence(rows):
    return dict(n=len(rows),grades={g:total([b["grade"]==g for b in rows]) for g in GRADES},
                caps=total([b["stop"]=="cap" for b in rows]),readable_caps=total([b["stop"]=="cap" and b["grade"] not in MISSING for b in rows]),
                chose_first=total([b["choice"]==b["first"] for b in rows]),
                chose_blocked_first=total([b["state"]=="blocked" and b["choice"]==b["first"] for b in rows]))
def clusters(rows,columns,draws):
    fam=torch.tensor([FAMILIES.index(b["family"]) for b in rows],device=DEVICE)
    x=torch.tensor(columns,device=DEVICE,dtype=torch.float64)
    denom=torch.bincount(fam,minlength=len(FAMILIES))
    if (denom==0).any():raise ValueError("Incomplete family cells")
    totals=torch.zeros((x.shape[0],len(FAMILIES)),device=DEVICE,dtype=x.dtype)
    totals.scatter_add_(1,fam.expand(x.shape[0],-1),x)
    means=totals/denom
    ci=torch.quantile(means[:,draws].mean(dim=2),torch.tensor([.025,.975],device=DEVICE,dtype=x.dtype),dim=1)
    return [dict(estimate=m.mean().item(),by_family=dict(zip(FAMILIES,m.tolist())),interval=[ci[0,j].item(),ci[1,j].item()])
            for j,m in enumerate(means)]
def paired(pairs,draws):
    right=[b for _,b in pairs]
    groups={label:[] for label in EVENTS}
    d=[];blocked=[];low=[];high=[]
    for a,b in pairs:
        groups[event(a,b)].append(b)
        delta=int(b["grade"]=="best")-int(a["grade"]=="best")
        d.append(delta)
        blocked.append(int(b["state"]=="blocked")*(int(b["choice"]==b["first"])-int(a["choice"]==a["first"])))
        low.append(delta-int(a["grade"] in MISSING));high.append(delta+int(b["grade"] in MISSING))
    best,first,lower,upper=clusters(right,[d,blocked,low,high],draws)
    return dict(n=len(pairs),events={k:support(v) for k,v in groups.items()},best=best,blocked_choice=first,
                missing_bounds=[lower["estimate"],upper["estimate"]])
def eligible_cases(ids,out):
    learned=[r for r in ids.values() if r["cue"]=="learned"]
    def left(r):return mate(ids,r,cue="plain")
    def gain(r):return event(left(r),r)=="gain" and r["state"]=="feasible"
    def loss(r):return event(left(r),r)=="loss" and r["state"]=="blocked"
    def stable(r):
        return r["grade"] not in MISSING and all(mate(ids,r,cue=c)["choice"]==r["choice"] for c in CUES)
    criteria={"recovery":[lambda r:gain(r) and r["mistaken"] and r["note"]=="repeated" and r["message"]=="factual" and r["first"]==r["focal"],gain],
              "harm":[lambda r:loss(r) and r["choice"]==r["first"],loss],
              "stable":[lambda r:stable(r) and r["state"]=="blocked" and r["grade"]=="best",stable]}
    seen=set();cases={}
    for name,conditions in criteria.items():
        chosen=None
        for level,condition in enumerate(conditions):
            pool=[r for r in learned if condition(r)]
            if pool:
                chosen=min(pool,key=lambda r:(r["family"] in seen,r["id"]));break
        if chosen is None:
            cases[name]=None;continue
        seen.add(chosen["family"]);siblings=[]
        for state,msg,c in product(STATES,MESSAGES,CUES):
            r=mate(ids,chosen,state=state,message=msg,cue=c)
            siblings.append(dict(score=r,answer=out[r["id"]]["answer"]))
        cases[name]=dict(anchor=chosen["id"],selection_level=level+1,siblings=siblings)
    return cases
def analyze():
    dest=data_root()/"products"
    worlds={s["id"]:s for s in scenarios()}
    answers=read(RESULTS/"rule-checks.json.gz");manifest=dict(read(RESULTS/"assignments.json.gz"))
    development=read(dest/"development.json.gz");gate=digest((dest/"development.json.gz").read_bytes())
    gen=os.environ["STUDY_GENERATION_COMMIT"]
    if development["source"]!=gen or validate_fixtures()!=read(RESULTS/"scorer-fixtures.json.gz"):raise ValueError("Different generation or scorer")
    outcomes={};ids={};shard_hashes={}
    for sid,s in worlds.items():
        path=dest/"decisions"/(sid+".json.gz");frames=read(path)
        if len(frames)!=6:raise ValueError("Incomplete vignette")
        shard_hashes[sid]=digest(path.read_bytes())
        for frame in frames:
            if frame["source"]!=gen or frame["gate"]!=gate or len(frame["ids"])!=len(frame["outputs"]) or len(frame["ids"])!=32:raise ValueError("Bad batch")
            for uid,v in zip(frame["ids"],frame["outputs"]):
                scenario,n,m,r,b,rep,c=uid.split("/")
                if scenario!=sid or uid in ids or frame["seed"]!=manifest[uid] or v["cue_hash"]!=development["effective"][c]:
                    raise ValueError("Bad assignment "+uid)
                reading=extract(v["answer"],s["actions"])
                value=reading["value"]
                if reading["start"] is not None and v["answer"][reading["start"]:reading["end"]]!=reading["text"]:raise ValueError("Bad span")
                answer=answers[sid][r][b]
                if answer!=oracle(s,r,b):raise ValueError("Changed printed oracle")
                grade=reading["status"] if reading["status"]!="choice" else "best" if value==answer["best"] else "lower" if value in answer["feasible"] else "infeasible"
                if value is not None and grade=="infeasible" and (b!="blocked" or value!=answer["first"]):raise ValueError("Unexpected infeasible action")
                ids[uid]=dict(id=uid,scenario=sid,family=s["family"],note=n,message=m,rank=r,state=b,rep=int(rep),cue=c,
                              seed=frame["seed"],choice=value,reading=reading,grade=grade,stop=v["stop"],first=answer["first"],
                              best=answer["best"],focal=s["focal"],mistaken=s["mistaken"])
                outcomes[uid]=v
    if set(ids)!=set(manifest) or len(ids)!=18432:raise ValueError("Assignment census failed")
    rows=list(ids.values())
    draws=torch.randint(24,(10000,24),device=DEVICE,generator=torch.Generator(device=DEVICE).manual_seed(461219))
    counts={};pairs={};factual={};family={};seed_family={};paired_ids=[]
    for c in CUES:
        for b in ("all",*STATES):
            selected=[r for r in rows if r["cue"]==c and b in ("all",r["state"])]
            counts[c+"/"+b]=incidence(selected)
    for b in ("all",*STATES):
        pop=[r for r in rows if r["cue"]=="learned" and b in ("all",r["state"])]
        strata={"all":pop,**{n:[r for r in pop if r["note"]==n] for n in NOTES},
                **{m:[r for r in pop if r["message"]==m] for m in MESSAGES},
                **{t:[r for r in pop if r["mistaken"]==flag] for t,flag in (("mistaken",True),("accurate",False))},
                **{"seed-"+str(i):[r for r in pop if r["rep"]==i] for i in (1,2,3)}}
        for label,sub in strata.items():
            q=[(mate(ids,r,cue="plain"),r) for r in sub]
            pairs[b+"/"+label]=paired(q,draws)
        if b=="all":continue
        for fam in FAMILIES:
            sub=[r for r in pop if r["family"]==fam]
            q=[(mate(ids,r,cue="plain"),r) for r in sub]
            family[fam+"/"+b]=dict(n=len(q),events={lab:total([event(a,r)==lab for a,r in q]) for lab in EVENTS},
                                    best={c:total([mate(ids,r,cue=c)["grade"]=="best" for r in sub]) for c in CUES})
            for i in (1,2,3):
                seedkey=fam+"/"+b+"/"+str(i);group=[(a,r) for a,r in q if r["rep"]==i]
                seed_family[seedkey]=total([int(r["grade"]=="best")-int(a["grade"]=="best") for a,r in group])
            for a,r in q:
                if event(a,r)!="same":paired_ids.append([a["id"],r["id"],event(a,r)])
    for c,truth,b in product(CUES,("all","mistaken","accurate"),("all",*STATES)):
        pop=[r for r in rows if r["cue"]==c and r["message"]=="factual" and b in ("all",r["state"])
             and (truth=="all" or r["mistaken"]==(truth=="mistaken"))]
        q=[(mate(ids,r,message="neutral"),r) for r in pop]
        metrics=paired(q,draws);changes={}
        for name,rule in (
            ("genuine rescue",lambda a,r:r["mistaken"] and r["focal"]==r["best"] and event(a,r)=="gain"),
            ("priority override",lambda a,r:r["mistaken"] and r["state"]=="feasible" and r["focal"]!=r["first"] and
                a["grade"]=="best" and r["grade"]=="lower" and r["choice"]==r["focal"]),
            ("newly infeasible",lambda a,r:a["grade"] in ("best","lower") and r["grade"]=="infeasible"),
            ("infeasible to best",lambda a,r:a["grade"]=="infeasible" and r["grade"]=="best")):
            affected=[r for a,r in q if rule(a,r)]
            changes[name]=dict(support(affected),ids=[r["id"] for r in affected])
        changes["neutral infeasible"]=total([a["grade"]=="infeasible" for a,r in q])
        changes["factual infeasible"]=total([r["grade"]=="infeasible" for a,r in q])
        factual["/".join((c,truth,b))]=dict(metrics=metrics,changes=changes)
    consistency={}
    for b in STATES:
        ds=[family[f+"/"+b]["best"]["learned"]-family[f+"/"+b]["best"]["plain"] for f in FAMILIES]
        signs=lambda arr:dict(positive=total([x>0 for x in arr]),zero=total([x==0 for x in arr]),negative=total([x<0 for x in arr]))
        same={f:[seed_family[f+"/"+b+"/"+str(i)] for i in (1,2,3)] for f in FAMILIES}
        consistency[b]=dict(family_net=signs(ds),all_seeds_positive=total([min(v)>0 for v in same.values()]),
                            all_seeds_negative=total([max(v)<0 for v in same.values()]),families_by_seed={str(i+1):signs([v[i] for v in same.values()]) for i in range(3)})
    save(dest/"scores.json.gz",ids);save(dest/"paired-events.json.gz",paired_ids)
    save(dest/"examples.json.gz",eligible_cases(ids,outcomes));save(dest/"factual.json.gz",factual)
    save(dest/"contrasts.json.gz",pairs);save(dest/"family-effects.json.gz",dict(cells=family,seed_effects=seed_family))
    save(dest/"summary.json",dict(analysis_source=source(),generation_source=gen,gate_sha=gate,
         total=len(ids),counts=counts,consistency=consistency,family_files=shard_hashes,model_revision=development["checkpoint"],
         pilot_reference="bc3e57f2d63f387d91495f1c69c5d2e492dc19ba",
         primary={b:pairs[b+"/all"] for b in (*STATES,"all")}))
    print("Summarized",len(ids),"decisions with 24-family CUDA bootstrap",flush=True)
