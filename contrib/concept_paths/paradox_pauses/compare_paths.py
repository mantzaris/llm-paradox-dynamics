"""Exploratory checks added after the main analysis. Do schedules reach the same causes?"""
from collections import Counter
import argparse
import json
import numpy as np
import design_pauses as cfg
from read_pauses import joined
from analyze_direction import trace,ci

COMPARE=("plain","risk","riskall","heat","heatall","continuous")
TEST=("alt","resume","stop")
MEASURES=("new","late","late_valid","late_broad","strong","post","H","distance")


def audit(data):
    fresh=json.loads((data/"summary.json").read_text())["fresh"]
    v=fresh["per_question"]
    effects={}
    for a in TEST:
        for b in COMPARE:
            effects[a+"-"+b]={m:ci(np.subtract(v[a][m],v[b][m])) for m in MEASURES}
    result={"effects":effects}
    for part,_ in cfg.groups():
        pairs=[("resume","stop"),("resume","continuous"),("stop","continuous")]
        if part=="fresh":
            pairs+= [("alt",b) for b in COMPARE]
        counts={a+"-"+b:Counter() for a,b in pairs}
        hits={a:Counter() for a in TEST}
        examples=[]
        for raw,groups,_ in joined(data,part):
            paths={(p["start"],p["draw"],p["arm"]):p["steps"] for p in raw["paths"]}
            def codes(rows,sensible=False):
                return {r["code"] for r in rows if r["code"]!="x" and (not sensible or r["valid"])}
            pool=set().union(*(codes(rows) for (s,d,a),rows in paths.items() if a in COMPARE))
            sensible_pool=set().union(*(codes(rows,True) for (s,d,a),rows in paths.items() if a in COMPARE[0:-1]))
            for (s,d,a),rows in paths.items():
                paths_here={k:r for (u,w,k),r in paths.items() if (u,w)==(s,d)}
                z=trace(s,rows)
                if part=="fresh" and a in TEST:
                    for j,(r,isnew) in enumerate(zip(rows,z["new"])):
                        if j<8 or not isnew:
                            continue
                        code=r["code"]
                        h=hits[a]
                        h["late"]+=1
                        h["not_plain"]+=int(code not in codes(paths_here["plain"]))
                        h["not_continuous"]+=int(code not in codes(paths_here["continuous"]))
                        h["not_earlier_plain"]+=int(code not in codes(paths_here["plain"][:8]))
                        h["not_in_matched_controls"]+=int(all(code not in codes(paths_here[k]) for k in COMPARE))
                        h["outside_sensible_match"]+=int(all(code not in codes(paths_here[k],True) for k in COMPARE[:-1]))
                        h["outside_sensible_pool"]+=int(code not in sensible_pool and code not in ("a","b"))
                        h["not_in_matched_nonparadox"]+=int(all(code not in codes(paths_here[k]) for k in COMPARE[:-1]))
                        h["outside_question_pool"]+=0
                        if code not in pool and code not in ("a","b"):
                            h["outside_question_pool"]+=1
                            examples.append([raw["task"]["id"],a,s,d,j+1,r["name"],r["text"]])
                for left,right in pairs:
                    if left!=a:
                        continue
                    tally=counts[left+"-"+right]
                    other=paths_here[right]
                    y=trace(s,other)
                    for window,j in (("late",8),("post",9)):
                        delta=sum(z["new"][j:])-sum(y["new"][j:])
                        tally[window+("_win" if delta>0 else "_loss" if delta<0 else "_tie")]+=1
                    for j in range(9,12):
                        r,w=rows[j],other[j]
                        tally["equal_text"]+=int(r["text"]==w["text"])
                        tally["both_valid"]+=int(r["valid"] and w["valid"])
                        tally["same_valid"]+=int(r["valid"] and w["valid"] and r["code"]==w["code"])
        for t in counts.values():
            assert sum(t["late_"+m] for m in ("win","loss","tie"))==48
        if part=="fresh":
            for k in TEST:
                assert hits[k]["late"]==fresh["totals"][k]["late"]
            result["coverage"]={k:dict(h) for k,h in hits.items()}
            result["outside_examples"]=examples
        result[part]={k:dict(h) for k,h in counts.items()}
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    data=cfg.HERE/"data"
    result=audit(data)
    out=data/"overlap.json"
    if args.check:
        assert result==json.loads(out.read_text())
        print("Post-hoc matches reproduced")
    else:
        out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
        print(result["coverage"],result["fresh"]["resume-stop"])
