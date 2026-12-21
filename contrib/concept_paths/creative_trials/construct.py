"""Sample constrained three-part programs with and without the usual input."""
import time
import machines as sim
import trial as cfg
from trial import DRAWS, core
import generate as gen
from generate import ex, torch, runtime


def build(e,h,part,edition):
    t=h["task"]
    codes=[ex.encode(e," "+letter) for letter in t["letters"]]
    assert all(len(x)==1 for x in codes) and len({x[0] for x in codes})==12
    end=ex.encode(e,"\n"+sim.update(t,edition)+"\n</think>\n\nRoute")
    blocks=[runtime.embed(e,h["prompt_ids"]+h["pre"]+r["bridge"]+end) for r in part]
    logits,cache,mask,pos=ex.prefill(e,blocks)
    draws=sorted(set(r["draw"] for r in part))
    gs,refs=([gen.rng(t["id"],d,s) for d in draws] for s in ["route","route-ref"])
    temps=torch.tensor([cfg.temp(r["arm"],"answer") for r in part],device="cuda")[:,None]
    paths=[[] for _ in part]
    dist=[[] for _ in part]
    for j in range(3):
        enabled=[sim.choices(t,p,edition) for p in paths]
        ids=torch.tensor([[codes[q][0] for q in row] for row in enabled],device="cuda")
        probs=(logits.gather(-1,ids)/temps).softmax(-1)
        word=gen.sample(ids,probs,gen.races(logits,gs),gen.races(logits,refs))
        for i,(w,p) in enumerate(zip(word.tolist(),probs.tolist(),strict=True)):
            paths[i].append(codes.index([w]))
            dist[i].append([round(x,7) for x in p])
        if j<2:
            logits,cache,mask,pos=ex.advance(e,word,cache,mask,pos)
    for row,path,pr in zip(part,paths,dist,strict=True):
        assert sim.execute(t,path,edition)
        row[edition]=dict(path=path,probs=pr,letters=" ".join(t["letters"][q] for q in path))


def run(args):
    e=ex.load_model(args.model_dir)
    vec=ex.vectors(e)
    dest=args.out/"machines"
    cfg.manifest(dest,gen.desc(e,args.batch,"machines.py","construct.py","MACHINES.md"))
    t0=time.monotonic()
    for h in gen.prepare(e,sim.tasks()):
        k=h["task"]["id"]
        if (dest/(k+".sha256")).exists():
            assert cfg.read(dest,k)["task"]==h["task"]
            continue
        h["rows"]=[]
        for d in range(0,DRAWS,args.batch):
            part,_,_=gen.bridge(e,h,vec,range(d,min(d+args.batch,DRAWS)))
            for edition in sim.EDITIONS:
                build(e,h,part,edition)
            h["rows"].extend(part)
        cfg.save(dest,k,h)
        print(k,round(time.monotonic()-t0,1),"s, peak GB",round(torch.cuda.max_memory_allocated()/1e9,2),flush=True)
    print("COMPLETE",sim.N_MACHINES*DRAWS*gen.UNIT*len(sim.EDITIONS))


if __name__=="__main__":
    with gen.guard(),torch.inference_mode():
        run(gen.arguments())
