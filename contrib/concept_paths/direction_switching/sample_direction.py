"""Paired adaptive sampling with direction controls and matched forks. Run on one BF16 GPU."""
import argparse
import re
import time
from pathlib import Path
import design_direction as cfg
from design_direction import core, ARMS, THINK, LIMIT
import generate as gen
from generate import ex, runtime, torch
from detector import Reader


def rnd(x):
    return [round(v,6) for v in x]


def prepare(e,ts):
    ps = [ex.chat(e,t) for t in ts]
    blocks = [runtime.embed(e,p+ex.encode(e,"<think>\n")) for p in ps]
    gs = [torch.Generator(device="cuda").manual_seed(cfg.seed(t["id"],"_",0,0)) for t in ts]
    z,cache,mask,pos = ex.prefill(e,blocks)
    ids = []
    for i in range(24):
        z[:,gen.forbidden(e)] = -torch.inf
        v,y = z.topk(core.K)
        w = ex.pick(y[:,None],(v/.6).softmax(-1)[:,None],gen.races(z,gs))
        ids.append(w)
        z,cache,mask,pos = ex.advance(e,w,cache,mask,pos)
    out = {}
    for t,p,seq in zip(ts,ps,torch.stack(ids,1).tolist(),strict=True):
        raw = ex.decode(e,seq)
        ends = [m.end() for m in re.finditer(r"[.?!](?=\s|$)",raw)]
        native = raw[:ends[-1]] if ends else raw.rstrip()+"…"
        out[t["id"]] = dict(task=t,prompt=p,native_ids=seq,native=native,
                            paths=[dict(start=s,draw=d,arm=a,steps=[]) for s,d,a in cfg.keys()])
    return out


def branches(blocks):
    # Decide before any path advances. Share identical jobs only within a paired draw.
    jobs,refs={},[]
    for b in blocks:
        for r in b["paths"]:
            s,d,a=r["start"],r["draw"],r["arm"]
            stream=(b["task"]["id"],s,d)
            past=tuple(x["text"] for x in r["steps"])
            act=cfg.decide(b["task"],s,d,a,r["steps"])
            def job(action):
                key=stream,past,action
                if key not in jobs:
                    jobs[key]=len(jobs)
                return jobs[key]
            main=job(act)
            forks=cfg.alternatives(a,r["steps"],act)
            refs.append((r,main,{name:job(key) for name,key in forks.items()}))
    return list(jobs),refs


def generate_jobs(e,jobs,index,j,cues,reader):
    n=len(jobs)
    streams=list(dict.fromkeys(stream for stream,_,_ in jobs))
    gs=[torch.Generator(device="cuda").manual_seed(cfg.seed(*st,j)) for st in streams]
    noise_id=torch.tensor([streams.index(st) for st,_,_ in jobs],device="cuda")
    primary,shadow,ii,prefix=[],[],[],[]
    for i,((k,s,d),past,name) in enumerate(jobs):
        b=index[k]
        pre=ex.encode(e,cfg.history(b["task"],b["native"],s,past))
        prefix.append(pre)
        def make(tag):
            return runtime.assemble(e,{"placement":"onset"},b["prompt"],pre,None,cues[tag])[0]
        primary.append(make("base" if name=="hot" else name))
        if name in cfg.GUIDED:
            shadow.append(make(name+"e"))
            ii.append(i)
    assert max(x.shape[1] for x in primary+shadow)+THINK+LIMIT+20 < e.config["context"]
    ix=torch.tensor(ii,device="cuda",dtype=torch.long)
    temperature=torch.tensor([1.5 if a=="hot" else .6 for _,_,a in jobs],device="cuda")[:,None]

    def draws(ids,prob):
        return ex.pick(ids[:,None],prob[:,None],gen.races(z,gs)[noise_id])

    z,cache,mask,pos=ex.prefill(e,primary+shadow)
    banned=gen.forbidden(e)
    ids0,hs=[],[]
    for t in range(THINK):
        h=z[:n].clone()
        h.index_copy_(0,ix,z[n:]+8*(h[ix]-z[n:]))
        h[:,banned]=-torch.inf
        val,ids=h.topk(core.K)
        prob=(val/temperature).softmax(-1)
        w=draws(ids,prob)
        ids0.append(w)
        hs.append(ex.entropy(prob))
        if t+1<THINK:
            z,cache,mask,pos=ex.advance(e,torch.cat([w,w[ix]]),cache,mask,pos)
    del cache,h,primary,shadow,z
    seq=torch.stack(ids0,1).tolist()
    close=ex.encode(e,"\n</think>\n\n")
    answer=[runtime.embed(e,index[st[0]]["prompt"]+pre+mid+close)
            for (st,_,_),pre,mid in zip(jobs,prefix,seq,strict=True)]
    z,cache,mask,pos = ex.prefill(e,answer)
    tokens,final_h = [],[]
    for t in range(LIMIT):
        val,ids = z.topk(core.K)
        prob = (val/1.1).softmax(-1)
        w = draws(ids,prob)
        final_h.append(ex.entropy(prob))
        tokens.append(w)
        if t+1<LIMIT:
            z,cache,mask,pos = ex.advance(e,w,cache,mask,pos)
    del cache
    tok,ent,fh=[torch.stack(arr,1).tolist() for arr in (tokens,hs,final_h)]
    results=[]
    for i,(st,_,a) in enumerate(jobs):
        stop=next((t for t,x in enumerate(tok[i]) if x in e.eos),LIMIT)
        results.append(dict(seed=cfg.seed(*st,j),prefix=prefix[i],action=a,
                       bridge=seq[i],H=rnd(ent[i]),tokens=tok[i][:stop+1],
                       answer_H=rnd(fh[i][:stop+1]),stop="eos" if stop<LIMIT else "budget",
                       text=ex.decode(e,tok[i][:stop])))
    reader.add([r["text"] for r in results]+[b["task"][s] for b in index.values() for s in cfg.STARTS])
    for row,((k,s,d),past,_) in zip(results,jobs,strict=True):
        row.update(reader.compare([index[k]["task"][s],*past],row["text"]))
    return results


