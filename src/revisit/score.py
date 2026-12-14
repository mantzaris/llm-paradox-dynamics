"""Register the independent ballots, reconstructable witnesses and keyed calibration."""
from .common import *
from .fixtures import fixtures
from .challenge import challenge
from .atomicity import atomic_questions
from .readers import Reader
from .stance import clauses, phase_one, nomination, interval_question, verdict, pure
from paradox_study.detect import Encoder, prepare, evaluate
from paradox_study.stats import wilson

def baseline(records):
    from transformers import logging
    logging.set_verbosity_error()
    enc=Encoder()
    chosen=as_json(ROOT/"results/manifests/calibration.json")["chosen"]
    for r in records:
        uid=r["id"]
        if restore("baseline",uid):continue
        obj=dict(r)
        if r["split"]=="legacy":
            prev=old("trials",r["legacy_id"])
            obj.update(scenario=prev["scenario"],answer=prev["answer"])
        moves,sim=prepare(enc,obj)
        alarms,prod=evaluate(moves,sim,chosen["threshold"],chosen["window"])
        emit("baseline",uid,dict(moves=moves,alarms=alarms,productive=prod,
            threshold=chosen["threshold"],window=chosen["window"],device=str(DEVICE)))
    del enc
    clear()

def score(records):
    if not records:return
    index={r["id"]:r for r in records}
    units={k:clauses(r) for k,r in index.items()}
    # Shard per reviewer and transcript. No model name or condition flag is shown to judges.
    for name in SPEC["models"]:
        todo=[k for k in index if not restore("stance",k+"-"+name)]
        if not todo:continue
        reviewer=Reader(name)
        for count,k in enumerate(todo,1):
            ballots=reviewer.ballots(phase_one(index[k],units[k]))
            emit("stance",k+"-"+name,dict(parent=k,reviewer=name,ballots=ballots,unit_count=len(units[k]),
                revision=reviewer.engine.revision,device=str(DEVICE),resident=reviewer.engine.meta()))
            if count%24==0:print("clause review",name,count,len(todo),flush=True)
        del reviewer
        clear()
    proposals={};atoms={};first={}
    for k in index:
        first[k]={m:restore("stance",k+"-"+m)["ballots"] for m in SPEC["models"]}
        proposals[k],atoms[k],_=nomination(index[k],units[k],first[k])
    for name in SPEC["models"]:
        todo=[k for k in index if proposals[k] and not restore("atomic",k+"-"+name)]
        if not todo:continue
        reviewer=Reader(name)
        for k in todo:
            questions=[interval_question(index[k],units[k],c) for c in proposals[k]]
            if not restore("interval",k+"-"+name):
                result=reviewer.ballots(questions)
                emit("interval",k+"-"+name,dict(parent=k,reviewer=name,ballots=result,device=str(DEVICE),revision=reviewer.engine.revision))
            ixs=sorted({i for c in proposals[k] for i in range(c["anchors"][0],c["anchors"][-1]+1)})
            extra=reviewer.ballots(atomic_questions(index[k],units[k],ixs))
            emit("atomic",k+"-"+name,dict(parent=k,reviewer=name,ballots=dict(zip(map(str,ixs),extra)),device=str(DEVICE)))
        del reviewer
        clear()
    for k,r in index.items():
        ext={m:(restore("interval",k+"-"+m) or {}).get("ballots",[]) for m in SPEC["models"]}
        atom_votes={m:{int(i):q for i,q in (restore("atomic",k+"-"+m) or {}).get("ballots",{}).items()} for m in SPEC["models"]}
        v=verdict(r,units[k],first[k],proposals[k],atoms[k],ext,atom_votes)
        emit("verdict-v2",k,dict(v,units=units[k],raw_sha256=digest(r["raw"].encode()),device=str(DEVICE)))
    baseline(records)

def summarize_fixtures(records):
    out=[]
    for r in records:
        v=restore("verdict-v2",r["id"])
        original={}
        if r["split"]=="legacy-stops":
            for m in SPEC["models"]:
                previous=old("keyed-reviews",r["id"].removeprefix("original-")+"-"+m)
                original[m]=[w["label"]["choice"] for w in previous["votes"]]
        out.append(dict(id=r["id"],split=r["split"],kind=r["kind"],expected=r["expected"],raw=r["raw"],prompt=r["prompt"],
                        names=r["names"],label=v["label"],screen=v["screen"],original_votes=original,
                        verified_spans=[v["units"][i] for i in v["candidates"][v["positive"]]["anchors"]] if v["positive"] is not None else []))
    groups=[]
    for split in ("development","audit","challenge","legacy-stops"):
        for kind in sorted({x["kind"] for x in out if x["split"]==split}|{"all"}):
            s=[x for x in out if x["split"]==split and (kind=="all" or x["kind"]==kind)]
            n=len(s);tp=sum_gpu(x["expected"] and x["label"]=="verified" for x in s)
            fp=sum_gpu(not x["expected"] and x["label"]=="verified" for x in s)
            pos=sum_gpu(x["expected"] for x in s)
            groups.append(dict(split=split,kind=kind,n=n,positives=pos,verified_positive=tp,verified_negative=fp,
                unresolved=sum_gpu(x["label"]=="unresolved" for x in s),
                sensitivity_interval=wilson(tp,pos) if pos else None,false_positive_interval=wilson(fp,n-pos) if n>pos else None,
                qwen_order_switch=sum_gpu(x["screen"][0]!=x["screen"][1] for x in s),
                gemma_order_switch=sum_gpu(x["screen"][2]!=x["screen"][3] for x in s),
                raw_screen_stall=[sum_gpu(x["screen"][i]=="stall" for x in s) for i in range(4)]))
    a=next(x for x in groups if x["split"]=="challenge" and x["kind"]=="all")
    l=next(x for x in groups if x["split"]=="legacy-stops" and x["kind"]=="all")
    gate=a["verified_positive"]/a["positives"]>=.70 and a["verified_negative"]==0 and l["verified_negative"]==0
    write("validation.json",dict(device=str(DEVICE),passed=gate,groups=groups,cases=out,gate=SPEC["audit_gate"]))

def run():
    if (DIR/"validation.json").exists() and not (DIR/"validation-initial.json").exists():
        write("validation-initial.json",as_json(DIR/"validation.json"))
    records=fixtures()+challenge()
    for r in records:
        emit("fixtures",r["id"],{k:v for k,v in r.items() if k!="id"})
    score(records)
    summarize_fixtures(records)
    if len(rows("legacy"))!=8:raise ValueError("Legacy horizon diagnostics incomplete")
    score(rows("legacy"))
    previous=as_json(DIR/"legacy-replay.json")
    for x in previous:
        v=restore("verdict-v2",x["id"]);b=restore("baseline",x["id"])
        x.update(extended_alarms=len(b["alarms"]),extended_progress_windows=len(b["productive"]),label=v["label"],
                 candidates=len(v["candidates"]),screen=v["screen"],outcome=v["outcome"])
    write("legacy-replay.json",previous)
    print("validation",as_json(DIR/"validation.json")["passed"],flush=True)
