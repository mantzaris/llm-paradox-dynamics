"""Aggregate the saved histories. Each bootstrap unit is a complete problem."""
import argparse
import json
import re
from pathlib import Path

import numpy as np

import measure
import plan
import reading
from plan import ARMS, DRAWS, HERE, pilot
from records import answers, checked, packets, probes, tracking, paths, FINAL_ARMS, TRACK_ARMS

PAIRS = [("related",b) for b in ("hot","cooled","resolved","base","unrelated","weak_loop","matched")]
PAIRS += [(a,"hot") for a in ("weak_loop","base","resolved","anneal","matched","init","random","unrelated")]
PAIRS += [(a,"cooled") for a in ("hot","weak_loop","base","other_hot","resolved","matched")]
PAIRS += [("weak_loop","init"),("weak_loop","random"),("hot","hot"),("base","base"),("related","related")]
STATS = ("reply","probe")


def delta(a,b):
    d = 1 - (a*b).sum(-1)
    return np.where(np.abs(d) < 5e-7, 0., np.maximum(0.,d))


def words(s):
    return set(re.findall(r"[^\W_]+",s.casefold()))


def get_dist(x,a,b,lex=False):
    left, right = x[:,:,:,ARMS.index(a)], x[:,:,:,ARMS.index(b)]
    if a == b:
        right = np.roll(right, -1, axis=2)
    if lex:
        def jac(u,v):
            s,t = words(u),words(v)
            return 1-len(s&t)/max(1,len(s|t))
        return np.vectorize(jac,otypes=[float])(left,right)
    return delta(left,right)


def whole_tasks(n):
    return np.random.default_rng(191226).integers(n,size=(10000,n))


def interval(x):
    tasks = np.asarray(x,dtype=float)
    means = tasks.reshape(len(tasks),-1).mean(1)
    return [float(means.mean()),*np.quantile(means[whole_tasks(len(means))].mean(1),[.025,.975]).tolist()]


def start(data):
    return {(k,p["draw"],p["arm"]):p for k,b in data.items() for p in b["paths"]}


def read_codes(folder,data):
    final,tr,fix,rec = reading.labels(folder,data)
    live = {}
    for c,k,p in packets(data):
        live[k,p["draw"],p["arm"]] = dict(**final[c],packet=c)
    for c,k,p in reading.fixes(data):
        live[k,p["draw"],p["arm"]].update(fix=fix[c],fix_packet=c)
    for c,k,p,m in tracking(data):
        live[k,p["draw"],p["arm"]].update(trace=tr[c],original=m["method"],tracked=c,
                                          uncertain=bool(int(m["borderline"]) or m["tension"]))
    memory = reading.recovered(folder,data)
    for h,c,k,p,m,v,r in reading.eligible(data,tr,memory):
        live[k,p["draw"],p["arm"]].setdefault("recall",{})[v] = rec[h]
    return live, memory


def strict(row):
    return set(row["methods"]) if not row["flag"] or row["flag"][0]=="risk" else set()


def grouped(data,live):
    rows = {}
    for a in FINAL_ARMS:
        group = [live[k,d,a] for k in data for d in range(DRAWS)]
        final = dict(any=sum(bool(r["methods"]) for r in group),strict=sum(bool(strict(r)) for r in group),
                     flagged=sum(bool(r["flag"]) for r in group),
                     unique=sum(len(set.union(*(strict(live[k,d,a]) for d in range(DRAWS)))) for k in data),
                     fixes=sum(len({live[k,d,a]["fix"] for d in range(DRAWS)}) for k in data))
        if a in TRACK_ARMS:
            prev = [r for r in group if "trace" in r]
            seen = [r for r in prev if "0" in r["trace"]]
            lost = [r for r in seen if "5" not in r["trace"]]
            back = [r for r in seen if "5" in r["trace"]]
            def hits(rs):
                return [sum(str(i) in r["trace"] for r in rs) for i in range(6)]
            final.update(pilot=len(prev),mentioned=hits(prev),conditional=hits(seen),
                         unbroken=[sum(all(str(s) in r["trace"] for s in range(i+1)) for r in seen)
                                   for i in range(6)],
                         after_gap=sum(len(r["trace"])<6 for r in back),
                         strict_original=[len([r for r in rs if not r["uncertain"]]) for rs in (seen,back)],
                         recovery_n=len(lost),full=sum(bool(r["recall"]["full"]) for r in lost),
                         anchor=sum(bool(r["recall"]["anchor"]) for r in lost),
                         both=sum(all(r["recall"].values()) for r in lost))
        rows[a] = final
    return rows


