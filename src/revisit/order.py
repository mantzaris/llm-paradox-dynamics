"""Menu-order sensitivity on identical candidate windows and the same chronological transcript."""
from .common import restore
from .stance import nomination, verdict

def fixed_windows(r,v,first):
    k=r["id"];units=v["units"]
    candidates=[{a:c[a] for a in ("anchors","direction","supported")} for c in v["candidates"]]
    models=("qwen","gemma")
    ext={m:(restore("interval",k+"-"+m) or {}).get("ballots",[]) for m in models}
    atoms={m:(restore("atomic",k+"-"+m) or {}).get("ballots",{}) for m in models}
    out=[]
    for pos in (0,1):
        duplicate=lambda xs:[xs[pos],xs[pos]]
        initial={m:[duplicate(xs) for xs in first[m]] for m in models}
        _,lex,choices=nomination(r,units,initial)
        aligned=[dict(c,supported=all(choices[i]==s for i,s in zip(c["anchors"],c["direction"]))) for c in candidates]
        interval={m:[duplicate(xs) for xs in ext[m]] for m in models}
        atomic={m:{int(i):duplicate(xs) for i,xs in atoms[m].items()} for m in models}
        out.append(verdict(r,units,initial,aligned,lex,interval,atomic)["label"])
    return out
