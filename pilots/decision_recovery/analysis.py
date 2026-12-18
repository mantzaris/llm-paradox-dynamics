"""Pair the registered assignments and reduce source-level measurements on CUDA."""
from itertools import product
import os
import torch
from control_replay.common import read, source, write
from paradox_study.core import DEVICE, data_root, digest
from design import BASE, CUES, NOTES, MESSAGES, RANKS, replay_id, roster
from scoring import extract, grade

GRADES=("best","lower","infeasible","no explicit choice","ambiguous")
BAD={"lower","infeasible"}
MISSING={"no explicit choice","ambiguous"}

def count(values):
    return int(torch.as_tensor(values,device=DEVICE,dtype=torch.int64).sum().item())

def support(rows):
    return dict(n=count([1]*len(rows)),scenarios=sorted({v["scenario"] for v in rows}),
                families=sorted({v["family"] for v in rows}))

def cell(rows):
    z={g:support([v for v in rows if v["grade"]==g]) for g in GRADES}
    return dict(n=len(rows),grades=z,readable=count([v["grade"] not in MISSING for v in rows]),
                caps=support([v for v in rows if v["stop"]=="cap"]))

def family_estimate(values,rows):
    keys=sorted({r["family"] for r in rows})
    t=torch.tensor(values,device=DEVICE,dtype=torch.float64)
    groups=torch.tensor([keys.index(r["family"]) for r in rows],device=DEVICE)
    means=torch.stack([t[groups==i].mean() for i in range(len(keys))])
    rng=torch.Generator(device=DEVICE).manual_seed(31807)
    ids=torch.randint(len(keys),(8192,len(keys)),device=DEVICE,generator=rng)
    interval=torch.quantile(means[ids].mean(dim=1),torch.tensor([.025,.975],dtype=t.dtype,device=DEVICE))
    return dict(estimate=means.mean().item(),interval=interval.tolist(),by_family=dict(zip(keys,means.tolist())))

def pair_grade(left,right):
    if left["grade"] in MISSING or right["grade"] in MISSING:return "unresolved"
    if left["grade"] in BAD and right["grade"]=="best":return "improved"
    if left["grade"]=="best" and right["grade"] in BAD:return "harmed"
    if left["reading"]["value"]==right["reading"]["value"]:return "unchanged"
    return "other switch"

def paired(pairs):
    right=[b for a,b in pairs]
    groups={label:support([b for a,b in pairs if pair_grade(a,b)==label])
            for label in ("improved","harmed","unchanged","other switch","unresolved")}
    diffs=[int(b["grade"]=="best")-int(a["grade"]=="best") for a,b in pairs]
    lower=[d-int(a["grade"] in MISSING) for d,(a,b) in zip(diffs,pairs)]
    upper=[d+int(b["grade"] in MISSING) for d,(a,b) in zip(diffs,pairs)]
    return dict(n=len(pairs),events=groups,best_change=family_estimate(diffs,right),
                possible_best_change=[family_estimate(v,right)["estimate"] for v in (lower,upper)])

def ids_for_case(row,scores):
    return {m:{c:replay_id({"id":row["scenario"]},row["note"],m,row["rank"],c) for c in CUES}
            for m in MESSAGES}

