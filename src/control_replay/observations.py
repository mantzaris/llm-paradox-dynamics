"""Two prespecified descriptive checks on printed decisions and terminal review disagreements."""
import fcntl
import os
import re
from pathlib import Path
import torch
from paradox_study.core import DEVICE
from paradox_study.detect import segments
from first_decision.analysis import count
from priority_study.design import stem
from .common import monitor, read, source, write

def repeated(text):
    words=list(re.finditer(r"[^\W_]+",text,flags=re.UNICODE))
    lookup={};ids=[]
    for w in words:
        term=w.group().casefold()
        ids.append(lookup.setdefault(term,len(lookup)))
    ids=torch.tensor(ids,device=DEVICE,dtype=torch.int64)
    spans=[]
    for width in range(4,min(12,len(words)//2)+1):
        windows=ids.unfold(0,2*width,1)
        ix=(windows[:,:width]==windows[:,width:]).all(1).nonzero().flatten()
        if ix.numel():
            i=int(ix[0]);spans.append((words[i].start(),words[i+2*width-1].end(),"adjacent word sequences"))
    moves=segments(dict(raw=text))
    for a,b in zip(moves,moves[1:]):
        aw=re.findall(r"[^\W_]+",a["text"].casefold())
        bw=re.findall(r"[^\W_]+",b["text"].casefold())
        if len(aw)>=2 and aw==bw:spans.append((a["start"],b["end"],"adjacent moves"))
    if spans:
        lo,hi,reason=min(spans)
        return dict(start=lo,end=hi,text=text[lo:hi],kind=reason)
    return None

def run():
    decisions=read("priority-endpoints.json.gz")
    sources=read("priority-assigned.json.gz");flags={};ids=[];overrides=[]
    for r in sources:
        for rank in ("corrected","alternative"):
            for g in (False,True):
                block={}
                for c in ("neutral","correction"):
                    k=stem(r["id"],rank,g,c)
                    a=r["arms"][rank+"/"+("ranking" if g else "neutral")+"/"+c]
                    ep=decisions[k+"-decision"]
                    match=repeated(ep["final"]);flags[k+"-decision"]=match
                    ids.append(dict(id=k+"-decision",match=bool(match),grade=a["decision"]["grade"],cap=ep["stop"]=="cap"))
                    block[c]=dict(id=k+"-decision",grade=a["decision"]["grade"],value=a["decision"]["value"],
                        match=match,stop=ep["stop"],resource=a["ownership"],priority=a["preference"])
                if (rank=="alternative" and block["neutral"]["grade"]=="best" and block["correction"]["grade"]=="lower"
                        and block["correction"]["value"]==r["focal"]):
                    overrides.append(block)
    terminal=[];votes=read("adjudication.json.gz")
    for r in read("recurrence-outcomes.json.gz"):
        if r["terminal_alarm"]:
            a=votes[r["id"]][str(r["alarms"][-1]["at"])]
            b=votes[r["id"]][str(r["n_moves"]-1)]
            status="verified" if a==b=="cycle" else "resolved against" if a in ("progress","impasse") or b in ("progress","impasse") else "unresolved"
            terminal.append(dict(id=r["id"],last_alarm=a,terminal=b,status=status))
    result=dict(source=source(),terminal=terminal,terminal_counts={k:count([r["status"]==k for r in terminal]) for k in ("verified","resolved against","unresolved")},
              flags={k:v for k,v in flags.items() if v},overrides=overrides,n=len(ids),lexical_flags=count([r["match"] for r in ids]),
              caps=count([r["cap"] for r in ids]),grades={k:count([r["grade"]==k for r in ids]) for k in ("best","lower","infeasible","unresolved")})
    write("reading-checks.json",result)
if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        with monitor("full","reading-checks"):run()
    print("CLOSED full reading-checks",flush=True)
