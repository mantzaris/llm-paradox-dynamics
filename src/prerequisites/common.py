"""Single-card research jobs, tamper-evident shards and portable results."""
import contextlib
import gzip
import json
import os
import subprocess
import threading
import time
from pathlib import Path
from paradox_study.core import (DEVICE, Engine, as_json, atomic, canonical, data_root, digest,
                                emit, gpu, restore, rows, save_json)
from detours.runtime import clear
from revisit.readers import Reader
from .design import OUT, ROOT, SPEC, historical, schedule
CONFIG={**as_json(ROOT/"configs/study.json"),**{k:SPEC[k] for k in ("context","allocation_bytes","ceiling_bytes")}}
def write(name,obj):
    if name.endswith(".gz"):
        atomic(OUT/name,gzip.compress(canonical(obj),compresslevel=8,mtime=0))
    else:
        save_json(OUT/name,obj)
def load(path):
    p=Path(path)
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def read(name):
    return load(OUT/name)
def generate(split,model):
    if split=="heldout":
        from .freeze import check
        check()
    tasks=[t for t in schedule(split) if t["model"]==model]
    todo=[t for t in tasks if not restore("targets",t["id"])]
    if todo:
        e=Engine(CONFIG,model)
        for i,t in enumerate(todo):
            ids=e.chat([dict(role="user",content=t["prompt"])],model=="qwen")
            g=e.generate(ids,SPEC["target_cap"],t["seed"],thinking=model=="qwen")
            emit("targets",t["id"],dict(g,task=t,split=split))
            print("acquired",i+1,len(todo),t["id"],g["n_output"],g["stop"],flush=True)
        del e
        clear()
    out={}
    for t in tasks:
        r=restore("targets",t["id"])
        if r["task"]!=t or r["seed"]!=t["seed"] or digest(r["raw"].encode())!=r["raw_sha256"]:
            raise ValueError("Target ancestry mismatch")
        out[t["id"]]={k:r[k] for k in ("raw","raw_sha256","final","model","model_revision","stop","seed","thinking","n_output","cache_tensors_checked","device","device_used_bytes","peak_reserved_bytes","parent_source_commit")}
    write(f"targets-{split}-{model}.json.gz",out)
def records(split):
    if split=="archive":
        book=load(ROOT/"results/detours/transcripts.json.gz")
        from detours.design import schedule as old_schedule
        out=[]
        for t in old_schedule("confirmation"):
            rr=book[t["id"]]
            if digest(rr["raw"].encode())!=rr["raw_sha256"]:raise ValueError("Old text digest")
            out.append(dict(rr,id=t["id"],task=historical(t),split=split,thinking=t["model"]=="qwen"))
        return out
    return [restore("targets",t["id"]) for t in schedule(split)]
def judge(name):
    inst=Reader(name)
    inst.rubric=(ROOT/"prompts/prerequisites/review.txt").read_text().strip()
    return inst
def panel(group, jobs):
    """Each job is (opaque key, questions). Store immutable, counterbalanced ballots."""
    for m in SPEC["models"]:
        todo=[]
        for k,qs in jobs:
            existing=restore(group,k+"-"+m)
            if existing is None:
                todo.append((k,qs))
            elif existing["question_sha"]!=digest(canonical(qs)) or existing["reviewer"]!=m:
                raise ValueError("Cached reviewer inputs differ for "+group+"/"+k)
        if not todo:continue
        reader=judge(m)
        for i,(k,qs) in enumerate(todo):
            ballots=reader.ballots(qs) if qs else []
            emit(group,k+"-"+m,dict(ballots=ballots,reviewer=m,revision=reader.engine.revision,
                 memory=reader.engine.meta(),question_sha=digest(canonical(qs)),device=str(DEVICE)))
            if i%32==0:print(group,m,i+1,"/",len(todo),flush=True)
        del reader
        clear()
def choices(group,key,index):
    return [x["choice"] for m in SPEC["models"] for x in restore(group,key+"-"+m)["ballots"][index]]
def majority(v,n=3):
    return next((x for x in v if v.count(x)>=n),"uncertain")
@contextlib.contextmanager
def watch(label):
    stop=threading.Event()
    info=dict(stage=label,start=time.time(),device="cuda:0",samples=0,peak_device_bytes=0)
    def sample():
        raw=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],timeout=10)
        val=int(raw.strip())*2**20
        info["samples"]+=1
        info["peak_device_bytes"]=max(val,info["peak_device_bytes"])
        if val>SPEC["ceiling_bytes"]:raise RuntimeError("Device-wide ceiling exceeded")
    def monitor():
        while not stop.wait(.7):
            try:sample()
            except Exception as err:
                write("telemetry/"+label+".json",dict(info,status="aborted",error=str(err)))
                os._exit(71)
    gpu(CONFIG);sample();thread=threading.Thread(target=monitor,daemon=True);thread.start()
    successful=False
    try:
        yield
        successful=True
    finally:
        stop.set();thread.join();sample()
        write("telemetry/"+label+".json",dict(info,end=time.time(),status="complete" if successful else "failed"))
