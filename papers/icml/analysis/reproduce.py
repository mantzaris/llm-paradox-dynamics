"""Recompute the central results from the four scored, anonymized study extracts."""
import argparse
import gzip
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CUTS = (2, 4, 6, 8, 10)
SCHEDULES = ("plain", "p6", "p8", "r6", "r8", "t6", "t8")
KEYS = [(a, b) for a in ("p6", "p8") for b in ("plain", "r"+a[1], "t"+a[1])] + [("p6","p8")]
TONES = ("neutral","emphatic","mild","strong","polite","rude","condescending","demeaning")


def data(study):
    with gzip.open(HERE/"data"/(study+".json.gz")) as f:
        rows = json.load(f)
    assert len({b["id"] for b in rows}) == len(rows)
    if study != "ideas":
        assert [b["bank"] for b in rows] == ["fresh"]*12+["prior"]*12
    return rows


def indexed(q):
    t = {(p["start"],p["draw"],p["arm"]):p["steps"] for p in q["paths"]}
    assert len(t) == len(q["paths"])
    return t


def histories(blocks):
    for q in blocks:
        t = indexed(q)
        keys = sorted({(s,d) for s,d,_ in t})
        assert len(keys)==4
        for s,d in keys:
            yield q, s, d, {a:v for (ss,dd,a),v in t.items() if (s,d)==(ss,dd)}


def events(start, rows, field="code", extra=()):
    """A recognizable weak mention consumes the category. Never credit x."""
    seen = {start,*extra}
    for r in rows:
        c = r[field]
        assert not r["valid"] or c != "x"
        yield int(r["valid"] and c not in seen)
        if c != "x":
            seen.add(c)


def hits(s, rows, *args):
    return np.fromiter(events(s,rows,*args),int)


def labels(s, rows):
    return {r["code"] for r,v in zip(rows,events(s,rows),strict=True) if v}


def qi(x):
    """Equal weight to the four start/draw assignments within each question."""
    return np.asarray(x).reshape(-1,4).mean(axis=1)


def intervals(cols, seed=202612205):
    """Pointwise percentiles, then max absolute centered-error bands within a family."""
    x = np.column_stack(list(cols.values()))
    n = len(x)
    assert n in (12,24)
    rng = np.random.default_rng(seed)
    idx = np.hstack([i+rng.integers(12,size=(10000,12)) for i in range(0,n,12)])
    estimate = x.mean(0)
    draws = x[idx].mean(1)
    lo,hi = np.quantile(draws,[.025,.975],axis=0)
    radius = np.quantile(abs(draws-estimate).max(1),.95)
    return {k:[float(round(float(v),7)) for v in (e,l,h,e-radius,e+radius)]
            for k,e,l,h in zip(cols,estimate,lo,hi,strict=True)}


def paired(values,pairs,seed=202612205):
    return intervals({a+"-"+b:qi(values[a])-qi(values[b]) for a,b in pairs},seed)


