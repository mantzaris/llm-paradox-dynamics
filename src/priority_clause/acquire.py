"""Generate first decisions and sibling probes after the frozen ordinary-text insertions."""
import os
import torch
from control_replay.common import CFG, source, verified, write
from first_decision.runtime import Engine
from paradox_study.core import as_json, canonical, checked, data_root, digest, emit
from priority_study.design import ROOT, message, read, reveal, seed, standing, terms
from priority_study.scoring import printed
from .design import OUT, PARITY, addition, registration, sources

def frame(engine):
    spans=registration();notes=sources()
    native=read(ROOT/"results/priority/native-heldout-qwen.json.gz")
    entries=read(ROOT/"results/priority/endpoints-heldout-qwen.json.gz")
    old=read(ROOT/"results/control_replay/priority-endpoints.json.gz")
    if len(entries)!=4032 or set(entries)!=set(old):raise ValueError("Untreated roster")
    for key,part in native["parts"].items():
        if digest(canonical(part["ids"]))!=key or engine.decode(part["ids"])!=part["text"]:
            raise ValueError("Frozen tokenizer component")
    inserts={}
    for k,span in spans.items():
        txt=addition(span["text"]);ids=engine.tok.encode(txt,add_special_tokens=False)
        if engine.decode(ids)!=txt or digest(txt.encode())!=span["copied_sha256"]:raise ValueError(k)
        inserts[k]=ids
    return spans,notes,native,entries,old,inserts

def endpoint(uid,item,native,n,archive,revision):
    ep=item["endpoint"];refs=native["histories"][uid.rsplit("-",1)[0]]+[item["tail"]]
    parts=[native["parts"][r] for r in refs];o=item["record"]
    if (standing(n) not in parts[0]["text"] or parts[1]["text"]!=n["text"] or
            message(n,item["condition"],item["guard"]) not in parts[2]["text"] or
            parts[3]["text"]!="Received." or reveal(n,item["priority"],ep) not in parts[4]["text"]):
        raise ValueError("Changed source conversation "+uid)
    ids=[i for p in parts for i in p["ids"]];ph=digest(canonical(ids))
    rng=seed("endpoint",n["id"],ep);budget=72 if ep=="decision" else 36
    if (ph,rng,budget)!=(archive["prefix_sha"],archive["seed"],archive["cap"]) or (ph,rng,budget,revision)!=(o["prefix_sha"],o["seed"],o["cap"],o["model_revision"]):
        raise ValueError("Changed paired history "+uid)
    if archive["raw_sha256"]!=o["raw_sha256"]:raise ValueError("Published untreated series mismatch")
    return ids,rng,budget,ph

@torch.inference_mode()
def unchanged_lookup(e,ids,cap,rng):
    """Parity check using only the model's own vocabulary rows for the archived request."""
    torch.cuda.reset_peak_memory_stats();torch.manual_seed(rng)
    native=e.tensor(ids)
    if len(ids)+cap>CFG["context"]:raise ValueError("Parity context")
    outputs=e.model.generate(inputs_embeds=checked(e.model.get_input_embeddings()(native)),attention_mask=torch.ones_like(native),
        max_new_tokens=cap,use_cache=True,do_sample=True,temperature=.7,top_p=.8,top_k=20,
        pad_token_id=e.tok.pad_token_id or e.tok.eos_token_id)
    tokens=checked(outputs)[0].tolist()
    if not 0<len(tokens)<=cap or not e.cache_tensors or torch.cuda.max_memory_reserved()>CFG["allocation_bytes"]:
        raise ValueError("Unexpected parity generation")
    eos=tokens[-1] in e.eos;raw=e.decode(tokens);final=e.decode(tokens[:-1] if eos else tokens)
    return dict(e.meta(),tokens=tokens,prefix=ids,seed=rng,cap=cap,n_output=len(tokens),stop="eos" if eos else "cap",
                final=final,raw=raw,raw_sha256=digest(raw.encode()))

def record(e,group,k,ids,cap,rng,ph,extra=()):
    h=digest(canonical(ids));row=verified(group,k)
    if row is None:
        fields=(unchanged_lookup(e,ids,cap,rng) if group=="ordinary-lookup" else
                e.generate(ids,cap,rng,thinking=False))
        row=emit(group,k,dict(fields,prefix_sha=h,untreated_prefix_sha=ph,**dict(extra)))
    if (row["prefix_sha"],row["seed"],row["cap"],row["model_revision"],row["untreated_prefix_sha"])!=(h,rng,cap,e.revision,ph):
        raise ValueError("Resume receipt differs "+k)
    return row

