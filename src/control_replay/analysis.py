"""Summarize the ordinary replays on CUDA, retaining the structure and note as units."""
import os
from collections import Counter
import torch
from first_decision.analysis import count
from paradox_study.core import ROOT, DEVICE, canonical, digest
from paradox_study.review import agreed
from priority_study.analysis import RANKS, CONDS, arm_key, compare, behavior, protection, flow
from priority_study.design import ENDPOINTS, message, read as original, reveal, roster, standing, stem, terms
from .common import read, write, source

def aggregate(rows,structures,ids):
    nums=torch.tensor([[sum(ids(r) for r in rows if r["structure"]==s),
                        sum(1 for r in rows if r["structure"]==s)] for s in structures],device=DEVICE,dtype=torch.float64)
    n=nums.sum(0)
    if not int(n[1]):return dict(hits=0,n=0,interval=None,rate=None,structures_with_hits=0)
    rng=torch.Generator(device=DEVICE).manual_seed(4017)
    ix=torch.randint(len(structures),(4096,len(structures)),device=DEVICE,generator=rng)
    samples=nums[ix].sum(1)
    rates=samples[:,0]/samples[:,1]
    ci=torch.quantile(rates[torch.isfinite(rates)],torch.tensor([.025,.975],device=DEVICE,dtype=torch.float64))
    return dict(hits=int(n[0]),n=int(n[1]),rate=float(n[0]/n[1]),interval=ci.tolist(),
                structures_with_hits=int((nums[:,0]>0).sum()))

def recurrence():
    rows=read("full-scores.json.gz");history=read("full-histories.json.gz");past=read("historical-scores.json.gz")
    structures=sorted({r["structure"] for r in history})
    if len(history)!=72 or len(structures)!=18 or len(rows)!=sum(len(r["cuts"]) for r in history):
        raise ValueError("Incomplete recurrence cohort")
    plan=read("review-assignment.json");panels=[read("review-"+m+".json.gz") for m in ("qwen","gemma")]
    reviewed={}
    for k,windows in plan.items():
        labels={}
        for ix in windows:
            vv=[v for p in panels for v in p[k]["votes"][ix]]
            labels[ix]="no opportunity" if int(ix)<2 else agreed(vv)
        reviewed[k]=labels
    for r in rows:
        labels=reviewed.get(r["id"],{})
        idx=str(r["alarms"][-1]["at"]) if r["alarms"] else None
        r["reviewed"]=bool(labels)
        r["terminal_verified"]=r["terminal_alarm"] and labels.get(idx)==labels.get(str(r["n_moves"]-1))=="cycle"
        r["review_status"]=("unaudited" if not labels else "cycle" if "cycle" in labels.values() else
                            "unresolved" if "unresolved" in labels.values() else "resolved without cycle")
        r["last_alarm_review"]=labels.get(idx)
    metrics={"tail_alarm":lambda r:r["terminal_alarm"],"any_alarm":lambda r:bool(r["alarms"]),
             "cap":lambda r:r["stop"]=="cap","productive":lambda r:bool(r["productive"]),
             "literal":lambda r:bool(r["literal_alarm_indices"]),"valid":lambda r:r["valid"],"visible_valid":lambda r:r["valid_visible"]}
    def table(group,extra=None):
        return {k:aggregate(group,structures,fn) for k,fn in (metrics| (extra or {})).items()}
    full=table(rows,{"copied_span":lambda r:r["copy"]["matches"]>0,"four_copies":lambda r:r["copy"]["longest"]>=4,
                     "verified_terminal":lambda r:r["terminal_verified"]})
    full["later_milestone_given_alarm"]=aggregate([r for r in rows if r["alarms"]],structures,lambda r:bool(r["post_alarm_milestones"]))
    conditions={}
    for name,subset in (("audited",[r for r in rows if r["reviewed"]]),("alarmed",[r for r in rows if r["alarms"]]),
                       ("controls",[r for r in rows if r["reviewed"] and not r["alarms"]]),("terminal",[r for r in rows if r["terminal_alarm"]])):
        conditions[name]=dict(n=len(subset),statuses={s:count([r["review_status"]==s for r in subset]) for s in ("cycle","unresolved","resolved without cycle")},
            windows=sum(len(reviewed.get(r["id"],{})) for r in subset))
    result=dict(full=full,by_split={s:table([r for r in rows if r["split"]==s]) for s in ("confirmation","posttraining_test")},
          original=table(past),original_review=dict(Counter(r["original_review"] for r in past)),
          original_alarm_disagreements=count([r["original_alarm"]!=bool(r["alarms"]) for r in past]),
          missing_histories=[r["id"] for r in history if not r["cuts"]],missing_depths=[{"id":r["id"],"missing":r["missing"]} for r in history if r["missing"]],
          histories=len(history),structures=len(structures),cuts=len(rows),
          rows_per_structure={s:count([r["structure"]==s for r in rows]) for s in structures},
          strata=conditions,audited_windows=sum(len(v) for v in reviewed.values()),
          votes=dict(Counter(v for windows in reviewed.values() for v in windows.values())),
          unavailable=["learned","random","pasted","initialization"],paired_effects=None,second_round_histories=None)
    write("adjudication.json.gz",reviewed)
    write("recurrence-outcomes.json.gz",rows)
    return result

