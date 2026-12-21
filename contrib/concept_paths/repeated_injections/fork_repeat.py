"""Resample the fifth proposal conditional on the same archived histories."""
import argparse
from pathlib import Path
import json
import random
from copy import deepcopy
import design_repeat as cfg
from read_repeat import digest, packet as primary

ORIGINS=("p","hot")
ARMS=tuple(a for a in cfg.ARMS if a!="once")
STREAM=104
PAST=4


def packet(data,k):
    seen=set(primary(cfg.read(data/"paths",k)))
    rows=cfg.read(data/"fork",k)["rows"]
    texts=sorted({r["step"]["text"] for r in rows}-seen)
    random.Random(cfg.seed(k,"forkblind",0,-1)).shuffle(texts)
    return texts


def meta(data):
    return dict(parents={t["id"]:(data/"paths"/(t["id"]+".sha256")).read_text().strip()
                         for t in cfg.tasks()},sources={**cfg.sources(),**{n:cfg.core.sha((cfg.HERE/n).read_bytes())
                         for n in ("fork_repeat.py","FORK.md")}},stream=STREAM,policies=list(ARMS),
                histories=list(ORIGINS),length=PAST)


def run(e,data):
    from sample_repeat import step,ex,torch
    folder=data/"fork"
    original=json.loads((data/"paths"/"manifest.json").read_text())
    assert original["sources"]==cfg.sources() and original["model"]==cfg.core.REV
    assert original["gpu"]==torch.cuda.get_device_name() and original["torch"]==str(torch.__version__)
    assert original["transformers"]==ex.transformers.__version__
    cfg.manifest(folder,meta(data))
    ts=cfg.tasks()
    for i in range(0,len(ts),2):
        ks=[t["id"] for t in ts[i:i+2]]
        if all((folder/(k+".sha256")).exists() for k in ks):
            for k in ks:
                assert cfg.read(folder,k)["id"]==k
            continue
        b=[cfg.read(data/"paths",k) for k in ks]
        out={k:[] for k in ks}
        for a0 in ORIGINS:
            batch=deepcopy(b)
            for z in batch:
                pre={(r["start"],r["draw"]):r["steps"][:PAST] for r in z["paths"] if r["arm"]==a0}
                for r in z["paths"]:
                    r["steps"]=list(pre[r["start"],r["draw"]])
            step(e,batch,STREAM,original["cues"])
            for z in batch:
                for r in z["paths"]:
                    if r["arm"] in ARMS:
                        out[z["task"]["id"]].append(dict(source=a0,start=r["start"],draw=r["draw"],
                                                         arm=r["arm"],step=r["steps"][-1]))
        for k in ks:
            cfg.save(folder,k,dict(id=k,rows=out[k]))
        print(ks,"sampled",flush=True)
    print("Complete",len(ts)*len(ORIGINS)*len(cfg.STARTS)*cfg.DRAWS*len(ARMS))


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
            meta(args.data)
            run(ex.load_model(args.model_dir),args.data)
