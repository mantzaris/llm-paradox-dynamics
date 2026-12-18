"""Resume native Qwen decoding from the original embedding input and archived token IDs."""
import base64
from pathlib import Path
import os

import torch
from transformers import LogitsProcessor, LogitsProcessorList

from control_replay.common import CFG, source
from paradox_study.core import DEVICE, data_root
from prose_priority.checks import require
from prose_priority.design import CUES, POSITIONS, canonical, digest, history_key, read, save, scenarios
from prose_priority.gpu import ProseModel, jobs_for
from recovery_confirmation.engine import PairedSampling, generator, noise_vector
from recovery_confirmation.token_audit import token_bytes
from .design import CUT, LIMIT, ORIGINAL, RESULTS, prefix_id
from engine import tensor_hash

def output():
    return data_root()/"products"

class ContinuationSampler(LogitsProcessor):
    """Teacher-force the registered prefix and restore the random cursor before draw 73."""
    def __init__(self,seed,original,eligible,eos,pad,restore):
        self.seed=seed
        self.original=original
        self.active=torch.tensor(eligible,device=DEVICE,dtype=torch.bool)
        self.eos=eos
        self.restore=restore
        self.step=0
        self.sampler=PairedSampling(seed,len(original),True)
        self.lengths=torch.tensor([len(v["tokens"]) for v in original],device=DEVICE)
        self.saved=torch.tensor([v["tokens"]+[pad]*(CUT-len(v["tokens"])) for v in original],device=DEVICE)
        self.match=torch.tensor(True,device=DEVICE)
        self.cursor=None

    def __call__(self,input_ids,scores):
        step=self.step
        self.step+=1
        if step==CUT:
            original_state=self.sampler.common.get_state()
            self.cursor=tensor_hash(original_state)
            if self.restore:
                # The frozen native sampler took one exponential draw across the vocabulary per answer token.
                resumed=generator(self.seed)
                prototype=scores.new_empty((1,scores.shape[-1]))
                for _ in range(CUT):
                    noise_vector(prototype,resumed)
                require(torch.equal(resumed.get_state(),original_state),"Next-token random state")
                self.sampler.common.set_state(resumed.get_state())
        selected=self.sampler(input_ids,scores)
        if step<CUT:
            sampled=selected.argmax(-1)
            saved=self.saved[:,step]
            self.match &= ((sampled==saved)|(self.lengths<=step)).all()
            if self.restore:
                return torch.full_like(scores,-torch.inf).scatter_(1,saved[:,None],0.)
        elif self.restore:
            # Only the enrolled rows have a continuation. Terminate the other batch slots.
            closed=torch.full_like(selected,-torch.inf)
            closed[:,self.eos]=0.
            return torch.where(self.active[:,None],selected,closed)
        return selected

