"""Repeat just the final answer with a changed temperature. Retain only new records."""
from pathlib import Path
import argparse,time,json
import trial as cfg
from trial import core, HERE, DRAWS, BRIDGE, ANSWER, ARMS
import validate
CROSS=("base","hot","easy","p1","p4","p8","ask","init","soft","replay")
LEVELS={a:(.6 if a=="hot" else 1.1) for a in CROSS}


def ordering():
    return [(a,d) for d in range(DRAWS) for a in CROSS]


def parents(data):
    return {t["id"]:(data/"open"/(t["id"]+".sha256")).read_text().strip() for t in cfg.items()}


def sample(e,b):
    import generate as g
    from generate import torch,ex,runtime
    k=b["task"]["id"]
    closing=ex.encode(e,"\n</think>\n\n")
    rows={(r["arm"],r["draw"]):r for r in b["rows"]}
    blocks=[]
    for a,d in ordering():
        parent=rows["hot" if a=="replay" else a,d]
        blocks.append(runtime.embed(e,b["prompt_ids"]+b["pre"]+parent["bridge"]+closing))
    logits,cache,mask,pos=ex.prefill(e,blocks)
    temps=torch.tensor([LEVELS[a] for a,d in ordering()],device="cuda")[:,None]
    gs=[g.rng(k,d) for d in range(DRAWS)]
    for _ in range(BRIDGE):
        g.races(logits,gs)
    seq=[]
    for j in range(ANSWER):
        val,idx=logits.topk(core.K)
        probs=(val/temps).softmax(-1)
        word=ex.pick(idx.view(DRAWS,len(CROSS),-1),probs.view(DRAWS,len(CROSS),-1),g.races(logits,gs))
        seq.append(word)
        if j+1<ANSWER:
            logits,cache,mask,pos=ex.advance(e,word,cache,mask,pos)
    new=[]
    for (a,d),ids in zip(ordering(),torch.stack(seq,1).tolist(),strict=True):
        end=next((j for j,t in enumerate(ids) if t in e.eos),ANSWER)
        new.append(dict(arm=a,draw=d,tokens=ids[:end+1],stop="budget" if end==ANSWER else "eos",
                        text=ex.decode(e,ids[:end])))
    return new


def run(args):
    from generate import ex
    import judge
    data=args.out
    rows=validate.records(data,"open")
    votes=validate.ratings(data,rows)
    e=ex.load_model(args.model_dir)
    dest=data/"crossover"
    cfg.manifest(dest,dict(sources=cfg.sources("CROSSOVER.md","crossover.py","generate.py","judge.py"),
                 parents=parents(data),temperatures=LEVELS,eos=sorted(e.eos),model=core.REV))
    t0=time.monotonic()
    for k,b in rows.items():
        if (dest/(k+".sha256")).exists():
            assert cfg.read(dest,k)["id"]==k
            continue
        new=sample(e,b)
        cfg.save(dest,k,dict(id=k,rows=new))
        print(k,round(time.monotonic()-t0,1),flush=True)
    # Score only previously unseen responses. Reuse identical original votes.
    from generate import runtime
    letters=[ex.encode(e,c) for c in ("A","B")]
    assert all(len(x)==1 for x in letters)
    jobs=[]
    extra={}
    for k,b in rows.items():
        extra[k]={}
        for s in sorted({r["text"] for r in cfg.read(dest,k)["rows"]}-set(votes[k])):
            extra[k][s]=[None,None]
            for swap in (False,True):
                q=judge.ballot(b["task"]["question"],s,swap)
                chat=e.tok.apply_chat_template([dict(role="user",content=q)],tokenize=False,
                                                enable_thinking=False,add_generation_prompt=True)
                jobs.append((ex.encode(e,chat),k,s,swap))
    jobs.sort(key=lambda job:len(job[0]))
    for start in range(0,len(jobs),48):
        batch=jobs[start:start+48]
        logits,cache,mask,pos=ex.prefill(e,[runtime.embed(e,row[0]) for row in batch])
        del cache
        margins=(logits[:,letters[0][0]]-logits[:,letters[1][0]]).tolist()
        for (_,k,s,swap),margin in zip(batch,margins,strict=True):
            extra[k][s][int(swap)]=-margin if swap else margin
        if start%480==0:
            print(start,"of",len(jobs),"votes",round(time.monotonic()-t0,1),flush=True)
    cfg.save(dest,"votes",extra)
    print("COMPLETE",len(rows)*len(ordering()),len(jobs),"votes")


def read(data,tok=None):
    original=validate.records(data,"open")
    votes=validate.ratings(data,original)
    dest=data/"crossover"
    meta=json.loads((dest/"manifest.json").read_text())
    assert cfg.sources(*meta["sources"])==meta["sources"] and meta["model"]==core.REV
    assert meta["parents"]==parents(data) and meta["temperatures"]==LEVELS
    extra=cfg.read(dest,"votes")
    eos=set(meta["eos"])
    new={}
    replays=0
    for k,b in original.items():
        blob=cfg.read(dest,k)
        assert blob["id"]==k and [(r["arm"],r["draw"]) for r in blob["rows"]]==ordering()
        assert set(extra[k])=={r["text"] for r in blob["rows"]}-set(votes[k])
        assert all(len(v)==2 and all(isinstance(x,(int,float)) for x in v) for v in extra[k].values())
        votes[k].update(extra[k])
        new[k]=blob["rows"]
        hot=[r["tokens"] for r in b["rows"] if r["arm"]=="hot"]
        for r in new[k]:
            ids=r["tokens"]
            stop=ids[-1] in eos
            assert 1<=len(ids)<=ANSWER and not set(ids[:-1]).intersection(eos)
            assert r["stop"]==("eos" if stop else "budget") and (stop or len(ids)==ANSWER)
            if tok:
                assert r["text"]==tok.decode(ids[:-1] if stop else ids,skip_special_tokens=False,
                                               clean_up_tokenization_spaces=False)
            if r["arm"]=="replay":
                replays+=int(ids==hot[r["draw"]])
    return original,new,votes,replays


if __name__=="__main__":
    from generate import arguments,guard,torch
    with guard(),torch.inference_mode():
        run(arguments())
