"""Check all saved histories, seeds, paired jobs and decisions without regenerating answers."""
import argparse
from pathlib import Path
import json
import math
import design_pauses as cfg
from design_pauses import base,parent
from detector import Reader
import re


def verify(data,tok=None,reader=None):
    n=total=0
    old=json.loads((cfg.OLD/"data"/"ask"/"manifest.json").read_text())
    for part,tasks in cfg.groups():
        prior=part=="prior"
        folder=data/part
        meta=json.loads((folder/"manifest.json").read_text())
        assert meta["sources"]==cfg.sources() and meta["plans"]==cfg.PLANS
        assert meta["model"]==base.core.REV and meta["draws"]==list(parent.DRAWS if prior else cfg.DRAWS)
        assert meta["request"]==parent.ASK and meta["arms"]==list(cfg.LATE if prior else cfg.ARMS)
        assert meta["max_cost"]==cfg.MAX_COST and meta["batch"]==(6 if prior else cfg.BATCH)
        for x in ("cues","eos","exclude","gpu"):
            assert meta[x]==old[x]
        if tok:
            def enc(x):
                return tok.encode(x,add_special_tokens=False)
            assert meta["cues"]=={a:enc(s) for a,s in base.inserts().items()}
        for t in tasks:
            k=t["id"]
            b=base.read(folder,k)
            assert b["task"]==t
            assert [(p["start"],p["draw"],p["arm"]) for p in b["paths"]]==cfg.keys(prior)
            if prior:
                assert meta["parents"][k]==(cfg.OLD/"data"/"ask"/(k+".sha256")).read_text().strip()
                cached=cfg.archived(t)
                assert b["native"]==cached["native"] and b["prompt"]==cached["prompt"]
                for p,start in zip(b["paths"],cached["paths"],strict=True):
                    assert start["steps"]==p["steps"][:len(start["steps"])]
            else:
                assert len(b["native_ids"])==24 and b["native"]
                if tok:
                    native=tok.decode(b["native_ids"],skip_special_tokens=False,clean_up_tokenization_spaces=False)
                    ends=[m.end() for m in re.finditer(r"[.?!](?=\s|$)",native)]
                    assert b["native"]==(native[:ends[-1]] if ends else native.rstrip()+"…")
            if tok:
                chat=tok.apply_chat_template([dict(role="user",content=parent.prompt(t,True))],
                            tokenize=False,add_generation_prompt=True,enable_thinking=True)
                assert b["prompt"]==enc(chat)
            if reader:
                reader.add([t[s] for s in cfg.STARTS]+[u["text"] for p in b["paths"] for r in p["steps"]
                                                       for u in (r,*r.get("fork",{}).values())])
            shared={}
            paths={(p["start"],p["draw"],p["arm"]):p["steps"] for p in b["paths"]}
            for (s,d,a),rows in paths.items():
                assert len(rows)==cfg.ROUNDS
                if a=="resume":
                    assert rows[:8]==paths[s,d,"continuous"][:8]
                    assert rows[:9]==paths[s,d,"stop"][:9]
                past=[]
                for j,row in enumerate(rows):
                    n+=1
                    assert row["action"]==cfg.action(t,s,d,a,j)
                    assert cfg.fork(a,j)==("fork" in row)
                    if "fork" in row:
                        assert list(row["fork"])==["next"]
                        assert row["fork"]["next"]["action"]==cfg.action(t,s,d,a,j,True)
                    for r in (row,*row.get("fork",{}).values()):
                        total+=1
                        assert r["seed"]==base.seed(k,s,d,j) and r["prefix"]==row["prefix"]
                        key=(s,d,j,tuple(past),r["action"])
                        item={m:v for m,v in r.items() if m!="fork"}
                        if not prior:
                            assert shared.setdefault(key,item)==item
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
                    past.append(row["text"])
    assert n==(11+3)*48*12 and total==n+96
    print("Verified",11*48*12,"new-schedule positions, 96 matched alternatives,",
          3*48*12,"archived-series positions including",2*48*3,"new continuations",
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