@torch.inference_mode()
def run_batch(model,jobs,original,eligible,seed,restore=True):
    pieces=[model.history(key,model.rows[cue]) for key,cue in jobs]
    lengths=[x.shape[1] for x,_ in pieces]
    width=max(lengths)
    require(len(jobs)==32 and width+LIMIT<=CFG["context"],"Original geometry or context limit")
    first=pieces[0][0]
    inputs=first.new_zeros((len(jobs),width,first.shape[-1]))
    mask=torch.zeros((len(jobs),width),device=DEVICE,dtype=torch.long)
    for j,((value,_),length) in enumerate(zip(pieces,lengths)):
        inputs[j,-length:]=value[0]
        mask[j,-length:]=1
    checked=[]
    def inspect(module,args,kwargs):
        if checked:return
        actual=kwargs["inputs_embeds"]
        require(actual.device==DEVICE and torch.equal(inputs,actual),"Original embedding prefill")
        for j,((key,cue),length,(_,offset)) in enumerate(zip(jobs,lengths,pieces)):
            visible=actual[j,-length:]
            h=tensor_hash(visible)
            require(h==original[j]["prefill"] and tensor_hash(visible[offset:offset+len(model.rows[cue])])==
                    original[j]["cue_hash"]==model.applied[cue],"Input or cue changed")
            checked.append(h)
    pad=model.e.tok.pad_token_id or model.e.tok.eos_token_id
    sampler=ContinuationSampler(seed,original,eligible,model.closing,pad,restore)
    hook=model.e.model.register_forward_pre_hook(inspect,with_kwargs=True)
    torch.cuda.reset_peak_memory_stats()
    try:
        generated=model.e.model.generate(inputs_embeds=inputs,attention_mask=mask,use_cache=True,do_sample=False,
                  temperature=1.,top_k=50,top_p=1.,max_new_tokens=LIMIT,
                  logits_processor=LogitsProcessorList([sampler]),pad_token_id=pad)
    finally:
        hook.remove()
    require(bool(sampler.match.item()) and sampler.cursor and len(checked)==len(jobs),"Published token replay or RNG cursor")
    require(generated.device==DEVICE and model.e.cache_tensors>0 and torch.cuda.max_memory_reserved()<=CFG["allocation_bytes"],
            "Single-GPU decoding or memory limit")
    sequences=[]
    for j,ids in enumerate(generated.tolist()):
        end=next((i+1 for i,t in enumerate(ids) if t in model.e.eos),len(ids))
        seq=ids[:end]
        require(seq[:len(original[j]["tokens"])]==original[j]["tokens"],"Original answer changed")
        sequences.append(seq)
    meta=dict(model.e.meta(),width=width,original_rows=len(jobs),reserved_bytes=torch.cuda.max_memory_reserved(),
              original_tokens_matched=sum(len(v["tokens"]) for v in original),rng_at_73=sampler.cursor)
    return sequences,meta

def load_model():
    model=ProseModel()
    model.frozen()
    require(model.fast is True and read(ORIGINAL/"development.json.gz")["fast"] is True,"Published sampler")
    require(digest(canonical(model.registry()))==read(ORIGINAL/"development.json.gz")["registry_sha"],
            "Frozen native histories and cues")
    return model

def development():
    model=load_model()
    baseline=read(ORIGINAL/"development.json.gz")
    scenario=scenarios(True)[0]
    matched={}
    for position in POSITIONS:
        jobs=jobs_for(scenario,"repeated",position)
        rows=[baseline["batches"][position]["outputs"][k+"/"+c] for k,c in jobs]
        active=[v["stop"]=="cap" for v in rows]
        uninterrupted,first=run_batch(model,jobs,rows,active,baseline["seed"],False)
        resumed,second=run_batch(model,jobs,rows,active,baseline["seed"])
        require(first["rng_at_73"]==second["rng_at_73"],"Excluded random state")
        comparisons={}
        for j,(key,cue) in enumerate(jobs):
            if not active[j]:continue
            require(resumed[j]==uninterrupted[j] and len(resumed[j])>CUT,"Split/uninterrupted suffix")
            comparisons[key+"/"+cue]=dict(prefix=prefix_id(rows[j]),suffix_tokens=len(resumed[j])-CUT,
                stopped=resumed[j][-1] in model.e.eos,suffix_sha256=digest(canonical(resumed[j][CUT:])))
        require(len(comparisons)>0,"No excluded prefix crossed token 72")
        matched[position]=dict(comparisons=comparisons,uninterrupted=first,restored=second)
    save(output()/"development.json",dict(source=source(),seed=baseline["seed"],scenario=scenario["id"],
         roster=read(RESULTS/"registration.json")["roster_sha256"],model=model.e.revision,
         template=model.e.template,tensors=model.hashes,effective=model.applied,mode="original RNG at token 73",
         positions=matched))
    print("Verified split and uninterrupted tokens at both positions",flush=True)