def compare_tags(data,live,a,b):
    per = []
    unique = [set(),set()]
    for k in data:
        rows = []
        for d in range(DRAWS):
            l = live[k,d,a]
            r = live[k,(d+int(a==b))%DRAWS,b]
            x,y = strict(l),strict(r)
            for pool,items in zip(unique,[x,y]):
                pool.update((k,m) for m in items)
            good = not any(t["fix"].startswith("!") for t in (l,r))
            diff = l["fix"] != r["fix"] and good
            rows.append([bool(x),bool(y),bool(x-y),bool(y-x),x!=y,diff,good,diff and x==y,
                         diff and not x and not y, bool(x) and not y, bool(y) and not x])
        per.append(rows)
    arr = np.array(per,dtype=int)
    left,right = unique
    keys = ["left","right","left_extra","right_extra","different","different_fix","usable",
            "fix_only","fix_neither_final","left_only","right_only"]
    return dict(**dict(zip(keys,arr.sum((0,1)).tolist())),per_task=arr.sum(1).tolist(),
                different_fix_ci=interval(arr[:,:,5]),final_delta=interval(arr[:,:,0]-arr[:,:,1]),
                pooled_both=sorted(left&right),pooled_left=sorted(left-right),pooled_right=sorted(right-left))


def average(d):
    return d.mean(axis=(1,2)).tolist()


def metrics(data,x,live):
    txt = measure.dataset(data)
    raw = {a+"-"+b:get_dist(x,a,b) for a,b in PAIRS}
    ref = raw["hot-hot"]
    control = raw["other_hot-cooled"]
    mean_between = np.stack([delta(x[:,:,:,ARMS.index("related")],
                                   np.roll(x[:,:,:,ARMS.index("hot")],j,axis=1))
                             for j in range(1,len(data))]).mean(0)
    details = {}
    for a,b in PAIRS:
        key = a+"-"+b
        arr = raw[key]
        lex = get_dist(txt,a,b,lex=True)
        result = {}
        for i,name in enumerate(STATS):
            d = arr[i]
            gap = d-ref[i]
            valid = gap[:,:,1:]
            big = d > np.quantile(ref[i],.75,axis=(0,1))
            result[name] = dict(means=d.mean((0,1)).tolist(),word=lex[i].mean((0,1)).tolist(),
                median=np.median(d,axis=(0,1)).tolist(),post=interval(d[:,:,1:]),
                by_task=d.mean(1).tolist(),vs_hot=interval(valid),vs_cooled=interval((d-control[i])[:,:,1:]),
                vs_hot_final=interval(gap[:,:,5]),change=interval(d[:,:,5]-d[:,:,0]),
                vs_hot_stage=[interval(gap[:,:,j]) for j in range(6)],
                above75=big.sum((0,1)).tolist(),all5=int(big[:,:,1:].all(-1).sum()),
                three_or_more=int((big[:,:,1:].sum(-1)>=3).sum()),
                first_and_last=int((big[:,:,0]&big[:,:,5]).sum()),
                first_to_last=float(np.corrcoef(d[:,:,0].flatten(),d[:,:,5].flatten())[0,1])
                if d[:,:,0].std()>1e-6 and d[:,:,5].std()>1e-6 else None)
        if a in FINAL_ARMS and b in FINAL_ARMS:
            result["coded"] = compare_tags(data,live,a,b)
        details[key] = result
    return dict(tasks=list(data),groups=grouped(data,live),pairs=details,between=average(mean_between),
                thresholds=np.quantile(ref,.75,axis=(1,2)).tolist(),
                caps={t:sum(item["stop"]=="cap" for b in data.values() for p in b["paths"] for item in p[t])
                      for t in ("turns","probes")},
                extended=sum(bool(r["extension"]) for b in data.values() for r in b["initial"]))


def main(folder,check):
    data = checked(folder)
    live,memory = read_codes(folder,data)
    x = measure.load(folder,data)
    res = metrics(data,x,live)
    res["caps"]["recovery"] = sum(item["stop"]=="cap" for item in memory.values())
    out = folder/"summary.json"
    if check:
        old = json.loads(out.read_text())
        def match(r,s):
            if isinstance(r,dict):
                return r.keys()==s.keys() and all(match(r[k],s[k]) for k in r)
            if isinstance(r,(list,tuple)):
                return len(r)==len(s) and all(match(a,b) for a,b in zip(r,s))
            if isinstance(r,float):
                return abs(r-s)<1e-7
            return r==s
        assert match(res,old), "Analysis differs"
    else:
        pilot.save(out,res)
    print(len(data),"problems,",len(live),"coded plans,",len(memory),"recall responses")
    print(json.dumps(res["groups"],indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=HERE/"data")
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    main(args.folder,args.check)
