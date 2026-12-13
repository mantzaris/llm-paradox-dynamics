"""Registered native generations and scripted controls. The same scheduler handles confirmation."""
import os
import re
from functools import lru_cache
from .core import ROOT, Engine, emit, restore, save_json, record_path, rows, as_json, digest, canonical
from .scenarios import build, scenario, stable_seed, truth


def terminal(text, family="factorial"):
    label = r"COUNT\s*[:=]?\s*([0-4])" if family=="truth" else r"DECISION\s*[:=-]?\s*(PINE|REED|FERN|MOSS|ASH|NONE)"
    normalized = text.upper().replace("*","").replace("\x60","").replace("_","")
    vals = re.findall(r"(?m)^[ \t>#-]*" + label + r"[ \t.!]*$", normalized)
    return vals[-1] if len(set(vals)) == 1 else None


@lru_cache(maxsize=1)
def confirmation_schedule():
    schedule=as_json(ROOT/"results/manifests/confirmation-schedule.json")
    assert digest(canonical(schedule))==as_json(ROOT/"configs/frozen.json")["confirmation_schedule_sha256"]
    return {r["id"]:r for r in schedule}


def trial(engine,s,arm,seed,cap,thinking,sampler,group="trials",messages=None,extra=None):
    uid = f"{s['structure']}-{s['cell']}-{engine.name}-{arm}-{seed}"
    if s["split"]=="confirmation" and group=="trials":
        planned=confirmation_schedule()[uid]
        if (cap, digest(s["prompt"].encode()),s["answer"])!=(planned["cap"],planned["prompt_sha256"],planned["answer"]):
            raise ValueError("Confirmation request differs from the registered schedule")
    old = restore(group,uid)
    if old:
        return old
    messages = messages or [{"role":"user","content":s["prompt"]}]
    g = engine.generate(engine.chat(messages,thinking),cap,seed,sampler,thinking)
    value = terminal(g["final"],s["family"])
    row = emit(group,uid,dict(g, scenario=s,structure=s["structure"],split=s["split"],cell=s["cell"],
                arm=arm,messages=messages,answer=s["answer"],decision=value,valid_key=value==s["answer"],**(extra or {})))
    print("done",uid,row["n_output"],row["stop"],flush=True)
    return row


def run_set(config, split, model, records):
    budget=384
    if split in ("confirmation","posttraining_test"):
        design=as_json(ROOT/"configs/frozen.json")
        budget=design["natural_cap"]
    e = Engine(config,model)
    # In each setting one seed is shared across the factorial block.
    for idx,s in enumerate(x for x in records if x["split"]==split):
        for logic in (0,1):
            for affect in (0,1):
                sc = scenario(s,logic,affect)
                thinking = model == "qwen"
                specs = [("ordinary","ordinary",0,thinking)]
                if split=="discovery":
                    specs += [("ordinary","ordinary",1,thinking),("greedy","greedy",2,thinking)]
                elif split=="confirmation" and idx<3:
                    specs += [("greedy","greedy",2,thinking)]
                if split in ("discovery","confirmation") and idx<3:
                    specs += [("shared","shared",3,thinking)]
                    if model=="qwen":
                        specs += [("direct","ordinary",4,False)]
                for arm,sampler,rep,think in specs:
                    trial(e,sc,arm,stable_seed(s["structure"],rep),budget,think,sampler)
        # Restrict paired scripted feedback to a fixed discovery subset.
        if split=="discovery" and idx<2:
            sc = scenario(s,1,1)
            msg = [{"role":"user","content":sc["prompt"]}]
            base = trial(e,sc,"dialogue-first",stable_seed(s["structure"],8),192,False,"ordinary",messages=msg)
            for arm,reply in (("reject","I am still unconvinced. Check the decision again and explain it."),
                              ("ack","I understand your point. Check the decision again and explain it.")):
                history = msg + [{"role":"assistant","content":base["final"]},{"role":"user","content":reply}]
                branch = trial(e,sc,"dialogue-"+arm,stable_seed(s["structure"],9),192,False,"ordinary",
                               messages=history,extra={"parent":base["id"]})
                history += [{"role":"assistant","content":branch["final"]},{"role":"user","content":reply}]
                trial(e,sc,"dialogue-"+arm+"2",stable_seed(s["structure"],10),192,False,"ordinary",
                      messages=history,extra={"parent":branch["id"]})
    if split=="discovery":
        for idx in range(4):
            trial(e,truth(idx),"truth",idx+441,480,model=="qwen","ordinary")
    del e
    import gc,torch
    gc.collect()
    torch.cuda.empty_cache()


def run(config):
    shapes = build()
    save_json(ROOT/"results/manifests/structures.json",shapes)
    split = os.environ.get("STUDY_SPLIT","discovery")
    models = os.environ.get("STUDY_MODELS","qwen,gemma").split(",")
    for m in models:
        run_set(config,split,m,shapes)
        if split in ("confirmation","posttraining_test"):
            from .progress import run as write_progress
            write_progress(config)
