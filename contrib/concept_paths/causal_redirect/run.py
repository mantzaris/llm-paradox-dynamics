"""Onset intervention using the same Qwen runtime and vocabulary-indexed paired sampler."""
import argparse,time,re
from pathlib import Path
import design_redirect as cfg
from design_redirect import ARMS, STARTS, DRAWS, THINK, LIMIT, CONTRAST, core
import generate as gen
from generate import ex,torch,runtime
N=len(ARMS)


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
        # The same short native beginning precedes every assigned opening.
        native=raw[:ends[-1]] if ends else raw.rstrip()+"…"
        prefix={s:ex.encode(e,"<think>\n"+native+cfg.opening(t,s)) for s in STARTS}
        cues={a:ex.encode(e,c) for a,c in cfg.cues(t).items()}
        for a,b in [("bh","be"),("wh","we"),("bh","wh"),("be","we"),("risk_e","risk_h")]:
            assert sum(x!=y for x,y in zip(cues[a],cues[b],strict=True))==1
        result.append(dict(task=t,prompt=p,native_ids=ids,native=native,prefix=prefix,cues=cues))
    return result


def sample(z,temperatures,gs,nstarts,matched=False):
    value,idx=z.topk(core.K)
    probs=(value/temperatures).softmax(-1)
    if matched:
        eq=slice(ARMS.index("equal"),None,N)
        target=slice(ARMS.index("b8"),None,N)
        T=ex.match_temperature(value[eq],ex.entropy(probs[target]))
        probs[eq]=(value[eq]/T[:,None]).softmax(-1)
    noise=gen.races(z,gs).repeat(nstarts,1)
    word=ex.pick(idx.view(-1,N,core.K),probs.view(-1,N,core.K),noise)
    return word,ex.entropy(probs)


def generate(e,b,starts):
    k=b["task"]["id"]
    keys=[(s,d,a) for s in starts for d in range(DRAWS) for a in ARMS]
    def block(s,key):
        return runtime.assemble(e,{"placement":"onset"},b["prompt"],b["prefix"][s],
                                None,b["cues"].get(key,[]))[0]
    n=len(keys)
    main=[]
    shadow=[]
    idxs=[]
    gains=[]
    for s in starts:
        row=[block(s,CONTRAST[a][0] if a in CONTRAST else "be" if a=="equal" else a) for a in ARMS]
        main.extend(row*DRAWS)
        shadow.extend([block(s,c) for _,c,_ in CONTRAST.values()]*DRAWS)
    for i,(_,_,a) in enumerate(keys):
        if a in CONTRAST:
            idxs.append(i)
            gains.append(CONTRAST[a][-1])
    assert max(x.shape[1] for x in main+shadow)+THINK+LIMIT+20<e.config["context"]
    ix=torch.tensor(idxs,device="cuda")
    scale=torch.tensor(gains,device="cuda")[:,None]
    temp=torch.tensor([1.1 if a=="heat" else .6 for _,_,a in keys],device="cuda")[:,None]
    gs=[torch.Generator(device="cuda").manual_seed(cfg.seed(k,d)) for d in range(DRAWS)]
    logits,cache,mask,pos=ex.prefill(e,main+shadow)
    thought,ent=[],[]
    exclude=gen.forbidden(e)
    for j in range(THINK):
        z=logits[:n].clone()
        ref=logits[n:]
        z.index_copy_(0,ix,ref+scale*(z[ix]-ref))
        z[:,exclude]=-torch.inf
        word,H=sample(z,temp,gs,len(starts),True)
        thought.append(word)
        ent.append(H)
        if j+1<THINK:
            logits,cache,mask,pos=ex.advance(e,torch.cat([word,word[ix]]),cache,mask,pos)
    del cache,ref,logits,z
    bridge=torch.stack(thought,1).tolist()
    h=torch.stack(ent,1).tolist()
    closing=ex.encode(e,"\n</think>\n\nCause:")
    blocks=[runtime.embed(e,b["prompt"]+b["prefix"][s]+ids+closing)
            for (s,d,a),ids in zip(keys,bridge,strict=True)]
    logits,cache,mask,pos=ex.prefill(e,blocks)
    seq=[]
    for j in range(LIMIT):
        word,_=sample(logits,1.1,gs,len(starts))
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
    meta=dict(arms=list(ARMS),starts=list(STARTS),draws=DRAWS,model=core.REV,
              gpu=torch.cuda.get_device_name(),torch=str(torch.__version__),transformers=ex.transformers.__version__,
              eos=sorted(e.eos),exclude=gen.forbidden(e),sources=cfg.sha(cfg.FILES),split=args.split)
    root=args.out/"answers"
    cfg.manifest(root,meta)
    t0=time.monotonic()
    for b in prep(e):
        k=b["task"]["id"]
        if (root/(k+".sha256")).exists():
            assert cfg.read(root,k)["task"]==b["task"]
            continue
        b["rows"]=[]
        groups=[[s] for s in STARTS] if args.split else [STARTS]
        for starts in groups:
            b["rows"].extend(generate(e,b,starts))
        assert [(r["start"],r["draw"],r["arm"]) for r in b["rows"]]==cfg.index()
        cfg.save(root,k,b)
        print(k,len(b["rows"]),round(time.monotonic()-t0,1),"s peak GB",
              round(torch.cuda.max_memory_allocated()/1e9,2),flush=True)
    print("COMPLETE",len(cfg.tasks())*len(cfg.index()))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--model-dir")
    p.add_argument("--split",action="store_true")
    with gen.guard(),torch.inference_mode():
        run(p.parse_args())
