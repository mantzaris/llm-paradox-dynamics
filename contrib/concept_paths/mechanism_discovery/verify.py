"""Structural integrity, replay of every prompt and optional full tokenizer checks."""
import re,argparse,json,math
from pathlib import Path
import discovery as cfg
import challenge as ch
import reading
import isolate as iso
from discovery import core,HERE


def verify(data,tok=None):
    meta=json.loads((data/"answers"/"manifest.json").read_text())
    assert meta["arms"]=={k:list(v) for k,v in cfg.ARMS.items()} and meta["draws"]==cfg.DRAWS
    assert meta["sources"]==cfg.sha() and meta["model"]==core.REV
    parents={t["id"]:(data/"answers"/(t["id"]+".sha256")).read_text().strip() for t in ch.tasks()}
    other=json.loads((data/"challenge"/"manifest.json").read_text())
    assert other["parents"]==parents
    assert other["sources"]=={**cfg.sha(),**{n:core.sha((HERE/n).read_bytes()) for n in ch.FILES}}
    for var in ("torch","gpu","model","transformers"):
        assert meta[var]==other[var]
    third=json.loads((data/"isolate"/"manifest.json").read_text())
    assert third["parents"]=={t["id"]:(data/"answers"/(t["id"]+".sha256")).read_text().strip() for t in iso.tasks()}
    assert third["sources"]=={**cfg.sha(),**{n:core.sha((HERE/n).read_bytes()) for n in iso.FILES}}
    assert all(meta[var]==third[var] for var in ("torch","gpu","model","transformers"))
    eos=set(meta["eos"])
    def enc(s):
        return tok.encode(s,add_special_tokens=False)
    def dec(ids):
        return tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    def check(k,rows,keys):
        assert [(r["start"],r["draw"],r["arm"]) for r in rows]==keys
        for r in rows:
            assert r["seed"]==cfg.seed(k,r["draw"])
            assert len(r["H"])==len(r["bridge"])==cfg.THINK
            assert not set(r["bridge"]).intersection(meta["exclude"])
            assert all(0<=h<=math.log2(core.K)+.00001 for h in r["H"])
            ids=r["tokens"]
            assert 1<=len(ids)<=cfg.LIMIT and not set(ids[:-1])&eos
            finished=ids[-1] in eos
            assert r["stop"]==("eos" if finished else "budget")
            assert finished or len(ids)==cfg.LIMIT
            if tok:
                assert r["text"]==dec(ids[:-1] if finished else ids)
    n=0
    for t in cfg.tasks():
        k=t["id"]
        b=cfg.read(data/"answers",k)
        assert b["task"]==t and len(b["native_ids"])==24
        assert len(b["cues"])==cfg.DRAWS[t["study"]]
        for d,cs in enumerate(b["cues"]):
            for x,y in cfg.pairs(t):
                assert sum(a!=b for a,b in zip(cs[x],cs[y],strict=True))==1
            if tok:
                assert cs=={a:enc(c) for a,c in cfg.cues(t,d).items()}
        if tok:
            p=tok.apply_chat_template([dict(role="user",content=t["prompt"])],tokenize=False,
                                      add_generation_prompt=True,enable_thinking=True)
            assert b["prompt"]==enc(p)
            raw=dec(b["native_ids"])
            ends=[m.end() for m in re.finditer(r"[.?!](?=\s|$)",raw)]
            assert b["native"]==(raw[:ends[-1]] if ends else raw.rstrip()+"…")
            assert b["prefix"]=={s:enc("<think>\n"+b["native"]+cfg.opening(t,s)) for s in cfg.STARTS[t["study"]]}
        check(k,b["rows"],cfg.index(t))
        n+=len(b["rows"])
        if k in parents:
            z=cfg.read(data/"challenge",k)
            assert z["id"]==k
            assert all(z["prefix"][s]==v for s,v in b["prefix"].items())
            if tok and t["study"]=="topic":
                assert z["prefix"]["_"]==enc("<think>\n"+b["native"])
            check(k,z["rows"],ch.index(t))
            n+=len(z["rows"])
        v=cfg.read(data/"isolate",k)
        assert v["id"]==k and v["prefix"]==b["prefix"]
        if tok:
            assert v["cues"]==[{a:enc(c) for a,c in iso.cues(t,d).items()} for d in range(cfg.DRAWS[t["study"]])]
        for d,cs in enumerate(v["cues"]):
            for x,y in iso.OTHER.values():
                if x in cs:
                    assert sum(u!=w for u,w in zip(cs[x],cs[y],strict=True))==1
            for x,y in (("pw","p"),("pw","r"),("rb","r"),("rb","p")):
                assert sum(u!=w for u,w in zip(cs[x],b["cues"][d][y],strict=True))==1
        check(k,v["rows"],iso.index(t))
        n+=len(v["rows"])
    assert n==3712
    assert sum(map(len,reading.joined(data).values()))==2112
    print("Verified",n,"proposals", "and every tokenizer round trip" if tok else "without model weights")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--model-dir")
    args=p.parse_args()
    tok=None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    verify(args.data,tok)
