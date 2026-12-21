"""Relate large distance to extra actions and inspect dependence on the task mix."""
import argparse
import json
from pathlib import Path

import numpy as np

import analysis as a
import copy_control
from plan import HERE, DRAWS, pilot
from records import checked


def describe(folder):
    data = checked(folder)
    live, _ = a.read_codes(folder,data)
    x = a.measure.load(folder,data)
    hot = a.get_dist(x,"hot","hot")
    threshold = np.quantile(hot,.75,axis=(1,2))
    hot_rows = x[:,:,:,a.ARMS.index("hot")]
    all_six = np.stack([a.delta(hot_rows[:,:,i],hot_rows[:,:,j])
                        for i in range(4) for j in range(i+1,4)],axis=2)
    local_q75 = np.quantile(all_six,.75,axis=2,keepdims=True)
    texts = a.measure.dataset(data)
    out = {}
    for l,r in [("related","hot"),("hot","hot"),("related","cooled"),("other_hot","cooled"),
                ("weak_loop","hot"),("hot","cooled"),("related","resolved")]:
        mat = a.get_dist(x,l,r)
        items = []
        for i,k in enumerate(data):
            for d in range(DRAWS):
                left = live[k,d,l]
                right = live[k,(d+int(l==r))%DRAWS,r]
                y,z = a.strict(left),a.strict(right)
                diff = left["fix"] != right["fix"] and not any(t["fix"].startswith("!") for t in (left,right))
                items.append(dict(name=f"{k}.{d+1}",left=bool(y),right=bool(z),different=y!=z,
                                  adjustment=diff,extra=bool(y-z),reverse=bool(z-y)))
        result = {}
        different = np.array([row["different"] for row in items])
        for j,name in enumerate(a.STATS):
            m = mat[j].reshape(-1,6)
            upper = m > threshold[j]
            high5 = upper[:,1:].all(1)
            def cells(mask):
                return dict(total=int(mask.sum()),different=int((different&mask).sum()),
                       cases=[t["name"] for t,include in zip(items,mask) if include])
            within = (mat[j] > local_q75[j]).reshape(-1,6)
            ltxt,rtxt = texts[j,:,:,a.ARMS.index(l)],texts[j,:,:,a.ARMS.index(r)]
            if l==r:
                rtxt = np.roll(rtxt,-1,axis=1)
            equal = (ltxt==rtxt)
            result[name] = dict(local_all=cells(within[:,1:].all(1)),
                local_three=cells(within[:,1:].sum(1)>=3),
                vs_all_six=a.interval((mat[j]-all_six[j].mean(1,keepdims=True))[:,:,1:]),
                identical=equal.sum((0,1)).tolist(), same_history=int(equal.all(2).sum()),
                large_final=cells(upper[:,5]),lower_final=cells(~upper[:,5]),
                large_throughout=cells(high5),early_but_not_late=cells(upper[:,0]&~upper[:,5]),
                late_but_not_early=cells(~upper[:,0]&upper[:,5]),
                median_final_if_distinct=float(np.median(m[different,5])),
                median_final_if_equal=float(np.median(m[~different,5])),
                mean_post_minus_hot=a.interval((mat[j]-hot[j])[:,:,1:]),
                per_task_post=mat[j,:,:,1:].mean((1,2)).tolist())
        result["skip"] = {}
        for omit in [(),("school",),("theater",),("school","theater"),("school","theater","beach")]:
            keep = [row for row in items if row["name"].split(".")[0] not in omit]
            result["skip"]["+".join(omit) or "none"] = dict(n=len(keep),**{
                k:sum(row[k] for row in keep) for k in ("left","right","different","extra","reverse","adjustment")})
        result["cases"] = items
        out[l+"-"+r] = result
    for field in ["different","adjustment","extra","reverse"]:
        for l,r in [("related-hot","hot-hot"),("related-cooled","other_hot-cooled")]:
            gap = np.array([x[field]-y[field] for x,y in zip(out[l]["cases"],out[r]["cases"])]).reshape(-1,4)
            out[l].setdefault("versus_reference",{})[field] = a.interval(gap)
    coverage = {}
    for k in data:
        for d in range(DRAWS):
            for method in sorted(a.strict(live[k,d,"related"])):
                arms = {arm:[j+1 for j in range(DRAWS) if method in a.strict(live[k,j,arm])]
                        for arm in a.FINAL_ARMS}
                coverage[k+"/"+method] = {arm:draws for arm,draws in arms.items() if draws}
    out["related_coverage"] = coverage
    out["copy_check"] = copy_control.summary(folder)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=HERE/"data")
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    path = args.folder/"patterns.json"
    result = describe(args.folder)
    if args.check:
        def rounded(x):
            if isinstance(x,float):
                return round(x,7)
            if isinstance(x,dict):
                return {k:rounded(y) for k,y in x.items()}
            if isinstance(x,list):
                return list(map(rounded,x))
            return x
        assert rounded(result) == rounded(json.loads(path.read_text()))
    else:
        pilot.save(path,result)
    print("Verified trajectory comparisons and transcript access control.")
