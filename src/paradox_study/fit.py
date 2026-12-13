"""Single-GPU continuation-only LoRA fits with precomputed BF16 reference scores."""
import gc
import hashlib
import os
from pathlib import Path
import shutil
import time
import torch
import torch.nn.functional as F
from peft import LoraConfig,get_peft_model
from .core import ROOT,DEVICE,Engine,as_json,rows,restore,emit,data_root,save_json,digest,checked,audit_model,device_used
from .mining import TRAIN


def score(model,row):
    y=row["tokens"]
    k=TRAIN["positions_per_continuation"]
    if len(y)<k:
        raise ValueError("Insufficient continuation to match target exposure")
    x=torch.tensor([row["prefix"]+y],device=DEVICE)
    n=len(y)
    idx=torch.linspace(0,n-1,k,device=DEVICE).round().long()
    selected=checked(model(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False,
                           logits_to_keep=n+1).logits)[0,idx,:].float()
    return -F.cross_entropy(selected,x[0,len(row["prefix"])+idx],reduction="sum")


def refid(ref):
    return "--".join(ref)


def inventory(folder):
    return {p.name:{"bytes":p.stat().st_size,"sha256":digest(p.read_bytes())}
            for p in sorted(folder.glob("*")) if p.is_file() and p.name in ("adapter_model.safetensors","adapter_config.json")}


def recipes(bundle):
    task=[["task-data",r["id"]] for r in rows("task-data") if r["valid_key"] and r["n_output"]>=TRAIN["positions_per_continuation"]]
    clean=bundle["clean"]
    on=[p for p in bundle["pairs"] if p["depth"]=="early"]
    inside=[p for p in bundle["pairs"] if p["depth"]=="deep"]
    return task,clean,on,inside


def reference(config,bundle):
    e=Engine(config,"qwen")
    task,clean,on,inside=recipes(bundle)
    refs={tuple(r) for r in task+clean+bundle["positive"]}
    for p in on+inside:
        refs.update([tuple(p["chosen"]),tuple(p["rejected"])])
    with torch.no_grad():
        for ref in sorted(refs):
            uid=refid(ref)
            if restore("reference",uid):continue
            val=score(e.model,restore(*ref))
            emit("reference",uid,dict(record=list(ref),logp=float(val),device=str(DEVICE),revision=e.revision,
                                      positions=TRAIN["positions_per_continuation"],peak_alloc_bytes=torch.cuda.max_memory_allocated()))
    del e;gc.collect();torch.cuda.empty_cache()


