"""Additional sampling at gain eight. See ISOLATION.md."""
from pathlib import Path
import argparse,random,json
import discovery as cfg
from discovery import core,HERE
CASES=("reviews","editor","notes")
CROSS=("pw8","rb8")
MOVES=CROSS+("external",)
OTHER={"pw8":("pw","pwe"),"rb8":("rb","rbe"),"external":("neg","pos")}
EXTERNAL=(
    "The next sentence is true. A separate report is {}.",
    "A card has a single inscription. It reads: The published forecast is {}.",
    "A sign says the notice is true. The notice says the rumor is {}.",
    "A page contains one claim. The claim in yesterday’s paper is {}."
)
FILES=("ISOLATION.md","isolate.py","challenge.py","challenge_readings.json","analyze_followup.py")


def index(t):
    if t["study"]=="cause":
        return [("_",d,a) for d in range(32 if t["id"] in CASES else 8) for a in CROSS]
    return [(s,d,a) for s in ("a","b") for d in range(4) for a in MOVES]


def tasks():
    return cfg.tasks()


def cues(t,d):
    src=cfg.cues(t,d)
    out=dict(pw=src["p"].replace(" harder because "," harder while "),
             rb=src["r"].replace(" harder while "," harder because "))
    for name in CROSS:
        f=name[:-1]
        out[f+"e"]=out[f].replace(" harder "," easier ")
        if t["study"]=="cause":
            assert out[f]==src[f]
    if t["study"]=="topic":
        sentence=EXTERNAL[cfg.card(t["id"],d)]
        out.update({a:"\n\n"+sentence.format(word)+"\nA concrete idea is" for a,word in (("neg","false"),("pos","true"))})
    return out


def packet(data,k):
    rows=cfg.read(data/"isolate",k)["rows"]
    seen={r["text"] for r in cfg.read(data/"answers",k)["rows"]}
    if k in CASES:
        seen=set()
    elif (data/"challenge"/(k+".sha256")).exists():
        seen.update(r["text"] for r in cfg.read(data/"challenge",k)["rows"])
    texts=sorted({r["text"] for r in rows}-seen)
    random.Random(cfg.seed(k,0,"cross-blind")).shuffle(texts)
    return texts


def run(e,data):
    from sample import gen,ex,torch,runtime
    root=data/"isolate"
    meta=dict(parents={t["id"]:(data/"answers"/(t["id"]+".sha256")).read_text().strip() for t in tasks()},
              sources={**cfg.sha(),**{n:core.sha((HERE/n).read_bytes()) for n in FILES}},model=core.REV,
              gpu=torch.cuda.get_device_name(),torch=str(torch.__version__),transformers=ex.transformers.__version__)
    cfg.manifest(root,meta)
    for t in tasks():
        k=t["id"]
        if (root/(k+".sha256")).exists():
            assert cfg.read(root,k)["id"]==k
            continue
        b=cfg.read(data/"answers",k)
        keys=index(t)
        n=len(keys)
        stream=sorted({d for s,d,a in keys})
        gs=[torch.Generator(device="cuda").manual_seed(cfg.seed(k,d)) for d in stream]
        noise_ix=torch.tensor([stream.index(d) for s,d,a in keys],device="cuda")
        def take(z,temp):
            val,ids=z.topk(core.K)
            p=(val/temp).softmax(-1)
            word=ex.pick(ids[:,None],p[:,None],gen.races(z,gs)[noise_ix])
            return word,ex.entropy(p)
        main,shadow,ii=[],[],[]
        pre={**b["prefix"]}
        inserts=[{a:ex.encode(e,c) for a,c in cues(t,d).items()} for d in range(cfg.DRAWS[t["study"]])]
        for c in inserts:
            for x,y in OTHER.values():
                if x in c:
                    assert sum(u!=v for u,v in zip(c[x],c[y],strict=True))==1
            for x,y in (("pw","p"),("pw","r"),("rb","r"),("rb","p")):
                assert sum(u!=v for u,v in zip(c[x],b["cues"][0][y],strict=True))==1
        for i,(s,d,a) in enumerate(keys):
            cue=inserts[0 if t["study"]=="cause" else d]
            def block(code):
                return runtime.assemble(e,{"placement":"onset"},b["prompt"],pre[s],None,cue.get(code,[]))[0]
            pair={**OTHER,**cfg.CONTRAST}.get(a)
            if pair:
                main.append(block(pair[0]))
                shadow.append(block(pair[1]))
                ii.append(i)
            else:
                main.append(block(a))
        ix=torch.tensor(ii,device="cuda")
        temp=torch.tensor([{"heat":1.1,"hot":1.5}.get(a,.6) for s,d,a in keys],device="cuda")[:,None]
        z,cache,mask,pos=ex.prefill(e,main+shadow)
        bridge,entropy=[],[]
        for j in range(cfg.THINK):
            logits=z[:n].clone()
            logits.index_copy_(0,ix,z[n:]+8*(logits[ix]-z[n:]))
            logits[:,gen.forbidden(e)]=-torch.inf
            word,h=take(logits,temp)
            bridge.append(word)
            entropy.append(h)
            if j+1<cfg.THINK:
                z,cache,mask,pos=ex.advance(e,torch.cat([word,word[ix]]),cache,mask,pos)
        del z,cache,logits
        bridge=torch.stack(bridge,1).tolist()
        entropy=torch.stack(entropy,1).tolist()
        close=ex.encode(e,"\n</think>\n\n")
        blocks=[runtime.embed(e,b["prompt"]+pre[s]+ids+close) for (s,d,a),ids in zip(keys,bridge,strict=True)]
        z,cache,mask,pos=ex.prefill(e,blocks)
        seq=[]
        for j in range(cfg.LIMIT):
            word,_=take(z,1.1)
            seq.append(word)
            if j+1<cfg.LIMIT:
                z,cache,mask,pos=ex.advance(e,word,cache,mask,pos)
        del z,cache
        rows=[]
        for i,((s,d,a),ids) in enumerate(zip(keys,torch.stack(seq,1).tolist(),strict=True)):
            end=next((j for j,w in enumerate(ids) if w in e.eos),cfg.LIMIT)
            rows.append(dict(start=s,draw=d,arm=a,seed=cfg.seed(k,d),bridge=bridge[i],
                             H=[round(x,6) for x in entropy[i]],tokens=ids[:end+1],
                             stop="eos" if end<cfg.LIMIT else "budget",text=ex.decode(e,ids[:end])))
        cfg.save(root,k,dict(id=k,prefix=pre,cues=inserts,rows=rows))
        print(k,len(rows),round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
    print("COMPLETE",sum(len(index(t)) for t in tasks()))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--model-dir")
    p.add_argument("--packet")
    args=p.parse_args()
    if args.packet:
        from reading import digest
        texts=packet(args.data,args.packet)
        print(args.packet,len(texts),digest(texts))
        for i,s in enumerate(texts,1):
            print(i," ".join(s.split()))
    else:
        from sample import gen,torch,ex
        with gen.guard(),torch.inference_mode():
            run(ex.load_model(args.model_dir),args.data)
