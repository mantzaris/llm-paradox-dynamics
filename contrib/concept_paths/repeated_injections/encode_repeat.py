"""CPU sentence-distance cross-check. Store cosine matrices for each path."""
import argparse
import json
from pathlib import Path
import numpy as np
import design_repeat as cfg


def dataset(data):
    rows = []
    for t in cfg.tasks():
        b = cfg.read(data/"paths",t["id"])
        for p in b["paths"]:
            rows.append([t[p["start"]]]+[" ".join(r["text"].replace("**","").split()) for r in p["steps"]])
    return np.array(rows)


def fingerprint(data):
    return {t["id"]:(data/"paths"/(t["id"]+".sha256")).read_text().strip() for t in cfg.tasks()}


def encode(data,model):
    import torch
    from transformers import AutoModel, AutoTokenizer
    info=json.loads((cfg.HERE/"encoder.json").read_text())
    for n,h in info["sha256"].items():
        assert cfg.core.sha((model/n).read_bytes())==h,n
    tok=AutoTokenizer.from_pretrained(model,local_files_only=True)
    net=AutoModel.from_pretrained(model,local_files_only=True).eval().cpu()
    texts=dataset(data)
    unique,idx=np.unique(texts.reshape(-1),return_inverse=True)
    mat=[]
    with torch.inference_mode():
        for i in range(0,len(unique),64):
            batch=tok(unique[i:i+64].tolist(),padding=True,return_tensors="pt")
            assert batch["input_ids"].shape[1]<=256
            mask=batch["attention_mask"].unsqueeze(-1)
            x=net(**batch).last_hidden_state
            mat.append(torch.nn.functional.normalize((x*mask).sum(1)/mask.sum(1),dim=-1).numpy())
    v=np.concatenate(mat)[idx].reshape(texts.shape+(-1,))
    D=np.maximum(0,1-np.matmul(v,v.transpose(0,2,1)))
    f=data/"distances.npy"
    np.save(f,D,allow_pickle=False)
    cfg.core.save(data/"embedding.json",dict(encoder=info,parents=fingerprint(data),
                  sha256=cfg.core.sha(f.read_bytes()),unique=len(unique)))
    print(D.shape,len(unique))


def load(data):
    meta=json.loads((data/"embedding.json").read_text())
    assert meta["parents"]==fingerprint(data)
    assert meta["encoder"]==json.loads((cfg.HERE/"encoder.json").read_text())
    f=data/"distances.npy"
    assert meta["sha256"]==cfg.core.sha(f.read_bytes())
    D=np.load(f,allow_pickle=False)
    assert D.shape==(len(cfg.tasks())*len(cfg.keys()),cfg.ROUNDS+1,cfg.ROUNDS+1)
    assert np.isfinite(D).all() and np.max(np.abs(D.diagonal(axis1=1,axis2=2)))<.00001
    return D


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("data",type=Path)
    ap.add_argument("model_dir",type=Path)
    args=ap.parse_args()
    encode(args.data,args.model_dir)
