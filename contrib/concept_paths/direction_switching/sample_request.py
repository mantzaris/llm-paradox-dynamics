"""Rebranch from all round-8 histories with a common request for a new cause."""
import argparse
import json
from pathlib import Path
import time
import design_direction as cfg
from detector import Reader

ASK=" Use a different causal mechanism from every idea listed so far, including the current idea."
ARMS=("switch","hold","risk","heat","plain")
START=8
BATCH=4


def metadata(data):
    p=data/"paths"
    return dict(sources={f:cfg.core.sha((cfg.HERE/f).read_bytes())
                         for f in ("sample_request.py","NOVELTY_REQUEST.md")},
                parents={t["id"]:(p/(t["id"]+".sha256")).read_text().strip() for t in cfg.tasks()},
                parent=cfg.core.sha((p/"manifest.json").read_bytes()),
                arms=list(ARMS),start=START,request=ASK,batch=BATCH)


def decide(t,s,d,a,rows):
    if a=="plain":
        return cfg.BASE
    if a=="hold":
        if not cfg.signal(rows):
            return cfg.BASE
        return "p."+cfg.prior_lenses(rows[:START])[-1]
    return cfg.decide(t,s,d,a,rows)


def histories(data,t):
    b=cfg.read(data/"paths",t["id"])
    paths={(p["start"],p["draw"]):p["steps"] for p in b["paths"] if p["arm"]=="switch"}
    assert all(cfg.prior_lenses(rows[:START]) for rows in paths.values())
    return b,paths


def one_round(e,blocks,j,cues,reader):
    from sample_direction import generate_jobs
    jobs,assign={},[]
    index={}
    for b,original in blocks:
        t=b["task"]
        k=t["id"]
        index[k]=b
        for p in b["paths"]:
            s,d=p["start"],p["draw"]
            rows=original[s,d][:START]+p["steps"]
            assert len(rows)==j
            a=decide(t,s,d,p["arm"],rows)
            token=((k,s,d),tuple(r["text"] for r in rows),a)
            assign.append((p,jobs.setdefault(token,len(jobs))))
    results=[]
    keys=list(jobs)
    lo=cost=0
    for i,(_,_,act) in enumerate(keys):
        n=1+int(act in cfg.GUIDED)
        if cost+n>120:
            results.extend(generate_jobs(e,keys[lo:i],index,j,cues,reader))
            lo,cost=i,0
        cost+=n
    results.extend(generate_jobs(e,keys[lo:],index,j,cues,reader))
    for p,i in assign:
        p["steps"].append(results[i].copy())


def run(e,data,encoder):
    from sample_direction import ex,torch
    source=json.loads((data/"paths"/"manifest.json").read_text())
    assert source["sources"]==cfg.sources() and source["gpu"]==torch.cuda.get_device_name()
    assert source["cues"]=={a:ex.encode(e,u) for a,u in cfg.inserts().items()}
    assert source["eos"]==sorted(e.eos)
    folder=data/"request"
    cfg.manifest(folder,metadata(data))
    reader=Reader(encoder)
    ts=cfg.tasks()
    start=time.monotonic()
    for i in range(0,len(ts),BATCH):
        blocks=[]
        for t in ts[i:i+BATCH]:
            b,paths=histories(data,t)
            reader.add([r["text"] for v in paths.values() for r in v[:START]])
            task=dict(t,prompt=t["prompt"]+ASK)
            block=dict(task=task,native=b["native"],prompt=ex.chat(e,task),
                       paths=[dict(start=s,draw=d,arm=a,steps=[]) for s,d in paths for a in ARMS])
            blocks.append((block,paths))
        for j in range(START,cfg.ROUNDS):
            one_round(e,blocks,j,source["cues"],reader)
            print(i,j+1,round(time.monotonic()-start,1),"s",round(torch.cuda.max_memory_allocated()/1e9,1),"GB",flush=True)
        for b,_ in blocks:
            cfg.save(folder,b["task"]["id"],b)


if __name__=="__main__":
    from sample_direction import gen,ex,torch
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--model-dir")
    p.add_argument("--encoder",type=Path,required=True)
    args=p.parse_args()
    with gen.guard(),torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data,args.encoder)
