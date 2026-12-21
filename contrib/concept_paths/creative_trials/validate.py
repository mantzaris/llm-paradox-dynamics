"""Replay the data flow, deterministic generation plan and simulator. Optional tokenizer integrity check."""
import argparse,json,math
from pathlib import Path
import trial as cfg
import machines as sim
import blind
from trial import core,ARMS,DRAWS,BRIDGE,ANSWER,HERE


def manifest(dest):
    meta=json.loads((dest/"manifest.json").read_text())
    assert meta["model"]==core.REV and meta["arms"]==list(ARMS) and meta["draws"]==DRAWS
    assert meta["weights"]==core.WEIGHTS and meta["alpha"]==core.ALPHA
    assert cfg.sources(*meta["sources"])==meta["sources"]
    return meta


def records(data,mode,tok=None):
    machines=mode=="machines"
    tasks=sim.tasks() if machines else cfg.items()
    dest=data/mode
    meta=manifest(dest)
    eos=set(meta["eos"])
    assert {p.name for p in dest.glob("*.json.gz")}=={t["id"]+".json.gz" for t in tasks}
    result={}
    def encode(s):
        return tok.encode(s,add_special_tokens=False)
    def decode(ids):
        return tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    for t in tasks:
        k=t["id"]
        blob=cfg.read(dest,k)
        assert blob["task"]==t and len(blob["native"])==32
        assert blob["prefix"].startswith("<think>\n") and blob["prefix"].endswith(t["anchor"]+".")
        assert "</think>" not in blob["prefix"]
        if tok:
            chat=tok.apply_chat_template([{"role":"user","content":t["prompt"]}],tokenize=False,
                                         add_generation_prompt=True,enable_thinking=True)
            assert encode(chat)==blob["prompt_ids"] and encode(blob["prefix"])==blob["pre"]
            assert blob["inserts"]=={a:encode(s) for a,s in cfg.cues(t["anchor"]).items()}
        for a,b in [("easy","p1"),("safe","risk")]:
            assert sum(u!=v for u,v in zip(blob["inserts"][a],blob["inserts"][b],strict=True))==1
        assert [(r["draw"],r["arm"]) for r in blob["rows"]]==[(d,a) for d in range(DRAWS) for a in ARMS]
        if machines:
            allowed={ed:sim.routes(t,ed) for ed in sim.EDITIONS}
            assert list(map(len,allowed.values()))==[16,12]
        for r in blob["rows"]:
            assert r["seed"]==cfg.seed(k,r["draw"],"ref" if r["arm"]=="ref" else "paired")
            assert len(r["bridge"])==len(r["H"])==BRIDGE
            assert not set(r["bridge"]).intersection(meta["exclude"])
            assert all(0<=h<=math.log2(core.K)+.00001 for h in r["H"])
            if machines:
                for ed in sim.EDITIONS:
                    route=r[ed]
                    path=route["path"]
                    assert tuple(path) in allowed[ed] and sim.execute(t,path,ed)
                    assert route["letters"]==" ".join(t["letters"][i] for i in path)
                    assert len(route["probs"])==3
                    for j,probs in enumerate(route["probs"]):
                        enabled=sim.choices(t,path[:j],ed)
                        assert path[j] in enabled and len(probs)==len(enabled)
                        assert all(0<=p<=1 for p in probs) and abs(sum(probs)-1)<1e-5
            else:
                ids=r["tokens"]
                assert 1<=len(ids)<=ANSWER and not set(ids[:-1]).intersection(eos)
                stop=ids[-1] in eos
                assert r["stop"]==("eos" if stop else "budget")
                assert stop or len(ids)==ANSWER
                if tok:
                    assert decode(ids[:-1] if stop else ids)==r["text"]
        result[k]=blob
    return result


def ratings(data,rows):
    meta=json.loads((data/"screen"/"manifest.json").read_text())
    assert meta["source"]==cfg.sources("judge.py","RUBRIC.md") and meta["model"]==core.REV
    assert meta["parents"]=={k:(data/"open"/(k+".sha256")).read_text().strip() for k in rows}
    votes=cfg.read(data/"screen","votes")
    assert set(votes)==set(rows) and meta["votes"]==sum(len(x)*2 for x in votes.values())
    for k,blob in rows.items():
        assert set(votes[k])=={r["text"] for r in blob["rows"]}
        assert all(len(x)==2 and all(map(math.isfinite,x)) for x in votes[k].values())
    return votes


def main(data,model_dir,mode,skip_review=False):
    tok=None
    if model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(model_dir,local_files_only=True)
    if mode!="machines":
        rows=records(data,"open",tok)
        print("Open",sum(len(b["rows"]) for b in rows.values()),"answers")
        if mode=="both":
            print("Screened",sum(len(v) for v in ratings(data,rows).values()),"unique strings within task")
            if not skip_review:
                n=sum(len(blind.join(data,f)) for f in ("Uses","Hypotheses"))
                print("Audited",n*len(blind.REVIEW)*DRAWS,"responses")
            if (data/"crossover"/"votes.sha256").exists():
                import crossover
                _,cross,_,matches=crossover.read(data,tok)
                print("Crossover",sum(len(rs) for rs in cross.values()),"including",matches,"matching replays")
            if (data/"matched"/"votes.sha256").exists():
                import full_batch
                _,matched,_,stable=full_batch.read(data,tok)
                print("Batch matched",sum(len(rs) for rs in matched.values()),"replay matches",stable)
    if mode!="open":
        mach=records(data,"machines",tok)
        print("Simulated",sum(len(b["rows"]) for b in mach.values())*2,"routes")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--model-dir")
    p.add_argument("--mode",choices=("both","open","machines"),default="both")
    p.add_argument("--skip-review",action="store_true")
    args=p.parse_args()
    main(args.data,args.model_dir,args.mode,args.skip_review)
