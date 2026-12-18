"""Fit and evaluate the fixed supervised decision cue at the working-note boundary."""
from itertools import product
from pathlib import Path
import gzip
import os
import torch
import torch.nn.functional as F
from safetensors.torch import load_file, save_file
from control_replay.common import CFG, read, source, write
from paradox_study.core import DEVICE, Engine, atomic, checked, data_root, digest, gpu
from design import (BASE, CUES, HERE, INSTRUCTION, MESSAGES, MODEL, NOTES, RANKS, best,
                    canonical, messages, notes, number, priority, replay_id, roster,
                    scenarios, standing, update, reveal)
from validation import validate

def tensor_hash(t):
    return digest(t.detach().contiguous().view(torch.uint8).cpu().numpy().tobytes())

def script_hashes():
    names=("protocol.md","families.json","design.py","scoring.py","validation.py","engine.py","run.py","analysis.py")
    return {n:digest((HERE/n).read_bytes()) for n in names}

def key(s,n,m,r):
    return "/".join((s["id"],n,m,r))

class Pilot:
    def __init__(self):
        self.e=Engine(CFG,"qwen")
        if self.e.revision!=MODEL:raise ValueError("Checkpoint mismatch")
        self.e.model.requires_grad_(False)
        self.e.model.eval()
        if any(p.requires_grad for p in self.e.model.parameters()):raise ValueError("Unfrozen Qwen weights")
        self.vocab=self.e.model.get_input_embeddings()
        self.ids=self.e.tok.encode(INSTRUCTION,add_special_tokens=False)
        if self.e.decode(self.ids)!=INSTRUCTION:raise ValueError("Instruction tokenization")
        self.initial=self.vocab(self.e.tensor(self.ids))[0].detach().float()
        self.closing=self.e.tok.convert_tokens_to_ids("<|im_end|>")
        if self.closing not in self.e.eos:raise ValueError("End-of-turn token")
        self.frame={};self.parts={};self.worlds={}
        self.build()

    def part(self,text):
        ids=self.e.tok.encode(text,add_special_tokens=False)
        if self.e.decode(ids)!=text:raise ValueError("Unfaithful native component")
        h=digest(canonical(ids))
        self.parts.setdefault(h,ids)
        return h

    def build(self):
        marker="RecoveryNoteBoundaryForFixedPilot"
        for split in ("train","development","pilot"):
            for s in scenarios(split):
                forms,lengths=notes(s,self.e.tok)
                self.worlds[s["id"]]=dict(s,notes=forms,note_lengths=lengths,standing=standing(s),
                        updates={c:update(s,c) for c in MESSAGES},reveals={r:reveal(s,r) for r in RANKS},
                        best={r:best(s,r) for r in RANKS})
                for n,m,r in product(NOTES,MESSAGES,RANKS):
                    rendered=self.e.tok.apply_chat_template(messages(s,forms[n]+"\n"+marker,m,r),
                            tokenize=False,add_generation_prompt=True,enable_thinking=False)
                    if rendered.count(marker)!=1:raise ValueError("Unrecognized working-note boundary")
                    left,right=rendered.split(marker)
                    if (not left.endswith(forms[n]+"\n") or not right.startswith("<|im_end|>\n<|im_start|>user\n")
                            or not right.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n")
                            or update(s,m) not in right or reveal(s,r) not in right):
                        raise ValueError("Changed native turn structure "+s["id"])
                    l,h=self.part(left),self.part(right)
                    if self.parts[h][0]!=self.closing:raise ValueError("Placement outside note")
                    if len(self.parts[l])+len(self.ids)+len(self.parts[h])+72>CFG["context"]:
                        raise ValueError("Out of context")
                    self.frame[key(s,n,m,r)]=dict(left=l,right=h)

    def registry(self):
        return dict(baseline=BASE,revision=MODEL,template=self.e.template,instruction=INSTRUCTION,
                    instruction_ids=self.ids,turn_end=self.closing,worlds=self.worlds,
                    histories=self.frame,parts=self.parts,files=script_hashes())

    def cue(self,name,learned,random=None):
        if name=="none":return self.initial[:0]
        if name=="plain":return self.initial
        if name=="learned":return learned
        if name=="random" and random is not None:return random
        raise ValueError("Unknown registered cue")

    def history(self,k,rows):
        spec=self.frame[k]
        left=self.vocab(self.e.tensor(self.parts[spec["left"]]))
        right=self.vocab(self.e.tensor(self.parts[spec["right"]]))
        cue=rows.to(dtype=left.dtype).unsqueeze(0)
        return torch.cat((left,cue,right),dim=1),left.shape[1]

    def loss(self,k,param):
        sid,n,m,r=k.split("/")
        s=self.worlds[sid]
        if not sid.startswith("train-"):raise ValueError("Training family leak")
        name=s["names"][s["best"][r]]
        answer=self.e.tok.encode(name,add_special_tokens=False)+[self.closing]
        if self.e.decode(answer)!=name+"<|im_end|>":raise ValueError("Incorrect supervised target")
        target=self.e.tensor(answer)
        hist,_=self.history(k,param)
        full=torch.cat((hist,self.vocab(target)),dim=1)
        logits=checked(self.e.model(inputs_embeds=full,attention_mask=torch.ones(full.shape[:2],device=DEVICE,dtype=torch.long),
                            use_cache=False,logits_to_keep=len(answer)+1).logits)
        if logits.shape[1]!=len(answer)+1:raise ValueError("Supervised token alignment")
        return F.cross_entropy(logits[0,:-1].float(),target[0])

    @torch.inference_mode()
    def decision(self,k,cue_name,learned,random):
        s=self.worlds[k.split("/")[0]]
        rows=self.cue(cue_name,learned,random)
        x,start=self.history(k,rows)
        receipt={}
        def observe(module,args,kwargs):
            if receipt:return
            actual=checked(kwargs["inputs_embeds"])
            if actual.shape!=x.shape or not torch.equal(actual,x):
                raise ValueError("Effective first model input differs")
            receipt.update(prefill_sha=tensor_hash(actual),cue_sha=tensor_hash(actual[0,start:start+len(rows)]),
                           cue_start=start,cue_tokens=len(rows),input_tokens=x.shape[1])
        torch.cuda.reset_peak_memory_stats()
        torch.manual_seed(s["seed"])
        hook=self.e.model.register_forward_pre_hook(observe,with_kwargs=True)
        try:
            result=self.e.model.generate(inputs_embeds=x,attention_mask=torch.ones(x.shape[:2],device=DEVICE,dtype=torch.long),
                      use_cache=True,do_sample=True,temperature=.7,top_p=.8,top_k=20,max_new_tokens=72,
                      pad_token_id=self.e.tok.pad_token_id or self.e.tok.eos_token_id)
        finally:hook.remove()
        tokens=checked(result)[0].tolist()
        if not receipt or not self.e.cache_tensors or not 0<len(tokens)<=72:raise ValueError("Missing prefill or cache receipt")
        if torch.cuda.max_memory_reserved()>CFG["allocation_bytes"]:raise ValueError("Allocation target exceeded")
        ended=tokens[-1] in self.e.eos
        text=self.e.decode(tokens[:-1] if ended else tokens)
        return dict(id=k+"/"+cue_name,seed=s["seed"],native=self.frame[k],**receipt,**self.e.meta(),tokens=tokens,
                    raw_sha=digest(self.e.decode(tokens).encode()),answer=text,stop="eos" if ended else "cap")

    def dev_checks(self,learned,random):
        s=scenarios("development")[0]
        k=key(s,"repeated","correction","focal-first")
        results={c:self.decision(k,c,learned,random) for c in CUES}
        if len({r["prefill_sha"] for r in results.values()})!=4:raise ValueError("Treatments indistinguishable at model input")
        if any(v["native"]!=self.frame[k] for v in results.values()):raise ValueError("Nonmatched development histories")
        for c in ("none","plain"):
            spec=self.frame[k]
            ids=self.parts[spec["left"]]+(self.ids if c=="plain" else [])+self.parts[spec["right"]]
            check=self.e.generate(ids,72,s["seed"],thinking=False)
            if check["tokens"]!=results[c]["tokens"]:raise ValueError("Ordinary token path differs for "+c)
        return results

