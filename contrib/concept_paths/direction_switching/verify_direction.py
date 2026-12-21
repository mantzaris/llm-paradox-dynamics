"""Check the archived interventions, paths, token IDs, and pairing."""
import argparse
import json
import math
from pathlib import Path
import re
import design_direction as cfg
from detector import Reader


def verify(data,tok=None,reader=None):
    folder = data/"paths"
    meta = json.loads((folder/"manifest.json").read_text())
    assert meta["sources"]==cfg.sources() and meta["model"]==cfg.core.REV
    assert meta["arms"]==list(cfg.ARMS)
    cues = meta["cues"]
    def enc(s):
        return tok.encode(s,add_special_tokens=False)
    def dec(ids):
        return tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    matched=[(f+"."+k+suffix,"rb."+k+suffix) for k in cfg.DIRECTIONS
             for f in ("p","r") for suffix in ("","e")]
    for a,b in [(a,a+"e") for a in cfg.GUIDED]+matched:
        assert sum(x!=y for x,y in zip(cues[a],cues[b],strict=True))==1
    if tok:
        assert cues=={a:enc(s) for a,s in cfg.inserts().items()}
    n=forks=0
    assert meta['cuts']==cfg.CUTS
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
        shared={}
        if reader:
            reader.add([t[s] for s in cfg.STARTS]+[q["text"] for path in lookup.values() for r in path
                       for q in [r,*r.get("fork",{}).values()]])
        for (s,d,a),rows in lookup.items():
            assert len(rows)==cfg.ROUNDS
            prev=[]
            for j,rec in enumerate(rows):
                n+=1
                act=cfg.decide(t,s,d,a,rows[:j])
                assert rec["action"]==act
                expected=cfg.alternatives(a,rows[:j],act)
                assert ("fork" in rec)==bool(expected)
                assert {name:u["action"] for name,u in rec.get("fork",{}).items()}==expected
                forks+=len(expected)
                for r in [rec,*rec.get("fork",{}).values()]:
                    assert r["prefix"]==rec["prefix"]
                    assert list(r["coverage"])==list(cfg.BENEFITS)
                    assert all(-1.00001<=u<=1.00001 for u in r["coverage"].values())
                    key=s,d,j,tuple(prev),r["action"]
                    item={k:v for k,v in r.items() if k!="fork"}
                    assert shared.setdefault(key,item)==item
                    assert r["seed"]==cfg.seed(k,s,d,j)
                    assert len(r["bridge"])==len(r["H"])==cfg.THINK
                    assert not set(r["bridge"]).intersection(meta["exclude"])
                    assert all(0<=h<=math.log2(cfg.core.K)+.00001 for h in r["H"]+r["answer_H"])
                    assert -1<=r["previous"]<=r["score"]<=1 and 0<=r["nearest"]<=j
                    if reader:
                        ref=reader.compare([t[s],*prev],r["text"])
                        for lens in cfg.BENEFITS:
                            assert abs(r["coverage"][lens]-ref["coverage"][lens])<.00001
                        for name in ("score","previous"):
                            assert abs(r[name]-ref[name])<.00001
                        cut=cfg.CUTS["first" if j==0 else "later"]
                        assert (r["score"]>=cut)==(ref["score"]>=cut)
                    ids=r["tokens"]
                    assert len(ids)==len(r["answer_H"]) and 1<=len(ids)<=cfg.LIMIT
                    assert not set(ids[:-1])&eos
                    stop=ids[-1] in eos
                    assert stop or len(ids)==cfg.LIMIT
                    assert r["stop"]==("eos" if stop else "budget")
                    if tok:
                        assert dec(ids[:-1] if stop else ids)==r["text"]
                        assert r["prefix"]==enc(cfg.history(t,b["native"],s,prev))
                prev.append(rec["text"])
            if a in ("switch","risk","shuffle"):
                used=cfg.prior_lenses(rows)
                assert len(used)==len(set(used))
            if a in ("fixed","fixedrisk"):
                assert len(set(cfg.prior_lenses(rows)))<=1
            if a=="switch":
                for i,r in enumerate(rows):
                    if "fork" in r:
                        assert r["action"]!=r["fork"]["hold"]["action"]
                        assert r["action"].split(".")[1]==r["fork"]["risk"]["action"].split(".")[1]
    assert n==5760 and forks%6==0 and forks<=48*12
    if (data/"gain").exists():
        import sample_gain as gain
        assert json.loads((data/"gain"/"manifest.json").read_text())==gain.meta(data)
        rows=[r for t in cfg.tasks() for r in cfg.read(data/"gain",t["id"])]
        for r,job in zip(rows,gain.jobs(data),strict=True):
            assert all(r[k]==v for k,v in job.items() if k!="prompt")
            assert list(r["choices"])==list(gain.ACTIONS)
            for v in r["choices"].values():
                assert len(v["H"])==len(v["bridge"])==cfg.THINK
                assert not set(v["bridge"])&set(meta["exclude"])
                assert all(0<=h<=math.log2(cfg.core.K)+1e-5 for h in v["H"]+v["answer_H"])
                ids=v["tokens"]
                stop=ids[-1] in eos
                assert len(ids)==len(v["answer_H"]) and 1<=len(ids)<=cfg.LIMIT
                assert not set(ids[:-1])&eos and (stop or len(ids)==cfg.LIMIT)
                assert v["stop"]==("eos" if stop else "budget")
                if tok:
                    assert dec(ids[:-1] if stop else ids)==v["text"]
        print("Verified",len(rows)*len(gain.ACTIONS),"direct-amplification proposals")
        assert len(rows)*len(gain.ACTIONS)==forks
    if (data/"request").exists():
        import sample_request as req
        assert json.loads((data/"request"/"manifest.json").read_text())==req.metadata(data)
        count=0
        for t in cfg.tasks():
            b,old=req.histories(data,t)
            records=cfg.read(data/"request",t["id"])
            assert records["native"]==b["native"]
            assert records["task"]==dict(t,prompt=t["prompt"]+req.ASK)
            if tok:
                msg=dict(role="user",content=t["prompt"]+req.ASK)
                assert records["prompt"]==enc(tok.apply_chat_template([msg],tokenize=False,
                                                      add_generation_prompt=True,enable_thinking=True))
            assert [(p["start"],p["draw"],p["arm"]) for p in records["paths"]]==[
                (s,d,a) for s,d in old for a in req.ARMS]
            if reader:
                reader.add([r["text"] for p in records["paths"] for r in p["steps"]])
            reused={}
            for p in records["paths"]:
                s,d,a=p["start"],p["draw"],p["arm"]
                prior=old[s,d][:req.START]
                assert len(p["steps"])==cfg.ROUNDS-req.START
                for r in p["steps"]:
                    j=len(prior)
                    prev=[x["text"] for x in prior]
                    act=req.decide(t,s,d,a,prior)
                    assert r["action"]==act and r["seed"]==cfg.seed(t["id"],s,d,j)
                    assert reused.setdefault((s,d,j,tuple(prev),act),r)==r
                    assert len(r["H"])==len(r["bridge"])==cfg.THINK
                    assert not set(r["bridge"])&set(meta["exclude"])
                    assert all(0<=h<=math.log2(cfg.core.K)+1e-5 for h in r["H"]+r["answer_H"])
                    ids=r["tokens"]
                    stop=ids[-1] in eos
                    assert len(ids)==len(r["answer_H"]) and 1<=len(ids)<=cfg.LIMIT
                    assert not set(ids[:-1])&eos and (stop or len(ids)==cfg.LIMIT)
                    assert r["stop"]==("eos" if stop else "budget")
                    assert list(r["coverage"])==list(cfg.BENEFITS)
                    assert -1<=r["previous"]<=r["score"]<=1 and 0<=r["nearest"]<=j
                    if tok:
                        assert dec(ids[:-1] if stop else ids)==r["text"]
                        assert r["prefix"]==enc(cfg.history(t,b["native"],s,prev))
                    if reader:
                        ref=reader.compare([t[s],*prev],r["text"])
                        for lens in cfg.BENEFITS:
                            assert abs(r["coverage"][lens]-ref["coverage"][lens])<.00001
                        for name in ("score","previous"):
                            assert abs(r[name]-ref[name])<.00001
                        assert (r["score"]>=cfg.CUTS["later"])==(ref["score"]>=cfg.CUTS["later"])
                    count+=1
                    prior.append(r)
        assert count==960
        print("Verified",count,"continuations with an explicit novelty request")
    print("Verified",n,"path steps and",forks,"matched branches",
          "with tokenizer" if tok else "offline","and re-embedding" if reader else "")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("data",type=Path,nargs="?",default=cfg.HERE/"data")
    ap.add_argument("--model-dir")
    ap.add_argument("--encoder",type=Path)
    args=ap.parse_args()
    tok=None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    verify(args.data,tok,Reader(args.encoder) if args.encoder else None)