def step(e,blocks,j,cues,reader):
    jobs,refs=branches(blocks)
    index={b["task"]["id"]:b for b in blocks}
    results=[]
    # Bound simultaneous contexts. Paired random streams restart at the same
    # round seed even when members of a draw fall in separate sub-batches.
    lo=cost=0
    for i,(_,_,name) in enumerate(jobs):
        count=1+int(name in cfg.GUIDED)
        if cost+count>128:
            results.extend(generate_jobs(e,jobs[lo:i],index,j,cues,reader))
            lo,cost=i,0
        cost+=count
    results.extend(generate_jobs(e,jobs[lo:],index,j,cues,reader))
    for path,i,forks in refs:
        rec=results[i].copy()
        if forks:
            rec["fork"]={a:results[q].copy() for a,q in forks.items()}
        path["steps"].append(rec)


def run(e,data,batch,encoder):
    reader=Reader(encoder)
    folder = data/"paths"
    cues = {k:ex.encode(e,s) for k,s in cfg.inserts().items()}
    matched=[(f+"."+k+suffix,"rb."+k+suffix) for k in cfg.DIRECTIONS
             for f in ("p","r") for suffix in ("","e")]
    for a,b in [(a,a+"e") for a in cfg.GUIDED]+matched:
        assert sum(x!=y for x,y in zip(cues[a],cues[b],strict=True))==1
    cfg.manifest(folder,dict(sources=cfg.sources(),model=core.REV,arms=list(ARMS),batch=batch,
                        gpu=torch.cuda.get_device_name(),torch=str(torch.__version__),
                        transformers=ex.transformers.__version__,eos=sorted(e.eos),
                        exclude=gen.forbidden(e),cues=cues,cuts=cfg.CUTS))
    ts = cfg.tasks()
    prepared = prepare(e,ts)
    start = time.monotonic()
    for i in range(0,len(ts),batch):
        part = [t["id"] for t in ts[i:i+batch]]
        if all((folder/(k+".sha256")).exists() for k in part):
            for k in part:
                assert cfg.read(folder,k)["task"]==prepared[k]["task"]
            continue
        blocks = [prepared[k] for k in part]
        for j in range(cfg.ROUNDS):
            step(e,blocks,j,cues,reader)
            print(",".join(part),j+1,round(time.monotonic()-start,1),"s",
                  round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
        for b in blocks:
            cfg.save(folder,b["task"]["id"],b)
    print("Complete",len(ts)*len(cfg.keys())*cfg.ROUNDS)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--batch",type=int,default=2)
    p.add_argument("--model-dir")
    p.add_argument("--encoder",type=Path,required=True)
    args = p.parse_args()
    with gen.guard(),torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data,args.batch,args.encoder)
