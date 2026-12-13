"""Common held-out prompts and cuts for every recovery and regularization arm."""
import gc
import torch
from peft import PeftModel
from .core import ROOT,DEVICE,Engine,as_json,rows,restore,emit,data_root,save_json,audit_model
from .scenarios import stable_seed
from .fork import selected,cuts,next_turn,COMMON
from .cues import CUES
from .mining import TRAIN,task_item,total_value
from .pilot import terminal


def frames(config):
    e=Engine(config,"qwen")
    base=[r for r in rows("trials") if r["split"]=="posttraining_test" and r["model"]=="qwen" and r["arm"]=="ordinary"]
    structures=sorted({r["structure"] for r in base})
    if not structures:
        raise ValueError("Missing untouched test cohort")
    for i,s in enumerate(structures):
        for condition,cell in (("fresh","11" if i%2 else "00"),("clean","00")):
            row=next(r for r in base if r["structure"]==s and r["cell"]==cell)
            sc=row["scenario"]
            text=sc["prompt"]
            if condition=="clean":
                text=text[:text.index("Check the options,")]+COMMON
            ids=e.chat([{"role":"user","content":text}],False)
            emit("evalframes",f"{s}-{condition}",dict(parent=row["id"],scenario=sc,structure=s,cell=cell,
                 split="posttraining_test",condition=condition,prefix=ids,history_ids=[],at=-1,pre=0,cut=0,depth="prompt",
                 source=condition,cue="",cap=384 if condition=="fresh" else TRAIN["eval_cap"],seed=stable_seed("eval",s,condition)))
    parents,frame=selected("posttraining_test","qwen",{"natural":6,"progressing":6,"controlled":6})
    used=[]
    for source,row,d,_ in parents:
        ms=cuts(e,source,row,d,frame["matched_targets"])
        if not ms:continue
        if len(ms)==2 and source!="natural":
            ms=[ms[int(row["structure"][1:])%2]]
        for m in ms:
            uid=f"{row['structure']}-{source}-{m['depth']}"
            hist=m["P"]+m["span"]
            ids=next_turn(e,row,hist,COMMON)
            emit("evalframes",uid,dict(parent=row["id"],scenario=row["scenario"],structure=row["structure"],cell=row["cell"],
                 split="posttraining_test",condition=source,prefix=ids,history_ids=hist,at=m["at"],pre=m["pre"],cut=m["cut"],
                 depth=m["depth"],source=source,cue=COMMON,cap=TRAIN["eval_cap"],seed=stable_seed("eval",uid)))
            used.append(uid)
    for i in range(6):
        sc=task_item(i,"posttraining_test")
        sc.update(family="ledger",cell="ledger")
        ids=e.chat([{"role":"user","content":sc["prompt"]}],False)
        emit("evalframes",sc["structure"]+"-task",dict(parent=None,scenario=sc,structure=sc["structure"],cell="ledger",
             split="posttraining_test",condition="unrelated",prefix=ids,history_ids=[],at=-1,pre=0,cut=0,depth="prompt",source="unrelated",
             cue="",cap=96,seed=stable_seed("eval",sc["structure"])))
    save_json(ROOT/"results/manifests/evaluation-frame.json",dict(native_trial_ids=[r["id"] for r in base],frames=[r["id"] for r in rows("evalframes")],
              conditional_eligibility=frame,conditional_frame_ids=used))
    del e;gc.collect();torch.cuda.empty_cache()


def evaluate(config,arm,seed):
    e=Engine(config,"qwen")
    if arm not in ("base","cue"):
        e.model=PeftModel.from_pretrained(e.model,data_root()/"fits"/f"{arm}-{seed}",is_trainable=False)
        e.model.eval();audit_model(e.model)
    best=as_json(ROOT/"results/manifests/cue-choice.json")["qwen"]["best"]
    for frame in rows("evalframes"):
        uid=f"{arm}-{seed}-{frame['id']}"
        if restore("evaluation",uid):continue
        ids=frame["prefix"]
        cue=frame["cue"]
        if arm=="cue" and frame["condition"] in ("natural","progressing","controlled"):
            row=restore("trials",frame["parent"])
            cue=CUES[best];ids=next_turn(e,row,frame["history_ids"],cue)
        gen=e.generate(ids,frame["cap"],frame["seed"],"ordinary",False)
        task=frame["scenario"]
        key=total_value(gen["final"]) if frame["condition"]=="unrelated" else terminal(gen["final"])
        fields={k:frame[k] for k in ("parent","scenario","structure","cell","split","condition","history_ids","at","pre","cut","depth","source")}
        emit("evaluation",uid,dict(gen,**fields,frame=frame["id"],fit=arm,fit_seed=seed,arm=arm,
                  cue=cue,answer=task["answer"],decision=key,valid_key=key==task["answer"]))
    print("held-out evaluation",arm,seed,flush=True)
    del e;gc.collect();torch.cuda.empty_cache()


def run(config):
    frames(config)
    evaluate(config,"base",0);evaluate(config,"cue",0)
    for fit in rows("fit"):
        if fit["status"]=="fit":
            evaluate(config,fit["arm"],fit["seed"])
