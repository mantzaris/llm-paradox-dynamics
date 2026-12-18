"""Use the frozen pilot tensors at the native working-note boundary on one GPU."""
from itertools import product
import os
import sys
import torch
from safetensors.torch import load_file
from transformers import LogitsProcessor, LogitsProcessorList
from transformers.generation.logits_process import TemperatureLogitsWarper,TopKLogitsWarper,TopPLogitsWarper
from control_replay.common import CFG as GPU_CONFIG, source
from paradox_study.core import DEVICE, data_root
from .design import (CUES,MESSAGES,MODEL,NOTES,PILOT,RANKS,RESULTS,SEEDS,STATES,canonical,digest,
                     histories,key,note_versions,read,reveal,save,scenarios,standing,update)
sys.path.insert(0,str(PILOT))
from engine import Pilot,tensor_hash

BATCH=32
def location(name):
    return data_root()/"products"/name
def native_sampler(probs,gen):
    return torch.multinomial(probs,num_samples=1,generator=gen)
def noise_vector(probs,gen):
    return torch.empty_like(probs[0]).exponential_(1,generator=gen)
def generator(seed):
    return torch.Generator(device=DEVICE).manual_seed(seed)
def noise_parity(vocab,seed):
    """Choose the accelerated common random numbers path only on exact native RNG parity."""
    logits=torch.randn(5,vocab,device=DEVICE,generator=generator(150551))
    probs=torch.softmax(logits,dim=1)
    stock=[generator(seed) for _ in probs];shared=generator(seed)
    for _ in range(4):
        chosen=torch.cat([native_sampler(v,g) for v,g in zip(probs,stock)])
        proposed=(probs/noise_vector(probs,shared)).argmax(-1)
        if not torch.equal(chosen,proposed):return False
    return True

class PairedSampling(LogitsProcessor):
    """Apply the three published warpers and sample each request from its reset seed."""
    def __init__(self,seed,rows,fast):
        self.filters=(TemperatureLogitsWarper(.7),TopKLogitsWarper(20),TopPLogitsWarper(.8))
        self.fast=fast
        self.common=generator(seed)
        self.per_row=[generator(seed) for _ in range(rows)] if not fast else []
    def __call__(self,input_ids,scores):
        for proc in self.filters:scores=proc(input_ids,scores)
        probs=scores.softmax(-1)
        if self.fast:
            chosen=(probs/noise_vector(probs,self.common)).argmax(-1,keepdim=True)
        else:
            chosen=torch.stack([native_sampler(v,g) for v,g in zip(probs,self.per_row)])
        # The generation driver emits the stochastic decision selected above.
        return torch.full_like(scores,-torch.inf).scatter_(1,chosen,0.)

