"""Offline archive, pairing and policy checks. Optional tokenizer and sentence encoder replay."""
import argparse
from pathlib import Path
import json
import math
import design_cycles as cfg
from design_cycles import base
from detector import Reader


def verify(data,tok=None,reader=None):
    opens=cfg.openings()
    n=forks=0
    for ask,dirname in ((False,"controls"),(True,"ask")):
        folder=data/dirname
        meta=json.loads((folder/"manifest.json").read_text())
        assert meta["sources"]==cfg.sources() and meta["opening"]==opens
        assert meta["model"]==base.core.REV and meta["draws"]==list(cfg.DRAWS)
        assert meta["request"]==(cfg.ASK if ask else "")
        assert meta["arms"]==[a for a in cfg.ARMS if (a not in cfg.NOASK)==ask]
        assert meta["max_cost"]==cfg.MAX_COST and meta["batch"]==(cfg.BATCH if ask else 6)
        old=cfg.OLD/"data"/"paths"/"manifest.json"
        assert meta["previous"]==base.core.sha(old.read_bytes())
        previous=json.loads(old.read_text())
        for x in ("cues","eos","exclude"):
            assert meta[x]==previous[x]
        if tok:
            def enc(x):
                return tok.encode(x,add_special_tokens=False)
            assert meta["cues"]=={a:enc(s) for a,s in base.inserts().items()}
        for t in base.tasks():
            k=t["id"]
            b=base.read(folder,k)
            assert b["task"]==t and b["native"]==opens[k]
            assert [(p["start"],p["draw"],p["arm"]) for p in b["paths"]]==cfg.keys(ask)
            if tok:
                chat=tok.apply_chat_template([dict(role="user",content=cfg.prompt(t,ask))],
                            tokenize=False,add_generation_prompt=True,enable_thinking=True)
                assert b["prompt"]==enc(chat)
            if reader:
                reader.add([t[s] for s in cfg.STARTS]+[u["text"] for p in b["paths"] for r in p["steps"]
                                                       for u in (r,*r.get("fork",{}).values())])
            shared={}
            paths={(p["start"],p["draw"],p["arm"]):p["steps"] for p in b["paths"]}
            for (s,d,a),rows in paths.items():
                assert len(rows)==cfg.ROUNDS
                used=base.prior_lenses(rows)
                bank=cfg.bank(t,s,d)
                if a=="fixed":
                    assert set(used)<={bank[0]}
                elif a in ("cycle","risk","cycleonly","every","riskevery"):
                    assert used==(bank*3)[:len(used)]
                else:
                    assert not used
                if a in ("every","riskevery"):
                    assert len(used)==12
                past=[]
                for j,row in enumerate(rows):
                    n+=1
                    act=cfg.act(t,s,d,a,rows[:j])
                    assert act==row["action"]
                    expected=cfg.forks(a,rows[:j],act)
                    assert bool(expected)==("fork" in row)
                    assert expected=={name:u["action"] for name,u in row.get("fork",{}).items()}
                    forks+=len(expected)
                    if ask and a=="cycle" and j==0:
                        assert all(paths[s,d,other][0]==row for other in ("fixed","heat","plain","risk"))
                    if ask and a=="cycle" and act!=base.BASE and len(base.prior_lenses(rows[:j]))==0:
                        assert all(paths[s,d,other][:j]==rows[:j] for other in ("fixed","heat","plain","risk"))
                        assert {m:v for m,v in row.items() if m!="fork"}==paths[s,d,"fixed"][j]
                    for r in (row,*row.get("fork",{}).values()):
                        assert r["seed"]==base.seed(k,s,d,j) and r["prefix"]==row["prefix"]
                        key=(s,d,j,tuple(past),r["action"])
                        item={m:v for m,v in r.items() if m!="fork"}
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
                            assert enc(base.history(t,opens[k],s,past))==r["prefix"]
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
    assert n==5760 and 192<=forks<=384 and forks%4==0
    print("Verified",n,"policy entries and",forks,"alternatives",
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
