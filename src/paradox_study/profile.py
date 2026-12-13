"""Measure maximum-context inference, classification, actual prefix replay, and a training step."""
import gc
import time
import importlib.metadata
import sys
import torch
from peft import LoraConfig,get_peft_model
from .core import ROOT,DEVICE,Engine,checked,audit_model,save_json,rows,restore,emit
from .pilot import trial
from .scenarios import build,scenario


def run(config):
    result={}
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    pending=["torch","transformers","accelerate","peft","safetensors","huggingface-hub","tokenizers","sentencepiece"]
    versions={}
    while pending:
        pkg=canonicalize_name(pending.pop())
        if pkg in versions:continue
        try:
            dist=importlib.metadata.distribution(pkg)
        except importlib.metadata.PackageNotFoundError:
            versions[pkg]="no Python distribution metadata in the supplied image"
            continue
        versions[pkg]=dist.version
        for text in dist.requires or []:
            req=Requirement(text)
            if req.marker is None or req.marker.evaluate({"extra":""}):
                pending.append(req.name)
    save_json(ROOT/"results/manifests/environment.json",dict(python=sys.version.split()[0],packages=versions,
              cuda=torch.version.cuda,cudnn=torch.backends.cudnn.version(),device=torch.cuda.get_device_name(0),
              device_bytes=torch.cuda.get_device_properties(0).total_memory,active_precision="bfloat16"))
    s=scenario(build()[0],1,1)
    for name in ("qwen","gemma"):
        e=Engine(config,name)
        ids=e.chat([{"role":"user","content":s["prompt"]}],name=="qwen")
        long=trial(e,s,"long-pilot",933,config["context"]-len(ids),name=="qwen","ordinary",group="profiles")
        cut=min(128,len(long["tokens"])-1)
        uid=f"{name}-profile-replay"
        replay=restore("profiles",uid)
        if replay is None:
            replay=emit("profiles",uid,dict(e.generate(ids+long["tokens"][:cut],512,934,"ordinary",name=="qwen"),
                        parent=long["id"],cut=cut))
        # Full 4,095-token classification input is an engineering stress test.
        base=e.tok.encode(" Decide whether these constraints have been resolved.",add_special_tokens=False)
        testids=(base*(config["context"]//len(base)+1))[:config["context"]-1]
        torch.cuda.reset_peak_memory_stats()
        with torch.inference_mode():
            q=e.tensor(testids)
            scores=checked(e.model(input_ids=q,attention_mask=torch.ones_like(q),use_cache=False,logits_to_keep=1).logits)
            assert scores.shape[1]==1
        record={"long_id":long["id"],"long_tokens":long["n_output"],"long_cap":long["cap"],"long_stop":long["stop"],
                "long_seconds":long["seconds"],"generation_peak":long["peak_alloc_bytes"],"replay_id":uid,
                "replay_peak":replay["peak_alloc_bytes"],"classify_tokens":len(testids),"classify_peak":torch.cuda.max_memory_allocated()}
        del q,scores
        if name=="qwen":
            model=get_peft_model(e.model,LoraConfig(r=8,lora_alpha=16,target_modules=["q_proj","v_proj"],
                                 layers_to_transform=list(range(28,36)),layers_pattern="layers",task_type="CAUSAL_LM"))
            model.train()
            model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant":False})
            audit_model(model)
            p=[x for x in model.parameters() if x.requires_grad]
            opt=torch.optim.AdamW(p,lr=5e-5,fused=True)
            x=e.tensor((ids+long["tokens"])[:min(len(ids)+len(long["tokens"]),1536)])
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize();start=time.monotonic()
            trainout=model(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False,logits_to_keep=65)
            n=min(64,x.shape[1]-1)
            loss=torch.nn.functional.cross_entropy(trainout.logits[:,-n-1:-1,:].float().flatten(0,1),x[:,-n:].flatten())
            loss.backward()
            for par in p:
                if par.grad is not None: checked(par.grad)
            opt.step()
            for state in opt.state.values():
                for val in state.values():
                    if isinstance(val,torch.Tensor): checked(val)
            torch.cuda.synchronize()
            record.update(training_tokens=x.shape[1],training_seconds=time.monotonic()-start,training_peak=torch.cuda.max_memory_allocated(),train_loss=float(loss.detach()))
            del x,trainout,loss,model,p,opt,par,state,val
        result[name]=record
        save_json(ROOT/"results/manifests/device-profile.json",result)
        del e
        gc.collect()
        torch.cuda.empty_cache()
