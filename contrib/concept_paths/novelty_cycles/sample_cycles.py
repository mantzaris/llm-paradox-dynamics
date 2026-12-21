"""Fresh paired local sampling. Supply a local snapshot and a fresh data directory."""
from pathlib import Path
import argparse
import json
import time
import design_cycles as cfg
from design_cycles import base
from detector import Reader


def jobs(blocks,j):
    index={}
    assignments=[]
    for b in blocks:
        t=b["task"]
        for p in b["paths"]:
            s,d,a=p["start"],p["draw"],p["arm"]
            rows=p["steps"]
            assert len(rows)==j
            stream=(t["id"],s,d)
            past=tuple(r["text"] for r in rows)
            def register(action):
                return index.setdefault((stream,past,action),len(index))
            act=cfg.act(t,s,d,a,rows)
            assignments.append((p,register(act),{key:register(v) for key,v in cfg.forks(a,rows,act).items()}))
    return list(index),assignments


def step(e,blocks,j,cues,reader):
    from sample_direction import generate_jobs
    todo,assignments=jobs(blocks,j)
    index={b["task"]["id"]:b for b in blocks}
    out=[]
    lo=cost=0
    for i,(_,_,action) in enumerate(todo):
        n=1+int(action in base.GUIDED)
        if cost+n>cfg.MAX_COST:
            out.extend(generate_jobs(e,todo[lo:i],index,j,cues,reader))
            lo,cost=i,0
        cost+=n
    out.extend(generate_jobs(e,todo[lo:],index,j,cues,reader))
    assert len(out)==len(todo)
    for p,i,alts in assignments:
        record=out[i].copy()
        if alts:
            record["fork"]={a:out[q].copy() for a,q in alts.items()}
        p["steps"].append(record)
    return len(todo)


def run(e,data,encoder):
    from sample_direction import gen,ex,torch
    old=json.loads((cfg.OLD/"data"/"paths"/"manifest.json").read_text())
    cues={a:ex.encode(e,text) for a,text in base.inserts().items()}
    assert old["cues"]==cues and old["sources"]==base.sources() and old["model"]==base.core.REV
    assert old["exclude"]==gen.forbidden(e) and old["eos"]==sorted(e.eos)
    reader=Reader(encoder)
    native=cfg.openings()
    tasks=base.tasks()
    start=time.monotonic()
    for ask,dirname,batch in ((False,"controls",6),(True,"ask",cfg.BATCH)):
        folder=data/dirname
        arms=[a for a in cfg.ARMS if (a not in cfg.NOASK)==ask]
        base.manifest(folder,dict(sources=cfg.sources(),model=base.core.REV,opening=native,
            arms=arms,request=cfg.ASK if ask else "",batch=batch,max_cost=cfg.MAX_COST,
            draws=list(cfg.DRAWS),gpu=torch.cuda.get_device_name(),torch=str(torch.__version__),
            transformers=ex.transformers.__version__,cues=cues,eos=sorted(e.eos),exclude=gen.forbidden(e),
            previous=base.core.sha((cfg.OLD/"data"/"paths"/"manifest.json").read_bytes())))
        for i in range(0,len(tasks),batch):
            ts=tasks[i:i+batch]
            if all((folder/(t["id"]+".sha256")).exists() for t in ts):
                for t in ts:
                    base.read(folder,t["id"])
                continue
            blocks=[]
            for t in ts:
                ps=ex.chat(e,dict(t,prompt=cfg.prompt(t,ask)))
                blocks.append(dict(task=t,prompt=ps,native=native[t["id"]],
                             paths=[dict(start=s,draw=d,arm=a,steps=[]) for s,d,a in cfg.keys(ask)]))
            for j in range(cfg.ROUNDS):
                n=step(e,blocks,j,cues,reader)
                print(dirname,i,j+1,n,round(time.monotonic()-start,1),"s",
                      round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
            for b in blocks:
                base.save(folder,b["task"]["id"],b)
    print("Complete",len(cfg.ARMS)*48*cfg.ROUNDS,flush=True)


if __name__=="__main__":
    from sample_direction import gen,ex,torch
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--model-dir",required=True)
    p.add_argument("--encoder",type=Path,required=True)
    args=p.parse_args()
    with gen.guard(),torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data,args.encoder)
