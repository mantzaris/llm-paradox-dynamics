"""Single-card execution, resumable native records and compact source notes."""
from contextlib import contextmanager
import gzip
import os
import subprocess
import threading
import time
from first_decision.runtime import CONFIG, Engine, clear, payload, rec
from paradox_study.core import atomic, gpu
from decision_rescue.acquire import compact
from .design import CFG, OUT, canonical, read, schedule, standing

def save(name,value):
    data=canonical(value)
    atomic(OUT/name,gzip.compress(data,mtime=0) if name.endswith(".gz") else data+b"\n")
def load(name):return read(OUT/name)
@contextmanager
def monitor(name):
    gpu(CONFIG);stop=threading.Event()
    info=dict(start=time.time(),device="cuda:0",peak_bytes=0,samples=0)
    def sample():
        value=int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],timeout=8).strip())*2**20
        info["peak_bytes"]=max(info["peak_bytes"],value);info["samples"]+=1
        if value>32_000_000_000:raise RuntimeError("Single-card ceiling exceeded")
    def watch():
        while not stop.wait(.8):
            try:sample()
            except Exception:
                save("telemetry/"+name+".json",dict(info,status="aborted"));os._exit(71)
    sample();thread=threading.Thread(target=watch,daemon=True);thread.start();ok=False
    try:yield;ok=True
    finally:
        stop.set();thread.join();sample();save("telemetry/"+name+".json",dict(info,status="complete" if ok else "failed",end=time.time()))
def collect(split,model):
    e=Engine(CONFIG,model);rows={}
    for n in schedule(split,model,"written"):
        prefix=e.chat([dict(role="user",content=standing(n))],False)
        r=rec(e,"notes-"+split,n["id"],prefix,CFG["note_cap"],n["seed"])
        rows[n["id"]]=dict(n,record=compact(r),text=e.decode(payload(e,r)))
        if len(rows)%48==0:
            save("notes-"+split+"-"+model+".json.gz",rows);print("NOTES",split,model,len(rows),flush=True)
    save("notes-"+split+"-"+model+".json.gz",rows);del e;clear()
