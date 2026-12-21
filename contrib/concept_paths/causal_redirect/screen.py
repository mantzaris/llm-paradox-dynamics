"""Condition-hidden causal categories from the frozen local model, in two label orders."""
import argparse,time
from pathlib import Path
import design_redirect as cfg
from design_redirect import CLASSES as C,core

GLOSS={
    "V":"More uses, users, jobs, items, requests, operating hours or concentrated arrivals. New demand, not retries.",
    "U":"Higher cost, consumption, effort, complexity or duration per unit, including an added step for each case.",
    "R":"Errors, failed attempts, corrections, duplication, doing the work over or repeating a step after failure.",
    "C":"Lower shared capacity, an outage, fixed overhead or a separate bottleneck such as a staff or equipment shortage.",
    "X":"Other cause, vague, incoherent, or restates the outcome without a causal mechanism."
}
LETTERS="ABCDE"


def order(i,rev):
    seq=C[i%5:]+C[:i%5]
    return seq[::-1] if rev else seq


def ballot(t,text,seq):
    return ("Classify the proposed explanation. Choose the main upstream cause, not a consequence or the measurement. "
            "Use only the proposal, never your own theory.\nSituation: "+t["question"]+"\nProposal: Cause:"
            +text+"\nCategories:\n"+"\n".join(l+" = "+GLOSS[q] for l,q in zip(LETTERS,seq,strict=True))+
            "\nChoose exactly one letter.")


def labels(pair):
    assert len(pair)==2 and all(len(row)==5 for row in pair)
    def top(row):
        return C[max(range(len(C)),key=lambda i:row[i])]
    return [top([x+y for x,y in zip(*pair,strict=True)]),*[top(row) for row in pair]]


def run(args):
    from generate import ex,torch,runtime
    tasks=cfg.tasks()
    root=args.out
    dest=root/"screen"
    meta=dict(model=core.REV,sources=cfg.sha(("screen.py","CODEBOOK.md","design_redirect.py")),
              parents={t["id"]:(root/"answers"/(t["id"]+".sha256")).read_text().strip() for t in tasks})
    cfg.manifest(dest,meta)
    e=ex.load_model(args.model_dir)
    letters=[ex.encode(e,l) for l in LETTERS]
    assert all(len(row)==1 for row in letters)
    ids=[r[0] for r in letters]
    t0=time.monotonic()
    for i,t in enumerate(tasks):
        k=t["id"]
        if (dest/(k+".sha256")).exists():
            assert cfg.read(dest,k)["id"]==k
            continue
        blob=cfg.read(root/"answers",k)
        texts=sorted(set(r["text"] for r in blob["rows"]))
        scores={s:[None,None] for s in texts}
        jobs=[]
        for s in texts:
            for flip in (0,1):
                seq=order(i,flip)
                chat=e.tok.apply_chat_template([dict(role="user",content=ballot(t,s,seq))],tokenize=False,
                                               add_generation_prompt=True,enable_thinking=False)
                jobs.append((ex.encode(e,chat),s,flip,seq))
        jobs.sort(key=lambda j:len(j[0]))
        for start in range(0,len(jobs),64):
            batch=jobs[start:start+64]
            z,cache,mask,pos=ex.prefill(e,[runtime.embed(e,j[0]) for j in batch])
            del cache
            for (_,s,flip,seq),values in zip(batch,z[:,ids].tolist(),strict=True):
                scores[s][flip]=[values[seq.index(c)] for c in C]
        cfg.save(dest,k,dict(id=k,scores=scores))
        print(k,len(jobs),"votes",round(time.monotonic()-t0,1),"s",flush=True)
    print("COMPLETE")


if __name__=="__main__":
    from generate import guard,torch
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--model-dir")
    with guard(),torch.inference_mode():
        run(p.parse_args())