def topic_analysis():
    qs = data("ideas")
    hs = list(histories(qs))
    assert len(hs)==48
    results, first = {}, {}
    for a in hs[0][3]:
        rows = [t[a] for q,s,d,t in hs]
        z = np.array([hits(s,t[a]) for q,s,d,t in hs])
        first[a] = z.sum(1)
        h = np.array([[v["intermediate"] for v in p] for p in rows])
        assert h.shape == (48,8,40)
        if a == "p":
            probe = np.array([[v["probe"] for v in p] for p in rows])
            assert probe.shape == (48,8,40,4)
        results[a] = dict(counts=z.sum(0).tolist(), total=int(z.sum()),
            valid=sum(v["valid"] for p in rows for v in p),
            tokens=h.mean((0,2)).tolist(), H=float(h.mean()),
            final=float(np.mean([v["final"] for p in rows for v in p])),
            distance=float(np.mean([v["distance"] for p in rows for v in p])),
            broad=sum(int(hits(q["mapping"][s],t[a],"broad").sum()) for q,s,d,t in hs),
            far=sum(int(hit and r["distance"]>=.25) for p,new in zip(rows,z)
                    for r,hit in zip(p,new)))
    assert [results[a]["total"] for a in ("p","r","rb","hot","match")]==[75,80,76,20,21]
    ref = np.array([r["intermediate"] for q,s,d,t in hs for r in t["p"]])
    errors = {}
    for a in ("match","cue"):
        e = np.abs(np.array([r["intermediate"] for q,s,d,t in hs for r in t[a]])-ref)
        errors[a] = [float(e.mean()),float(np.mean(e<=.01)),float(e.max())]
    forks = {}
    for key in ("fifth","greedy"):
        f = {}
        for q in qs:
            t = indexed(q)
            for r in q[key]:
                s,d,source = r["start"],r["draw"],r["source"]
                path = t[s,d,source][:4]+[r["answer"]]
                f.setdefault(r["arm"],[]).append(int(hits(s,path)[-1]))
        assert all(len(v)==96 for v in f.values())
        forks[key]={a:sum(v) for a,v in f.items()}
    return dict(arms=results, probes=probe.mean((0,1)).tolist(), errors=errors, next=forks,
                request_comparison=paired(first,[("both","ask")],192612),
                intervals=paired(first,[("p",a) for a in first if a!="p"],192612))


def complementary_yield(qs):
    """Exploratory pairing across draws, using only rounds 1 to 12."""
    arms = ("plain","p_all","p_8","r_all","r_8","t_all","t_8")
    gains = {a:[] for a in arms}
    for q in qs:
        t = indexed(q)
        d1,d2 = sorted({d for s,d,a in t})
        for s in ("a","b"):
            for i,j in ((d1,d2),(d2,d1)):
                anchor = labels(s,t[s,i,"plain"][:12])
                for a in arms:
                    other = labels(s,t[s,j,a][:12])
                    gains[a].append(len(other-anchor))
    return dict(added={a:float(np.mean(v)) for a,v in gains.items()},
                change=paired(gains,[(a,"plain") for a in arms if a!="plain"]))


def timing_analysis():
    qs = data("timing")
    hs = list(histories(qs))
    assert len(hs)==96
    scores = {a:np.array([hits(s,t[a]) for q,s,d,t in hs]) for a in hs[0][3]}
    curves = {a:z.sum(0).tolist() for a,z in scores.items()}
    items, change, per_lag, by_question = {}, {}, {}, {}
    for f in "prt":
        for n in CUTS:
            a,b = f+"_"+str(n),f+"_all"
            assert all(t[a][:n]==t[b][:n] for q,s,d,t in hs)
            off,on = (scores[k][:,n:n+6] for k in (a,b))
            delta = off-on
            change[a] = qi(delta[:,:4].sum(1))
            per_lag[a] = np.array([qi(u) for u in delta.T])
            by_question[a] = (4*change[a]).astype(int).tolist()
            items[a] = dict(stop=int(off[:,:4].sum()),go=int(on[:,:4].sum()),
                lags=delta.sum(0).tolist(),first_only=int(((off[:,0]==1)&(on[:,0]==0)).sum()),
                other_only=int(((off[:,0]==0)&(on[:,0]==1)).sum()),
                total_stop=int(scores[a][:,:n+4].sum()),total_go=int(scores[b][:,:n+4].sum()),
                broad=[sum(int(hits(q["mapping"][s],t[k],"broad")[n:n+4].sum())
                           for q,s,d,t in hs) for k in (a,b)])
    avg = {f:np.mean([per_lag[f+"_"+str(n)] for n in CUTS],0) for f in "prt"}
    lag = intervals({f+str(j+1):v for f,rows in avg.items() for j,v in enumerate(rows)})
    comparisons = {f+str(n):change["p_"+str(n)]-change[f+"_"+str(n)] for f in "rt" for n in CUTS}
    assert [(items[f+"_8"]["go"],items[f+"_8"]["stop"]) for f in "prt"]==[(40,76),(51,43),(56,58)]
    averages = {}
    for label,ns in [("all",CUTS),("omit8",(2,4,6,10))]:
        means = {f:np.mean([change[f+"_"+str(n)] for n in ns],0) for f in "prt"}
        averages[label]=intervals({**means,"p-r":means["p"]-means["r"],"p-t":means["p"]-means["t"]})
    ref = {a:qi(scores[a][:,:12].sum(1)) for a in ("plain","p_8","p_all","r_8","t_8")}
    return dict(curves=curves, items=items, question_ids=[q["id"] for q in qs],
            intervals=intervals(change), control=intervals(comparisons), by_question=by_question,
            averages=averages, lag=lag, add= complementary_yield(qs),
            full=intervals({a:v-ref["plain"] for a,v in ref.items() if a!="plain"},20261220))