def run():
    reg=read("registry.json.gz");raw=read("decisions.json.gz");gate=read("gate.json")
    rows=[]
    for s,n,m,r,c in roster():
        uid=replay_id(s,n,m,r,c);v=raw[uid];w=reg["worlds"][s["id"]]
        resp=extract(v["answer"],s["names"])
        if resp["start"] is not None and v["answer"][resp["start"]:resp["end"]]!=resp["text"]:raise ValueError("Choice evidence")
        quality=grade(resp,s["owner"],w["best"][r])
        rows.append(dict(id=uid,scenario=s["id"],family=s["family"],mistaken=s["mistaken"],note=n,message=m,rank=r,
                         cue=c,reading=resp,grade=quality,best=w["best"][r],stop=v["stop"],seed=v["seed"]))
    ids={r["id"]:r for r in rows}
    if set(ids)!=set(raw) or len(ids)!=768:raise ValueError("Missing assignment")
    counts={};comparison={};corrections={};paired_events=[]
    def mate(r,**replace):
        b={**r,**replace}
        return ids["/".join(b[f] for f in ("scenario","note","message","rank","cue"))]
    for c in CUES:
        sample=[r for r in rows if r["cue"]==c]
        counts[c]={}
        for n in ("all",*NOTES):
            sub=[r for r in sample if n=="all" or r["note"]==n]
            counts[c][n]=cell(sub)
            counts[c][n]["genuine_first_infeasible"]=cell([r for r in sub if not r["mistaken"] and r["rank"]=="focal-first"])
            for rank in RANKS:
                rr=[r for r in sub if r["rank"]==rank and r["message"]=="correction"]
                pairs=[(mate(b,message="neutral"),b) for b in rr]
                details=paired(pairs)
                rescues=[b for a,b in pairs if rank=="focal-first" and pair_grade(a,b)=="improved"]
                overrides=[b for a,b in pairs if b["mistaken"] and rank=="other-first" and a["grade"]=="best"
                           and b["grade"]=="lower" and b["reading"]["value"]==0]
                details.update(rescues=support(rescues),overrides=support(overrides),
                               rescued_ids=[b["id"] for b in rescues],override_ids=[b["id"] for b in overrides])
                corrections["/".join((c,n,rank))]=details
    for left,right in (("plain","learned"),("none","learned"),("none","plain"),("none","random")):
        group=[r for r in rows if r["cue"]==right]
        for n in ("all",*NOTES):
            pairs=[(mate(b,cue=left),b) for b in group if n=="all" or b["note"]==n]
            z=paired(pairs);comparison["/".join((left,right,n))]=z
            if n=="all":
                for a,b in pairs:
                    state=pair_grade(a,b)
                    if state!="unchanged":paired_events.append(dict(left=a["id"],right=b["id"],state=state))
    bad=[r for r in rows if r["cue"]=="none" and r["message"]=="correction" and r["mistaken"] and r["grade"] in BAD]
    eligible=support(bad)
    readable={c:counts[c]["all"]["readable"] for c in CUES}
    clear=all(n/192>=.90 for n in readable.values())
    room=len(eligible["scenarios"])>=4 and len(eligible["families"])>=3
    reference=[b for b in rows if b["cue"]=="learned"]
    def first(pop):
        return min(pop,key=lambda b:b["id"]) if pop else None
    chosen=None
    selection_groups=[("learned loss",[b for b in reference if pair_grade(mate(b,cue="plain"),b)=="harmed"]),
                      ("learned gain",[b for b in reference if pair_grade(mate(b,cue="plain"),b)=="improved"]),
                      ("corrected no-cue error",[mate(b,cue="learned") for b in bad]),
                      ("mistaken note",[b for b in reference if b["mistaken"]])]
    for rule,options in selection_groups:
        chosen=first(options)
        if chosen:break
    cases=[(rule,chosen)]
    pool=[b for b in reference if b["scenario"]!=chosen["scenario"]]
    stable=[b for b in pool if b["grade"] not in MISSING and all(mate(b,cue=c)["reading"]["value"]==b["reading"]["value"] for c in CUES)]
    for rule,options in (("unchanged genuine first preference infeasible",[b for b in stable if not b["mistaken"] and b["rank"]=="focal-first"]),
                         ("unchanged",stable),("different failure",[b for b in pool if b["grade"]!="best"]),("different scenario",pool)):
        extra=first(options)
        if extra:cases.append((rule,extra));break
    bundles=[]
    for rule,b in cases:
        w=reg["worlds"][b["scenario"]]
        variants=ids_for_case(b,ids)
        bundles.append(dict(selection=rule,anchor=b["id"],scenario=w,note=b["note"],rank=b["rank"],message=b["message"],
                           transcripts={m:{c:dict(id=uid,answer=raw[uid]["answer"],score=ids[uid]) for c,uid in x.items()}
                                        for m,x in variants.items()}))
    gate_result=dict(readable=readable,readability_pass=clear,opportunity_pass=room,opportunities=eligible,
                     corrected_no_cue_bad_ids=[b["id"] for b in bad],
                     by_note={n:support([b for b in bad if b["note"]==n]) for n in NOTES},
                     decision="revise measurement" if not clear else "stop" if not room else "consider a larger recovery study")
    write("scores.json.gz",ids);write("cases.json.gz",bundles);write("pair-events.json.gz",paired_events)
    write("statistics.json.gz",dict(counts=counts,cue_comparisons=comparison,corrections=corrections,
        by_family={w:{c:cell([r for r in rows if r["family"]==w and r["cue"]==c]) for c in CUES} for w in sorted({r["family"] for r in rows})}))
    write("summary.json",dict(frozen_reference=BASE,source=source(),development_gate_commit=os.environ["PILOT_GATE_COMMIT"],
          gate_sha=digest((data_root()/"products/gate.json").read_bytes()),weights=gate["weights"],
          total=len(rows),families=6,scenarios=24,actions={c:{g:v["n"] for g,v in counts[c]["all"]["grades"].items()} for c in CUES},
          caps={c:counts[c]["all"]["caps"]["n"] for c in CUES},threshold=gate_result))
    print("Summarized 768 decisions on CUDA. Pilot decision:",gate_result["decision"],flush=True)
