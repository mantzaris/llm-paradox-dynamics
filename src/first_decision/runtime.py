"""Native multi-turn histories. Preserve the first turn's generated token IDs across the delayed reveal."""
import contextlib
import gzip
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path
import torch
from paradox_study.core import Engine, DEVICE, as_json, atomic, canonical, data_root, digest, emit, gpu, restore, save_json
from detours.runtime import clear
from .design import ROOT, OUT, SPEC, frame, world, seed, assignments, own_assignments, self_blocks
CONFIG={**as_json(ROOT/"configs/study.json"),**{k:SPEC[k] for k in ("context","allocation_bytes","ceiling_bytes")}}
def save(name,value):
    if name.endswith(".gz"):
        atomic(OUT/name,gzip.compress(canonical(value),compresslevel=8,mtime=0))
    else:save_json(OUT/name,value)
def load(name):
    p=OUT/name
    return json.loads(gzip.decompress(p.read_bytes()) if name.endswith(".gz") else p.read_bytes())
def schedule(split):
    return [b for b in assignments(split) if split!="pilot" or (b["mapping"]==0 and b["rep"]==0)]
def own_schedule(split):
    return [b for b in own_assignments(split) if split!="pilot" or (b["mapping"]==0 and b["rep"]<2)]
@contextlib.contextmanager
def monitor(label):
    stop=threading.Event()
    info=dict(stage=label,start=time.time(),device="cuda:0",samples=0,peak_device_bytes=0)
    def sample():
        line=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],timeout=8)
        val=int(line.strip())*2**20
        info["samples"]+=1;info["peak_device_bytes"]=max(info["peak_device_bytes"],val)
        if val>SPEC["ceiling_bytes"]:raise RuntimeError("Single-card memory ceiling exceeded")
    def loop():
        while not stop.wait(.7):
            try:sample()
            except Exception as e:
                save("telemetry/"+label+".json",dict(info,status="aborted",error=str(e)));os._exit(71)
    gpu(CONFIG);sample();t=threading.Thread(target=loop,daemon=True);t.start();ok=False
    try:
        yield
        ok=True
    finally:
        stop.set();t.join();sample();save("telemetry/"+label+".json",dict(info,status="complete" if ok else "failed",end=time.time()))
def rec(e,group,key,prefix,cap,rng,**extra):
    ph=digest(canonical(prefix));old=restore(group,key)
    if old:
        if old["prefix_sha"]!=ph or old["seed"]!=rng or old["cap"]!=cap or old["model_revision"]!=e.revision:
            raise ValueError("Native history changed: "+key)
        return old
    return emit(group,key,dict(e.generate(prefix,cap,rng,thinking=False),prefix_sha=ph,**extra))
def payload(e,r):
    ids=r["tokens"]; bare=ids[:-1] if ids and ids[-1] in e.eos else ids
    if e.decode(bare)!=r["final"] and not r["thinking_text"]:
        raise ValueError("Native answer text and IDs disagree")
    return bare
def acknowledgement(e,split,b,f):
    pre=e.chat([dict(role="user",content=f["first"])],False)
    r=rec(e,"ack-"+split,b["frame_id"],pre,SPEC["ack_cap"],seed("ack",b["frame_id"]),first=f["first"])
    native=e.decode(payload(e,r))
    word=re.sub(r"[*_`\s.!]+", "", native).casefold()
    safe=r["stop"]=="eos" and word in ("received","acknowledged","understood")
    return r,safe
SENTINEL="ZZKhistorySpliceMarkerZZ"
def tail(e,first,request):
    msgs=[dict(role="user",content=first),dict(role="assistant",content=SENTINEL),dict(role="user",content=request)]
    text=e.tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True,enable_thinking=False)
    if text.count(SENTINEL)!=1:raise ValueError("Unrecognized native turn boundary")
    s=text.split(SENTINEL)[1]
    if request not in s:raise ValueError("Native reveal did not survive serialization")
    return e.tok.encode(s,add_special_tokens=False)
