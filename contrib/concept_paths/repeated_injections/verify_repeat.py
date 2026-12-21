"""Check the archived interventions, paths, token IDs, and pairing."""
import argparse
import json
import math
from pathlib import Path
import re
import design_repeat as cfg
import fork_repeat as fork
import readout as ro


def verify(data,tok=None):
    folder = data/"paths"
    meta = json.loads((folder/"manifest.json").read_text())
    assert meta["sources"]==cfg.sources() and meta["model"]==cfg.core.REV
    assert meta["arms"]==list(cfg.ARMS)
    cues = meta["cues"]
    def enc(s):
        return tok.encode(s,add_special_tokens=False)
    def dec(ids):
        return tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    for a,b in [(a,a+"e") for a in cfg.GUIDED]+[("p","rb"),("pe","rbe"),("r","rb"),("re","rbe")]:
        assert sum(x!=y for x,y in zip(cues[a],cues[b],strict=True))==1
    if tok:
        assert cues=={a:enc(s) for a,s in cfg.inserts().items()}
    n=0
    eos = set(meta["eos"])
    for t in cfg.tasks():
        k=t["id"]
        b=cfg.read(folder,k)
        assert b["task"]==t and len(b["native_ids"])==24
        if tok:
            chat=tok.apply_chat_template([dict(role="user",content=t["prompt"])],tokenize=False,
                                         add_generation_prompt=True,enable_thinking=True)
            assert b["prompt"]==enc(chat)
            raw=dec(b["native_ids"])
            ends=[m.end() for m in re.finditer(r"[.?!](?=\s|$)",raw)]
            assert b["native"]==(raw[:ends[-1]] if ends else raw.rstrip()+"…")
        assert [(r["start"],r["draw"],r["arm"]) for r in b["paths"]]==cfg.keys()
        lookup={(r["start"],r["draw"],r["arm"]):r["steps"] for r in b["paths"]}
        for (s,d,a),rows in lookup.items():
            assert len(rows)==cfg.ROUNDS
            if a=="once":
                assert rows[0]==lookup[s,d,"p"][0]
            prev=[]
            for j,r in enumerate(rows):
                n+=1
                assert r["seed"]==cfg.seed(k,s,d,j)
                assert len(r["bridge"])==len(r["H"])==len(r["temp"])==cfg.THINK
                assert not set(r["bridge"]).intersection(meta["exclude"])
                assert all(0<=h<=math.log2(cfg.core.K)+.00001 for h in r["H"]+r["answer_H"])
                assert all(.003<=x<=100 for x in r["temp"])
                if a not in ("match","cue"):
                    assert set(r["temp"])=={1.5 if a=="hot" else .6}
                if a=="p" or (a=="once" and j==0):
                    assert len(r["probe"])==cfg.THINK
                    for win,o,v,h in r["probe"]:
                        assert win in (0.,1.) and 0<=o<=1.000001 and 0<=v<=1 and 0<=h<=4.322
                ids=r["tokens"]
                assert len(ids)==len(r["answer_H"]) and 1<=len(ids)<=cfg.LIMIT
                assert not set(ids[:-1])&eos
                stop=ids[-1] in eos
                assert stop or len(ids)==cfg.LIMIT
                assert r["stop"]==("eos" if stop else "budget")
                if tok:
                    assert dec(ids[:-1] if stop else ids)==r["text"]
                    assert r["prefix"]==enc(cfg.history(t,b["native"],s,prev))
                prev.append(r["text"])
    assert n==3840
    if (data/"fork").exists():
        assert json.loads((data/"fork"/"manifest.json").read_text())==fork.meta(data)
        for t in cfg.tasks():
            k=t["id"]
            b=cfg.read(folder,k)
            lookup={(p["arm"],p["start"],p["draw"]):p for p in b["paths"]}
            items=cfg.read(data/"fork",k)["rows"]
            assert [(u["source"],u["start"],u["draw"],u["arm"]) for u in items]==[
                (a0,s,d,a) for a0 in fork.ORIGINS for s,d,a in cfg.keys() if a in fork.ARMS]
            prefixes={}
            for u in items:
                a0,s,d=u["source"],u["start"],u["draw"]
                r=u["step"]
                assert r["seed"]==cfg.seed(k,s,d,fork.STREAM)
                assert prefixes.setdefault((a0,s,d),r["prefix"])==r["prefix"]
                assert len(r["bridge"])==len(r["H"])==len(r["temp"])==cfg.THINK
                assert not set(r["bridge"])&set(meta["exclude"])
                assert all(0<=h<=math.log2(cfg.core.K)+1e-5 for h in r["H"]+r["answer_H"])
                ids=r["tokens"]
                assert len(ids)==len(r["answer_H"]) and 1<=len(ids)<=cfg.LIMIT
                stop=ids[-1] in eos
                assert not set(ids[:-1])&eos and (stop or len(ids)==cfg.LIMIT)
                assert r["stop"]==("eos" if stop else "budget")
                if tok:
                    prev=[y["text"] for y in lookup[a0,s,d]["steps"][:fork.PAST]]
                    assert r["prefix"]==enc(cfg.history(t,b["native"],s,prev))
                    assert dec(ids[:-1] if stop else ids)==r["text"]
                n+=1
        assert n==4704
    if (data/"readout").exists():
        assert json.loads((data/"readout"/"manifest.json").read_text())==ro.meta(data)
        for t in cfg.tasks():
            k=t["id"]
            b=cfg.read(data/"readout",k)
            g={(r["source"],r["start"],r["draw"],r["arm"]):r["step"]
               for r in cfg.read(data/"fork",k)["rows"]}
            for name,arms in (("rows",ro.ARMS),("replay",("hot",))):
                records=b[name]
                keys=[(r["source"],r["start"],r["draw"],r["arm"]) for r in records]
                assert sorted(keys)==sorted((a0,s,d,a) for a0 in fork.ORIGINS for s in cfg.STARTS
                                            for d in range(cfg.DRAWS) for a in arms)
                for r,key in zip(records,keys):
                    ids=r["tokens"]
                    assert 1<=len(ids)<=cfg.LIMIT and not set(ids[:-1])&eos
                    stop=ids[-1] in eos
                    assert stop or len(ids)==cfg.LIMIT
                    assert r["stop"]==("eos" if stop else "budget")
                    if tok:
                        assert dec(ids[:-1] if stop else ids)==r["text"]
                    if name=="replay":
                        assert r["identical"]==(ids==g[key]["tokens"])
                    else:
                        n+=1
        assert n==5280
    print("Verified",n,"path steps", "with full tokenizer replay" if tok else "offline")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("data",type=Path,nargs="?",default=cfg.HERE/"data")
    ap.add_argument("--model-dir")
    args=ap.parse_args()
    tok=None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    verify(args.data,tok)
