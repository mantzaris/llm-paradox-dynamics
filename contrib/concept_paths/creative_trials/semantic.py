"""Embed delivered answers and initial ideas using the pilot encoder."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import trial as cfg
from trial import HERE,core,ARMS,DRAWS
sys.path.insert(0,str(HERE.parent/"longitudinal"))
from measure import encode, clean


def inputs(data):
    questions=cfg.items()
    records=[cfg.read(data/"open",t["id"]) for t in questions]
    n=len(ARMS)*DRAWS
    for t,b in zip(questions,records,strict=True):
        assert t==b["task"]
        assert [(r["draw"],r["arm"]) for r in b["rows"]]==[(d,a) for d in range(DRAWS) for a in ARMS]
    texts=np.array([[clean(r["text"]) for r in b["rows"]]+[b["task"]["anchor"]] for b in records])
    assert texts.shape==(len(questions),n+1)
    meta=json.loads((HERE.parent/"pilot"/"provenance.json").read_text())["encoder"]
    return texts,dict(encoder=meta,parents={t["id"]:(data/"open"/(t["id"]+".sha256")).read_text().strip()
                    for t in questions},sources=cfg.sources("semantic.py","../longitudinal/measure.py"),
                    tasks=[t["id"] for t in questions],arms=list(ARMS))


def load(data):
    texts,desc=inputs(data)
    info=json.loads((data/"embedding.json").read_text())
    assert info["inputs"]==desc and info["truncated"]==0
    f=data/"embedding.npy"
    assert info["sha256"]==core.sha(f.read_bytes())
    mat=np.load(f,allow_pickle=False)
    assert mat.shape==texts.shape+(384,)
    assert np.max(np.abs(np.linalg.norm(mat,axis=-1)-1))<1e-5
    return mat.astype(float)


def main(data,loc):
    texts,desc=inputs(data)
    arr,stats=encode(texts,loc,desc["encoder"])
    f=data/"embedding.npy"
    np.save(f,arr,allow_pickle=False)
    core.save(data/"embedding.json",dict(inputs=desc,sha256=core.sha(f.read_bytes()),**stats))
    print(load(data).shape,stats)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--encoder",type=Path,required=True)
    a=p.parse_args()
    main(a.data,a.encoder)
