"""Sample only missing endings, sharing identical jobs with the archived paths."""
import argparse
import json
from pathlib import Path
import time
import design_rhythm as cfg
from design_rhythm import base, parent
from detector import Reader


def step(e,blocks,j,cues,reader):
    from sample_direction import generate_jobs
    index = {b["task"]["id"]:b for b in blocks}
    known,targets = cfg.pending(blocks,j)
    todo = [k for k in targets if k not in known]
    for group in cfg.batch_jobs(todo,cfg.limit(j)):
        out = generate_jobs(e,group,index,j,cues,reader)
        known.update(zip(group,out,strict=True))
    for key,paths in targets.items():
        for p in paths:
            p.append(known[key].copy())
    return len(todo)


def run(e,data,encoder):
    from sample_direction import ex,gen,torch
    cues = {a:ex.encode(e,text) for a,text in base.inserts().items()}
    reader = Reader(encoder)
    start = time.monotonic()
    for part,tasks in cfg.GROUPS.items():
        folder = data/part
        old = json.loads((cfg.OLD/"data"/part/"manifest.json").read_text())
        assert old["sources"]==cfg.parent_study.sources()
        meta = dict(sources=cfg.sources(),parents=cfg.provenance(part),draws=list(cfg.draws(part)),
                    arms=list(cfg.ARMS),rounds=cfg.ROUNDS,gaps=list(cfg.GAPS),
                    follow=2,model=base.core.REV,request=parent.ASK,
                    batch=cfg.BATCH,max_cost=[cfg.limit(j) for j in range(cfg.ROUNDS)],torch=str(torch.__version__),
                    transformers=ex.transformers.__version__,gpu=torch.cuda.get_device_name(),
                    cues=cues,eos=sorted(e.eos),exclude=gen.forbidden(e))
        for k in ("model","request","draws","gpu","eos","exclude","cues","torch","transformers"):
            assert old[k]==meta[k],k
        base.manifest(folder,meta)
        for i in range(0,len(tasks),cfg.BATCH):
            ts = tasks[i:i+cfg.BATCH]
            if all((folder/(t["id"]+".sha256")).exists() for t in ts):
                for t in ts:
                    base.read(folder,t["id"])
                continue
            blocks = [cfg.started(part,t) for t in ts]
            for b in blocks:
                t = b["task"]
                assert b["prompt"]==ex.chat(e,dict(t,prompt=parent.prompt(t,True)))
                reader.add([t["a"],t["b"]]+[r["text"] for p in b["paths"] for r in p["steps"]])
            for j in range(min(cfg.GAPS)+2,cfg.ROUNDS):
                n = step(e,blocks,j,cues,reader)
                print(part,i,j+1,n,round(time.monotonic()-start,1),"s",
                      round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
            for b in blocks:
                base.save(folder,b["task"]["id"],b)
    print("Complete",flush=True)


if __name__=="__main__":
    from sample_direction import gen,ex,torch
    ap = argparse.ArgumentParser()
    ap.add_argument("data",type=Path)
    ap.add_argument("--model-dir",required=True)
    ap.add_argument("--encoder",type=Path,required=True)
    args = ap.parse_args()
    with gen.guard(),torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data,args.encoder)