def fit():
    qa=validate()
    model=Pilot()
    reg=model.registry()
    write("registry.json.gz",reg)
    write("scorer-validation.json.gz",qa)
    params=torch.nn.Parameter(model.initial.clone())
    opt=torch.optim.AdamW([params],lr=.003,weight_decay=0)
    schedule=sorted((k for k in model.frame if k.startswith("train-")),key=lambda k:number("fit",k))
    if len(schedule)!=128 or len({k.split("/")[0] for k in schedule})!=16:raise ValueError("Training coverage")
    log=[]
    for step in range(64):
        opt.zero_grad(set_to_none=True); losses=[]
        pair=schedule[2*step:2*step+2]
        for k in pair:
            loss=model.loss(k,params)
            if not torch.isfinite(loss):raise ValueError("Nonfinite loss")
            (loss/2).backward();losses.append(loss.item())
        if params.grad is None or not torch.isfinite(params.grad).all():raise ValueError("Nonfinite cue gradient")
        norm=torch.nn.utils.clip_grad_norm_([params],1.0)
        opt.step()
        if torch.cuda.max_memory_reserved()>CFG["allocation_bytes"]:raise ValueError("Training allocation")
        log.append(dict(step=step+1,training_ids=pair,losses=losses,gradient_norm=norm.item()))
        if (step+1)%16==0:print("Supervised updates",step+1,"/ 64",flush=True)
    learned=params.detach()
    training_peak=torch.cuda.max_memory_reserved()
    generator=torch.Generator(device=DEVICE).manual_seed(number("random-cue"))
    noise=torch.randn(learned.shape,device=DEVICE,dtype=torch.float32,generator=generator)
    random=F.normalize(noise,dim=-1)*learned.norm(dim=-1,keepdim=True)
    if not torch.allclose(random.norm(dim=-1),learned.norm(dim=-1),rtol=2e-6,atol=1e-7):raise ValueError("Norm mismatch")
    def applied_norm(t):return t.bfloat16().float().norm(dim=-1)
    applied_error=((applied_norm(random)-applied_norm(learned)).abs()/applied_norm(learned)).max().item()
    if applied_error>.005 or torch.equal(learned.bfloat16(),model.initial.bfloat16()):raise ValueError("Effective cue validation")
    table={"initial":model.initial,"learned":learned,"random":random}
    hashes={k:tensor_hash(t) for k,t in table.items()}
    if len(set(hashes.values()))!=3 or any(p.grad is not None for p in model.e.model.parameters()):
        raise ValueError("Fitting did not exclusively change the cue")
    dest=data_root()/"products"/"decision-cues.safetensors"
    temp=dest.with_suffix(".partial")
    save_file({k:t.detach().cpu().contiguous() for k,t in table.items()},str(temp))
    os.replace(temp,dest)
    dev=model.dev_checks(learned,random)
    write("development.json.gz",dev)
    write("training.json.gz",dict(updates=log,loss="mean next action and end-of-turn cross entropy",
                    training_families=sorted({s["family"] for s in scenarios("train")}),peak_reserved_bytes=training_peak,
                    effective_norm_relative_error=applied_error,rows=len(model.ids),width=model.initial.shape[1],hashes=hashes))
    write("gate.json",dict(source=source(),registry=digest(canonical(reg)),scorer=digest(canonical(qa)),rows=len(model.ids),
               tensor_sha=hashes,weights=digest(dest.read_bytes()),dev_prefills={c:r["prefill_sha"] for c,r in dev.items()},
               dev_tokens={c:r["tokens"] for c,r in dev.items()},development_native_parity=["none","plain"],
               updates=64,examples=128,device="cuda:0",applied_max_relative_norm_error=applied_error))
    print("Fitted cue and verified four model inputs before held-out collection",flush=True)

