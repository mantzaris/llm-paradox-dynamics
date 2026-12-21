"""Verify source snapshots, shared histories and all answer records without resampling."""
import argparse
from pathlib import Path
import json
import math
import design_rhythm as cfg
from design_rhythm import base,parent
from detector import Reader


def verify(data,tok=None,reader=None,partial=False):
    n=jobs=fills=nt=0
    for part,tasks in cfg.GROUPS.items():
        folder=data/part
        if partial and not (folder/"manifest.json").is_file():
            continue
        meta=json.loads((folder/"manifest.json").read_text())
        old=json.loads((cfg.OLD/"data"/part/"manifest.json").read_text())
        assert meta["sources"]==cfg.sources() and meta["parents"]==cfg.provenance(part)
        assert meta["arms"]==list(cfg.ARMS) and meta["rounds"]==cfg.ROUNDS
        assert meta["gaps"]==list(cfg.GAPS) and meta["follow"]==2
        assert meta["model"]==base.core.REV and meta["draws"]==list(cfg.draws(part))
        assert meta["request"]==parent.ASK and meta["max_cost"]==[cfg.limit(j) for j in range(cfg.ROUNDS)] and meta["batch"]==cfg.BATCH
        for field in ("model","request","draws","gpu","eos","exclude","cues","torch","transformers"):
            assert meta[field]==old[field]
        if tok:
            def enc(x):
                return tok.encode(x,add_special_tokens=False)
            assert meta["cues"]=={a:enc(s) for a,s in base.inserts().items()}
        for t in tasks:
            k=t["id"]
            if partial and not (folder/(k+".sha256")).is_file():
                continue
            nt+=1
            b=base.read(folder,k)
            cached=cfg.started(part,t)
            assert {**b,"paths":[]}=={**cached,"paths":[]}
            assert [(p["start"],p["draw"],p["arm"]) for p in b["paths"]]==cfg.keys(part)
            archive=set()
            table=cfg.index(b)
            for p,start in zip(b["paths"],cached["paths"],strict=True):
                count=len(start["steps"])
                assert start["steps"]==p["steps"][:count]
                s,d,a=p["start"],p["draw"],p["arm"]
                rows=cfg.history(table,s,d,a)
                archive.update(cfg.job(t,s,d,a,j,rows[:j]) for j in range(cfg.start(a),cfg.start(a)+count))
                fills+=cfg.length(a)-cfg.start(a)-count
            if tok:
                chat=tok.apply_chat_template([dict(role="user",content=parent.prompt(t,True))],
                            tokenize=False,add_generation_prompt=True,enable_thinking=True)
                assert b["prompt"]==enc(chat)
            if reader:
                reader.add([t[s] for s in cfg.STARTS]+[r["text"] for p in b["paths"] for r in p["steps"]])
            shared={}
            for (s,d,a),steps in table.items():
                rows=cfg.history(table,s,d,a)
                assert len(rows)==cfg.length(a)
                if a not in cfg.MAIN:
                    cut=cfg.start(a)
                    off=table[s,d,a[:2]]
                    assert len(steps)==2
                    assert rows[:cut]==off[:cut] and steps[0]["prefix"]==off[cut]["prefix"]
                    assert steps[0]["seed"]==off[cut]["seed"]
                    assert all(r["action"]==base.BASE for r in off[cut:cut+2])
                    assert all(r["action"]!=base.BASE for r in steps)
                    actual=[cfg.active(a,j) for j in (cut,cut+1)]
                    assert actual==[int(a[1])*int(a[-1])+i for i in range(2)]
                elif a=="plain":
                    assert all(r["action"]==base.BASE for r in rows)
                else:
                    stops=[i+1 for i,r in enumerate(rows) if r["action"]==base.BASE]
                    assert stops==([7,8,15,16,23,24] if a[1]=="6" else [9,10,19,20,29,30])
                    acts=[r["action"] for r in rows if r["action"]!=base.BASE]
                    assert acts==(["hot"]*24 if a[0]=="t" else
                                  [a[0]+"."+q for q in parent.bank(t,s,d)]*6)
                for j,r in enumerate(steps,cfg.start(a)):
                    n+=1
                    key=cfg.job(t,s,d,a,j,rows[:j])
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
    assert nt>0 and n==984*nt and fills==656*nt
    if not partial:
        assert nt==24 and n==23616 and fills==15744
    else:
        print("Partial run covering",nt,"questions")
    print("Verified",n,"positions,",fills,"added slots,",jobs,"new generator calls",
          "including tokenizer" if tok else "offline","and re-embedding" if reader else "")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    p.add_argument("--partial",action="store_true",help="Check only finished question archives in an ongoing run")
    p.add_argument("--model-dir")
    p.add_argument("--encoder",type=Path)
    args=p.parse_args()
    tok=None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    verify(args.data,tok,Reader(args.encoder) if args.encoder else None,args.partial)
