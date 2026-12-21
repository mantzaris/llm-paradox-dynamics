"""Re-read frozen fork contexts with no final sampling or sustained heat."""
import argparse,json,random
from pathlib import Path
import design_repeat as cfg
import fork_repeat as fork
from read_repeat import digest,packet as primary

GREEDY=("p","r","hot","match","cue")
ARMS=GREEDY+("sustain",)


def packet(data,k):
    seen=set(primary(cfg.read(data/"paths",k)))|set(fork.packet(data,k))
    rows=cfg.read(data/"readout",k)["rows"]
    texts=sorted({r["text"] for r in rows}-seen)
    random.Random(cfg.seed(k,"readblind",0,-1)).shuffle(texts)
    return texts


def meta(data):
    return dict(parents={t["id"]:(data/"fork"/(t["id"]+".sha256")).read_text().strip()
                         for t in cfg.tasks()},sources={n:cfg.core.sha((cfg.HERE/n).read_bytes())
                         for n in ("readout.py","READOUT.md")},arms=list(ARMS),model=cfg.core.REV)


def run(e,data):
    from sample_repeat import gen,ex,torch,runtime
    folder=data/"readout"
    assert json.loads((data/"fork"/"manifest.json").read_text())==fork.meta(data)
    cfg.manifest(folder,meta(data))
    close=ex.encode(e,"\n</think>\n\n")
    ts=cfg.tasks()
    replay=0
    for i in range(0,len(ts),3):
        ids=[t["id"] for t in ts[i:i+3]]
        outputs={k:dict(id=k,rows=[],replay=[]) for k in ids}
        blocks,keys,gs=[],[],[]
        for k in ids:
            b=cfg.read(data/"paths",k)
            for r in cfg.read(data/"fork",k)["rows"]:
                if r["arm"] in GREEDY:
                    q=r["step"]
                    if r["arm"]=="hot":
                        gs.append(torch.Generator(device="cuda").manual_seed(q["seed"]))
                    keys.append((k,r))
                    blocks.append(runtime.embed(e,b["prompt"]+q["prefix"]+q["bridge"]+close))
        z,cache,mask,pos=ex.prefill(e,blocks+[blocks[j] for j,(_,r) in enumerate(keys) if r["arm"]=="hot"]*2)
        for _ in range(cfg.THINK):
            gen.races(z,gs)
        n,h=len(keys),len(gs)
        emitted=[]
        for j in range(cfg.LIMIT):
            greedy=z[:n].argmax(-1)
            v,y=z[n:].topk(cfg.core.K)
            noise=gen.races(z,gs)
            warm=ex.pick(y[:h,None],(v[:h]/1.5).softmax(-1)[:,None],noise)
            check=ex.pick(y[h:,None],(v[h:]/1.1).softmax(-1)[:,None],noise)
            w=torch.cat([greedy,warm,check])
            emitted.append(w)
            if j+1<cfg.LIMIT:
                z,cache,mask,pos=ex.advance(e,w,cache,mask,pos)
        del cache,z
        ordered=keys+[(k,r) for k,r in keys if r["arm"]=="hot"]*2
        for j,((k,r),seq) in enumerate(zip(ordered,torch.stack(emitted,1).tolist(),strict=True)):
            last=next((i for i,x in enumerate(seq) if x in e.eos),cfg.LIMIT)
            row={v:r[v] for v in ("source","start","draw","arm")}
            row.update(tokens=seq[:last+1],text=ex.decode(e,seq[:last]),stop="eos" if last<cfg.LIMIT else "budget")
            if j>=n+h:
                row["identical"]=row["tokens"]==r["step"]["tokens"]
                replay+=int(row["identical"])
                outputs[k]["replay"].append(row)
            else:
                if j>=n:
                    row["arm"]="sustain"
                outputs[k]["rows"].append(row)
        for k in ids:
            cfg.save(folder,k,outputs[k])
        print(ids,flush=True)
    print("Complete",len(ts)*8*len(ARMS),"exact replays",replay)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("data",type=Path)
    ap.add_argument("--model-dir")
    ap.add_argument("--packet")
    args=ap.parse_args()
    if args.packet:
        items=packet(args.data,args.packet)
        print(args.packet,len(items),digest(items))
        for i,s in enumerate(items,1):
            print(i," ".join(s.split()))
    else:
        from sample_repeat import gen,torch,ex
        with gen.guard(),torch.inference_mode():
            run(ex.load_model(args.model_dir),args.data)
