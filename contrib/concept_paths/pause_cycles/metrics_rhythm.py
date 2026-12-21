"""Per-path measures of discovery. Keep the entire prefix, even for the two-step controls."""
import numpy as np
import design_rhythm as cfg
from read_rhythm import norm
from analyze_direction import trace

PERIODS = {"early": (0, 10), "middle": (10, 20), "late": (20, 30), "full": (0, 30),
           "late8": (20, 28), "to16": (0, 16), "to20": (0, 20),
           "to24": (0, 24), "to28": (0, 28), "last2": (28, 30)}
KEYS = [(a, b) for a in ("p6", "p8") for b in ("plain", "r"+a[1], "t"+a[1])]
KEYS.append(("p6", "p8"))
FORKS = [a+"_"+str(i) for a in cfg.CYCLING for i in (1, 2, 3)]


def compute(start, rows, groups):
    """Every non-x label, even if weak, consumes its code from the first mention."""
    z = trace(start, rows)
    z["broad"] = trace(groups[start], rows, "broad")["new"]
    z["outside"] = trace(start, rows, initial=("a", "b"))["new"]
    z["lenient"] = trace(start, [dict(r, valid=r["code"]!="x") for r in rows])["new"]
    z["brief"] = [v * int(len(r["text"].split())<=12) for v,r in zip(z["new"], rows, strict=True)]
    z["pause"] = [v * int(r["action"]==cfg.base.BASE) for v,r in zip(z["new"], rows, strict=True)]
    seen = set()
    z["copy"] = []
    for r in rows:
        word = norm(r["text"])
        z["copy"].append(int(bool(word) and word in seen))
        seen.add(word)
    z["weak"] = [1-v for v in z["valid"]]
    z["entropy"] = [float(np.mean(r["H"])) for r in rows]
    z["final"] = [float(np.mean(r["answer_H"])) for r in rows]
    z["distance"] = [1-r["score"] for r in rows]
    z["valid_distance"] = [d*v for d,v in zip(z["distance"], z["valid"], strict=True)]
    return z


def record(start, rows, groups, plain):
    assert len(rows)==len(plain)==cfg.ROUNDS
    z = compute(start, rows, groups)
    excluded = {"a","b"} | {r["code"] for r in plain}
    z["exclusive"] = [int(v and r["code"] not in excluded)
                      for r,v in zip(rows,z["new"],strict=True)]
    out = {}
    for label,(i,j) in PERIODS.items():
        out[label] = sum(z["new"][i:j])
        if label in ("full","late","middle","early"):
            out["any_"+label] = int(out[label] > 0)
            out["twice_"+label] = int(out[label] > 1)
            for k in ("known","weak","valid","broad","outside","brief","lenient","copy",
                      "pause","exclusive","switch","revisit","entropy","final","distance","valid_distance"):
                out[k+"_"+label] = sum(z[k][i:j])
            assert out[label] + out["known_"+label] + out["weak_"+label] == j-i
            assert out["broad_"+label] <= out[label] <= out["valid_"+label]
    out["all_blocks"] = int(all(out[t] for t in ("early","middle","late")))
    out["last_two_blocks"] = int(out["late"] and out["middle"])
    out["none_after10"] = int(not (out["middle"] or out["late"]))
    for n in cfg.GAPS:
        # Apply both calendars to every schedule, including instruction alone.
        cuts = [cfg.cut("p"+str(n),i) for i in (1,2,3)]
        hits = [sum(z["new"][j:j+2]) for j in cuts]
        for i,(j,h) in enumerate(zip(cuts,hits,strict=True),1):
            key = f"{n}_{i}"
            out["at"+key] = h
            out["cycle"+key] = sum(z["new"][j-n:j+2])
            out["on"+key] = sum(z["new"][j-n:j])
        out[f"all{n}"] = int(all(hits))
        out[f"multi{n}"] = int(sum(bool(x) for x in hits)>=2)
        out[f"both_late{n}"] = int(all(hits[1:]))
        out[f"either_late{n}"] = int(any(hits[1:]))
        out[f"cycle_all{n}"] = int(all(out[f"cycle{n}_{i}"] for i in (1,2,3)))
    return out, z


def pair(start, z, off, on, groups, cut):
    assert len(on)==cut+2 and off[:cut]==on[:cut]
    assert off[cut]["prefix"]==on[cut]["prefix"] and off[cut]["seed"]==on[cut]["seed"]
    assert all(r["action"]==cfg.base.BASE for r in off[cut:cut+2])
    assert all(r["action"]!=cfg.base.BASE for r in on[cut:])
    continued = compute(start,on,groups)

    def side(m,rows,other):
        here = slice(cut, cut+2)
        both = sum(m["new"][here])
        elsewhere = {r["code"] for r in other[here]}
        unique = sum(int(h and r["code"] not in elsewhere)
                     for h,r in zip(m["new"][here],rows[here],strict=True))
        v = dict(new=both, first=m["new"][cut], second=m["new"][cut+1],
                 any=int(both>0), twice=int(both==2), absent=unique)
        for k in ("known","valid","weak","broad","outside","brief","copy","distance","entropy","final"):
            v[k] = sum(m[k][here])
        return v

    a, b = side(z,off,on), side(continued,on,off)
    return {"paused":a, "continued":b, "change":{k:a[k]-b[k] for k in a}}


def question(block,groups):
    t = block["task"]
    table = cfg.index(block)
    rows = {a:[] for a in cfg.MAIN}
    rounds = {a:[] for a in cfg.MAIN}
    forks = {a:[] for a in FORKS}
    unions = {a:set() for a in cfg.MAIN}
    late = {a:set() for a in cfg.MAIN}
    for s,d,a in table:
        if a not in cfg.MAIN:
            continue
        path = table[s,d,a]
        out,z = record(s,path,groups,table[s,d,"plain"])
        rows[a].append(out)
        rounds[a].append([z[k] for k in ("new","valid","copy","broad")])
        for j,(h,r) in enumerate(zip(z["new"],path,strict=True)):
            if h and r["code"] not in ("a","b"):
                unions[a].add(r["code"])
                if j>=20:
                    late[a].add(r["code"])
        if a=="plain":
            continue
        for i in (1,2,3):
            arm = a+"_"+str(i)
            cut = cfg.cut(a,i)
            on = cfg.history(table,s,d,arm)
            trial = pair(s,z,path,on,groups,cut)
            assert out[f"at{a[1]}_{i}"] == trial["paused"]["new"]
            forks[arm].append(trial)
    assert all(len(samples)==4 for samples in [*rows.values(),*forks.values()])
    pools = {}
    for a in cfg.MAIN:
        others = set().union(*(v for key,v in unions.items() if ("plain" if key=="plain" else key[0]) != ("plain" if a=="plain" else a[0])))
        pools[a] = dict(breadth=len(unions[a]), absent_plain=len(unions[a]-unions["plain"]),
                        unique_family=len(unions[a]-others), late_outside=len(late[a]-unions["plain"]))
    return dict(id=t["id"], main=rows, per_round=rounds, forks=forks, pools=pools)