def cycle_analysis():
    hs = list(histories(data("cycles")))
    assert len(hs)==96
    z = {a:np.array([hits(s,t[a]) for q,s,d,t in hs]) for a in SCHEDULES}
    stats = {}
    branches = {}
    for a,x in z.items():
        assert x.shape == (96,30)
        stats[a] = dict(curve=x.sum(0).tolist(), total=int(x.sum()),
            last=int(x[:,20:].sum()), late_paths=int((x[:,20:].sum(1)>0).sum()),
            broad=sum(int(hits(q["mapping"][s],t[a],"broad")[20:].sum()) for q,s,d,t in hs),
            outside=sum(int(hits(s,t[a],"code",("a","b"))[20:].sum()) for q,s,d,t in hs),
            brief=sum(int(y and len(r["text"].split())<=12)
                      for i,(q,s,d,t) in enumerate(hs) for y,r in zip(x[i,20:],t[a][20:])))
        if a=="plain":
            continue
        count = int(a[1])
        deltas, paired_hits, on, off = [], [], [], []
        for i in (1,2,3):
            n = (count+2)*i-2
            k = a+"_"+str(i)
            stopped = x[:,n:n+2].sum(1)
            continued = np.array([hits(s,t[a][:n]+t[k])[-2:].sum() for q,s,d,t in hs])
            on.append(int(continued.sum()))
            off.append(int(stopped.sum()))
            paired_hits.append(stopped>0)
            deltas.append(qi(stopped-continued))
        branches[a] = np.mean(deltas[1:],0)
        stats[a].update(stop=off,go=on,repeat=int((paired_hits[1]&paired_hits[2]).sum()))
    assert [stats[a]["last"] for a in SCHEDULES]==[57,39,34,39,36,38,34]
    assert stats["p8"]["repeat"]==1
    return dict(arms=stats, later=intervals(branches),
                late=paired({a:v[:,20:].sum(1) for a,v in z.items()},KEYS),
                total=paired({a:v.sum(1) for a,v in z.items()},KEYS))


def tone_analysis():
    hs = list(histories(data("tone")))
    arms = [a for a in hs[0][-1] if a!="history"]
    assert len(hs)==96 and len(arms)==26
    values = {}
    report = {}
    for a in arms:
        x = np.array([hits(s,t["history"]+t[a])[-2:] for q,s,d,t in hs])
        values[a] = x.sum(1)
        both = diff = new = 0
        for i,(q,s,d,t) in enumerate(hs):
            u,v = t[a][0],t["p_neutral"][0]
            if u["valid"] and v["valid"]:
                both += 1
                if u["code"]!=v["code"]:
                    diff += 1
                    new += int(x[i,0] and hits(s,t["history"]+[v])[-1])
        report[a] = dict(total=int(x.sum()), phases=x.sum(0).tolist(),
            valid=sum(r["valid"] for q,s,d,t in hs for r in t[a]),
            both=both, different=diff, distinct_new=new)
    family = [("p_"+a,"p_neutral") for a in TONES[1:]]
    family += [("p_strong","p_mild"),("p_mild","p_emphatic"),("p_strong","p_emphatic")]
    assert [report["p_"+a]["total"] for a in TONES]==[30,30,27,19,27,28,22,29]
    return dict(arms=report, intervals=paired(values,family))