def evaluate():
    gate_path=output()/"development.json"
    gate=read(gate_path)
    gate_hash=digest(gate_path.read_bytes())
    require(gate_hash==os.environ["CONTINUATION_GATE_SHA"] and gate["source"]==source(),"Published development gate")
    model=load_model()
    require(gate["tensors"]==model.hashes and gate["effective"]==model.applied,"Frozen treatment tensors")
    registered=read(RESULTS/"eligible.json.gz")
    batch_count=0
    seen=set()
    used_tokens=set()
    family_hashes={}
    worlds=scenarios()
    families=list(dict.fromkeys(s["family"] for s in worlds))
    for family in families:
        records={}
        receipts={}
        for s in (s for s in worlds if s["family"]==family):
            for frame in read(ORIGINAL/"decisions"/(s["id"]+".json.gz")):
                ids=frame["ids"]
                active=[k in registered for k in ids]
                if not any(active):continue
                uid=digest(canonical(ids))
                path=data_root()/"shards"/(uid+".json.gz")
                seal=path.with_suffix(".sha256")
                if seal.exists():
                    require(digest(path.read_bytes())==seal.read_text().strip(),"Resumed shard digest")
                    packet=read(path)
                else:
                    jobs=[(k.rsplit("/",2)[0],k.rsplit("/",1)[1]) for k in ids]
                    rows=frame["outputs"]
                    seqs,meta=run_batch(model,jobs,rows,active,frame["seed"])
                    entries={}
                    for j,key in enumerate(ids):
                        if not active[j]:continue
                        original=rows[j]
                        seq=seqs[j]
                        suffix=seq[CUT:]
                        natural=suffix[-1] in model.e.eos
                        require(0<len(suffix)<=LIMIT-CUT and (natural or len(seq)==LIMIT),"Answer limit")
                        require(prefix_id(original)==registered[key]["prefix_sha256"],"Prefix binding")
                        entries[key]=dict(tokens=suffix,stop="eos" if natural else "cap",added=len(suffix),total=len(seq),
                            seed=frame["seed"],prefix_sha256=prefix_id(original),prefill=original["prefill"],
                            cue_hash=original["cue_hash"],batch=uid,answer_sha256=digest(model.e.decode(seq[:-1] if natural else seq).encode()),
                            raw_sha256=digest(model.e.decode(seq).encode()))
                    packet=dict(source=source(),gate=gate_hash,group=uid,seed=frame["seed"],records=entries,device=meta)
                    save(path,packet)
                    tmp=seal.with_suffix(".pending")
                    tmp.write_text(digest(path.read_bytes())+"\n")
                    tmp.replace(seal)
                require(packet["source"]==source() and packet["gate"]==gate_hash and packet["group"]==uid and
                        set(packet["records"])=={k for k,keep in zip(ids,active) if keep},"Sealed batch membership")
                for key,row in packet["records"].items():
                    require(key not in seen and row["prefix_sha256"]==registered[key]["prefix_sha256"],"Duplicate or replaced prefix")
                    seen.add(key)
                    used_tokens.update(row["tokens"])
                records.update(packet["records"])
                receipts[uid]=dict(seed=packet["seed"],device=packet["device"],shard_sha256=seal.read_text().strip())
                batch_count+=1
        dest=output()/"suffixes"/(family+".json.gz")
        material=dict(source=source(),gate=gate_hash,records=records,batches=receipts)
        if dest.exists():require(read(dest)==material,"Previously sealed family changed")
        else:save(dest,material)
        family_hashes[family]=digest(dest.read_bytes())
        print("SEALED",family,len(seen),"of",len(registered),flush=True)
    require(set(registered)==seen and len(seen)==731,"Complete adaptive endpoint")
    dictionary=token_bytes(model.e.tok,sorted(used_tokens))
    save(output()/"collection.json",dict(source=source(),gate=gate_hash,n=len(seen),batches=batch_count,
        families=family_hashes,mode=gate["mode"],suffix_token_bytes={str(k):base64.b64encode(v).decode() for k,v in dictionary.items()}))
