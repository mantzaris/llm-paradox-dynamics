"""Rebuild the prior exact-answer dictionary from an adjacent adaptive study."""
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
prev=HERE.parent/"adaptive_injections"
sys.path.insert(0,str(prev))
import read_adaptive as rd
import analyze_late as al


def freeze():
    out={}
    main=json.loads((prev/"readings.json").read_text())
    extra=json.loads((prev/"late_readings.json").read_text())
    for t in rd.cfg.tasks():
        if t["kind"]!="cause":
            continue
        k=t["id"]
        b=rd.cfg.read(prev/"data"/"paths",k)
        table,_=rd.labels(b,main[k])
        names={**main[k]["names"],**extra[k]["names"]}
        spec=dict(extra[k],names=names,merge="")
        table.update(rd.classify(t,al.packet(prev/"data",b),spec)[0])
        out[k]=dict(question=t["question"],a=t["a"],b=t["b"],names=names,
                    merge=main[k]["merge"],codes={v:r["raw"] for v,r in sorted(table.items())})
    return out


if __name__=="__main__":
    frozen=freeze()
    f=HERE/"previous.json"
    if f.exists():
        assert frozen==json.loads(f.read_text())
    else:
        rd.cfg.core.save(f,frozen)
    print("Prior judgments",sum(len(t["codes"]) for t in frozen.values()))
