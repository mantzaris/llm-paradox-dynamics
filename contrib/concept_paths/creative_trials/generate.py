"""Local 4B generation. The simulator reuses prepare() and bridge()."""
import argparse, fcntl, os, re, time
from pathlib import Path
import trial as cfg
from trial import ARMS, BRIDGE, DRAWS, ANSWER, GUIDED, core
import experiment as ex
from experiment import torch, runtime

UNIT = len(ARMS)
REF = ARMS.index("ref")


def guard():
    lock=Path(os.environ.get("STUDY_SCRATCH_ROOT","/tmp"))/"research-gpu.lock"
    lock.parent.mkdir(exist_ok=True,parents=True)
    f=lock.open("a")
    fcntl.flock(f,fcntl.LOCK_EX)
    return f


def rng(task,d,stream="paired"):
    return torch.Generator(device="cuda").manual_seed(cfg.seed(task,d,stream))


def races(logits,gs):
    return torch.stack([torch.empty_like(logits[0]).exponential_(generator=g) for g in gs])


def sample(ids,p,noise,independent):
    n=len(noise)
    ids,p=ids.view(n,UNIT,-1),p.view(n,UNIT,-1)
    word=ex.pick(ids,p,noise)
    word.view(n,UNIT)[:,REF]=ex.pick(ids[:,REF:REF+1],p[:,REF:REF+1],independent)
    return word


def forbidden(e):
    return sorted(e.eos.union(ex.encode(e,"</think>"),ex.encode(e,"<think>")))


def prepare(e,tasks):
    prompts=[ex.chat(e,t) for t in tasks]
    start=ex.encode(e,"<think>\n")
    assert all("<think>" not in ex.decode(e,p) for p in prompts)
    logits,cache,mask,pos=ex.prefill(e,[runtime.embed(e,p+start) for p in prompts])
    gs=[rng(t["id"],0,"prefix") for t in tasks]
    seq=[]
    exclude=forbidden(e)
    for _ in range(32):
        logits[:,exclude]=-torch.inf
        val,idx=logits.topk(core.K)
        word=ex.pick(idx[:,None],(val/.6).softmax(-1)[:,None],races(logits,gs))
        seq.append(word)
        logits,cache,mask,pos=ex.advance(e,word,cache,mask,pos)
    results=[]
    for t,p,ids in zip(tasks,prompts,torch.stack(seq,1).tolist(),strict=True):
        # Keep through the last sentence boundary, otherwise visibly interrupt the fragment.
        raw=ex.decode(e,ids)
        ends=[m.end() for m in re.finditer(r"[.?!](?=\s|$)",raw)]
        early=raw[:ends[-1]] if ends else raw.rstrip()+"…"
        prefix="<think>\n"+early+"\nAn initial idea is to "+t["anchor"]+"."
        inserts={a:ex.encode(e,s) for a,s in cfg.cues(t["anchor"]).items()}
        for a,b in [("p1","easy"),("risk","safe")]:
            assert sum(u!=v for u,v in zip(inserts[a],inserts[b],strict=True))==1
        results.append(dict(task=t,prompt_ids=p,pre=ex.encode(e,prefix),prefix=prefix,native=ids,inserts=inserts))
    return results


