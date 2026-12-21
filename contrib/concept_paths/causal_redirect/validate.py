"""Verify generation files, paired design, optional re-decoding and independent votes."""
import argparse,json,math,re
from pathlib import Path
import design_redirect as cfg
from design_redirect import core,HERE,ARMS,STARTS,DRAWS,THINK,LIMIT
import screen,audit


def load(data,tok=None):
    dest=data/"answers"
    meta=json.loads((dest/"manifest.json").read_text())
    assert meta["sources"]==cfg.sha(cfg.FILES) and meta["model"]==core.REV
    assert meta["draws"]==DRAWS and meta["starts"]==list(STARTS) and meta["arms"]==list(ARMS)
    assert {p.name for p in dest.glob("*.json.gz")}=={t["id"]+".json.gz" for t in cfg.tasks()}
    eos=set(meta["eos"])
    def encode(s):
        return tok.encode(s,add_special_tokens=False)
    def decode(ids):
        return tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    out={}
    for t in cfg.tasks():
        k=t["id"]
        b=cfg.read(dest,k)
        assert b["task"]==t and len(b["native_ids"])==24
        assert [(r["start"],r["draw"],r["arm"]) for r in b["rows"]]==cfg.index()
        if tok:
            p=tok.apply_chat_template([{"role":"user","content":t["prompt"]}],tokenize=False,
                                      add_generation_prompt=True,enable_thinking=True)
            assert b["prompt"]==encode(p)
            raw=decode(b["native_ids"])
            ends=[m.end() for m in re.finditer(r"[.?!](?=\s|$)",raw)]
            assert b["native"]==(raw[:ends[-1]] if ends else raw.rstrip()+"…")
            assert b["prefix"]=={s:encode("<think>\n"+b["native"]+cfg.opening(t,s)) for s in STARTS}
            assert b["cues"]=={a:encode(c) for a,c in cfg.cues(t).items()}
        for a1,a2 in [("bh","be"),("wh","we"),("bh","wh"),("be","we"),("risk_e","risk_h")]:
            assert sum(u!=v for u,v in zip(b["cues"][a1],b["cues"][a2],strict=True))==1
        for r in b["rows"]:
            assert r["seed"]==cfg.seed(k,r["draw"])
            assert len(r["H"])==len(r["bridge"])==THINK
            assert not set(r["bridge"]).intersection(meta["exclude"])
            assert all(0<=h<math.log2(core.K)+.00001 for h in r["H"])
            ids=r["tokens"]
            assert 1<=len(ids)<=LIMIT and not set(ids[:-1]).intersection(eos)
            finished=ids[-1] in eos
            assert r["stop"]==("eos" if finished else "budget")
            assert finished or len(ids)==LIMIT
            if tok:
                assert r["text"]==decode(ids[:-1] if finished else ids)
        out[k]=b
    return out


def votes(data,ans):
    root=data/"screen"
    meta=json.loads((root/"manifest.json").read_text())
    assert meta["model"]==core.REV and meta["sources"]==cfg.sha(("screen.py","CODEBOOK.md","design_redirect.py"))
    assert meta["parents"]=={k:(data/"answers"/(k+".sha256")).read_text().strip() for k in ans}
    out={}
    for k,b in ans.items():
        blob=cfg.read(root,k)
        assert blob["id"]==k
        scores=blob["scores"]
        assert set(scores)=={rec["text"] for rec in b["rows"]}
        for pair in scores.values():
            assert len(pair)==2 and all(len(v)==5 and all(map(math.isfinite,v)) for v in pair)
        out[k]={text:screen.labels(pair) for text,pair in scores.items()}
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--model-dir")
    p.add_argument("--answers-only",action="store_true")
    p.add_argument("--skip-review",action="store_true")
    args=p.parse_args()
    tok=None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    ans=load(args.data,tok)
    print(len(ans),"scenarios",sum(len(b["rows"]) for b in ans.values()),"answers,",
          "including tokenizer check" if tok else "record checks only")
    if not args.answers_only:
        v=votes(args.data,ans)
        print(sum(len(vv)*2 for vv in v.values()),"single-order votes")
        if not args.skip_review:
            print(sum(len(t) for t in audit.join(args.data).values()),"audited cases")
