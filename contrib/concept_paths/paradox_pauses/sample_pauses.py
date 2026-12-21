"""Matched generation for 12 fresh tasks and continuation of saved pauses."""
from pathlib import Path
import argparse
import json
import time
import design_pauses as cfg
from design_pauses import base,parent
from detector import Reader


def jobs(blocks,j):
    index={}
    assignments=[]
    for b in blocks:
        t=b["task"]
        for p in b["paths"]:
            s,d,a=p["start"],p["draw"],p["arm"]
            rows=p["steps"]
            if len(rows)>j:
                assert a=="continuous" and j>=9 and len(rows)==12
                continue
            assert len(rows)==j
            stream=(t["id"],s,d)
            past=tuple(r["text"] for r in rows)
            def register(force=False):
                action=cfg.action(t,s,d,a,j,force)
                return index.setdefault((stream,past,action),len(index))
            assignments.append((p,register(),register(True) if cfg.fork(a,j) else None))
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
    for p,i,alt in assignments:
        record=out[i].copy()
        if alt is not None:
            record["fork"]={"next":out[alt].copy()}
        p["steps"].append(record)
    return len(todo)


def run(e,data,encoder):
    from sample_direction import gen,ex,torch,prepare
    previous=json.loads((cfg.OLD/"data"/"ask"/"manifest.json").read_text())
    cues={a:ex.encode(e,text) for a,text in base.inserts().items()}
    assert previous["cues"]==cues and previous["sources"]==parent.sources()
    assert previous["model"]==base.core.REV and previous["request"]==parent.ASK
    assert previous["exclude"]==gen.forbidden(e) and previous["eos"]==sorted(e.eos)
    assert previous["gpu"]==torch.cuda.get_device_name()
    reader=Reader(encoder)
    # The previous study also sampled common openings before appending the instruction.
    opens=prepare(e,cfg.tasks())
    start=time.monotonic()
    for dirname,tasks in cfg.groups():
        prior=dirname=="prior"
        folder=data/dirname
        batch=6 if prior else cfg.BATCH
        meta=dict(sources=cfg.sources(),model=base.core.REV,request=parent.ASK,plans=cfg.PLANS,
            arms=cfg.LATE if prior else cfg.ARMS,batch=batch,max_cost=cfg.MAX_COST,
            draws=parent.DRAWS if prior else cfg.DRAWS,gpu=torch.cuda.get_device_name(),
            torch=str(torch.__version__),transformers=ex.transformers.__version__,
            cues=cues,eos=sorted(e.eos),exclude=gen.forbidden(e))
        if prior:
            meta["parents"]={t["id"]:(cfg.OLD/"data"/"ask"/(t["id"]+".sha256")).read_text().strip() for t in tasks}
        base.manifest(folder,json.loads(json.dumps(meta)))
        for i in range(0,len(tasks),batch):
            ts=tasks[i:i+batch]
            if all((folder/(t["id"]+".sha256")).exists() for t in ts):
                for t in ts:
                    base.read(folder,t["id"])
                continue
            blocks=[]
            for t in ts:
                ps=ex.chat(e,dict(t,prompt=parent.prompt(t,True)))
                if prior:
                    b=cfg.archived(t)
                    assert b["prompt"]==ps
                    reader.add([r["text"] for p in b["paths"] for r in p["steps"]])
                else:
                    o=opens[t["id"]]
                    b=dict(task=t,prompt=ps,native=o["native"],native_ids=o["native_ids"],
                           paths=[dict(start=s,draw=d,arm=a,steps=[]) for s,d,a in cfg.keys()])
                blocks.append(b)
            for j in range(9 if prior else 0,cfg.ROUNDS):
                n=step(e,blocks,j,cues,reader)
                print(dirname,i,j+1,n,round(time.monotonic()-start,1),"s",
                      round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
            for b in blocks:
                base.save(folder,b["task"]["id"],b)
    print("Complete",flush=True)


if __name__=="__main__":
    from sample_direction import gen,ex,torch
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--model-dir",required=True)
    p.add_argument("--encoder",type=Path,required=True)
    args=p.parse_args()
    with gen.guard(),torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data,args.encoder)
