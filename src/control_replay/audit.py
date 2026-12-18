"""Passive recurrence measurement and blinded review of ordinary continuations."""
import csv
import gzip
import json
import os
import re
from pathlib import Path

import torch
from paradox_study.core import ROOT, DEVICE, as_json, canonical, digest, emit, restore
from paradox_study.detect import Encoder, evaluate, prepare
from paradox_study.pilot import terminal
from paradox_study.review import Reviewer
from .common import CFG, read, source, verified, write

def normalize(text):
    return " ".join(text.split()).casefold()

def copies(span, tokens):
    if not span or len(tokens)<len(span):
        return dict(matches=0,longest=0)
    words=torch.tensor(tokens,device=DEVICE)
    pattern=torch.tensor(span,device=DEVICE)
    matches=(words.unfold(0,len(span),1)==pattern).all(1)
    starts=matches.nonzero().flatten().tolist()
    run={}
    for i in reversed(starts):
        run[i]=1+run.get(i+len(span),0)
    return dict(matches=len(starts),longest=max(run.values(),default=0))

def measurement(encoder, cal, event, offset, key):
    moves,sim=prepare(encoder,event)
    a,p=evaluate(moves,sim,cal["threshold"],cal["window"])
    first=next((i for i,m in enumerate(moves) if m["start"]>=offset),len(moves))
    alarms=[x for x in a if x["at"]>=first]
    productive=[x for x in p if x["at"]>=first]
    flags=[i for i,x in enumerate(alarms) if normalize(moves[x["at"]]["text"])==normalize(moves[x["at"]-x["lag"]]["text"])]
    late=alarms[-1]["at"] if alarms else None
    new=[dict(move=i,tags=x["new"]) for i,x in enumerate(moves) if late is not None and i>late and x["new"]]
    raw=event["raw"]; _,closed,final=raw[offset:].partition("</think>")
    decision=terminal(final if closed else "",event["scenario"]["family"])
    # A decoded end-of-turn symbol may share the line with the printed decision.
    visible=re.sub(r"(?:<\|im_end\|>|<\|endoftext\|>)+\s*$","",final) if closed else ""
    visible_decision=terminal(visible,event["scenario"]["family"])
    return dict(id=key,structure=event["scenario"]["structure"],cell=event["scenario"]["cell"],
                split=event["scenario"]["split"],raw_sha256=digest(raw.encode()),offset=offset,
                first_continuation_move=first,n_moves=len(moves),alarms=alarms,productive=productive,
                literal_alarm_indices=flags,post_alarm_milestones=new,stop=event["stop"],
                terminal_alarm=event["stop"]=="cap" and any(x["at"]>=len(moves)-4 for x in alarms),
                valid=decision==event["answer"],decision=decision,visible_decision=visible_decision,
                valid_visible=visible_decision==event["answer"],answer=event["answer"],
                n_output=event["n_output"],cap=event["cap"]),moves

def scored(profile):
    return read(profile+"-scores.json.gz")

def historical(encoder,cal):
    rows=[]
    with (ROOT/"results/metrics/trials.csv").open() as stream:
        trials=[x for x in csv.DictReader(stream) if x["model"]=="qwen" and x["arm"]=="ordinary"
                and x["split"] in ("confirmation","posttraining_test")]
    root=Path(os.environ["STUDY_ORIGINAL_DATA"])/"trials"
    if len(trials)!=72:raise ValueError("Original ordinary cohort")
    for trial in trials:
        path=root/(trial["id"]+".json.gz")
        packet=path.read_bytes()
        if digest(packet)!=path.with_suffix(".sha256").read_text().strip():raise ValueError("Original shard checksum")
        row=json.loads(gzip.decompress(packet))
        if row["id"]!=trial["id"] or digest(row["raw"].encode())!=trial["raw_sha256"]:
            raise ValueError("Original text differs from frozen Git evidence")
        m,_=measurement(encoder,cal,row,0,row["id"])
        m.update(original_review=trial["status"],original_alarm=trial["alarm"]=="True",original_correct=trial["correct"]=="True")
        rows.append(m)
    write("historical-scores.json.gz",rows)