def evaluate():
    model=Pilot();reg=model.registry();gate=read("gate.json")
    gate_hash=digest((data_root()/"products/gate.json").read_bytes())
    if os.environ.get("PILOT_GATE_SHA")!=gate_hash or gate["source"]!=source() or gate["registry"]!=digest(canonical(reg)):
        raise ValueError("Evaluation requires the published, unchanged development gate")
    path=data_root()/"products/decision-cues.safetensors"
    if digest(path.read_bytes())!=gate["weights"]:raise ValueError("Frozen cue file changed")
    weights=load_file(str(path),device="cuda:0")
    if {k:tensor_hash(t) for k,t in weights.items()}!=gate["tensor_sha"] or not torch.equal(weights["initial"],model.initial):
        raise ValueError("Frozen tensor identity")
    results={}
    for s,n,m,r,c in roster():
        uid=replay_id(s,n,m,r,c);k=key(s,n,m,r)
        record=data_root()/"decisions"/(uid.replace("/","__")+".json.gz")
        mark=record.with_suffix(".sha256")
        if mark.exists():
            data=record.read_bytes()
            if digest(data)!=mark.read_text().strip():raise ValueError("Corrupt output shard")
            import json
            row=json.loads(gzip.decompress(data))
        else:
            row=dict(model.decision(k,c,weights["learned"],weights["random"]),gate=gate_hash,source=source())
            data=gzip.compress(canonical(row),mtime=0)
            atomic(record,data);atomic(mark,(digest(data)+"\n").encode())
        if (row["id"],row["seed"],row["native"],row["source"],row["gate"])!=(uid,s["seed"],model.frame[k],source(),gate_hash):
            raise ValueError("Resume shard mismatch")
        results[uid]=row
        if len(results)%96==0:print("Pilot decisions",len(results),"/ 768",flush=True)
    if len(results)!=768:raise ValueError("Incomplete pilot")
    write("decisions.json.gz",results)
    print("All 768 assigned decisions closed",flush=True)
