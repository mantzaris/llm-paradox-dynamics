"""Use the numbered study's exact input-embedding, sampling and memory checks."""
from itertools import product
import os

from control_replay.common import CFG,source
from paradox_study.core import data_root
from recovery_confirmation.engine import FrozenModel
from .design import (CUES,MESSAGES,MODEL,NOTES,NUMBERED,POSITIONS,RANKS,RESULTS,SEEDS,STATES,
                     canonical,digest,histories,history_key,numbered_reveal,read,render,save,scenarios)
from .checks import require

def output(name):
    return data_root()/"products"/name

class ProseModel(FrozenModel):
    def build(self):
        old=read(NUMBERED/"native-registry.json.gz")
        require(self.e.template==old["template"] and self.ids==old["instruction"] and self.closing==old["note_end"],
                "Tokenizer or working-note boundary changed")
        self.notes=old["forms"]
        self.seen_hashes={}
        self.worlds={s["id"]:dict(s,seed=s["seeds"][0]) for s in [*scenarios(True),*scenarios()]}
        strings={}
        self.parts={}
        for s in self.worlds.values():
            for n,m,r,b,pos in histories():
                key=history_key(s,n,m,r,b,pos)
                old_key=key.rsplit("/",1)[0]
                part=old["histories"][old_key]
                left,right=part["left"],part["right"]
                self.parts[left]=old["parts"][left]
                if right not in strings:
                    strings[right]=self.e.decode(old["parts"][right])
                template=strings[right]; numbered=numbered_reveal(s,r,b)
                require(template.count(numbered)==1 and template.startswith("<|im_end|>\n<|im_start|>user\n")
                        and template.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n"),"Native turn changed")
                value=template.replace(numbered,render(s,r,b,pos))
                h=self.part(value)
                require(len(self.parts[left])+len(self.parts[h])+len(self.ids)+72<=CFG["context"],"Request truncation")
                self.frame[key]=dict(left=left,right=h)

def jobs_for(s,n,pos):
    return [(history_key(s,n,m,r,b,pos),c) for m,r,b,c in product(MESSAGES,RANKS,STATES,CUES)]

def development():
    model=ProseModel();model.frozen()
    reg=model.registry();original=read(NUMBERED/"native-registry.json.gz")
    require(reg["effective"]==original["effective"] and reg["tensors"]==original["tensors"],"Effective cues differ from numbered study")
    scenario=scenarios(True)[0];seed=scenario["seeds"][0];matches={};batches={}
    for pos in POSITIONS:
        k=history_key(scenario,"repeated","factual",RANKS[0],"feasible",pos)
        for c in CUES:
            obs,meta=model.batch([(k,c)],seed,True)
            stock=model.decision(k,c,model.weights["learned"],model.weights["random"])
            require(obs[0]["tokens"]==stock["tokens"] and obs[0]["prefill"]==stock["prefill_sha"],"Native single-row sampler differs")
            if c in ("none","plain"):
                h=model.frame[k]
                ids=model.parts[h["left"]]+(model.ids if c=="plain" else [])+model.parts[h["right"]]
                require(model.e.generate(ids,72,seed,thinking=False)["tokens"]==obs[0]["tokens"],"Ordinary token input differs")
            matches[pos+"/"+c]=dict(output=obs[0],native=model.frame[k],native_single_parity=True)
        require(len({matches[pos+"/"+c]["output"]["prefill"] for c in CUES})==4,"Indistinguishable cues")
        jobs=jobs_for(scenario,"repeated",pos);rows,meta=model.batch(jobs,seed,True)
        require(len(jobs)==32 and all(v["prefill"]==matches[pos+"/"+c]["output"]["prefill"] for (h,c),v in zip(jobs,rows) if h==k),
                "Batched development input")
        batches[pos]=dict(meta=meta,outputs={h+"/"+c:v for (h,c),v in zip(jobs,rows)})
    save(output("native-registry.json.gz"),reg)
    save(output("development.json.gz"),dict(source=source(),model=MODEL,scenario=scenario["id"],seed=seed,
         roster=read(RESULTS/"registration.json")["frame_hash"],registry_sha=digest(canonical(reg)),
         tensors=model.hashes,effective=model.applied,matches=matches,batches=batches,fast=model.fast))
    print("PASSED four cues at both positions with native parity",flush=True)

def evaluate():
    gate=read(output("development.json.gz"))
    seal=digest(output("development.json.gz").read_bytes())
    require(seal==os.environ["PROSE_GATE_SHA"] and gate["source"]==source(),"Development gate or source")
    model=ProseModel();model.frozen()
    require(gate["registry_sha"]==digest(canonical(model.registry())) and gate["effective"]==model.applied
            and gate["fast"]==model.fast,"Development input registry changed")
    manifest=dict(read(RESULTS/"assignments.json.gz"))
    for i,s in enumerate(scenarios()):
        sid=s["id"]; completed=[]
        for si,n,pos in product(SEEDS,NOTES,POSITIONS):
            jobs=jobs_for(s,n,pos);seed=s["seeds"][si]
            ids=[k+"/"+str(si+1)+"/"+c for k,c in jobs]
            require(len(ids)==32 and all(manifest[k]==seed for k in ids),"Assignment mismatch")
            shard=data_root()/"shards"/sid/f"{si+1}-{n}-{pos}.json.gz"
            marker=shard.with_suffix(".sha256")
            if marker.is_file():
                require(digest(shard.read_bytes())==marker.read_text().strip(),"Damaged sealed shard")
                frame=read(shard)
            else:
                rows,meta=model.batch(jobs,seed)
                frame=dict(source=source(),gate=seal,seed=seed,ids=ids,outputs=rows,device=meta)
                save(shard,frame)
                temporary=marker.with_suffix(".pending")
                temporary.write_text(digest(shard.read_bytes())+"\n")
                temporary.replace(marker)
            require(frame["source"]==source() and frame["gate"]==seal and frame["ids"]==ids and frame["seed"]==seed,"Incompatible shard")
            completed.append(frame)
        path=output("decisions/"+sid+".json.gz")
        if not path.exists():save(path,completed)
        require(read(path)==completed,"Vignette archive changed")
        if (i+1)%4==0:print("CLOSED family",(i+1)//4,"of 24,",(i+1)*384,"decisions",flush=True)
