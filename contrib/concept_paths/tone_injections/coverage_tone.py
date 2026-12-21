"""Exploratory coverage of two parallel continuations from the same history."""
from collections import Counter
import numpy as np
import design_tone as cfg
from read_tone import joined
from analyze_tone import trace, weights, band
from tables_tone import name, table, interval, sign


def discoveries(start, past, rows):
    flags = trace(start, past+rows)["new"][-2:]
    return {r["code"] for r, hit in zip(rows, flags, strict=True) if hit}


def compare(data=cfg.DATA):
    reference = "p_neutral"
    arms = [a for a in cfg.ARMS if a != reference]
    baseline = 0
    totals = {a:Counter() for a in arms}
    per_question = {a:[] for a in arms}
    for part in ("fresh", "prior"):
        for b,_,_ in joined(data, part):
            idx = cfg.prev.index(b)
            increment = Counter()
            for start, draw, key in idx:
                if key != "history":
                    continue
                past = idx[start,draw,key]
                base = idx[start,draw,reference]
                first = discoveries(start, past, base)
                baseline += len(first)
                for a in arms:
                    other = idx[start,draw,a]
                    second = discoveries(start, past, other)
                    t = totals[a]
                    t["shared"] += len(first & second)
                    t["extra"] += len(second - first)
                    t["union"] += len(first | second)
                    increment[a] += len(second - first)
                    for j,(x,y) in enumerate(zip(base,other,strict=True), 9):
                        if x["valid"] and y["valid"]:
                            t[j] += 1
                            t[-j] += int(x["code"] != y["code"])
            for a in arms:
                per_question[a].append(increment[a]/4)
    x = {a:np.asarray(v) for a,v in per_question.items()}
    assert all(v.shape == (24,) for v in x.values())
    bounds = band(weights(24),{a:x[a]-x["hot"] for a in arms if a!="hot"})
    rows = []
    for a in arms:
        t = totals[a]
        assert t["union"] == baseline+t["extra"] and t["extra"] == round(x[a].sum()*4)
        delta = "Reference" if a=="hot" else sign(bounds[a][0],3)+" "+interval(bounds[a],3)
        rows.append([name(a),f'{t[-9]} / {t[9]}',f'{t[-10]} / {t[10]}',
                     t["shared"],t["extra"],t["union"],delta])
    return table(["Second branch","Different 9","Different 10","Shared","Added","Union",
                  "Δ union vs heat per path, 95%"],rows)


if __name__ == "__main__":
    print(compare())
