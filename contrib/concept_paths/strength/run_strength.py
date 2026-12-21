"""Run new arms and join the frozen control windows on one local GPU."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import time

import design_dose as cfg
from design_dose import pilot, HERE, DRAWS, NEW, OLD, GAIN, BUDGET, PULSE
import experiment as ex
from experiment import torch, transformers, runtime
from safetensors.torch import load_file


def js(p,q):
    return (ex.entropy((p+q)*.5)-(ex.entropy(p)+ex.entropy(q))*.5).clamp_min(0)


def blocks(e,h,vec):
    rows, shadows, inserts = [],[],[]
    sizes = set()
    for d in range(DRAWS):
        for arm in NEW:
            body,ref = cfg.insert(h["task"],arm,d)
            def assemble(s):
                return runtime.assemble(e,{"placement":"onset"},h["prompt_ids"],h["pre"],
                                        vec.get(arm),ex.encode(e,s))[0]
            x = assemble(body)
            rows.append(x)
            length = x.shape[1]-len(h["pre"])-len(h["prompt_ids"])
            if arm in cfg.COUNTS or ref:
                sizes.add(length)
            if ref:
                y = assemble(ref)
                assert y.shape == x.shape
                shadows.append(y)
            inserts.append(dict(arm=arm,draw=d,text=body,reference=ref,length=length))
    assert len(sizes)==1, sizes
    assert max(x.shape[1] for x in rows)+BUDGET <= e.config["context"]
    return rows+shadows,inserts


def one_task(e,b,vec):
    h = b["history"]
    key = h["task"]["id"]
    blocks_all, inserts = blocks(e,h,vec)
    width = len(NEW)
    n = width*DRAWS
    dev = "cuda"
    seeds = [cfg.prescribed(key,d) for d in range(DRAWS)]
    assert all(seeds[r["draw"]]==r["seed"] for r in b["records"])
    rng = [torch.Generator(device=dev).manual_seed(seed) for seed in seeds]
    combine = torch.tensor([i for i,ins in enumerate(inserts) if ins["arm"] in GAIN],device=dev)
    gains = torch.tensor([GAIN[q["arm"]] for q in inserts if q["arm"] in GAIN],device=dev)[:,None]
    temps = torch.tensor([[cfg.temp(a,t) for a in NEW]*DRAWS for t in range(BUDGET)],device=dev)[:, :, None]
    logits,cache,mask,pos = ex.prefill(e,blocks_all)
    draws,entropies,first,contrasts = [],[],[],[]
    for t in range(BUDGET):
        if t==PULSE:
            del cache
            logits,cache,mask,pos = ex.prefill(e,ex.history_after_pulse(e,h,torch.stack(draws,1).tolist()))
        scores = logits[:n].clone()
        if t<PULSE:
            reference = logits[n:]
            guided = reference+gains*(scores[combine]-reference)
            scores.index_copy_(0,combine,guided)
            p = (guided/pilot.BASE).softmax(-1)
            q = (reference/pilot.BASE).softmax(-1)
            contrasts.append(js(p,q))
        val,idx = scores.topk(pilot.K)
        probs = (val/temps[t]).softmax(-1)
        if t==0:
            dist = (scores/temps[t]).softmax(-1)
            baseline = torch.arange(DRAWS,device=dev).repeat_interleave(width)*width+NEW.index("zero")
            base = dist[baseline]
            d = js(base,dist)
            overlaps = (idx[:,:,None]==idx[baseline,None,:]).any(-1).sum(-1)
            for i,(j,o,z) in enumerate(zip(d.tolist(),overlaps.tolist(),idx.tolist())):
                first.append(dict(js_zero=j,shared20=o,top20=z))
        entropies.append(ex.entropy(probs))
        noise = torch.stack([torch.empty_like(scores[0]).exponential_(generator=g) for g in rng])
        word = ex.pick(idx.view(DRAWS,width,-1),probs.view(DRAWS,width,-1),noise)
        draws.append(word)
        if t+1 not in (PULSE,BUDGET):
            feed = torch.cat([word,word[combine]]) if t<PULSE else word
            logits,cache,mask,pos = ex.advance(e,feed,cache,mask,pos)
    del cache
    new = torch.stack(draws,1).tolist()
    entropy = torch.stack(entropies,1).tolist()
    divergences = dict(zip(combine.tolist(),torch.stack(contrasts,1).tolist(),strict=True))
    rows = []
    def add(arm,d,ids,ent,**kw):
        end = next((i for i,tok in enumerate(ids) if tok in e.eos),len(ids))
        stop = end<len(ids)
        seq = ids[:end]
        text = ex.decode(e,seq)
        rows.append(dict(arm=arm,draw=d,seed=seeds[d],tokens=ids[:end+int(stop)],
                         stop="eos" if stop else "budget",text=text,
                         early=ex.decode(e,seq[:PULSE]),late=ex.decode(e,seq[PULSE:]),
                         entropy=[round(x,6) for x in ent[:end+int(stop)]],**pilot.repeated(seq),**kw))
    for old in b["records"]:
        if old["arm"] in OLD:
            add(old["arm"],old["draw"],old["tokens"][:BUDGET],old["entropy"][:BUDGET])
    for i,(ids,ent) in enumerate(zip(new,entropy,strict=True)):
        d,j = divmod(i,width)
        add(NEW[j],d,ids,ent,first=first[i],contrast_js=divergences.get(i,[]))
    return dict(task=key,records=rows,inserts=inserts)


def run(args):
    start=time.monotonic()
    data = cfg.parents()
    e = ex.load_model(args.model_dir)
    folder=args.out
    folder.mkdir(exist_ok=True,parents=True)
    initial = ex.vectors(e)["init"]
    trained = load_file(str(pilot.ROOT/"contrib/loop_prompt/results/induction/soft_prompt.safetensors"))["vectors"].float()
    vec = {"soft70":initial.lerp(trained,.7),"soft100":trained}
    meta = dict(arms=list(cfg.ARMS),gain=GAIN,pulse=PULSE,budget=BUDGET,draws=DRAWS,
                model=pilot.REV,weights=pilot.WEIGHTS,device=torch.cuda.get_device_name(),
                eos=sorted(e.eos),torch=str(torch.__version__),transformers=transformers.__version__,
                sources={f:pilot.sha((HERE/f).read_bytes()) for f in ("design_dose.py","run_strength.py","../experiment.py","../design.py")},
                parents={k:(cfg.PILOT/(k+".sha256")).read_text().strip() for k in data})
    path=folder/"manifest.json"
    if path.exists():
        assert json.loads(path.read_text())==meta
    else:
        assert not any(folder.iterdir())
        pilot.save(path,meta)
    for key,b in data.items():
        if (folder/(key+".sha256")).exists():
            assert cfg.raw_load(folder,key)["task"]==key
            continue
        value = one_task(e,b,vec)
        cfg.save_shard(folder,key,value)
        print("SAVED",key,len(value["records"]),round(time.monotonic()-start,1),
              "seconds",round(torch.cuda.max_memory_reserved()/1e9,2),"GB peak reserved",flush=True)
    print("COMPLETE",len(data)*len(cfg.ARMS)*DRAWS,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--model-dir")
    lock=Path(os.environ.get("STUDY_SCRATCH_ROOT","/tmp"))/"research-gpu.lock"
    lock.parent.mkdir(exist_ok=True,parents=True)
    with lock.open("a") as f,torch.inference_mode():
        fcntl.flock(f,fcntl.LOCK_EX)
        run(parser.parse_args())