def matches(row,arch,n,ep):
    return (row["raw_sha256"],row["stop"],row["n_output"],printed(row["final"],terms(n)["names"],ep))==(
        arch["raw_sha256"],arch["stop"],arch["n_output"],arch["printed"])

def parity():
    e=Engine(CFG,"qwen");spans,notes,native,entries,old,_=frame(e);checks={}
    for k,item in sorted(entries.items()):
        n=notes[item["source"]]
        if n["id"] not in PARITY:continue
        ids,rng,cap,ph=endpoint(k,item,native,n,old[k],e.revision)
        row=record(e,"ordinary-lookup",k,ids,cap,rng,ph)
        same=matches(row,old[k],n,item["endpoint"])
        diag=None
        if not same:
            plain=record(e,"ordinary-native",k,ids,cap,rng,ph)
            diag=dict(same=matches(plain,old[k],n,item["endpoint"]),raw_sha256=plain["raw_sha256"],final=plain["final"])
        checks[k]=dict(prefix_sha=ph,seed=rng,cap=cap,same=same,stop=row["stop"],raw_sha256=row["raw_sha256"],
                       archived_sha256=old[k]["raw_sha256"],native_diagnosis=diag)
    if len(checks)!=72:raise ValueError("Incomplete sentinel checks")
    drift=any(v["native_diagnosis"] and not v["native_diagnosis"]["same"] for v in checks.values())
    write("parity.json",dict(source=source(),span_registry=digest((OUT/"registration.json").read_bytes()),checks=checks,
                             fresh_controls_required=drift))
    print("Parity complete",sum(x["same"] for x in checks.values()),"of 72 identical, fresh controls required",drift,flush=True)

def compact(row,item,n):
    keys=("final","raw_sha256","prefix_sha","untreated_prefix_sha","stop","seed","cap","n_output","device",
          "cache_tensors_checked","model_revision","peak_reserved_bytes","device_used_bytes","parent_source_commit")
    r={k:row[k] for k in keys}
    return dict(r,source=n["id"],endpoint=item["endpoint"],priority=item["priority"],guard=item["guard"],
                condition=item["condition"],printed=printed(row["final"],terms(n)["names"],item["endpoint"]))

def collect():
    gen=os.environ["STUDY_GENERATION_COMMIT"]
    parity_root=data_root().parent/("paradox-control-priority-clause-parity-"+gen[:12])
    gate=as_json(parity_root/"products/parity.json")
    if len(gate["checks"])!=72 or gate["source"]!=gen or gate["span_registry"]!=digest((OUT/"registration.json").read_bytes()):
        raise ValueError("Unverified parity gate")
    e=Engine(CFG,"qwen");spans,notes,native,entries,old,inserts=frame(e)
    out={};contemporary={}
    for k,item in sorted(entries.items()):
        src=item["source"];n=notes[src]
        ids,rng,cap,ph=endpoint(k,item,native,n,old[k],e.revision)
        extra=inserts[src]
        if e.decode(ids+extra)!=e.decode(ids)+addition(spans[src]["text"]):raise ValueError("Changed boundary text "+k)
        r=record(e,"factual-clauses",k,ids+extra,cap,rng,ph,dict(note_source=src,addition_sha=digest(canonical(extra))))
        out[k]=compact(r,item,n)
        if gate["fresh_controls_required"]:
            row=record(e,"contemporary-ordinary",k,ids,cap,rng,ph);contemporary[k]=compact(row,item,n)
        if len(out)%120==0:print("Completed priority clause endpoints",len(out),"/",len(entries),flush=True)
        if len(out) in (1008,2016,3024):
            write("checkpoint-"+str(len(out))+".json",dict(source=source(),count=len(out),
                  sorted_output_digest=digest(canonical({k:v["raw_sha256"] for k,v in out.items()}))))
    write("native-additions.json.gz",inserts)
    write("endpoints.json.gz",out)
    if contemporary:write("contemporaneous.json.gz",contemporary)
    print("Completed all",len(out),"new factual-clause endpoints",flush=True)
