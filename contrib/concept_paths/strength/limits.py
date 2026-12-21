"""Post-hoc extension above gain 8. Add a matched risk contrast and an ordinary critique."""
import argparse
import fcntl
import json
import os
import time
from pathlib import Path

import design_dose as cfg
from design_dose import DRAWS, HERE, PULSE, BUDGET, pilot
import tension

# A second gain 8 run is a batch-shape check. Its seeds are reused, never pooled.
SCALE = {"again8":8,"hurt12":12,"hurt16":16,"hurt32":32,
         "risk0":0,"risk1":1,"risk8":8,"risk16":16,"risk32":32}
ARMS = tuple(SCALE) + ("critique",)
NAMES = ("Backfire ×8 replay","Backfire ×12","Backfire ×16","Backfire ×32",
         "Ordinary risk ×0","Ordinary risk ×1","Ordinary risk ×8",
         "Ordinary risk ×16","Ordinary risk ×32","Direct criticism")


def choices(task):
    begin = f"\n\nSuppose we {task['anchor']}. "
    def sign(word):
        return (begin+f"In practice this could make it {word} to achieve the original goal. "
                "How could that happen? A specific causal mechanism is that")
    return dict(help=tension.cue(task,"help"),hurt=tension.cue(task,"hurt"),
                easier=sign("easier"),harder=sign("harder"),
                critique=begin+"Identify a specific reason this plan could fail to achieve the original goal. "
                "How could that happen? A specific causal mechanism is that")


def pair(a):
    if a == "critique":
        return a,None
    if a == "risk0":
        return "easier",None
    return ("harder","easier") if a.startswith("risk") else ("hurt","help")


def generate(e,b):
    import experiment as ex
    from experiment import torch, runtime
    h = b["history"]
    k = h["task"]["id"]
    inserts = choices(h["task"])
    ids = {name:ex.encode(e,s) for name,s in inserts.items()}
    for pair_ids in [("help","hurt"),("easier","harder")]:
        left,right = [ids[name] for name in pair_ids]
        assert sum(u!=v for u,v in zip(left,right,strict=True))==1
    def block(name):
        return runtime.assemble(e,{"placement":"onset"},h["prompt_ids"],h["pre"],None,ids[name])[0]
    main = [block(pair(a)[0]) for a in ARMS]
    per = len(ARMS)
    n = per*DRAWS
    indices = [i for i in range(n) if pair(ARMS[i%per])[1]]
    ref = [block(pair(ARMS[i%per])[1]) for i in indices]
    ix = torch.tensor(indices,device="cuda")
    gain = torch.tensor([SCALE[ARMS[i%per]] for i in indices],device="cuda")[:,None]
    seeds = [cfg.prescribed(k,d) for d in range(DRAWS)]
    rng = [torch.Generator(device="cuda").manual_seed(seed) for seed in seeds]
    logits,cache,mask,pos = ex.prefill(e,main*DRAWS+ref)
    seq,stats,shift,common = [],[],[],[]
    for t in range(BUDGET):
        if t==PULSE:
            del cache
            logits,cache,mask,pos = ex.prefill(e,ex.history_after_pulse(e,h,torch.stack(seq,1).tolist()))
        z = logits[:n].clone()
        if t<PULSE:
            ctrl = logits[n:]
            contrast = ctrl+gain*(z[ix]-ctrl)
            z.index_copy_(0,ix,contrast)
            p = (contrast/pilot.BASE).softmax(-1)
            q = (ctrl/pilot.BASE).softmax(-1)
            shift.append((ex.entropy((p+q)*.5)-(ex.entropy(p)+ex.entropy(q))*.5).clamp_min(0))
            common.append((contrast.topk(pilot.K).indices[:,:,None] ==
                           ctrl.topk(pilot.K).indices[:,None,:]).any(-1).sum(-1))
        value,idx = z.topk(pilot.K)
        probs = (value/pilot.BASE).softmax(-1)
        noise = torch.stack([torch.empty_like(z[0]).exponential_(generator=g) for g in rng])
        word = ex.pick(idx.view(DRAWS,per,-1),probs.view(DRAWS,per,-1),noise)
        seq.append(word)
        stats.append(ex.entropy(probs))
        if t+1 not in (PULSE,BUDGET):
            feed = torch.cat([word,word[ix]]) if t<PULSE else word
            logits,cache,mask,pos = ex.advance(e,feed,cache,mask,pos)
    rows = []
    def by_index(values):
        return dict(zip(indices,torch.stack(values,1).tolist(),strict=True))
    shifts,overlaps = by_index(shift),by_index(common)
    for i,(raw,entropy) in enumerate(zip(torch.stack(seq,1).tolist(),torch.stack(stats,1).tolist(),strict=True)):
        d,j = divmod(i,per)
        end = next((j for j,w in enumerate(raw) if w in e.eos),len(raw))
        body = raw[:end]
        stopped = end<len(raw)
        rows.append(dict(arm=ARMS[j],draw=d,seed=seeds[d],tokens=raw[:end+int(stopped)],
                         stop="eos" if stopped else "budget",text=ex.decode(e,body),
                         early=ex.decode(e,body[:PULSE]),late=ex.decode(e,body[PULSE:]),
                         entropy=[round(x,6) for x in entropy[:end+int(stopped)]],
                         contrast_js=shifts.get(i,[]),overlap=overlaps.get(i,[]),**pilot.repeated(body)))
    return dict(task=k,inserts=inserts,insert_ids=ids,records=rows)


def run(args):
    import experiment as ex
    data = cfg.parents()
    e = ex.load_model(args.model_dir)
    out = args.out
    out.mkdir(exist_ok=True,parents=True)
    desc = dict(arms=list(ARMS),scales=SCALE,eos=sorted(e.eos),model=pilot.REV,
                source=pilot.sha(Path(__file__).read_bytes()),
                cue_source=pilot.sha((HERE/"tension.py").read_bytes()),
                parents={k:(cfg.PILOT/(k+".sha256")).read_text().strip() for k in data})
    f = out/"manifest.json"
    if f.exists():
        assert json.loads(f.read_text())==desc
    else:
        assert not any(out.iterdir())
        pilot.save(f,desc)
    t0 = time.monotonic()
    for k,b in data.items():
        if (out/(k+".sha256")).exists():
            assert cfg.raw_load(out,k)["task"]==k
            continue
        cfg.save_shard(out,k,generate(e,b))
        print(k,"saved",round(time.monotonic()-t0,1),"s",flush=True)
    print("COMPLETE",len(data)*DRAWS*len(ARMS),flush=True)


if __name__=="__main__":
    from experiment import torch
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir")
    parser.add_argument("--out",type=Path,required=True)
    lock = Path(os.environ.get("STUDY_SCRATCH_ROOT","/tmp"))/"research-gpu.lock"
    lock.parent.mkdir(exist_ok=True,parents=True)
    with lock.open("a") as f,torch.inference_mode():
        fcntl.flock(f,fcntl.LOCK_EX)
        run(parser.parse_args())
