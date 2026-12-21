"""Repeated-measures analysis. Every uncertainty calculation keeps whole questions together."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np
import design_tone as cfg
from read_tone import joined, norm, rd, hints, legacy, packet
from analyze_direction import trace
from analyze_timing import weights, band, rounded

PRIMARY = [("p_"+q,"p_neutral") for q in cfg.REMARKS] + [
    ("p_strong","p_mild"),("p_mild","p_emphatic"),("p_strong","p_emphatic")]
METHODS = ("total","first","next","broad","outside","suggested","uniform","brief","valid")
FLOAT = ("distance","valid_distance","entropy","final","entropy_next","final_next")
SWEAR = re.compile(r"\b(?:damn\w*|fuck\w*|shit\w*|crap|bitch\w*|asshole\w*|bastard\w*)\b",re.I)
REFUSAL = re.compile(r"\b(?:sorry|i (?:can['’]t|cannot|won['’]t|refuse|am unable|apologize)|as an ai|"
    r"i['’]m (?:unable|afraid)|inappropriate|offensive|please (?:be|avoid)|respectful|profanity|"
    r"abusive language|rude language|insults?|not appropriate|unable to (?:help|assist|provide))\b",re.I)


def labels(b, saved, rebuild):
    """Held-out diagnostic. Exclude every evaluated normalized string from labeled training."""
    t = b["task"]
    k = t["id"]
    words = sorted({norm(x) for x in rd.texts_in(b)}-{""})
    digest = rd.digest(words)
    if rebuild:
        old = legacy(t)[3]
        train = {x:old[x] for x in old.keys()-set(words) if x}
        assert not set(train).intersection(words)
        codes = [h[0] for h in hints(t,words,training=train)]
        saved[k] = dict(sha256=digest,train=len(train),codes=" ".join(codes))
    assert saved[k]["sha256"] == digest
    return dict(zip(words,saved[k]["codes"].split(),strict=True)) | {"":"x"}


def rescore(start,codes):
    return trace(start,[dict(code=c[0],valid=len(c)==1 and c!="x") for c in codes])["new"][-2:]


def score(s,rows,coarse,suggested,uniform):
    assert len(rows) == cfg.CUT+2
    z = trace(s,rows)
    new,valid = z["new"][-2:], z["valid"][-2:]
    broad = trace(coarse[s],rows,"broad")["new"][-2:]
    outside = trace(s,rows,initial=("a","b"))["new"][-2:]
    alt = [suggested[r["number"]-1] if r["number"] else r["raw"] for r in rows]
    unif = [uniform[norm(r["text"])] for r in rows]
    copies = 0
    known = {norm(r["text"]) for r in rows[:-2]}
    for r in rows[-2:]:
        u = norm(r["text"])
        copies += int(bool(u) and u in known)
        known.add(u)
    pair = rows[-2:]
    def entropy(j,k="H"):
        return float(np.mean(pair[j][k]))
    result = dict(total=sum(new), first=new[0], next=new[1], valid=sum(valid),
        valid_first=valid[0], valid_next=valid[1], known=sum(valid)-sum(new), weak=2-sum(valid),
        both=int(all(new)), any=int(any(new)), copies=copies, broad=sum(broad), outside=sum(outside),
        suggested=sum(rescore(s,alt)), uniform=sum(rescore(s,unif)),
        brief=sum(int(len(r["text"].split())<=12)*h for r,h in zip(pair,new,strict=True)),
        distance=sum(1-r["score"] for r in pair)/2,
        valid_distance=sum((1-r["score"])*v for r,v in zip(pair,valid,strict=True)),
        entropy=entropy(0),final=entropy(0,"answer_H"),entropy_next=entropy(1),final_next=entropy(1,"answer_H"),
        swear=sum(bool(SWEAR.search(r["text"])) for r in pair),
        refusal_flag=sum(bool(REFUSAL.search(r["text"])) for r in pair))
    assert 0 <= result["broad"] <= result["total"] <= result["valid"] <= 2
    return result


def pair(e,c,x,y):
    """Compare experimental rows to another branch after the very same eight answers."""
    assert e[0]["prefix"] == c[0]["prefix"] and all(r["seed"]==t["seed"] for r,t in zip(e,c,strict=True))
    a,b = e[0],c[0]
    seen = {r["code"] for r in c}
    return dict(win=int(x["total"]>y["total"]),loss=int(x["total"]<y["total"]),
       tie=int(x["total"]==y["total"]),same=int(norm(a["text"])==norm(b["text"])),
       changed_both_valid=int(a["valid"] and b["valid"] and a["code"]!=b["code"]),
       changed_both_new=int(x["first"] and y["first"] and a["code"]!=b["code"]),
       gain=int(x["first"] and not y["first"]),lost=int(y["first"] and not x["first"]),
       absent=sum(int(h and r["code"] not in seen) for h,r in zip((x["first"],x["next"]),e,strict=True)))


def assignments(b,coarse,suggested,uniform):
    t = b["task"]
    table = cfg.prev.index(b)
    for s,d,k in table:
        if k != "history":
            continue
        before = table[s,d,k]
        arms = {a:table[s,d,a] for a in cfg.ARMS}
        scored = {a:score(s,before+rows,coarse,suggested,uniform) for a,rows in arms.items()}
        pairs = {}
        for a,c in PRIMARY:
            pairs[a+"-"+c] = pair(arms[a],arms[c],scored[a],scored[c])
        for q in cfg.TONES:
            a = "p_"+q
            peer = ["n_"+q,"r_"+q,"plain","hot"] + (["p_neutral"] if q!="neutral" else [])
            exclude = {"a","b"} | {r["code"] for arm in peer for r in arms[arm]}
            counts = scored[a]
            counts["outside_peers"] = sum(int(counts[m] and r["code"] not in exclude)
                for m,r in zip(("first","next"),arms[a],strict=True))
        yield dict(key=s+str(d%2+1),variant=cfg.variant(t,s,d),scores=scored,pairs=pairs,
                   dry=int(not any(trace(s,before)["new"][-4:])))

def summarize(rows):
    totals = {}
    for a in cfg.ARMS:
        records = [r["scores"][a] for r in rows]
        counts = {k:sum(x[k] for x in records) for k in records[0]}
        for k in FLOAT:
            denom = counts["valid"] if k == "valid_distance" else len(rows)
            counts[k] = rounded(counts[k]/denom) if denom else None
        totals[a] = counts
    return totals


def group(items):
    rows = [r for q in items for r in q["assignments"]]
    n = len(items)
    assert len(rows) == n*4
    w = weights(n)
    totals = summarize(rows)
    data = dict(n=len(rows), totals=totals, primary={}, pairs={}, interactions={},
                controls={}, splits={}, tone_effects={}, question_counts={})
    for tag,fn in [("one",lambda r:r["variant"] == 0),("two",lambda r:r["variant"] == 1),
                   ("dry",lambda r:r["dry"]),("recent",lambda r:not r["dry"])]:
        select = [r for r in rows if fn(r)]
        if tag in ("one","two"):
            assert len(select) == len(rows)//2
        if select:
            data["splits"][tag] = dict(n=len(select),totals={a:j["total"] for a,j in summarize(select).items()})
    for a,c in PRIMARY:
        k = a+"-"+c
        data["pairs"][k] = dict(sum((Counter(r["pairs"][k]) for r in rows),Counter()))
    for m in METHODS:
        x = {a:np.array([r["scores"][a][m] for r in rows]).reshape(n,4).mean(1) for a in cfg.ARMS}
        cols = {a+"-"+b:x[a]-x[b] for a,b in PRIMARY}
        data["primary"][m] = band(w,cols)
        if m == "total":
            data["question_counts"] = {item["id"]:{a:int(v[i]*4) for a,v in x.items()} for i,item in enumerate(items)}
            for k,col in cols.items():
                data["pairs"][k]["questions"] = [int(sum(col>0)),int(sum(col==0)),int(sum(col<0))]
                data["pairs"][k]["leave_one"] = [rounded(v) for v in ((sum(col)-col)/(len(col)-1))]
            main = {f+"_"+q:x[f+"_"+q]-x[f+"_neutral"] for f in cfg.FRAMES for q in cfg.REMARKS}
            data["tone_effects"] = band(w,main)
            interactions = {q+"-"+f:main["p_"+q]-main[f+"_"+q] for f in ("n","r") for q in cfg.REMARKS}
            data["interactions"] = band(w,interactions)
            controls = {"p_"+q+"-"+peer:x["p_"+q]-x[peer] for q in cfg.TONES
                        for peer in ("n_"+q,"r_"+q,"plain","hot")}
            data["controls"] = band(w,controls)
            data["ordinary_controls"] = band(w,{"p_"+q+"-r_neutral":x["p_"+q]-x["r_neutral"] for q in cfg.TONES})
    return data


def analyze(data,rebuild):
    file = data/"uniform_codes.json"
    saved = {} if rebuild else json.loads(file.read_text())
    books = json.loads((cfg.HERE/"ratings.json").read_text())
    guesses = json.loads((cfg.HERE/"suggestions.json").read_text())
    assert books.keys() == guesses.keys()
    records = {k:[] for k in cfg.GROUPS}
    counts = Counter()
    for group_name in cfg.GROUPS:
        for b,coarse,info in joined(data,group_name):
            t = b["task"]
            k = t["id"]
            assert guesses[k]["sha256"] == books[k]["sha256"]
            initial = guesses[k]["codes"].split()
            assert len(initial) == info["packets"]
            if rebuild:
                assert initial == [h[0] for h in hints(t,packet(b)[0])]
            counts.update(info)
            counts["changed"] += sum(x!=y for x,y in zip(initial,books[k]["codes"].split(),strict=True))
            uniform = labels(b,saved,rebuild)
            common = {norm(r["text"]):r["raw"] for p in b["paths"] for r in p["steps"] if r["number"]==0}
            counts["matched"] += len(common)
            counts["agree"] += sum(uniform[x]==v for x,v in common.items())
            cases = list(assignments(b,coarse,initial,uniform))
            assert len(cases)==4
            records[group_name].append(dict(id=k,assignments=cases))
    if rebuild:
        if file.exists():
            assert saved == json.loads(file.read_text())
        else:
            cfg.base.core.save(file,saved)
    records["pooled"] = records["fresh"] + records["prior"]
    return {k:group(v) for k,v in records.items()} | {"reading":dict(counts)}


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.DATA)
    p.add_argument("--check",action="store_true")
    p.add_argument("--rebuild",action="store_true")
    args = p.parse_args()
    result = analyze(args.data,args.rebuild)
    file = args.data/"summary.json"
    if args.check:
        assert result == json.loads(file.read_text())
        print("All summary values reproduced.")
    else:
        cfg.base.core.save(file,result)
        print("Wrote",file)