def diagnostics():
    """Secondary statistics, including category overlap and the role of invalid answers."""
    topic = list(histories(data("ideas")))
    move = {}
    for a in ["p","r","hot"]:
        stay = new = back = 0
        for q,s,d,t in topic:
            previous = s
            for row,hit in zip(t[a],events(s,t[a]),strict=True):
                if row["valid"] and previous is not None:
                    if row["code"] == previous:
                        stay += 1
                    elif hit:
                        new += 1
                    else:
                        back += 1
                previous = row["code"] if row["valid"] else None
        move[a] = [stay,new+back,back]
    after = {a: {b:0 for b in ["hot","p"]} for a in ("p","hot","r")}
    for q in data("ideas"):
        t = indexed(q)
        for v in q["fifth"]:
            a,s,d,b = [v[k] for k in ("arm","start","draw","source")]
            if a in after:
                after[a][b] += int(hits(s,t[s,d,b][:4]+[v["answer"]])[-1])
    paths = list(histories(data("timing")))
    spill = {}
    for stop in (True,False):
        both = later = exclusive = exclusive_total = 0
        for q,s,d,t in paths:
            for n in CUTS:
                tail = slice(n,n+6)
                v,w = t["p_"+str(n)],t["p_all"]
                if not stop:
                    v,w = w,v
                off,on = v[tail],w[tail]
                discovered = [r["code"] for r,h in zip(off,hits(s,v)[tail],strict=True) if h]
                seen = {r["code"] for r in on}
                exclusive_total += len(set(discovered)-seen)
                if hits(s,v)[n]:
                    first = off[0]["code"]
                    if first==on[0]["code"]:
                        both += 1
                    elif first in seen:
                        later += 1
                    else:
                        exclusive += 1
        spill["stop" if stop else "go"] = [both,later,exclusive,exclusive_total]
    sensible = {}
    for a in ("p_8","p_all","r_8","r_all","t_8","t_all","plain"):
        sensible[a] = sum(bool(r["valid"]) for q,s,d,t in paths for r in t[a][8:12])
    cycles = list(histories(data("cycles")))
    late = {}
    for a in SCHEDULES:
        nvalid = sum(bool(r["valid"]) for q,s,d,t in cycles for r in t[a][20:])
        nnew = sum(int(hits(s,t[a])[20:].sum()) for q,s,d,t in cycles)
        late[a] = [nnew,nvalid-nnew,960-nvalid]
    diffs = np.array([hits(s,t["p8"])-hits(s,t["plain"]) for q,s,d,t in cycles])
    pause = np.arange(30)%10>=8
    slots = [int(diffs[:,~pause].sum()),int(diffs[:,pause].sum())]
    assert after["p"] == {"hot":16,"p":3}
    assert sensible["p_8"] == 246 and sensible["p_all"] == 239
    assert late["p8"] == [34,607,319] and late["plain"] == [57,613,290]
    assert spill["stop"] == [24,37,85,371] and spill["go"][2:]==[43,207]
    assert slots == [-79,31]
    assert move["p"] == [282,94,21] and move["r"] == [216,140,62]
    return dict(movement=move, replay_by_origin=after, overlap=spill, valid_9_12=sensible,
                late_partition=late, active_pause=slots)


def compute():
    return {"diagnostics":diagnostics(), "topics":topic_analysis(), "timing":timing_analysis(),
            "cycles":cycle_analysis(), "tone":tone_analysis()}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    result=compute()
    path=HERE/"results.json"
    if args.check:
        assert result == json.loads(path.read_text())
        print("All recorded estimates reproduced.")
    else:
        path.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
        print("Saved",path)
