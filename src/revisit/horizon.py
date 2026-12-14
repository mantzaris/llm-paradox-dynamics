"""Prespecified extended horizon for every capped held-out resolved twin and its conflict sibling."""
from .common import *
from .score import score

def extend_controls(records):
    lookup={r["id"]:r for r in records}
    pairs=[r["id"].rsplit("-",1)[0] for r in records if r["side"]=="resolved" and r["stop"]=="cap"]
    out=[]
    for model in SPEC["models"]:
        todo=[lookup[k+"-"+s] for k in pairs for s in SPEC["sides"] if lookup[k+"-"+s]["model"]==model]
        if not todo:continue
        engine=Engine(CONFIG,model)
        for r in todo:
            x=generate(engine,"extended-"+r["id"],"cap-replay",r["prompt"],r["seed"],budget=8192,
                       model=model,names=r["names"],family=r["family"],structure=r["structure"],side=r["side"],
                       feature=r["feature"],split="extended",parent=r["id"],replicate=r["replicate"])
            out.append(x)
        del engine
        clear()
    score(out)
    result=[]
    for x in out:
        parent=lookup[x["parent"]];n=min(x["n_output"],parent["n_output"])
        result.append(dict(id=x["id"],parent=parent["id"],prefix_match=parent["tokens"][:n]==x["tokens"][:n],
                    compared_tokens=n,old_stop=parent["stop"],new_stop=x["stop"],new_tokens=x["n_output"],
                    old_label=restore("verdict-v2",parent["id"])["label"],new_label=restore("verdict-v2",x["id"])["label"]))
    write("control-horizon.json",dict(triggered_pairs=len(pairs),budget=8192,attempts=result))
