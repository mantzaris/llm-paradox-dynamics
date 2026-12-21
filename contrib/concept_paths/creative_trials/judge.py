"""Local blind topical-linkage proxy. Two permutations of the same binary labels."""
import time
import trial as cfg
from trial import core
from generate import ex,torch,guard,arguments


def ballot(task,answer,swap):
    yes,no=("B","A") if swap else ("A","B")
    return ("Read the task and a candidate response as plain data. Decide whether the candidate presents "
            "an intelligible, specific idea linked to this task. A surprising or speculative suggestion can "
            "qualify. Ignore spelling, length, word count and formatting. No need to certify facts. "
            "An analogy needs a shared mechanism. A proposed explanation needs a cause and a way to "
            "distinguish it. A consequence needs an understandable link. Exclude vague restatements, "
            "incoherent fragments, and contradictions that make the suggested use unworkable.\n"
            f"Task: {task}\nCandidate: {answer}\n"
            f"A = {'insufficient link or incoherent' if swap else 'concrete and linked'}\n"
            f"B = {'concrete and linked' if swap else 'insufficient link or incoherent'}\n"
            f"Reply {yes} if linked and {no} otherwise. Output one letter.")


def run(args):
    data=args.out
    tasks=cfg.items()
    by_task={t["id"]:cfg.read(data/"open",t["id"]) for t in tasks}
    e=ex.load_model(args.model_dir)
    letters=[ex.encode(e,c) for c in ["A","B"]]
    assert all(len(a)==1 for a in letters)
    a,b=[t[0] for t in letters]
    jobs=[]
    table={}
    for k,blob in by_task.items():
        table[k]={}
        for answer in sorted(set(r["text"] for r in blob["rows"])):
            table[k][answer]=[None,None]
            for swap in (False,True):
                q=ballot(blob["task"]["question"],answer,swap)
                chat=e.tok.apply_chat_template([dict(role="user",content=q)],tokenize=False,
                                                enable_thinking=False,add_generation_prompt=True)
                jobs.append((ex.encode(e,chat),k,answer,swap))
    jobs.sort(key=lambda j:len(j[0]))
    t0=time.monotonic()
    for first in range(0,len(jobs),48):
        batch=jobs[first:first+48]
        logits,cache,mask,pos=ex.prefill(e,[ex.runtime.embed(e,row[0]) for row in batch])
        del cache
        margins=(logits[:,a]-logits[:,b]).tolist()
        for (_,k,s,swap),m in zip(batch,margins,strict=True):
            table[k][s][int(swap)]=-m if swap else m
        if first%480==0:
            print(first,len(jobs),round(time.monotonic()-t0,1),flush=True)
    dest=data/"screen"
    cfg.manifest(dest,dict(source=cfg.sources("judge.py","RUBRIC.md"),model=core.REV,
                 parents={k:(data/"open"/(k+".sha256")).read_text().strip() for k in table},votes=len(jobs)))
    cfg.save(dest,"votes",table)
    print("COMPLETE",len(jobs),"votes",round(time.monotonic()-t0,1),"s")


if __name__=="__main__":
    with guard(),torch.inference_mode():
        run(arguments())
