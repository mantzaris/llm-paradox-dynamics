"""Exploratory content overlap for matched 12-round paths using frozen labels."""
from collections import Counter
import argparse
import json
from pathlib import Path
import design_controls as cfg
from read_controls import joined
from analyze_pauses import score


def compare(data,part):
    counts={f+"_"+e:Counter() for f in cfg.FAMILIES for e in cfg.ENDS if e!="all"}
    for block,groups,_ in joined(data,part):
        paths={(p["start"],p["draw"],p["arm"]):p for p in block["paths"]}
        def seen(rows,strict=False):
            return {r["code"] for r in rows if r["valid"] or (not strict and r["code"]!="x")}
        for (s,d,a),p in paths.items():
            if a not in counts:
                continue
            off=p["steps"]
            ref=paths[s,d,a[0]+"_all"]
            on=ref["steps"]
            plain=paths[s,d,"plain"]["steps"]
            u=counts[a]
            z,v=score(p,groups)
            y,w=score(ref,groups)
            u["paths"]+=1
            u["win" if v["late"]>w["late"] else "tie" if v["late"]==w["late"] else "loss"]+=1
            u["same_text_9"]+=int(off[8]["text"]==on[8]["text"])
            if a.endswith("skip") and off[8]["text"]==on[8]["text"]:
                assert off[9:]==on[9:]
            for label,answers,signals,other in [("break",off,z,on),("continue",on,y,off)]:
                for i in range(8,12):
                    if not signals["new"][i]:
                        continue
                    k=answers[i]["code"]
                    u[label+"_late"]+=1
                    u[label+"_no_sensible_match"]+=int(k not in seen(other,True))
                    u[label+"_no_mention"]+=int(k not in seen(other))
                    u[label+"_no_mention_or_start"]+=int(k not in seen(other)|{"a","b"})
                    u[label+"_also_not_in_plain"]+=int(k not in seen(other)|seen(plain)|{"a","b"})
                    u[label+"_post_no_mention"]+=int(i>8 and k not in seen(other))
    return counts


def analyze(data):
    out={part:compare(data,part) for part in cfg.GROUPS}
    out["pooled"]={a:dict(v) for a,v in out["fresh"].items()}
    for a,v in out["prior"].items():
        for m,x in v.items():
            out["pooled"][a][m]=out["pooled"][a].get(m,0)+x
        for m in ("win","tie","loss"):
            out["pooled"][a].setdefault(m,0)
    for a,v in out["pooled"].items():
        assert v["win"]+v["tie"]+v["loss"]==v["paths"]==96
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,default=cfg.DATA)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    path=args.data/"overlap.json"
    result=analyze(args.data)
    if args.check:
        assert json.loads(path.read_text())==result
        print("All overlap counts reproduced.")
    else:
        cfg.base.core.save(path,result)
