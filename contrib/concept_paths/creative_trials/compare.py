"""Double the answer conditions on the prespecified crossover subset."""
import argparse, json
from pathlib import Path
import numpy as np
import crossover as x
import trial as cfg
from trial import ARMS, DRAWS, HERE, core
import semantic
from analyze_trials import open_measures,macro,paired,N_BOOT

KEYS=x.CROSS[:-1]
METRICS=["groups","new","groups_all","new_all","groups_strict","new_strict","linked","new65","new85","gap"]


def get_matrix(data,new,location,folder):
    meta=json.loads((data/"embedding.json").read_text())["inputs"]["encoder"]
    dest=data/folder
    source={k:(dest/(k+".sha256")).read_text().strip() for k in new}
    f=dest/"embedding.npy"
    info=dest/"embedding.json"
    if location:
        texts=np.array([[semantic.clean(r["text"]) for r in rows] for rows in new.values()])
        mat,stats=semantic.encode(texts,location,meta)
        np.save(f,mat,allow_pickle=False)
        core.save(info,dict(encoder=meta,parents=source,sha256=core.sha(f.read_bytes()),**stats))
    desc=json.loads(info.read_text())
    assert desc["encoder"]==meta and desc["parents"]==source and desc["truncated"]==0
    assert desc["sha256"]==core.sha(f.read_bytes())
    mat=np.load(f,allow_pickle=False)
    assert mat.shape==(len(new),len(x.ordering()),384)
    assert np.max(np.abs(np.linalg.norm(mat,axis=-1)-1))<1e-5
    return mat.astype(float)


def comparison(data,location=None,folder="crossover"):
    import full_batch
    original,new,votes,replays=(full_batch if folder=="matched" else x).read(data)
    base=semantic.load(data)
    extra=get_matrix(data,new,location,folder)
    combined={ed:{} for ed in ("cool","warm","change")}
    for i,(k,b) in enumerate(original.items()):
        old=open_measures(b,votes[k],base[i])
        vec=base[i].copy()
        rows=b["rows"].copy()
        for m,r in enumerate(new[k]):
            if r["arm"]=="replay":
                continue
            j=r["draw"]*len(ARMS)+ARMS.index(r["arm"])
            assert rows[j]["arm"]==r["arm"] and rows[j]["draw"]==r["draw"]
            rows[j]=dict(rows[j],**r)
            vec[j]=extra[i,m]
        alt=open_measures(dict(rows=rows),votes[k],vec)
        combined["cool"][k]={a:(alt if a=="hot" else old)[a] for a in KEYS}
        combined["warm"][k]={a:(old if a=="hot" else alt)[a] for a in KEYS}
    paired_summary={}
    sample=np.random.default_rng(191226).integers(0,len(original),size=(N_BOOT,len(original)))
    for condition in ["cool","warm"]:
        # Only request contrasts whose two arms are present in the crossover.
        paired_summary[condition]=paired(combined[condition],METRICS,arms=KEYS)
    for k in original:
        delta={}
        for a in KEYS:
            delta[a]={m:combined["warm"][k][a][m]-combined["cool"][k][a][m] for m in METRICS}
        combined["change"][k]=delta
    paired_summary["change"]={}
    for a in KEYS:
        paired_summary["change"][a]={}
        for m in METRICS:
            vals=np.array([combined["change"][k][a][m] for k in original],dtype=float)
            lo,hi=np.quantile(vals[sample].mean(1),[.025,.975])
            paired_summary["change"][a][m]=[float(vals.mean()),float(lo),float(hi)]
    return dict(replay_match=replays,per_task=combined,paired=paired_summary,
                **{ed:macro(per,KEYS) for ed,per in combined.items()})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",nargs="?",type=Path,default=HERE/"data")
    p.add_argument("--encoder",type=Path)
    p.add_argument("--check",action="store_true")
    p.add_argument("--matched",action="store_true")
    args=p.parse_args()
    folder="matched" if args.matched else "crossover"
    result=comparison(args.data,args.encoder,folder)
    f=args.data/folder/"summary.json"
    if args.check:
        from analyze_trials import compare
        assert compare(result,json.loads(f.read_text()))
    else:
        core.save(f,result)
    print("Replay",result["replay_match"])
    for ed in ["cool","warm","change"]:
        print(ed)
        for a,t in result[ed].items():
            print(a,"groups",round(t["groups"],2),"new",round(t["new"],2))
