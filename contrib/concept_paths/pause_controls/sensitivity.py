"""Post hoc sensitivity checks for grading consistency and repertoire size."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from difflib import SequenceMatcher
import argparse
import json
import design_controls as cfg
from read_controls import norm,joined
from analyze_pauses import score


def conflicts(block,threshold):
    """Flag both members of any similarly worded pair with a different raw grade."""
    lookup={}
    for p in block["paths"]:
        for row in p["steps"]:
            key=norm(row["text"])
            assert lookup.setdefault(key,row["raw"])==row["raw"]
    tokens={k:k.split() for k in lookup}
    bag={k:Counter(x) for k,x in tokens.items()}
    bad=set()
    edges=0
    for a,b in combinations(sorted(lookup),2):
        if lookup[a]==lookup[b]:
            continue
        required=threshold*(len(tokens[a])+len(tokens[b]))/2
        if min(len(tokens[a]),len(tokens[b]))<required or (bag[a]&bag[b]).total()<required:
            continue
        sm=SequenceMatcher(None,tokens[a],tokens[b],autojunk=False)
        if sm.ratio()>=threshold:
            bad.update([a,b])
            edges+=1
    return bad,edges


def sensitivity(data,part):
    out={a:Counter() for a in cfg.ARMS}
    flagged=edges=0
    matched={f:Counter() for f in ("r","t")}
    for b,groups,_ in joined(data,part):
        bad,e=conflicts(b,.90)
        flagged+=len(bad)
        edges+=e
        paths={(p["start"],p["draw"],p["arm"]):p for p in b["paths"]}
        results={key:score(p,groups) for key,p in paths.items()}
        pool={a:set() for a in cfg.ARMS}
        for (s,d,a),p in paths.items():
            z,v=results[s,d,a]
            seen=set()
            for j,r in enumerate(p["steps"]):
                if r["valid"] and r["code"] not in ("a","b"):
                    pool[a].add(r["code"])
                if j>=8 and z["new"][j]:
                    out[a]["late"]+=1
                    out[a]["unflagged"]+=int(norm(r["text"]) not in bad)
                    out[a]["unflagged_path"]+=int(not seen and norm(r["text"]) not in bad)
                if norm(r["text"]) in bad:
                    seen.add(r["code"])
            if a.endswith("_all"):
                out[a]["before"]+=v["early"]+v["mid"]
        for a,codes in pool.items():
            out[a]["breadth"]+=len(codes)
            if a.endswith("_stop"):
                others=set.union(*(v for key,v in pool.items()
                                   if key=="plain" or key[0]!=a[0]))
                out[a]["absent"]+=len(codes-others)
        for s in cfg.previous.STARTS:
            for d in cfg.draws(part):
                def first8(f):
                    v=results[s,d,f+"_all"][1]
                    return v["early"]+v["mid"]
                for f in ("r","t"):
                    if first8(f)!=first8("p"):
                        continue
                    u=matched[f]
                    u["n"]+=1
                    for family in ("p",f):
                        for end in ("all","stop"):
                            name=family+"_"+end
                            u[name]+=results[s,d,name][1]["late"]
    return dict(flagged=flagged,edges=edges,totals=out,matched=matched)


def analyze(data):
    out={part:sensitivity(data,part) for part in cfg.GROUPS}
    pool=dict(edges=sum(x["edges"] for x in out.values()),flagged=sum(x["flagged"] for x in out.values()))
    for name in ("totals","matched"):
        pool[name]={}
        for key,val in out["fresh"][name].items():
            both=val.copy()
            both.update(out["prior"][name][key])
            pool[name][key]=both
    out["pooled"]=pool
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,default=cfg.DATA)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    path=args.data/"sensitivity.json"
    result=analyze(args.data)
    if args.check:
        assert json.loads(path.read_text())==result
        print("All sensitivity checks reproduced.")
    else:
        cfg.base.core.save(path,result)
        print(json.dumps(result["pooled"],indent=2))
