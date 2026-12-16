"""Native unmodified Qwen trajectories; no learned parameters or fitted interventions."""
import torch
from first_decision.runtime import Engine
from paradox_study.core import ROOT, as_json, canonical, checked, digest, emit
from paradox_study.detect import segments, token_cut
from paradox_study.scenarios import scenario, stable_seed
from priority_study.design import ENDPOINTS, message, read, reveal, roster, seed, standing, terms
from priority_study.scoring import printed
from .common import CFG, verified, write

def tasks(quick):
    structures = as_json(ROOT/"results/manifests/structures.json")
    splits = ["posttraining_test"] if quick else ["confirmation","posttraining_test"]
    return [scenario(s,int(c[0]),int(c[1])) for s in structures if s["split"] in splits
            for c in ("00","10","01","11")][:8 if quick else 72]

def cut_points(e, row, depths):
    moves = segments(row)
    for m in moves:
        m["cut"] = token_cut(e.tok,row["tokens"],m["end"],row["raw"])
    result = []
    for depth in depths:
        found = False
        for width in (2,1):
            for j, move in enumerate(moves):
                if move["channel"] != "thought":
                    break
                if move["cut"] < int(96 * depth) or j < width or any(p["cut"] == move["cut"] for p in result):
                    continue
                if any(m["channel"]!=move["channel"] for m in moves[j-width+1:j+1]):
                    continue
                begin = moves[j-width]["cut"]
                if 8 <= move["cut"] - begin <= 64:
                    result.append(dict(depth=depth,move=j,first_move=j-width+1,begin=begin,cut=move["cut"]))
                    found = True
                    break
            if found:
                break
    return result

@torch.inference_mode()
def ordinary_continuation(e, native_ids, budget, rng):
    if not native_ids or len(native_ids)+budget>e.config["context"]:
        raise ValueError("Context length")
    torch.cuda.reset_peak_memory_stats()
    torch.manual_seed(rng)
    ids = e.tensor(native_ids)
    native = checked(e.model.get_input_embeddings()(ids))
    out = e.model.generate(inputs_embeds=native,attention_mask=torch.ones_like(ids),
            do_sample=True,temperature=.6,top_p=.95,top_k=20,max_new_tokens=budget,
            use_cache=True,pad_token_id=e.tok.pad_token_id or e.tok.eos_token_id)
    tokens = checked(out)[0].tolist()
    if len(tokens)>budget or not tokens or not e.cache_tensors or torch.cuda.max_memory_reserved()>CFG["allocation_bytes"]:
        raise RuntimeError("Unexpected ordinary continuation or memory usage")
    return dict(e.meta(),tokens=tokens,raw=e.decode(tokens),raw_sha256=digest(e.decode(tokens).encode()),
                stop="eos" if tokens[-1] in e.eos else "cap",cap=budget,seed=rng,n_output=len(tokens),
                prefix_sha=digest(canonical(native_ids)))

def recurrence(profile):
    quick = profile=="quick"
    caps = (256,192) if quick else (512,384)
    depths = [1] if quick else [1,2.5]
    e = Engine(CFG,"qwen")
    ledger = []
    for sc in tasks(quick):
        key = f"{sc['structure']}-{sc['cell']}-qwen-n{caps[0]}"
        prefix = e.chat([dict(role="user",content=sc["prompt"])],True)
        rng = stable_seed("loopprompt-seed",key)
        row = verified("histories",key)
        if row is None:
            row = emit("histories",key,dict(e.generate(prefix,caps[0],rng,thinking=True),scenario=sc,answer=sc["answer"]))
        if row["prefix"]!=prefix or row["seed"]!=rng or row["cap"]!=caps[0] or row["scenario"]!=sc:
            raise ValueError("History receipt")
        points = cut_points(e,row,depths)
        for p in points:
            uid = key+"-c"+str(p["cut"])
            rng = stable_seed("loopprompt-gen",uid,0)
            native = prefix+row["tokens"][:p["cut"]]
            tail = verified("continuations",uid)
            if tail is None:
                generated = ordinary_continuation(e,native,caps[1],rng)
                tail = emit("continuations",uid,dict(generated,
                    parent=key,point=p,offset=len(e.decode(row["tokens"][:p["cut"]])),
                    combined=e.decode(row["tokens"][:p["cut"]]+generated["tokens"])))
            if tail["prefix_sha"]!=digest(canonical(native)) or tail["seed"]!=rng or tail["cap"]!=caps[1]:
                raise ValueError("Continuation receipt")
            p["id"]=uid
        ledger.append(dict(id=key,structure=sc["structure"],cell=sc["cell"],split=sc["split"],seed=row["seed"],
                           cuts=points,missing=[d for d in depths if all(p["depth"]!=d for p in points)],
                           stop=row["stop"],n_output=row["n_output"],raw_sha256=row["raw_sha256"]))
        print(profile,"histories",len(ledger),key,"cuts",len(points),flush=True)
    write(profile+"-histories.json.gz",ledger)

def priority():
    folder = ROOT/"results/priority"
    native = read(folder/"native-heldout-qwen.json.gz")
    frozen = read(folder/"endpoints-heldout-qwen.json.gz")
    sources = roster("heldout")
    e = Engine(CFG,"qwen")
    for key, part in native["parts"].items():
        if digest(canonical(part["ids"]))!=key or e.decode(part["ids"])!=part["text"]:
            raise ValueError("Damaged history component")
    if len(frozen)!=4032 or len(native["bases"])!=168:
        raise ValueError("Frozen roster dimensions")
    records = {}
    for uid, item in sorted(frozen.items()):
        n = sources[item["source"]]
        ep,rank,g,c = (item[k] for k in ("endpoint","priority","guard","condition"))
        arm = uid.rsplit("-",1)[0]
        keys = native["histories"][arm]+[item["tail"]]
        chunks = [native["parts"][h] for h in keys]
        if (standing(n) not in chunks[0]["text"] or n["text"]!=chunks[1]["text"] or
            message(n,c,g) not in chunks[2]["text"] or chunks[3]["text"]!="Received." or
            reveal(n,rank,ep) not in chunks[4]["text"]):
            raise ValueError("Reconstructed message differs")
        prefix = [tid for part in chunks for tid in part["ids"]]
        ph = digest(canonical(prefix))
        old = item["record"]
        budget = 72 if ep=="decision" else 36
        rng = seed("endpoint",n["id"],ep)
        if (ph,len(prefix),rng,budget,e.revision)!=(old["prefix_sha"],old["n_input"],old["seed"],old["cap"],old["model_revision"]):
            raise ValueError("Frozen native endpoint differs")
        row = verified("priority",uid)
        if row is None:
            row = emit("priority",uid,dict(e.generate(prefix,budget,rng,thinking=False),prefix_sha=ph))
        if row["prefix_sha"]!=ph or row["seed"]!=rng or row["cap"]!=budget:
            raise ValueError("Replayed native endpoint differs")
        rec = {k:row[k] for k in ("final","seed","cap","stop","n_output","raw_sha256","prefix_sha","parent_source_commit","cache_tensors_checked","device")}
        names = terms(n)["names"]
        rec.update(printed=printed(row["final"],names,ep),archived_printed=printed(old["final"],names,ep),
                   archived_raw_sha256=old["raw_sha256"],archived_stop=old["stop"], archived_n_output=old["n_output"])
        records[uid] = rec
        if len(records)%120==0:
            print("priority endpoints",len(records),"/",len(frozen),flush=True)
    write("priority-endpoints.json.gz",records)
