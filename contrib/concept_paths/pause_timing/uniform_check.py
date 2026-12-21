"""Exploratory grading sensitivity. Apply one text model to every answer, including old answers.

No normalized wording present on any evaluated path for that question can enter
the labelled training set. The resulting check still depends on prior grades.
"""
import argparse
from pathlib import Path
import json
import numpy as np
import design_timing as cfg
from read_timing import joined, legacy, norm, hints, rd
from analyze_timing import KEYS, intervals, weights
from analyze_direction import trace


def predict(data,rebuild):
    target=data/"uniform_codes.json"
    saved={} if rebuild else json.loads(target.read_text())
    assisted=json.loads((cfg.HERE/"suggestions.json").read_text())
    parts={part:[] for part in cfg.GROUPS}
    for part in parts:
        for b,_,_ in joined(data,part):
            t=b["task"]
            k=t["id"]
            answers=sorted({norm(r["text"]) for p in b["paths"] for r in p["steps"]}-{""})
            sha=rd.digest(answers)
            if rebuild:
                prior=legacy(t)[3]
                train={x:prior[x] for x in prior.keys()-set(answers) if x}
                assert not train.keys() & set(answers)
                pred=[c[0] for c in hints(t,answers,training=train)]
                saved[k]=dict(sha256=sha,train=len(train),test=len(answers),codes=" ".join(pred))
            assert saved[k]["sha256"]==sha
            uniform=dict(zip(answers,saved[k]["codes"].split(),strict=True))
            uniform[""]="x"
            proposed=assisted[k]["codes"].split()
            paths={}
            for p in b["paths"]:
                s,d,a=p["start"],p["draw"],p["arm"]
                def hits(mode):
                    def code(r):
                        if mode=="uniform":
                            return uniform[norm(r["text"])]
                        if mode=="suggested" and r["number"]:
                            return proposed[r["number"]-1]
                        return r["raw"]
                    rows=[dict(code=c[0],valid=c!="x" and "?" not in c)
                          for c in map(code,p["steps"])]
                    return np.array(trace(s,rows)["new"])
                paths[s,d,a]=np.stack([hits(m) for m in ("main","suggested","uniform")])
            values={}
            for a in KEYS:
                cut=cfg.cutoff(a)
                v=np.array([[paths[s,d,arm][:,cut:cut+6] for arm in (a,a[0]+"_all")]
                            for s in cfg.STARTS for d in cfg.draws(part)])
                assert v.shape==(4,2,3,6)
                values[a]=v.sum(0)
            parts[part].append(values)
    if rebuild:
        if target.exists():
            assert saved==json.loads(target.read_text())
        else:
            cfg.base.core.save(target,saved)
    return parts,saved


def score(parts):
    w=weights(len(parts))
    result={}
    for j,m in enumerate(("main","suggested","uniform")):
        counts={}
        effects={}
        for a in KEYS:
            v=np.stack([r[a][:,j,:] for r in parts])
            counts[a]={key:q.tolist() for key,q in zip(("paused","continued"),v.sum(0),strict=True)}
            x=(v[:,0]-v[:,1])/4
            effects[a]=dict(first=x[:,0],next=x[:,1:4].sum(1),four=x[:,:4].sum(1),
                            tail=x[:,4:].sum(1),six=x.sum(1))
        av={}
        for label,ns in (("all",cfg.BREAKS),("without8",(2,4,6,10))):
            means={f:{metric:np.mean([effects[f+"_"+str(n)][metric] for n in ns],axis=0)
                      for metric in effects["p_2"]} for f in cfg.FAMILIES}
            for f in ("r","t"):
                means["p-"+f]={k:means["p"][k]-means[f][k] for k in means["p"]}
            av[label]={f:intervals(w,v) for f,v in means.items()}
        result[m]=dict(counts=counts,average=av)
    return result


def analyze(data,rebuild=False):
    parts,saved=predict(data,rebuild)
    parts["pooled"]=parts["fresh"]+parts["prior"]
    result={part:score(rows) for part,rows in parts.items()}
    summary=json.loads((data/"summary.json").read_text())
    for g in parts:
        for a in KEYS:
            for label in ("paused","continued"):
                assert result[g]["main"]["counts"][a][label]==[
                    summary[g]["items"][a][label]["lag"+str(i)] for i in range(1,7)]
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.DATA)
    p.add_argument("--check",action="store_true")
    p.add_argument("--rebuild",action="store_true",help="Fit from disjoint wording with SciPy and scikit-learn")
    args=p.parse_args()
    result=analyze(args.data,args.rebuild)
    file=args.data/"uniform.json"
    if args.check:
        assert result==json.loads(file.read_text())
        print("Grading sensitivity reproduced")
    else:
        cfg.base.core.save(file,result)
        for k,v in result["pooled"]["uniform"]["average"]["without8"].items():
            print(k,v["four"],v["six"])
