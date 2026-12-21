"""Keep the original batch geometry, testing all unchanged rows for replay."""
import json,time
import trial as cfg
import crossover as x
from trial import ARMS,DRAWS,BRIDGE,core

STABLE=("hot","ref","r4","r8","positive","equal")


def run(args):
    import generate as g
    import judge
    data=args.out
    original,_,votes,_=x.read(data)
    e=g.ex.load_model(args.model_dir)
    dest=data/"matched"
    cfg.manifest(dest,dict(sources=cfg.sources("full_batch.py","MATCHED.md","crossover.py","generate.py","judge.py"),
                 parents=x.parents(data),temperatures=x.LEVELS,eos=sorted(e.eos),model=core.REV,
                 stable=list(STABLE)))
    t0=time.monotonic()
    for k,b in original.items():
        if (dest/(k+".sha256")).exists():
            assert cfg.read(dest,k)["id"]==k
            continue
        gs,refs=([g.rng(k,d,s) for d in range(DRAWS)] for s in ("paired","ref"))
        dummy=g.torch.empty((1,e.model.config.vocab_size),device="cuda",dtype=g.torch.float32)
        for _ in range(BRIDGE):
            g.races(dummy,gs)
            g.races(dummy,refs)
        old={(r["arm"],r["draw"]):r for r in b["rows"]}
        # The pulse slot has the same context length as the original hot row.
        # Duplicate its reasoning but lower that one answer temperature.
        batch=[]
        for r in b["rows"]:
            a,d=r["arm"],r["draw"]
            if a=="pulse":
                batch.append(dict(arm="base",bridge=old["hot",d]["bridge"]))
            else:
                batch.append(dict(arm=a if a in STABLE else "hot",bridge=r["bridge"]))
        g.answer(e,b,batch,gs,refs)
        lookup={}
        audit={}
        for r,n in zip(b["rows"],batch,strict=True):
            a,d=r["arm"],r["draw"]
            if a in STABLE:
                audit.setdefault(a,[]).append(n["tokens"])
            target={"pulse":"hot","hot":"replay"}.get(a,a)
            if target in x.CROSS:
                lookup[target,d]=dict(arm=target,draw=d,tokens=n["tokens"],text=n["text"],stop=n["stop"])
        rows=[lookup[idx] for idx in x.ordering()]
        cfg.save(dest,k,dict(id=k,rows=rows,audit=audit))
        print(k,round(time.monotonic()-t0,1),"s, stable",sum(
              ids==old[a,d]["tokens"] for a,seq in audit.items() for d,ids in enumerate(seq)),flush=True)
    labels={}
    jobs=[]
    for k,b in original.items():
        labels[k]={}
        for s in sorted(set(r["text"] for r in cfg.read(dest,k)["rows"])):
            if s in votes[k]:
                labels[k][s]=votes[k][s]
            else:
                labels[k][s]=[None,None]
                for flip in (False,True):
                    q=judge.ballot(b["task"]["question"],s,flip)
                    chat=e.tok.apply_chat_template([dict(role="user",content=q)],tokenize=False,
                                                   enable_thinking=False,add_generation_prompt=True)
                    jobs.append((g.ex.encode(e,chat),k,s,flip))
    jobs.sort(key=lambda job:len(job[0]))
    a_id,b_id=[g.ex.encode(e,c)[0] for c in ("A","B")]
    for start in range(0,len(jobs),48):
        group=jobs[start:start+48]
        logits,cache,mask,pos=g.ex.prefill(e,[g.runtime.embed(e,j[0]) for j in group])
        del cache
        for (_,k,s,flip),value in zip(group,(logits[:,a_id]-logits[:,b_id]).tolist(),strict=True):
            labels[k][s][int(flip)]=-value if flip else value
    cfg.save(dest,"votes",labels)
    print("COMPLETE",len(original)*len(x.ordering()),len(jobs),"additional votes")


def read(data,tok=None):
    original,_,votes,_=x.read(data,tok)
    dest=data/"matched"
    meta=json.loads((dest/"manifest.json").read_text())
    assert cfg.sources(*meta["sources"])==meta["sources"] and meta["model"]==core.REV
    assert meta["parents"]==x.parents(data) and meta["temperatures"]==x.LEVELS
    labels=cfg.read(dest,"votes")
    eos=set(meta["eos"])
    new={}
    stable={a:0 for a in STABLE}
    for k,b in original.items():
        blob=cfg.read(dest,k)
        assert blob["id"]==k and [(r["arm"],r["draw"]) for r in blob["rows"]]==x.ordering()
        assert set(labels[k])=={r["text"] for r in blob["rows"]}
        for s,v in labels[k].items():
            assert len(v)==2 and all(isinstance(u,(float,int)) for u in v)
            if s in votes[k]:
                assert votes[k][s]==v
        votes[k].update(labels[k])
        assert set(blob["audit"])==set(STABLE)
        for a,seq in blob["audit"].items():
            old=[r["tokens"] for r in b["rows"] if r["arm"]==a]
            stable[a]+=sum(u==v for u,v in zip(seq,old,strict=True))
        new[k]=blob["rows"]
        for r in new[k]:
            ids=r["tokens"]
            stop=ids[-1] in eos
            assert 1<=len(ids)<=cfg.ANSWER and not set(ids[:-1]).intersection(eos)
            assert r["stop"]==("eos" if stop else "budget") and (stop or len(ids)==cfg.ANSWER)
            if r["arm"]=="replay":
                assert ids==blob["audit"]["hot"][r["draw"]]
            if tok:
                assert r["text"]==tok.decode(ids[:-1] if stop else ids,skip_special_tokens=False,
                                               clean_up_tokenization_spaces=False)
    return original,new,votes,stable


if __name__=="__main__":
    from generate import guard,torch,arguments
    with guard(),torch.inference_mode():
        run(arguments())