def bridge(e,h,vec,draws):
    n=len(draws)*UNIT
    def context(a):
        key=GUIDED[a][0] if a in GUIDED else ("easy" if a=="equal" else a)
        v=vec.get({"soft":"weak_loop","init":"init"}.get(a))
        return runtime.assemble(e,{"placement":"onset"},h["prompt_ids"],h["pre"],v,h["inserts"].get(key,[]))[0]
    main=[context(a) for a in ARMS]
    shadow=[context(b) for _,b,_ in GUIDED.values()]
    assert max(x.shape[1] for x in main+shadow)+BRIDGE+ANSWER+20 < e.config["context"]
    indexes=torch.tensor([d*UNIT+ARMS.index(a) for d in range(len(draws)) for a in GUIDED],device="cuda")
    factors=torch.tensor([v[2] for v in GUIDED.values()]*len(draws),device="cuda")[:,None]
    eq=slice(ARMS.index("equal"),n,UNIT)
    target=slice(ARMS.index("p4"),n,UNIT)
    k=h["task"]["id"]
    gs,refs=([rng(k,d,s) for d in draws] for s in ["paired","ref"])
    temps=torch.tensor([cfg.temp(a,"bridge") for a in ARMS]*len(draws),device="cuda")[:,None]
    logits,cache,mask,pos=ex.prefill(e,main*len(draws)+shadow*len(draws))
    seq,ent=[],[]
    exclude=forbidden(e)
    for i in range(BRIDGE):
        # Both sides of each contrast have seen exactly the same sampled continuation.
        z=logits[:n].clone()
        ctrl=logits[n:]
        z.index_copy_(0,indexes,ctrl+factors*(z[indexes]-ctrl))
        z[:,exclude]=-torch.inf
        val,idx=z.topk(core.K)
        probs=(val/temps).softmax(-1)
        matched=ex.match_temperature(val[eq],ex.entropy(probs[target]))
        probs[eq]=(val[eq]/matched[:,None]).softmax(-1)
        word=sample(idx,probs,races(z,gs),races(z,refs))
        seq.append(word)
        ent.append(ex.entropy(probs))
        if i+1<BRIDGE:
            logits,cache,mask,pos=ex.advance(e,torch.cat((word,word[indexes])),cache,mask,pos)
    rows=[]
    tokens=torch.stack(seq,1).tolist()
    for i,H in enumerate(torch.stack(ent,1).tolist()):
        d,j=divmod(i,UNIT)
        a=ARMS[j]
        rows.append(dict(arm=a,draw=draws[d],seed=cfg.seed(k,draws[d],"ref" if a=="ref" else "paired"),
                         bridge=tokens[i],H=[round(x,6) for x in H]))
    return rows,gs,refs


def answer(e,h,part,gs,refs):
    # Recompute without the cue or vector in the context. Keep the branch's own sampled tokens.
    closing=ex.encode(e,"\n</think>\n\n")
    blocks=[runtime.embed(e,h["prompt_ids"]+h["pre"]+r["bridge"]+closing) for r in part]
    logits,cache,mask,pos=ex.prefill(e,blocks)
    temps=torch.tensor([cfg.temp(r["arm"],"answer") for r in part],device="cuda")[:,None]
    seq=[]
    for j in range(ANSWER):
        val,idx=logits.topk(core.K)
        word=sample(idx,(val/temps).softmax(-1),races(logits,gs),races(logits,refs))
        seq.append(word)
        if j+1<ANSWER:
            logits,cache,mask,pos=ex.advance(e,word,cache,mask,pos)
    for r,ids in zip(part,torch.stack(seq,1).tolist(),strict=True):
        end=next((j for j,t in enumerate(ids) if t in e.eos),ANSWER)
        r.update(tokens=ids[:end+1],stop="budget" if end==ANSWER else "eos",text=ex.decode(e,ids[:end]))


def desc(e,batch,*files):
    return dict(arms=list(ARMS),draws=DRAWS,batch=batch,eos=sorted(e.eos),exclude=forbidden(e),
                model=core.REV,weights=core.WEIGHTS,alpha=core.ALPHA,torch=str(torch.__version__),
                transformers=ex.transformers.__version__,gpu=torch.cuda.get_device_name(),
                sources=cfg.sources("trial.py","generate.py","PROTOCOL.md","../experiment.py","../design.py",*files))


def run(args):
    e=ex.load_model(args.model_dir)
    vec=ex.vectors(e)
    dest=args.out/"open"
    cfg.manifest(dest,desc(e,args.batch,"curated4.json"))
    t0=time.monotonic()
    for h in prepare(e,cfg.items()):
        k=h["task"]["id"]
        if (dest/(k+".sha256")).exists():
            assert cfg.read(dest,k)["task"]==h["task"]
            continue
        h["rows"]=[]
        for d in range(0,DRAWS,args.batch):
            part,gs,refs=bridge(e,h,vec,range(d,min(d+args.batch,DRAWS)))
            answer(e,h,part,gs,refs)
            h["rows"].extend(part)
        cfg.save(dest,k,h)
        print(k,round(time.monotonic()-t0,1),"s, peak GB",round(torch.cuda.max_memory_allocated()/1e9,2),flush=True)
    print("COMPLETE",len(cfg.items())*DRAWS*UNIT)


def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-dir")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--batch",type=int,choices=[1,2,5,10],default=10)
    return p.parse_args()


if __name__=="__main__":
    with guard(),torch.inference_mode():
        run(arguments())
