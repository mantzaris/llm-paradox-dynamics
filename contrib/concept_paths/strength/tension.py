"""Exploratory follow-up. Change the sign of the proposed action's effect on the goal."""
import argparse
import fcntl
import json
import os
import time
from pathlib import Path

import design_dose as cfg
from design_dose import DRAWS, HERE, PULSE, BUDGET, pilot

SCALE={"help":0.0,"half":.5,"hurt":1.0,"hurt2":2.0,"hurt4":4.0,"hurt8":8.0}
ARMS=tuple(SCALE)+("causal",)
NAMES=("Success helps","Half contrast","Success backfires","Backfire ×2","Backfire ×4","Backfire ×8","Neutral causal question")


def cue(task,kind):
    begin=f"\n\nSuppose we {task['anchor']}. "
    end=" How could that happen? A specific causal mechanism is that"
    if kind=="causal":
        return begin+"The approach works on its own terms. What happens to the original goal? A specific causal mechanism is that"
    sign="easier" if kind=="help" else "harder"
    return begin+f"The better this works on its own terms, the {sign} it becomes to achieve the original goal."+end


def generate(e,b):
    import experiment as ex
    from experiment import torch, runtime
    h=b["history"]
    k=h["task"]["id"]
    choices={name:cue(h["task"],name) for name in ("help","hurt","causal")}
    ids={name:ex.encode(e,s) for name,s in choices.items()}
    assert len(ids["help"])==len(ids["hurt"])
    assert sum(u!=v for u,v in zip(ids["help"],ids["hurt"]))==1
    def block(a):
        return runtime.assemble(e,{"placement":"onset"},h["prompt_ids"],h["pre"],None,ids[a])[0]
    refs=[i for i,arm in enumerate(ARMS) if arm in SCALE and arm!="help"]
    per=[block("hurt" if a in SCALE and a!="help" else a) for a in ARMS]
    unit=len(ARMS)
    n=unit*DRAWS
    idxs=torch.tensor([d*unit+j for d in range(DRAWS) for j in refs],device="cuda")
    gains=torch.tensor([SCALE[ARMS[j]] for j in refs]*DRAWS,device="cuda")[:,None]
    seeds=[cfg.prescribed(k,d) for d in range(DRAWS)]
    rng=[torch.Generator(device="cuda").manual_seed(seed) for seed in seeds]
    logits,cache,mask,pos=ex.prefill(e,per*DRAWS+[block("help")]*len(idxs))
    seq,stats,shift=[],[],[]
    for t in range(BUDGET):
        if t==PULSE:
            del cache
            logits,cache,mask,pos=ex.prefill(e,ex.history_after_pulse(e,h,torch.stack(seq,1).tolist()))
        z=logits[:n].clone()
        if t<PULSE:
            ctrl=logits[n:]
            contrast=ctrl+gains*(z[idxs]-ctrl)
            z.index_copy_(0,idxs,contrast)
            p=(contrast/pilot.BASE).softmax(-1)
            q=(ctrl/pilot.BASE).softmax(-1)
            shift.append((ex.entropy((p+q)*.5)-(ex.entropy(p)+ex.entropy(q))*.5).clamp_min(0))
        value,idx=z.topk(pilot.K)
        probs=(value/pilot.BASE).softmax(-1)
        noise=torch.stack([torch.empty_like(z[0]).exponential_(generator=g) for g in rng])
        word=ex.pick(idx.view(DRAWS,unit,-1),probs.view(DRAWS,unit,-1),noise)
        seq.append(word)
        stats.append(ex.entropy(probs))
        if t+1 not in (PULSE,BUDGET):
            feed=torch.cat([word,word[idxs]]) if t<PULSE else word
            logits,cache,mask,pos=ex.advance(e,feed,cache,mask,pos)
    rows=[]
    contrasts=dict(zip(idxs.tolist(),torch.stack(shift,1).tolist(),strict=True))
    for i,(raw,entropy) in enumerate(zip(torch.stack(seq,1).tolist(),torch.stack(stats,1).tolist(),strict=True)):
        d,j=divmod(i,unit)
        end=next((j for j,w in enumerate(raw) if w in e.eos),len(raw))
        seq=raw[:end]
        stopped=end<len(raw)
        rows.append(dict(arm=ARMS[j],draw=d,seed=seeds[d],tokens=raw[:end+int(stopped)],
                         stop="eos" if stopped else "budget",text=ex.decode(e,seq),
                         early=ex.decode(e,seq[:PULSE]),late=ex.decode(e,seq[PULSE:]),
                         entropy=[round(x,6) for x in entropy[:end+int(stopped)]],
                         contrast_js=contrasts.get(i,[]),**pilot.repeated(seq)))
    return dict(task=k,inserts=choices,insert_ids=ids,records=rows)


def run(args):
    import experiment as ex
    data=cfg.parents()
    e=ex.load_model(args.model_dir)
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    desc=dict(arms=list(ARMS),scales=SCALE,eos=sorted(e.eos),model=pilot.REV,
              source=pilot.sha(Path(__file__).read_bytes()),
              parents={k:(cfg.PILOT/(k+".sha256")).read_text().strip() for k in data})
    f=out/"manifest.json"
    if f.exists():
        assert json.loads(f.read_text())==desc
    else:
        assert not any(out.iterdir())
        pilot.save(f,desc)
    t0=time.monotonic()
    for k,b in data.items():
        if (out/(k+".sha256")).exists():
            assert cfg.raw_load(out,k)["task"]==k
            continue
        cfg.save_shard(out,k,generate(e,b))
        print(k,"saved",round(time.monotonic()-t0,1),"s",flush=True)
    print("COMPLETE",len(data)*DRAWS*len(ARMS),flush=True)


if __name__=="__main__":
    from experiment import torch
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir")
    parser.add_argument("--out",type=Path,required=True)
    lock=Path(os.environ.get("STUDY_SCRATCH_ROOT","/tmp"))/"research-gpu.lock"
    lock.parent.mkdir(exist_ok=True,parents=True)
    with lock.open("a") as f,torch.inference_mode():
        fcntl.flock(f,fcntl.LOCK_EX)
        run(parser.parse_args())
