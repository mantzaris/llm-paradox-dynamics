"""Single-card engine, immutable raw archives and compact portable outputs."""
import gc
import gzip
import json
from pathlib import Path
import torch
from paradox_study.core import DEVICE, Engine, as_json, atomic, canonical, data_root, device_used, digest, emit, gpu, restore, rows, save_json
from revisit.readers import Reader
from .design import OUT, ROOT, SPEC

CONFIG = {**as_json(ROOT/"configs/study.json"), **{k:SPEC[k] for k in ("context","allocation_bytes","ceiling_bytes")}}

def clear():
    gc.collect()
    torch.cuda.empty_cache()
    device_used(CONFIG)

def write(name, data):
    if name.endswith(".gz"):
        atomic(OUT/name,gzip.compress(canonical(data),compresslevel=8,mtime=0))
    else:
        save_json(OUT/name,data)

def target(r):
    return restore("targets",r["id"])

def generate(split, only_model=None):
    from .design import schedule
    schedule_rows=schedule(split)
    if split=="confirmation":
        from .registration import check_gate
        check_gate()
    group=[r for r in schedule_rows if not only_model or r["model"]==only_model]
    for m in SPEC["models"]:
        todo=[r for r in group if r["model"]==m and not target(r)]
        if not todo: continue
        e=Engine(CONFIG,m)
        for i,r in enumerate(todo):
            prefix=e.chat([{"role":"user","content":r["prompt"]}],m=="qwen")
            budget=SPEC["confirmation_cap"] if split=="confirmation" else SPEC["cap"]
            gen=e.generate(prefix,budget,r["seed"],thinking=m=="qwen")
            emit("targets",r["id"],dict(gen,task=r,split=split,structure=r["structure"]))
            if i%6==0: print("target",i+1,"/",len(todo),r["id"],gen["stop"],gen["n_output"],flush=True)
        del e
        clear()
    acquired=[target(r) for r in group]
    name="acquisition-"+split+("-"+only_model if only_model else "")+".json"
    write(name,dict(device=str(DEVICE),count=len(acquired),records=[
        dict(id=x["id"],sha256=x["raw_sha256"],tokens=x["n_output"],stop=x["stop"],model=x["model"],
             device=x["device"],peak=x["peak_reserved_bytes"],device_bytes=x["device_used_bytes"],cache=x["cache_tensors_checked"])
        for x in acquired]))