def sample_for_review(rows):
    by_id={r["id"]:r for r in rows}
    positives=sorted(k for k,r in by_id.items() if r["alarms"])
    negatives={k for k,r in by_id.items() if not r["alarms"] and r["n_moves"]>0}
    selected={}
    def add(k,pos,reason):
        selected.setdefault(k,{}).setdefault(str(pos),[]).append(reason)
    for k in positives:
        row=by_id[k]
        add(k,row["alarms"][0]["at"],"first alarm")
        add(k,row["alarms"][-1]["at"],"last alarm")
        if row["terminal_alarm"]:add(k,row["n_moves"]-1,"terminal alarm audit")
        if negatives:
            def distance(uid):
                alt=by_id[uid]
                return (row["structure"]!=alt["structure"],row["cell"]!=alt["cell"],
                        abs(row["depth"]-alt["depth"]),digest(canonical([k,uid])))
            ctrl=min(negatives,key=distance);negatives.remove(ctrl)
            add(ctrl,by_id[ctrl]["n_moves"]-1,"matched control for "+k)
    for structure in sorted({r["structure"] for r in rows}):
        group=[k for k in negatives if by_id[k]["structure"]==structure]
        if group:
            k=min(group,key=lambda v:digest(canonical(["control",v])))
            add(k,by_id[k]["n_moves"]-1,"additional structure control")
    return selected

def score(profile):
    encoder=Encoder()
    cal=as_json(ROOT/"results/manifests/calibration.json")["chosen"]
    rows=[];windows={}
    for parent in read(profile+"-histories.json.gz"):
        row=verified("histories",parent["id"])
        for p in parent["cuts"]:
            key=p["id"];tail=verified("continuations",key)
            sc=row["scenario"]
            event=dict(raw=tail["combined"],model="qwen",thinking=True,scenario=sc,answer=row["answer"],
                       stop=tail["stop"],cap=tail["cap"],n_output=tail["n_output"])
            m,moves=measurement(encoder,cal,event,tail["offset"],key)
            m.update(depth=p["depth"],cut=p["cut"],parent=parent["id"],seed=tail["seed"],
                     prefix_sha=tail["prefix_sha"],gen_sha256=tail["raw_sha256"],
                     copy=copies(row["tokens"][p["begin"]:p["cut"]],tail["tokens"]))
            rows.append(m);windows[key]=dict(raw=event["raw"],scenario=sc,moves=moves)
    write(profile+"-scores.json.gz",rows)
    if profile=="full":
        plan=sample_for_review(rows)
        write("review-assignment.json",plan)
        write("review-contexts.json.gz",{k:windows[k] for k in plan})
        historical(encoder,cal)
    print("Scored",profile,len(rows),flush=True)

def review(name):
    judge=Reviewer(CFG,name)
    roster=read("review-assignment.json");contexts=read("review-contexts.json.gz")
    evidence={}
    for uid,positions in sorted(roster.items()):
        row=contexts[uid]
        key=uid+"-"+name
        packet=restore("review",key)
        if packet is None:
            votes={}
            for ix in positions:
                votes[ix]=[judge.window(row,row,int(ix),"onset",reverse) for reverse in (False,True)]
            packet=emit("review",key,dict(votes=votes,revision=judge.e.revision,parent=uid,reviewer=name,
                                           rubric_sha256=digest(judge.rubric.encode()),device=str(DEVICE)))
        if packet["parent_source_commit"]!=source() or set(packet["votes"])!=set(positions):
            raise ValueError("Reviewer source or audit roster changed")
        evidence[uid]=dict(votes=packet["votes"],reviewer=name,revision=packet["revision"],rubric_sha256=packet["rubric_sha256"])
    write("review-"+name+".json.gz",evidence)
    print("Blinded review",name,len(evidence),flush=True)
