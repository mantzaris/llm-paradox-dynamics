"""Reuse the original generator, adding the registered contrasts in this process only."""
from pathlib import Path
import argparse
import json
import time
import design_tone as cfg
from design_tone import base, parent
from detector import Reader


def run(e, data, encoder):
    from sample_direction import ex, gen, generate_jobs, torch
    phrases, guided = cfg.library()
    base.GUIDED = guided
    cues = {k:ex.encode(e, v) for k,v in phrases.items()}
    for key in guided:
        assert sum(u!=v for u,v in zip(cues[key],cues[key+"e"],strict=True)) == 1
    reader = Reader(encoder)
    start = time.monotonic()
    for part,tasks in cfg.GROUPS.items():
        folder = data/part
        old = json.loads((cfg.OLD/"data"/part/"manifest.json").read_text())
        assert old["sources"] == cfg.prev.sources()
        meta = dict(sources=cfg.sources(), parents=cfg.provenance(part), draws=list(cfg.draws(part)),
                    arms=list(cfg.ARMS), cut=cfg.CUT, model=base.core.REV, request=parent.ASK,
                    batch=cfg.BATCH, max_cost=cfg.LIMIT, torch=str(torch.__version__),
                    transformers=ex.transformers.__version__, gpu=torch.cuda.get_device_name(),
                    cues=cues, eos=sorted(e.eos), exclude=gen.forbidden(e))
        for k in ("model","request","draws","gpu","eos","exclude","torch","transformers"):
            assert old[k] == meta[k], k
        base.manifest(folder, meta)
        for i in range(0,len(tasks),cfg.BATCH):
            ts = tasks[i:i+cfg.BATCH]
            if all((folder/(t["id"]+".sha256")).exists() for t in ts):
                for t in ts:
                    base.read(folder,t["id"])
                continue
            blocks = {t["id"]:cfg.opening(part,t) for t in ts}
            for b in blocks.values():
                t = b["task"]
                assert b["prompt"] == ex.chat(e,dict(t,prompt=parent.prompt(t,True)))
                reader.add([t["a"],t["b"]]+[r["text"] for p in b["paths"] for r in p["steps"]])
            for j in (cfg.CUT,cfg.CUT+1):
                targets = {}
                for b in blocks.values():
                    for k, rows in cfg.jobs(b,j):
                        assert len(rows) == j-cfg.CUT
                        targets.setdefault(k,[]).append(rows)
                for group in cfg.batch_jobs(list(targets),cfg.LIMIT):
                    results = generate_jobs(e,group,blocks,j,cues,reader)
                    for k,r in zip(group,results,strict=True):
                        for dest in targets[k]:
                            dest.append(r.copy())
                print(part,i,j+1,len(targets),round(time.monotonic()-start,1),"s",
                      round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
            for key,b in blocks.items():
                base.save(folder,key,b)
    print("Complete", flush=True)


if __name__ == "__main__":
    from sample_direction import gen, ex, torch
    ap = argparse.ArgumentParser()
    ap.add_argument("data",type=Path)
    ap.add_argument("--model-dir",required=True)
    ap.add_argument("--encoder",type=Path,required=True)
    args = ap.parse_args()
    with gen.guard(), torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data,args.encoder)
