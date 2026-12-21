"""Onset intervention using the same Qwen runtime and vocabulary-indexed paired sampler."""
import argparse,time,re
from pathlib import Path
import discovery as cfg
from discovery import ARMS, DRAWS, STARTS, THINK, LIMIT, CONTRAST, core
import generate as gen
from generate import ex,torch,runtime


def prep(e):
    tasks=cfg.tasks()
    prompts=[ex.chat(e,t) for t in tasks]
    start=ex.encode(e,"<think>\n")
    rng=[torch.Generator(device="cuda").manual_seed(cfg.seed(t["id"],0,"native")) for t in tasks]
    z,cache,mask,pos=ex.prefill(e,[runtime.embed(e,p+start) for p in prompts])
    words=[]
    block=gen.forbidden(e)
    for i in range(24):
        z[:,block]=-torch.inf
        value,idx=z.topk(core.K)
        word=ex.pick(idx[:,None],(value/.6).softmax(-1)[:,None],gen.races(z,rng))
        words.append(word)
        z,cache,mask,pos=ex.advance(e,word,cache,mask,pos)
    result=[]
    for t,p,ids in zip(tasks,prompts,torch.stack(words,1).tolist(),strict=True):
        raw=ex.decode(e,ids)
        ends=[m.end() for m in re.finditer(r"[.?!](?=\s|$)",raw)]
        native=raw[:ends[-1]] if ends else raw.rstrip()+"…"
        prefix={s:ex.encode(e,"<think>\n"+native+cfg.opening(t,s)) for s in STARTS[t["study"]]}
        cues=[{a:ex.encode(e,c) for a,c in cfg.cues(t,d).items()} for d in range(DRAWS[t["study"]])]
        for cue in cues:
            for a,b in cfg.pairs(t):
                assert sum(x!=y for x,y in zip(cue[a],cue[b],strict=True))==1
        result.append(dict(task=t,prompt=p,native_ids=ids,native=native,prefix=prefix,cues=cues))
    return result


def sample(z,temperatures,gs,narms,nstarts):
    value,idx=z.topk(core.K)
    probs=(value/temperatures).softmax(-1)
    word=ex.pick(idx.view(-1,narms,core.K),probs.view(-1,narms,core.K),gen.races(z,gs).repeat(nstarts,1))
    return word,ex.entropy(probs)


def generate(e,b):
    k=b["task"]["id"]
    t=b["task"]
    study=t["study"]
    keys=cfg.index(t)
    dims=(len(ARMS[study]),len(STARTS[study]))
    def block(s,d,key):
        return runtime.assemble(e,{"placement":"onset"},b["prompt"],b["prefix"][s],
                                None,b["cues"][d].get(key,[]))[0]
    n=len(keys)
    main=[]
    shadow=[]
    idxs=[]
    gains=[]
    for i,(s,d,a) in enumerate(keys):
        if a in CONTRAST:
            primary,ref=CONTRAST[a]
            main.append(block(s,d,primary))
            shadow.append(block(s,d,ref))
            idxs.append(i)
            gains.append(8)
        else:
            main.append(block(s,d,a))
    assert max(x.shape[1] for x in main+shadow)+THINK+LIMIT+20<e.config["context"]
    ix=torch.tensor(idxs,device="cuda")
    scale=torch.tensor(gains,device="cuda")[:,None]
    temp=torch.tensor([{"heat":1.1,"hot":1.5}.get(a,.6) for s,d,a in keys],device="cuda")[:,None]
    gs=[torch.Generator(device="cuda").manual_seed(cfg.seed(k,d)) for d in range(DRAWS[study])]
    logits,cache,mask,pos=ex.prefill(e,main+shadow)
    thought,ent=[],[]
    exclude=gen.forbidden(e)
    for j in range(THINK):
        z=logits[:n].clone()
        ref=logits[n:]
        z.index_copy_(0,ix,ref+scale*(z[ix]-ref))
        z[:,exclude]=-torch.inf
        word,H=sample(z,temp,gs,*dims)
        thought.append(word)
        ent.append(H)
        if j+1<THINK:
            logits,cache,mask,pos=ex.advance(e,torch.cat([word,word[ix]]),cache,mask,pos)
    del cache,ref,logits,z
    bridge=torch.stack(thought,1).tolist()
    h=torch.stack(ent,1).tolist()
    closing=ex.encode(e,"\n</think>\n\n")
    blocks=[runtime.embed(e,b["prompt"]+b["prefix"][s]+ids+closing)
            for (s,d,a),ids in zip(keys,bridge,strict=True)]
    logits,cache,mask,pos=ex.prefill(e,blocks)
    seq=[]
    for j in range(LIMIT):
        word,_=sample(logits,1.1,gs,*dims)
        seq.append(word)
        if j+1<LIMIT:
            logits,cache,mask,pos=ex.advance(e,word,cache,mask,pos)
    rows=[]
    for i,((s,d,a),ids) in enumerate(zip(keys,torch.stack(seq,1).tolist(),strict=True)):
        end=next((j for j,w in enumerate(ids) if w in e.eos),LIMIT)
        rows.append(dict(start=s,draw=d,arm=a,seed=cfg.seed(k,d),bridge=bridge[i],
                         H=[round(x,6) for x in h[i]],tokens=ids[:end+1],
                         stop="eos" if end<LIMIT else "budget",text=ex.decode(e,ids[:end])))
    return rows


def run(args):
    e=ex.load_model(args.model_dir)
    meta=dict(arms={k:list(v) for k,v in ARMS.items()},draws=DRAWS,model=core.REV,
              gpu=torch.cuda.get_device_name(),torch=str(torch.__version__),transformers=ex.transformers.__version__,
              eos=sorted(e.eos),exclude=gen.forbidden(e),sources=cfg.sha())
    root=args.out/"answers"
    cfg.manifest(root,meta)
    t0=time.monotonic()
    for b in prep(e):
        k=b["task"]["id"]
        if (root/(k+".sha256")).exists():
            assert cfg.read(root,k)["task"]==b["task"]
            continue
        b["rows"]=generate(e,b)
        assert [(r["start"],r["draw"],r["arm"]) for r in b["rows"]]==cfg.index(b["task"])
        cfg.save(root,k,b)
        print(k,len(b["rows"]),round(time.monotonic()-t0,1),"s peak GB",
              round(torch.cuda.max_memory_allocated()/1e9,2),flush=True)
    print("COMPLETE",sum(len(cfg.index(t)) for t in cfg.tasks()))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--model-dir")
    with gen.guard(),torch.inference_mode():
        run(p.parse_args())
