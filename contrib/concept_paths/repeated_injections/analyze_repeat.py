"""Question-paired cumulative discovery, revisiting, and paired entropy diagnostics."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np
import design_repeat as cfg
from design_repeat import ARMS, ROUNDS
import read_repeat
import encode_repeat


def mean(x):
    return float(np.mean(x))


def hbits(values):
    if not values:
        return 0.
    p=np.array(list(Counter(values).values()))/len(values)
    return -float(p @ np.log2(p))


def trace(start,answers,field="code",initial=()):
    """A weak mention vetoes discovery. Invalid turns break adjacent switches and cycles."""
    seen={start,*initial}
    seq=[start]
    result=[]
    for r in answers:
        v=r[field]
        ok=bool(r["valid"])
        old=v in seen
        prev=seq[-1]
        change=ok and prev is not None and prev!=v
        revisit=change and old
        back=change and len(seq)>=2 and v==seq[-2]
        alternating=back and len(seq)>=3 and prev==seq[-3]
        result.append(dict(new=int(ok and not old),valid=int(ok),stay=int(ok and prev==v),
                           switch=int(change),revisit=int(revisit),back=int(back),
                           alternating=int(alternating),known=int(ok and old),
                           other_start=int(ok and v in ("a","b") and v!=start)))
        if v!="x":
            seen.add(v)
        seq.append(v if ok else None)
    return {k:[r[k] for r in result] for k in result[0]}


def trajectory(path,coarse,D):
    rows=path["steps"]
    s=path["start"]
    z=trace(s,rows)
    z["broad"]=trace(coarse[s],rows,"broad")["new"]
    z["outside"]=trace(s,rows,initial=("a","b"))["new"]
    z["usable_new"]=trace(s,[{**r,"code":r["code"] if r["valid"] else "x"} for r in rows])["new"]
    for q in (.15,.25,.35):
        z["semantic_"+str(round(q*100))]=[int(z["new"][i-1] and D[i,:i].min()>=q) for i in range(1,len(rows)+1)]
    z["H"]=[mean(r["H"]) for r in rows]
    z["answer_H"]=[mean(r["answer_H"]) for r in rows]
    z["temperature"]=[mean(r["temp"]) for r in rows]
    z["distance"]=[float(D[i,i-1]) for i in range(1,len(rows)+1)]
    z["nearest"]=[float(D[i,:i].min()) for i in range(1,len(rows)+1)]
    z["valid_nearest"]=[d*ok for d,ok in zip(z["nearest"],z["valid"])]
    z["coverage"]=np.cumsum(z["new"]).tolist()
    z["tokens"]=[len(r["tokens"]) for r in rows]
    z["cap"]=[int(r["stop"]=="budget") for r in rows]
    known=set()
    z["verbatim"]=[]
    for r in rows:
        text=re.sub(r"\W+"," ",r["text"].lower()).strip()
        z["verbatim"].append(int(bool(text) and text in known))
        known.add(text)
    summary={k:sum(v) for k,v in z.items()}
    for k in ("H","answer_H","temperature","distance","nearest","valid_nearest","tokens"):
        summary[k]=mean(z[k])
    summary.pop("coverage")
    mid=len(rows)//2
    codes=[r["code"] for r in rows if r["valid"]]
    late=sum(z["new"][mid:])
    summary.update(first=z["new"][0],second_to_fourth=sum(z["new"][1:mid]),late=late,
                   stalled=int(late==0),late_switch=sum(z["switch"][mid:]),
                   late_revisit=sum(z["revisit"][mid:]),late_valid=sum(z["valid"][mid:]),
                   any_aba=int(any(z["back"])),any_abab=int(any(z["alternating"])),
                   unique_shown=len(set(codes)),topic_bits=hbits(codes),
                   max_two=int(len(set(codes))<=2),ever_new=int(any(z["new"])),
                   final_two=sum(z["new"][-2:]))
    return z,summary


def ci(v):
    a=np.asarray(v,float)
    ix=np.random.default_rng(192612).integers(len(a),size=(10000,len(a)))
    low,high=np.quantile(a[ix].mean(1),[.025,.975])
    return [round(float(n),6) for n in (a.mean(),low,high)]


CONTRASTS=(("p","once"),("p","hot"),("p","r"),("p","rb"),("p","match"),
           ("p","cue"),("p","base"),("p","ask"),("both","ask"),("both","p"),
           ("r","hot"),("r","rb"),("hot","base"),("ask","hot"))

def analyze(data):
    D=iter(encode_repeat.load(data))
    paths={a:[] for a in ARMS}
    probes=[]
    error={"match":[],"cue":[]}
    ntext=0
    for b,coarse in read_repeat.joined(data):
        k=b["task"]["id"]
        ntext+=len(read_repeat.packet(b))
        lookup={(p["start"],p["draw"],p["arm"]):p["steps"] for p in b["paths"]}
        for p in b["paths"]:
            a,s,d=p["arm"],p["start"],p["draw"]
            rows=p["steps"]
            z,v=trajectory(p,coarse,next(D))
            paths[a].append(dict(k=k,s=s,d=d,z=z,v=v))
            if a=="p":
                probes.append([r["probe"] for r in rows])
            if a in error:
                control=lookup[s,d,"p"]
                error[a].append([np.subtract(r["H"],q["H"]).tolist() for r,q in zip(rows,control)])
    assert next(D,None) is None
    keys=[t["id"] for t in cfg.tasks()]
    summary={}
    curves={}
    per={}
    for a,arr in paths.items():
        assert len(arr)==len(keys)*4
        by={m:np.array([r["v"][m] for r in arr]).reshape(len(keys),4) for m in arr[0]["v"]}
        per[a]={m:vs.mean(1).tolist() for m,vs in by.items()}
        summary[a]={m:ci(v) for m,v in per[a].items()}
        curves[a]={m:np.mean([r["z"][m] for r in arr],axis=0).round(6).tolist() for m in arr[0]["z"]}
    diff={}
    for a,b in CONTRASTS:
        diff[a+"-"+b]={m:ci(np.subtract(per[a][m],per[b][m])) for m in per[a]}
    probe=np.asarray(probes)
    assert probe.shape==(len(keys)*4,ROUNDS,cfg.THINK,4)
    metrics={}
    for i,name in enumerate(("winner","outside","tv","residual")):
        v=probe[...,i]
        metrics[name]=dict(overall=ci(v.reshape(len(keys),-1).mean(1)),
                           round=v.mean((0,2)).round(6).tolist(),
                           step=v.mean((0,1)).round(6).tolist(),
                           after_first=ci(v[:,:,1:].reshape(len(keys),-1).mean(1)),
                           last_half=ci(v[:,:,20:].reshape(len(keys),-1).mean(1)))
    for a,err in error.items():
        v=np.abs(np.array(err))
        metrics[a]=dict(mean=mean(v),maximum=float(v.max()),within_01=mean(v<.01),
                        within_10=mean(v<.1),p95=float(np.quantile(v,.95)))
    events={}
    for a,items in paths.items():
        events[a]={m:int(sum(r["v"][m] for r in items)) for m in items[0]["v"]
                   if m not in ("H","answer_H","tokens","temperature","nearest","valid_nearest","distance","topic_bits")}
    # Compare the within-policy intermediate entropy of discoveries and repeats.
    # Center within each question and round to remove task and round composition.
    for a,items in paths.items():
        valid=np.array([r["z"]["valid"] for r in items],bool)
        new=np.array([r["z"]["new"] for r in items],bool)
        entropy=np.array([r["z"]["H"] for r in items])
        metrics["assoc_"+a]=dict(new=mean(entropy[new]),old=mean(entropy[valid&~new]))
        contrasts=[]
        for i in range(0,len(valid),4):
            for j in range(ROUNDS):
                eligible=valid[i:i+4,j]
                mask=new[i:i+4,j]
                v=entropy[i:i+4,j]
                if mask.any() and (eligible&~mask).any():
                    contrasts.append(mean(v[mask])-mean(v[eligible&~mask]))
        metrics["assoc_"+a].update(matched=mean(contrasts) if contrasts else None,cells=len(contrasts))
    return dict(questions=keys,distinct_texts=ntext,arms=summary,by_question=per,
                curves=curves,diff=diff,events=events,diagnostics=metrics)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("data",nargs="?",type=Path,default=cfg.HERE/"data")
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    dest=args.data/"summary.json"
    result=analyze(args.data)
    if args.check:
        assert json.loads(dest.read_text())==result
        print("Reproduced all trajectory metrics")
    else:
        cfg.core.save(dest,result)