class FrozenModel(Pilot):
    def build(self):
        self.notes={}; self.seen_hashes={}
        prior=read(PILOT/"evidence/registry.json.gz")
        if self.e.template!=prior["template"] or self.ids!=prior["instruction_ids"] or self.closing!=prior["turn_end"]:
            raise ValueError("Changed tokenizer or no-thinking template")
        for s in [*scenarios(True),*scenarios()]:
            forms,lengths=note_versions(s,self.e.tok)
            self.worlds[s["id"]]=dict(s,seed=s["seeds"][0])
            self.notes[s["id"]]=dict(forms=forms,lengths=lengths)
            for n,m,r,b in histories(s):
                mark="ConfirmationCueBoundary"
                msgs=[dict(role="user",content=standing(s)),dict(role="assistant",content=forms[n]+"\n"+mark),
                      dict(role="user",content=update(s,m)),dict(role="assistant",content="Noted."),
                      dict(role="user",content=reveal(s,r,b))]
                history=self.e.tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True,enable_thinking=False)
                left,right=history.split(mark)
                if not left.endswith(forms[n]+"\n") or not right.startswith("<|im_end|>\n<|im_start|>user\n") or not right.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n"):
                    raise ValueError("Changed native boundary")
                if update(s,m) not in right or reveal(s,r,b) not in right:raise ValueError("Changed reveal or message")
                k=key(s,n,m,r,b);l,h=self.part(left),self.part(right)
                if len(self.parts[l])+len(self.parts[h])+len(self.ids)+72>GPU_CONFIG["context"]:raise ValueError("Truncation risk")
                self.frame[k]=dict(left=l,right=h)
    def frozen(self):
        gate=read(PILOT/"evidence/gate.json")
        path=PILOT/"evidence/decision-cues.safetensors"
        if digest(path.read_bytes())!=gate["weights"]:raise ValueError("Frozen tensor file changed")
        self.weights=load_file(str(path),device="cuda:0")
        self.hashes={k:tensor_hash(v) for k,v in self.weights.items()}
        if self.hashes!=gate["tensor_sha"] or not torch.equal(self.weights["initial"],self.initial):
            raise ValueError("Frozen tensor or instruction embedding mismatch")
        self.rows={c:self.cue(c,self.weights["learned"],self.weights["random"]) for c in CUES}
        self.applied={c:tensor_hash(v.bfloat16()) for c,v in self.rows.items()}
        self.fast=noise_parity(self.vocab.weight.shape[0],19337)
    def registry(self):
        return dict(model=MODEL,template=self.e.template,note_end=self.closing,instruction=self.ids,forms=self.notes,
                    parts=self.parts,histories=self.frame,tensors=self.hashes,effective=self.applied)

    @torch.inference_mode()
    def batch(self,jobs,seed,dev=False):
        pieces=[self.history(k,self.rows[c]) for k,c in jobs]
        lengths=[p.shape[1] for p,_ in pieces];width=max(lengths)
        first=pieces[0][0]
        inp=first.new_zeros((len(jobs),width,first.shape[-1]))
        mask=torch.zeros((len(jobs),width),device=DEVICE,dtype=torch.long)
        for j,((v,start),length) in enumerate(zip(pieces,lengths)):
            inp[j,-length:]=v[0];mask[j,-length:]=1
        observed=[]
        def first_forward(module,args,kwargs):
            if observed:return
            actual=kwargs.get("inputs_embeds")
            if actual is None or not actual.is_cuda or not torch.equal(actual,inp):raise ValueError("First GPU input mismatch")
            mask_arg=kwargs.get("attention_mask")
            masks=mask_arg.values() if isinstance(mask_arg,dict) else (mask_arg,)
            for effective in masks:
                if effective is None:
                    if not torch.all(mask==1):raise ValueError("Missing padding mask")
                elif effective.ndim==2:
                    if not torch.equal(effective,mask):raise ValueError("Changed padding mask")
                else:
                    last=effective[:,0,-1,:width]
                    allowed=last if last.dtype==torch.bool else last==0
                    if not torch.equal(allowed,mask.bool()):raise ValueError("Changed causal padding mask")
            for j,((k,c),length,(_,start)) in enumerate(zip(jobs,lengths,pieces)):
                valid=actual[j,-length:]
                pair=(k,c)
                if dev or pair not in self.seen_hashes:
                    seg=valid[start:start+len(self.rows[c])]
                    if tensor_hash(seg)!=self.applied[c]:raise ValueError("Wrong effective cue")
                    self.seen_hashes[pair]=tensor_hash(valid)
                observed.append(self.seen_hashes[pair])
        hook=self.e.model.register_forward_pre_hook(first_forward,with_kwargs=True)
        torch.cuda.reset_peak_memory_stats()
        try:
            result=self.e.model.generate(inputs_embeds=inp,attention_mask=mask,use_cache=True,do_sample=False,
                       temperature=1.,top_k=50,top_p=1.,max_new_tokens=72,
                       logits_processor=LogitsProcessorList([PairedSampling(seed,len(jobs),self.fast)]),
                       pad_token_id=self.e.tok.pad_token_id or self.e.tok.eos_token_id)
        finally:hook.remove()
        if result.device!=DEVICE or not self.e.cache_tensors or len(observed)!=len(jobs):raise ValueError("GPU receipt missing")
        reserved=torch.cuda.max_memory_reserved()
        if reserved>GPU_CONFIG["allocation_bytes"]:raise ValueError("Allocator target exceeded")
        output=[]
        for j,ids in enumerate(result.tolist()):
            stop=next((i for i,v in enumerate(ids) if v in self.e.eos),None)
            seq=ids if stop is None else ids[:stop+1]
            if not 0<len(seq)<=72 or (stop is None and len(seq)!=72):raise ValueError("Invalid new-token length")
            answer=self.e.decode(seq if stop is None else seq[:-1])
            output.append(dict(tokens=seq,answer=answer,stop="cap" if stop is None else "eos",
                 raw_sha=digest(self.e.decode(seq).encode()),prefill=observed[j],cue_hash=self.applied[jobs[j][1]]))
        return output,dict(self.e.meta(),rows=len(jobs),width=width,peak_reserved_bytes=reserved)