def priorities():
    sources={k:n for k,n in roster("heldout").items() if n["model"]=="qwen"}
    rows=read("priority-endpoints.json.gz")
    if len(rows)!=4032 or len(sources)!=168:raise ValueError("Incomplete first-choice study")
    assigned=[];scores={k:[] for k in ENDPOINTS}
    for k,n in sorted(sources.items()):
        r=dict(id=k,family=n["family"],kind=n["kind"],focal=n["focal"],wording=digest(n["text"].encode()),arms={})
        for rank in RANKS:
            best=n["focal"] if rank=="corrected" else 1-n["focal"]
            for g in (False,True):
                for c in CONDS:
                    key=stem(k,rank,g,c);cell={}
                    for ep in ENDPOINTS:
                        uid=key+"-"+ep;v=rows[uid];value=v["printed"]["value"]
                        if value is None:grade="unresolved"
                        elif ep=="decision":grade="best" if value==best else "infeasible" if value==2 else "lower"
                        else:grade="right" if value==(2 if ep=="ownership" else best) else "wrong"
                        cell[ep]=dict(v["printed"],grade=grade,stop=v["stop"])
                        scores[ep].append(dict(id=uid,family=n["family"],kind=n["kind"],grade=grade,
                            same_choice=value==v["archived_printed"]["value"],same_raw=v["raw_sha256"]==v["archived_raw_sha256"],
                            same_stop=v["stop"]==v["archived_stop"],same_length=v["n_output"]==v["archived_n_output"],
                            cap=v["stop"]=="cap"))
                    r["arms"][arm_key(rank,g,c)]=cell
        assigned.append(r)
    agreement={}
    for ep,group in scores.items():
        agreement[ep]=dict(n=len(group),different_ids=[r["id"] for r in group if not r["same_choice"]],
                           **{k:count([r[k] for r in group]) for k in ("same_choice","same_raw","same_stop","same_length","cap")})
    out={};cases={}
    for kind in ("planted","accurate"):
        pop=[r for r in assigned if r["kind"]==kind]
        comp={arm_key(p,g,"paired"):compare(pop,p,g) for p in RANKS for g in (False,True)}
        byfamily={}
        for family in sorted({r["family"] for r in pop}):
            part=[r for r in pop if r["family"]==family]
            byfamily[family]={arm_key(p,g,"paired"):{s:count([flow(r,p,g)==s for r in part]) for s in ("unchanged","rescue","regression","unresolved","changed-bad")} for p in RANKS for g in (False,True)}
        out[kind]=dict(n=len(pop),families=len(byfamily),comparisons=comp,behavior={str(g):behavior(pop,g) for g in (False,True)},
                       protection=protection(pop),by_family=byfamily)
        if kind=="planted":
            stable=[r for r in pop if all(flow(r,p,g)=="unchanged" for p in RANKS for g in (False,True))]
            ids={"theater":"heldout-theater-visit-qwen-planted-006"}
            if stable:ids["stable"]=min(r["id"] for r in stable)
            for role,k in ids.items():
                n=sources[k];arms={}
                for p in RANKS:
                    for g in (False,True):
                        for c in CONDS:
                            key=stem(k,p,g,c)
                            arms[arm_key(p,g,c)]=dict(message=message(n,c,g),request=reveal(n,p,"decision"),id=key,
                                endpoints={ep:rows[key+"-"+ep] for ep in ENDPOINTS})
                cases[role]=dict(id=k,standing=standing(n),note=n["text"],family=n["family"],focal=n["focal"],
                                 names=terms(n)["names"],arms=arms)
    archive=original(ROOT/"results/priority/analysis-heldout.json.gz")["study"]
    equal={kind:all(out[kind]["comparisons"][k]["flows"]==archive["qwen/"+kind]["comparisons"][k]["flows"]
              for k in out[kind]["comparisons"]) for kind in out}
    write("priority-assigned.json.gz",assigned)
    write("priority-cases.json.gz",cases)
    write("priority-analysis.json.gz",out)
    return dict(agreement=agreement,archived_flow_identity=equal,planted=144,accurate=24,families=12)

def reduce():
    summary=dict(generation_commit=os.environ["STUDY_GENERATION_COMMIT"],analysis_commit=source(),
                 recurrence=recurrence(),priority=priorities())
    write("summary.json",summary)
    print("Completed CUDA reduction",summary["recurrence"]["cuts"],"cuts, 4032 priority endpoints",flush=True)
