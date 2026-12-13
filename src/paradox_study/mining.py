"""Mine bounded on-policy tails on the training split and build exact preference pairs."""
from collections import defaultdict
import re
import torch
from .core import ROOT,DEVICE,Engine,rows,restore,emit,save_json,as_json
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
        val=terminal(r["final"])
        r["key_valid"]=val==r["answer"]
        if r["n_output"]<TRAIN["positions_per_continuation"]:
            continue
        if r["key_valid"]:
            positive.append(["train-tails",r["id"]])
            if r["source"] in ("clean","progressing"):
                clean.append(["train-tails",r["id"]])
        if r["source"] not in ("natural","controlled"):
            continue
        group[(r["parent"],r["source"],r["depth"],r["prefix_sha256"])].append(r)
    pairs=[]
    for (parent,source,depth,prefix),members in group.items():
        good=[r for r in members if r["key_valid"]]
        bad=[r for r in members if not r["key_valid"] and (terminal(r["final"]) is not None or r["stop"]=="eos")]
        ranked=[]
        for g in good:
            for b in bad:
                ratio=max(g["n_output"],b["n_output"])/min(g["n_output"],b["n_output"])
                if ratio<=1.5:
                    ranked.append((ratio,g["id"],b["id"]))
        if ranked:
            ratio,win,lose=min(ranked)
            pairs.append(dict(parent=parent,source=source,depth=depth,chosen=["train-tails",win],
                         rejected=["train-tails",lose],length_ratio=ratio,prefix_sha256=prefix))
    return dict(pairs=pairs,clean=clean,positive=positive,attempted_contexts=len(group),
                attempted_tails=len(rows("train-tails")),separate_sources=True)


def run(config):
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
    data=make_pairs()
    save_json(ROOT/"results/manifests/training-pairs.json",data)
    print("mining finished; contexts, pairs, clean",data["attempted_contexts"],len(data["pairs"]),len(data["clean"]),flush=True)