def train_one(config,bundle,arm,seed):
    uid=f"{arm}-{seed}"
    folder=data_root()/"fits"/uid
    old=restore("fit",uid)
    if old:
        if old["status"]=="fit" and inventory(folder)!=old["files"]:
            raise ValueError("Fit artifact checksum mismatch")
        return old
    task,clean,on,inside=recipes(bundle)
    taskarm=arm.startswith("task-")
    deep_positive=[ref for ref in bundle["positive"] if (item:=restore(*ref))["depth"]=="deep" and item["source"] in ("natural","controlled")]
    supervised_pool=[p["chosen"] for p in inside] if inside else deep_positive
    needed=((not task if taskarm else not clean) or
            (arm in ("onset","combined","task-loop") and not on) or
            (arm in ("combined","task-loop") and not inside) or (arm=="supervised" and not deep_positive))
    if needed:
        return emit("fit",uid,dict(arm=arm,seed=seed,status="inestimable",reason="no eligible examples in required stratum",
                    counts={"clean":len(clean),"task":len(task),"onset":len(on),"inside":len(inside),"deep_positive":len(deep_positive)}))
    e=Engine(config,"qwen")
    torch.manual_seed(seed)
    count=e.model.config.num_hidden_layers
    lc=LoraConfig(r=TRAIN["rank"],lora_alpha=TRAIN["alpha"],lora_dropout=0.10 if arm=="task-dropout" else 0.0,
                  layers_to_transform=list(range(count-TRAIN["layer_count"],count)),layers_pattern="layers",
                  target_modules=["q_proj","v_proj"],task_type="CAUSAL_LM",bias="none")
    model=get_peft_model(e.model,lc)
    model.train()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant":False})
    audit_model(model)
    params=[p for p in model.parameters() if p.requires_grad]
    optim=torch.optim.AdamW(params,lr=TRAIN["lr"],fused=True)
    rehearsal=clean if clean else task
    losses=[];samples=[]
    k=TRAIN["positions_per_continuation"]
    def example(xs,idx):
        return xs[(idx+seed)%len(xs)]
    def lp(ref):
        return score(model,restore(*ref))
    def baseline(ref):
        return restore("reference",refid(ref))["logp"]
    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize();start=time.monotonic()
    for step in range(TRAIN["steps"]):
        optim.zero_grad(set_to_none=True)
        for j in range(TRAIN["gradient_accumulation"]):
            i=step*TRAIN["gradient_accumulation"]+j
            cleanref=example(task if taskarm else clean,i)
            cl=-lp(cleanref)/k
            if arm in ("placebo","task-clean","task-dropout"):
                ref1=example(rehearsal,2*i+1);ref2=example(rehearsal,2*i+2)
                term=-(lp(ref1)+lp(ref2))/(2*k)
            elif arm=="supervised":
                ref1=example(supervised_pool,i);ref2=example(supervised_pool,i+1)
                term=-(lp(ref1)+lp(ref2))/(2*k)
            else:
                pool=on if arm=="onset" or i%2==0 else inside
                pair=example(pool,i//2 if arm!="onset" else i)
                ref1,ref2=pair["chosen"],pair["rejected"]
                pos=lp(ref1)-baseline(ref1); neg=lp(ref2)-baseline(ref2)
                term=-F.logsigmoid(TRAIN["beta"]*(pos-neg))
            loss=(cl+term)/TRAIN["gradient_accumulation"]
            if not bool(torch.isfinite(loss)):
                raise ValueError("Nonfinite training loss")
            loss.backward()
            samples.append([cleanref,ref1,ref2]);losses.append(float(loss.detach()))
        torch.nn.utils.clip_grad_norm_(params,1.0,error_if_nonfinite=True)
        for p in params:
            if p.grad is not None:checked(p.grad)
        optim.step()
        device_used(config)
        for state in optim.state.values():
            for v in state.values():
                if isinstance(v,torch.Tensor):checked(v)
    torch.cuda.synchronize()
    elapsed=time.monotonic()-start
    tmp=folder.with_name(folder.name+".partial")
    tmp.mkdir(parents=True,exist_ok=True)
    model.save_pretrained(tmp,safe_serialization=True,save_embedding_layers=False)
    # The release is adapter weights and portable configuration.
    cfg=as_json(tmp/"adapter_config.json")
    cfg["base_model_name_or_path"]=config["models"]["qwen"]["repo"]
    cfg["revision"]=config["models"]["qwen"]["revision"]
    save_json(tmp/"adapter_config.json",cfg)
    folder.mkdir(parents=True,exist_ok=True)
    for filename in ("adapter_model.safetensors","adapter_config.json"):
        os.replace(tmp/filename,folder/filename)
    files=inventory(folder)
    if len(files)!=2:raise ValueError("Missing adapter files")
    row=emit("fit",uid,dict(arm=arm,seed=seed,status="fit",files=files,archive="fits/"+uid,
             base_revision=e.revision,device=str(DEVICE),precision="BF16 base / FP32 trainable LoRA",
             seconds=elapsed,peak_alloc_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),
             parameters=sum(p.numel() for p in params),steps=TRAIN["steps"],sampled_target_positions=len(samples)*3*k,
             deep_positive_candidates=len(deep_positive),rehearsal_pool="clean project tails" if clean else "disjoint ledger examples",
             supervised_source="matched inside preferences" if inside else "independently accepted deep positives",
             reference_positions=k,samples=samples,losses=losses))
    if arm==TRAIN["release_arm"] and seed==TRAIN["release_seed"]:
        dest=ROOT/"results/adapters"/uid;dest.mkdir(parents=True,exist_ok=True)
        for fn in files:shutil.copyfile(folder/fn,dest/fn)
    return row


def run(config):
    data=as_json(ROOT/"results/manifests/training-pairs.json")
    reference(config,data)
    focus=os.environ.get("STUDY_FIT_ARMS")
    arms=focus.split(",") if focus else TRAIN["recovery"]+TRAIN["regularization"]
    for arm in arms:
        for seed in TRAIN["seeds"]:
            item=train_one(config,data,arm,seed)
            print("fit",item["id"],item["status"],flush=True)
            gc.collect();torch.cuda.empty_cache()
    save_json(ROOT/"results/manifests/fits.json",[{k:v for k,v in r.items() if k not in ("losses","samples")} for r in rows("fit")])