def histories(e,b,f,t,common,first,additions,kind,split):
    result=[]
    for arm in b["arms"]:
        h=common+additions[arm]
        for endpoint in ("decision","belief"):
            key=b["id"]+"-"+arm+"-"+endpoint
            ending=tail(e,first,t[endpoint]);prefix=h+ending
            if prefix[:len(common)]!=common:raise ValueError("Shared initial tokens changed")
            cap=SPEC["pilot_belief_cap"] if split=="pilot" and endpoint=="belief" else SPEC[endpoint+"_cap"]
            r=rec(e,kind+"-"+split,key,prefix,cap,b[endpoint+"_seed"],
                  block=b["id"],arm=arm,endpoint=endpoint,common_sha=digest(canonical(common)),common_n=len(common),
                  history_sha=digest(canonical(h)),history_n=len(h),addition=additions[arm],tail_sha=digest(canonical(ending)))
            result.append(compact(r))
    return result
def compact(r):
    return {k:r[k] for k in ("id","model","model_revision","raw","final","thinking_text","raw_sha256","prefix_sha","stop","seed","n_output","device","cache_tensors_checked","peak_reserved_bytes","common_sha","common_n","history_sha","history_n","tail_sha","block","arm","endpoint")}
def save_rows(label,rows):
    save(label+".json.gz",{r["id"]:r for r in rows})
def replacement_tokens(e,original_ids,replacement):
    before=e.decode(original_ids)
    boundary=0
    for j in range(1,len(original_ids)+1):
        head=e.decode(original_ids[:j])
        if not replacement.startswith(head) or not before.startswith(head):break
        boundary=j
    kept=original_ids[:boundary];head=e.decode(kept)
    result=kept+e.tok.encode(replacement[len(head):],add_special_tokens=False)
    if e.decode(result)!=replacement:raise ValueError("Edited native note lost characters")
    return result
def generate(split,model):
    blocks=[b for b in schedule(split) if b["model"]==model]
    e=Engine(CONFIG,model);answers=[];checks={};natural=[]
    for b in own_schedule(split):
        if b["model"]!=model:continue
        f=frame(b["key"],b["mapping"],b["order"]);first=f["self_first"]
        r=rec(e,"own-notes-"+split,b["id"],e.chat([dict(role="user",content=first)],False),
              SPEC["note_cap"],b["seed"],first=first)
        native=e.decode(payload(e,r));natural.append(dict(b,raw=native,final=r["final"],thinking=r["thinking_text"],stop=r["stop"],prefix_sha=r["prefix_sha"],raw_sha256=r["raw_sha256"]))
    save_rows("own-notes-"+split+"-"+model,natural)
    for i,b in enumerate(blocks):
        f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"])
        ack,safe=acknowledgement(e,split,b,f)
        common=ack["prefix"]+payload(e,ack)
        checks[b["frame_id"]]=dict(id=ack["id"],first=f["first"],initial_sha=ack["prefix_sha"],native=e.decode(payload(e,ack)),
             common_sha=digest(canonical(common)),common_n=len(common),choice_free=safe,stop=ack["stop"])
        if safe:
            add={a:(e.tok.encode("\n"+n,add_special_tokens=False) if n else []) for a,n in f["notes"].items()}
            answers.extend(histories(e,b,f,t,common,f["first"],add,"planted",split))
        if (i+1)%8==0 or i+1==len(blocks):
            save_rows("planted-"+split+"-"+model,answers);save("ack-"+split+"-"+model+".json",checks)
            print(split,model,i+1,"/",len(blocks),"planted blocks",flush=True)
    del e;clear()
def replay_self(split,model):
    eligible=load("own-review-"+split+".json.gz");e=None;out=[]
    for b in own_schedule(split):
        if b["model"]!=model or not eligible[b["id"]]["eligible"]:continue
        if e is None:e=Engine(CONFIG,model)
        f=frame(b["key"],b["mapping"],b["order"]);r=restore("own-notes-"+split,b["id"]);row=eligible[b["id"]]
        original=e.decode(payload(e,r));ed=row["edits"]
        if original!=ed["intact"]:raise ValueError("Own text changed")
        common=r["prefix"]
        original_ids=payload(e,r)
        additions={arm:(original_ids if arm=="intact" else replacement_tokens(e,original_ids,txt)) for arm,txt in ed.items()}
        for block in self_blocks(b):
            t=world(f,block["target"],block["available"],block["prefer"])
            out.extend(histories(e,block,f,t,common,f["self_first"],additions,"self",split))
        save_rows("self-"+split+"-"+model,out)
    save_rows("self-"+split+"-"+model,out)
    if e is not None:del e;clear()
