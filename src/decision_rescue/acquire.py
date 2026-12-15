"""Save native choice-free histories and preserve the model's original emitted note tokens."""
from contextlib import contextmanager
import gzip
import os
from pathlib import Path
import subprocess
import threading
import time
from paradox_study.core import atomic, save_json, gpu
from first_decision.runtime import Engine, CONFIG, rec, payload, clear, SENTINEL
from .design import OUT, CFG, P, frame, world, schedule, read, canonical, seed, sha, order_by_salt

def save(name,value):
    if name.endswith(".gz"):atomic(OUT/name,gzip.compress(canonical(value),mtime=0))
    else:save_json(OUT/name,value)
def load(name):
    return read(OUT/name)
@contextmanager
def monitor(name):
    gpu(CONFIG); stop=threading.Event();start=time.time()
    info=dict(device="cuda:0",peak_bytes=0,samples=0)
    def sample():
        line=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],timeout=8)
        used=int(line.strip())*2**20;info["samples"]+=1;info["peak_bytes"]=max(info["peak_bytes"],used)
        if used>CFG.get("ceiling_bytes",32_000_000_000):raise RuntimeError("GPU memory ceiling exceeded")
    def watch():
        while not stop.wait(.8):
            try:sample()
            except Exception:
                save("telemetry/"+name+".json",dict(info,status="aborted"));os._exit(71)
    sample();thread=threading.Thread(target=watch,daemon=True);thread.start();ok=False
    try:yield;ok=True
    finally:
        stop.set();thread.join();sample();save("telemetry/"+name+".json",dict(info,start=start,end=time.time(),status="complete" if ok else "failed"))
def compact(r):
    return {k:r[k] for k in ("id","model","model_revision","seed","prefix_sha","final","thinking_text","raw_sha256","stop","cap","n_input","n_output","device","cache_tensors_checked","peak_reserved_bytes","device_used_bytes","parent_source_commit","source_hash")}
def collect(split,model):
    e=Engine(CONFIG,model);rows={}
    for n in schedule(split):
        if n["model"]!=model:continue
        f=frame(n);first=e.chat([dict(role="user",content=f["first"])])
        r=rec(e,"notes-"+split,n["id"],first,CFG["note_cap"],n["seed"])
        rows[n["id"]]=dict(n,record=compact(r),text=e.decode(payload(e,r)))
        if len(rows)%12==0:
            save(f"notes-{split}-{model}.json.gz",rows);print("NOTES",split,model,len(rows),flush=True)
    save(f"notes-{split}-{model}.json.gz",rows);del e;clear()
def sources(split):
    return {k:v for m in CFG["models"] for k,v in load(f"notes-{split}-{m}.json.gz").items()}
