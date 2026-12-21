"""Compute reproducible normalized vectors for the generated portions and two reference texts."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from study import ARMS, cfg, v, load

WINDOWS = ("early","late","text")


def inputs(rows):
    history = cfg.parents()
    texts = [v.clean(pool[a,d][field]) for pool in rows.values()
             for d in range(cfg.DRAWS) for a in ARMS for field in WINDOWS]
    for k in rows:
        h = history[k]["history"]
        t = h["task"]
        texts.extend([t["goal"]+" "+t["constraint"],v.clean(h["prefix"])])
    return texts


def descriptors(rows, texts):
    return dict(encoder=json.loads((cfg.PILOT/"provenance.json").read_text())["encoder"],
                tasks=list(rows),arms=list(ARMS),windows=list(WINDOWS),
                inputs=cfg.pilot.sha(json.dumps(texts,ensure_ascii=False).encode()))


def read(folder,rows):
    meta = json.loads((folder/"vectors.json").read_text())
    texts = inputs(rows)
    for k,value in descriptors(rows,texts).items():
        assert meta[k] == value, k
    f = folder/"vectors.npy"
    assert meta["sha256"] == cfg.pilot.sha(f.read_bytes())
    x = np.load(f,allow_pickle=False).astype(float)
    assert x.shape == (len(texts),384)
    assert np.max(np.abs(np.linalg.norm(x,axis=-1)-1)) < .00001
    n = len(rows)
    return x[:-2*n].reshape(n,cfg.DRAWS,len(ARMS),3,384),x[-2*n:].reshape(n,2,384)


def main(folder,location):
    sys.path.insert(0,str(cfg.HERE.parent/"longitudinal"))
    from measure import encode
    rows,_ = load(folder,rated=False)
    texts = inputs(rows)
    meta = descriptors(rows,texts)
    x,stats = encode(np.array(texts),location,meta["encoder"])
    dest = folder/"vectors.npy"
    np.save(dest,x,allow_pickle=False)
    cfg.pilot.save(folder/"vectors.json",dict(**meta,**stats,sha256=cfg.pilot.sha(dest.read_bytes())))
    print(stats,read(folder,rows)[0].shape)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",nargs="?",type=Path,default=cfg.HERE/"data")
    p.add_argument("--encoder",type=Path,required=True)
    opt = p.parse_args()
    main(opt.folder,opt.encoder)
