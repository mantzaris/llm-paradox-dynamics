"""Fresh paired comparisons at the first late adaptive paradox alarm per path."""
import argparse
import json
from pathlib import Path
import time
import design_adaptive as cfg
from design_adaptive import core, THINK, LIMIT

ACTIONS=("p","r","rb","hot","base")
DRAWS=2


def selected(block):
    for path in block["paths"]:
        if path["arm"]!="ap":
            continue
        for j in range(8,cfg.ROUNDS):
            if path["steps"][j]["action"]=="p":
                yield path,j
                break


def seed(k,s,d,j,rep):
    return cfg.seed(k,s,d,100+j*DRAWS+rep)


def meta(data):
    return dict(sources={p:core.sha((cfg.HERE/p).read_bytes()) for p in ("LATE.md","sample_late.py")},
                parent=core.sha((data/"paths"/"manifest.json").read_bytes()),
                parents={t["id"]:(data/"paths"/(t["id"]+".sha256")).read_text().strip() for t in cfg.tasks()},
                actions=list(ACTIONS),draws=DRAWS,batch=6)


def jobs(data):
    for t in cfg.tasks():
        k=t["id"]
        b=cfg.read(data/"paths",k)
        for path,j in selected(b):
            for rep in range(DRAWS):
                s,d=path["start"],path["draw"]
                yield dict(k=k,s=s,d=d,j=j,rep=rep,seed=seed(k,s,d,j,rep),
                           prompt=b["prompt"],prefix=path["steps"][j]["prefix"])


def sample(e,items,cues):
    from sample_adaptive import gen, ex, runtime, torch, rnd
    n=len(items)*len(ACTIONS)
    gs=[torch.Generator(device="cuda").manual_seed(t["seed"]) for t in items]
    primary,shadow,ii,temps=[],[],[],[]
    for t in items:
        def make(tag):
            return runtime.assemble(e,{"placement":"onset"},t["prompt"],t["prefix"],None,cues[tag])[0]
        for name in ACTIONS:
            primary.append(make("base" if name=="hot" else name))
            if name in cfg.GUIDED:
                shadow.append(make(name+"e"))
                ii.append(len(primary)-1)
            temps.append(1.5 if name=="hot" else .6)
    assert max(x.shape[1] for x in primary+shadow)+THINK+LIMIT+20 < e.config["context"]
    ix=torch.tensor(ii,device="cuda")
    temperature=torch.tensor(temps,device="cuda")[:,None]

    def draws(ids,prob):
        return ex.pick(ids.view(len(gs),-1,core.K),prob.view(len(gs),-1,core.K),gen.races(z,gs))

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
    answer=[runtime.embed(e,items[i//len(ACTIONS)]["prompt"]+items[i//len(ACTIONS)]["prefix"]+mid+close)
            for i,mid in enumerate(seq)]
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
    for i,t in enumerate(items):
        row={k:v for k,v in t.items() if k!="prompt"}
        row["choices"]={}
        for a,name in enumerate(ACTIONS):
            q=i*len(ACTIONS)+a
            stop=next((u for u,x in enumerate(tok[q]) if x in e.eos),LIMIT)
            row["choices"][name]=dict(bridge=seq[q],H=rnd(ent[q]),tokens=tok[q][:stop+1],
                  answer_H=rnd(fh[q][:stop+1]),stop="eos" if stop<LIMIT else "budget",
                  text=ex.decode(e,tok[q][:stop]))
        yield row


def run(e,data):
    from sample_adaptive import ex, torch
    m=meta(data)
    folder=data/"late"
    cfg.manifest(folder,m)
    old=json.loads((data/"paths"/"manifest.json").read_text())
    assert old["sources"]==cfg.sources()
    assert old["gpu"]==torch.cuda.get_device_name() and old["eos"]==sorted(e.eos)
    assert old["cues"]=={a:ex.encode(e,c) for a,c in cfg.inserts().items()}
    pending=list(jobs(data))
    batch=m["batch"]
    results={t["id"]:[] for t in cfg.tasks()}
    start=time.monotonic()
    for i in range(0,len(pending),batch):
        for row in sample(e,pending[i:i+batch],old["cues"]):
            results[row["k"]].append(row)
        print("Contexts",min(i+batch,len(pending)),"of",len(pending),round(time.monotonic()-start,1),
              "s",round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
    for k,rows in results.items():
        cfg.save(folder,k,rows)


if __name__=="__main__":
    from sample_adaptive import gen, ex, torch
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--model-dir")
    args=p.parse_args()
    with gen.guard(),torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data)
