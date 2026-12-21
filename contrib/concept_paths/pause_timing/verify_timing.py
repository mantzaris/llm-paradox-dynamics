"""Verify source snapshots, shared histories and all answer records without resampling."""
import argparse
from pathlib import Path
import json
import math
import design_timing as cfg
from design_timing import base,parent
from detector import Reader


def verify(data,tok=None,reader=None):
    n=jobs=fills=0
    for part,tasks in cfg.GROUPS.items():
        folder=data/part
        meta=json.loads((folder/"manifest.json").read_text())
        old=json.loads((cfg.OLD/"data"/part/"manifest.json").read_text())
        assert meta["sources"]==cfg.sources() and meta["parents"]==cfg.provenance(part)
        assert meta["arms"]==list(cfg.ARMS) and meta["through12"]==list(cfg.REF)
        assert meta["breaks"]==list(cfg.BREAKS) and meta["follow"]==cfg.FOLLOW
        assert meta["model"]==base.core.REV and meta["draws"]==list(cfg.draws(part))
        assert meta["request"]==parent.ASK and meta["max_cost"]==cfg.LIMIT and meta["batch"]==cfg.BATCH
        for field in ("model","request","draws","gpu","eos","exclude","cues","torch","transformers"):
            assert meta[field]==old[field]
        if tok:
            def enc(x):
                return tok.encode(x,add_special_tokens=False)
            assert meta["cues"]=={a:enc(s) for a,s in base.inserts().items()}
        for t in tasks:
            k=t["id"]
            b=base.read(folder,k)
            cached=cfg.started(part,t)
            assert {**b,"paths":[]}=={**cached,"paths":[]}
            assert [(p["start"],p["draw"],p["arm"]) for p in b["paths"]]==cfg.keys(part)
            archive=set()
            for p,start in zip(b["paths"],cached["paths"],strict=True):
                count=len(start["steps"])
                assert start["steps"]==p["steps"][:count]
                archive.update(cfg.job(t,p,j) for j in range(count))
                fills+=cfg.length(p["arm"])-count
            if tok:
                chat=tok.apply_chat_template([dict(role="user",content=parent.prompt(t,True))],
                            tokenize=False,add_generation_prompt=True,enable_thinking=True)
                assert b["prompt"]==enc(chat)
            if reader:
                reader.add([t[s] for s in cfg.STARTS]+[r["text"] for p in b["paths"] for r in p["steps"]])
            shared={}
            paths={(p["start"],p["draw"],p["arm"]):p["steps"] for p in b["paths"]}
            for p in b["paths"]:
                s,d,a,rows=p["start"],p["draw"],p["arm"],p["steps"]
                assert len(rows)==cfg.length(a)
                cut=cfg.cutoff(a)
                if cut<cfg.ROUNDS:
                    on=paths[s,d,a[0]+"_all"]
                    assert rows[:cut]==on[:cut] and rows[cut]["prefix"]==on[cut]["prefix"]
                    assert rows[cut]["seed"]==on[cut]["seed"]
                    assert all(r["action"]==base.BASE for r in rows[cut:])
                    assert all(r["action"]!=base.BASE for r in on)
                    assert len(rows[cut:])==cfg.FOLLOW
                for j,r in enumerate(rows):
                    n+=1
                    key=cfg.job(t,p,j)
                    assert key[-1]==r["action"] and r["seed"]==base.seed(k,s,d,j)
                    if key in shared:
                        assert shared[key]==r
                        continue
                    shared[key]=r
                    past=list(key[1])
                    assert len(r["bridge"])==len(r["H"])==base.THINK
                    assert not set(meta["exclude"])&set(r["bridge"])
                    assert all(0<=v<=math.log2(base.core.K)+1e-5 for v in r["H"]+r["answer_H"])
                    tokens=r["tokens"]
                    assert 1<=len(tokens)<=base.LIMIT and len(tokens)==len(r["answer_H"])
                    stop=tokens[-1] in meta["eos"]
                    assert not set(tokens[:-1])&set(meta["eos"]) and (stop or len(tokens)==base.LIMIT)
                    assert r["stop"]==("eos" if stop else "budget")
                    assert -1<=r["previous"]<=r["score"]<=1 and 0<=r["nearest"]<=j
                    assert list(r["coverage"])==list(base.BENEFITS)
                    if tok:
                        assert enc(base.history(t,b["native"],s,past))==r["prefix"]
                        assert tok.decode(tokens[:-1] if stop else tokens,skip_special_tokens=False,
                                  clean_up_tokenization_spaces=False)==r["text"]
                    if reader:
                        ref=reader.compare([t[s],*past],r["text"])
                        for m in ("previous","score"):
                            assert abs(ref[m]-r[m])<1e-5
                        assert all(abs(v-r["coverage"][w])<1e-5 for w,v in ref["coverage"].items())
                        cut=base.CUTS["first" if j==0 else "later"]
                        assert (ref["score"]>=cut)==(r["score"]>=cut)
            jobs+=len(shared.keys()-archive)
    assert n==23424 and fills==9024
    print("Verified",n,"positions,",fills,"added slots,",jobs,"new generator calls",
          "including tokenizer" if tok else "offline","and re-embedding" if reader else "")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    p.add_argument("--model-dir")
    p.add_argument("--encoder",type=Path)
    args=p.parse_args()
    tok=None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    verify(args.data,tok,Reader(args.encoder) if args.encoder else None)