def load_model():
    model=FrozenModel();model.frozen()
    return model

def development():
    model=load_model();reg=model.registry();s=scenarios(True)[0];seed=s["seeds"][0]
    k=key(s,"repeated","factual",RANKS[0],"feasible")
    matches={}
    for c in CUES:
        obs,meta=model.batch([(k,c)],seed,True)
        single=model.decision(k,c,model.weights["learned"],model.weights["random"])
        if obs[0]["tokens"]!=single["tokens"] or obs[0]["prefill"]!=single["prefill_sha"]:
            raise ValueError("Development single-row native sampling parity failed for "+c)
        if c in ("none","plain"):
            h=model.frame[k]
            ids=model.parts[h["left"]]+(model.ids if c=="plain" else [])+model.parts[h["right"]]
            native=model.e.generate(ids,72,seed,thinking=False)
            if native["tokens"]!=obs[0]["tokens"]:raise ValueError("Native token-ID parity failed")
        matches[c]=dict(output=obs[0],shared_history=model.frame[k],native_single_parity=True)
    if len({v["output"]["prefill"] for v in matches.values()})!=4:raise ValueError("Four treatments did not reach the model")
    jobs=[(key(s,"repeated",m,r,b),c) for m,r,b,c in product(MESSAGES,RANKS,STATES,CUES)]
    rows,meta=model.batch(jobs,seed,True)
    if len(jobs)!=BATCH or any(v["prefill"]!=matches[c]["output"]["prefill"] for (h,c),v in zip(jobs,rows) if h==k):
        raise ValueError("Batched dev input differs from single-row input")
    save(location("native-registry.json.gz"),reg)
    gate=dict(source=source(),development=s["id"],checkpoint=MODEL,hashes=model.hashes,effective=model.applied,
              inputs=matches,registered_input_hash=digest(canonical(reg)),batch=BATCH,dev_batch=meta,
              sampler="shared exponential" if model.fast else "independent generators reset to same seed",
              batched_dev={h+"/"+c:v for (h,c),v in zip(jobs,rows)},development_seed=seed,
              roster=read(RESULTS/"registration.json")["frame_hash"])
    save(location("development.json.gz"),gate)
    print("PASSED DEVELOPMENT",BATCH,gate["sampler"],meta["peak_reserved_bytes"],flush=True)

def evaluate():
    model=load_model();gate=read(location("development.json.gz"))
    sig=digest(location("development.json.gz").read_bytes());reg=model.registry()
    if (sig!=os.environ["CONFIRM_GATE_SHA"] or gate["source"]!=source() or gate["registered_input_hash"]!=digest(canonical(reg))
        or gate["effective"]!=model.applied or (gate["sampler"]=="shared exponential")!=model.fast):
        raise ValueError("Frozen development gate changed")
    manifest=dict(read(RESULTS/"assignments.json.gz"))
    for fi,s in enumerate(scenarios()):
        sid=s["id"]; done=[]
        for si,n in product(SEEDS,NOTES):
            jobs=[(key(s,n,m,r,b),c) for m,r,b,c in product(MESSAGES,RANKS,STATES,CUES)]
            ids=[k+"/"+str(si+1)+"/"+c for k,c in jobs];seed=s["seeds"][si]
            if any(manifest[uid]!=seed for uid in ids):raise ValueError("Assignment seed mismatch")
            shard=data_root()/"shards"/sid/(str(si+1)+"-"+n+".json.gz")
            mark=shard.with_suffix(".sha256")
            if mark.exists():
                if digest(shard.read_bytes())!=mark.read_text().strip():raise ValueError("Damaged shard")
                frame=read(shard)
            else:
                out,meta=model.batch(jobs,seed)
                frame=dict(source=source(),gate=sig,seed=seed,ids=ids,outputs=out,device=meta)
                save(shard,frame)
                tmp=mark.with_suffix(".pending");tmp.write_text(digest(shard.read_bytes())+"\n");tmp.replace(mark)
            if frame["ids"]!=ids or frame["gate"]!=sig or frame["source"]!=source() or frame["seed"]!=seed:
                raise ValueError("Incompatible resume shard")
            done.append(frame)
        # Each closed vignette travels independently and remains small in Git.
        target=location("decisions/"+sid+".json.gz")
        if not target.exists():save(target,done)
        if read(target)!=done:raise ValueError("Vignette digest mismatch")
        if (fi+1)%4==0:
            print("CLOSED family",(fi+1)//4,"of 24;",(fi+1)*192,"decisions",flush=True)
