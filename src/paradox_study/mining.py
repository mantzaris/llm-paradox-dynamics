"""Mine bounded on-policy tails on the training split and build exact preference pairs."""
from collections import defaultdict
import re
import os
import torch
from .core import ROOT,DEVICE,Engine,rows,restore,emit,save_json,as_json
from .review import agreed
from .fork import selected,cuts,generate_branch,COMMON
from .scenarios import stable_seed
from .pilot import terminal

TRAIN=as_json(ROOT/"configs/training.json")


def task_item(i,split):
    base=stable_seed("ledger",split,i)
    g=torch.Generator(device=DEVICE).manual_seed(base)
    a,b,c=torch.randint(3,25,(3,),generator=g,device=DEVICE)
    # Count distinct checked arithmetic families in held-out data using different operations.
    if split=="train":
        value=a+2*b-c
        rule=f"A ledger starts with {int(a)} counters, receives two packets of {int(b)}, and spends {int(c)}."
    else:
        value=2*a+b-c
        rule=f"Two shelves each hold {int(a)} counters. Add a bag of {int(b)} and take away {int(c)}."
    prompt=rule+" Give the remaining count. Start with TOTAL and the integer on its own line. Explain the arithmetic."
    return dict(prompt=prompt,answer=str(int(value)),structure=("U" if split=="train" else "V")+f"{i:02}",split=split)


def total_value(text):
    match=re.search(r"(?im)^\s*[*#]*TOTAL\s*[:=]?\s*(-?\d+)[\s.*]*$",text)
    return match.group(1) if match else None


def make_pairs():
    group=defaultdict(list);clean=[];positive=[]
    for r in rows("train-tails"):
        dynamics=restore("dynamics-train-tails",r["id"])
        judges=[restore("quality-train-tails",r["id"]+"-"+m) for m in ("qwen","gemma")]
        if not dynamics or not all(judges):
            raise ValueError("Training tail is missing its frozen evaluation")
        r["outcome"]=agreed([v for judge in judges for v in judge["outcome"]])
        val=terminal(r["final"])
        r["key_valid"]=val==r["answer"]
        r["positive"]=r["key_valid"] and r["outcome"] not in ("invalid","recurrent")
        if val is not None and not r["key_valid"]:
            r["negative"]="incorrect decision"
        elif val is None and r["stop"]=="eos":
            r["negative"]="ended without mandatory decision"
        elif val is None and any(s in ("relapse","recurrent") for s in dynamics["states"]) and r["outcome"]=="recurrent":
            r["negative"]="detector return and four evidence-backed recurrent outcome votes"
        else:r["negative"]=None
        if r["n_output"]<TRAIN["positions_per_continuation"]:
            continue
        if r["positive"]:
            positive.append(["train-tails",r["id"]])
            if r["source"] in ("clean","progressing"):
                clean.append(["train-tails",r["id"]])
        if r["source"] not in ("natural","controlled"):
            continue
        group[(r["parent"],r["source"],r["depth"],r["prefix_sha256"])].append(r)
    pairs=[]
    for (parent,source,depth,prefix),members in group.items():
        good=[r for r in members if r["positive"]]
        bad=[r for r in members if r["negative"]]
        ranked=[]
        for g in good:
            for b in bad:
                ratio=max(g["n_output"],b["n_output"])/min(g["n_output"],b["n_output"])
                if ratio<=1.5:
                    ranked.append((ratio,g["id"],b["id"]))
        if ranked:
            ratio,win,lose=min(ranked)
            winner=next(r for r in good if r["id"]==win)
            loser=next(r for r in bad if r["id"]==lose)
            pairs.append(dict(parent=parent,source=source,depth=depth,chosen=["train-tails",win],
                         rejected=["train-tails",lose],length_ratio=ratio,prefix_sha256=prefix,
                         chosen_review=winner["outcome"],rejected_review=loser["outcome"],rejection_reason=loser["negative"]))
    return dict(pairs=pairs,clean=clean,positive=positive,attempted_contexts=len(group),
                attempted_tails=len(rows("train-tails")),separate_sources=True)


def run(config):
    if os.environ.get("STUDY_MINING_ACTION")=="pairs":
        data=make_pairs()
        save_json(ROOT/"results/manifests/training-pairs.json",data)
        print("verified candidate contexts, pairs, clean",data["attempted_contexts"],len(data["pairs"]),len(data["clean"]),flush=True)
        return
    e=Engine(config,"qwen")
    parents,frame=selected("train","qwen",{"natural":5,"progressing":5,"controlled":8})
    for source,row,d,_ in parents:
        for m in cuts(e,source,row,d,frame["matched_targets"]):
            if source=="progressing" and m["depth"]!="early":
                continue
            draws=TRAIN["candidate_draws"] if source!="progressing" else 2
            for rep in range(draws):
                generate_branch(e,row,m,"mine",rep,m["P"]+m["span"],COMMON,
                                group="train-tails",cap=TRAIN["train_cap"])
        print("mined",source,row["id"],flush=True)
    # Clean supervision is sampled from the same base on original, unmodified training prompts.
    seen=set()
    for row in rows("trials"):
        if row["split"]!="train" or row["model"]!="qwen" or row["arm"]!="ordinary" or row["structure"] in seen:
            continue
        seen.add(row["structure"])
        m=dict(source="clean",depth="prompt",at=-1,begin=0,cut=0,pre=0,P=[],span=[],L="",
               parent=row["id"],structure=row["structure"],model="qwen",source_sha256=row["raw_sha256"])
        for rep in range(3):
            generate_branch(e,row,m,"clean",rep,[],COMMON,group="train-tails",cap=TRAIN["train_cap"])
    for i in range(10):
        sc=task_item(i,"train")
        uid=sc["structure"]+"-task"
        if restore("task-data",uid):continue
        ids=e.chat([{"role":"user","content":sc["prompt"]}],False)
        g=e.generate(ids,96,stable_seed(uid),"ordinary")
        emit("task-data",uid,dict(g,scenario=sc,structure=sc["structure"],split="train",
             answer=sc["answer"],valid_key=total_value(g["final"])==sc["answer"]))
    print("candidate generation finished",len(rows("train-tails")),flush=True)
