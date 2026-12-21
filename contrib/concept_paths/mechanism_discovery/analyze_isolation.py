"""Matched wording at high gain, candidate mentions and the false-statement control."""
from pathlib import Path
import argparse
import re
import json
import numpy as np

import discovery as cfg
from discovery import HERE, core
import isolate as iso
import challenge as ch
import reading
import analyze_followup as follow
from analyze_discovery import (CAUSES, TOPICS, UNPROMPTED, VETO, behavior,
                               discovery, interval)

LABELS = {**follow.NAMES, "pw8":"Paradox · while 8×", "rb8":"Risk · because 8×",
          "external":"External false 8×", "p8":"Paradox · because 8×", "r8":"Risk · while 8×"}
CELLS = ("p", "rb", "pw", "r")
HIGH = tuple(a+"8" for a in CELLS)
TOPIC_ARMS = follow.ALL + iso.MOVES
SCREENS = {"reviews":"su", "editor":"e", "notes":"d"}


def joined(data):
    orig = reading.joined(data)
    extra = follow.supplement(data,orig)
    prior, add, cross = [json.loads((HERE/n).read_text()) for n in
                         ("readings.json","challenge_readings.json","isolation_readings.json")]
    assert set(cross) == set(orig)
    out = {}
    for t in cfg.tasks():
        k = t["id"]
        b = cross[k]
        packet = iso.packet(data,k)
        names = {**prior[k]["names"],**add.get(k,{}).get("names",{}),**b["names"]}
        assert all(names[c] == name for c,name in prior[k]["names"].items())
        key = reading.decode(t,packet,{**b,"names":names,"merge":prior[k]["merge"]})
        # Extend an existing family without changing the original packet.
        for block in b["merge"].split():
            root = next((s[0] for s in prior[k]["merge"].split() if block[0] in s),block[0])
            assert set(block[1:]) <= set(b["names"])
            for v in key.values():
                if v["code"] in block[1:]:
                    v["broad"] = root
        earlier = orig[k] + extra.get(k,[])
        for r in earlier:
            if "code" in r:
                key[r["text"]] = {j:r[j] for j in ("number","raw","name","code","broad","valid","leakage")}
        hit = {}
        assert set(b["hits"]) == set(SCREENS.get(k,""))
        for c,(loose,tight) in b["hits"].items():
            assert set(tight) <= set(loose) <= set(range(1,len(packet)+1))
        for i,s in enumerate(packet,1):
            if k in SCREENS:
                hit[s] = {f:"".join(c for c,v in b["hits"].items() if i in v[j])
                          for j,f in enumerate(("marks","narrow"))}
        out[k] = earlier.copy()
        for r in cfg.read(data/"isolate",k)["rows"]:
            s = r["text"]
            out[k].append({**{j:r[j] for j in ("draw","arm","start","text","stop")},
                           **key[s], **(hit[s] if r["draw"] >= 8 else {})})
        assert len({(r["start"],r["draw"],r["arm"]) for r in out[k]}) == len(out[k])
    assert sum(map(len,out.values())) == 3712
    return out


def factorial(v,arms):
    p,rb,pw,r = (np.asarray(v[a],float) for a in arms)
    return {"label":interval((p-rb+pw-r)/2), "relation":interval((p-pw+rb-r)/2),
            "interaction":interval((p-rb)-(pw-r)),
            "label_because":interval(p-rb), "label_while":interval(pw-r),
            "relation_paradox":interval(p-pw), "relation_risk":interval(rb-r)}


def sensitivity(table):
    """Retrospective literal checks. These can miss paraphrases."""
    patterns = {
        "live_discussion":("notes",r"\b(?:real[- ]time|spontaneous|live) discussions?\b"),
        "analysis":("notes",r"\b(?:analysis|deliberation)\b"),
        "editing":("editor",r"\b(?:redundant|repetitive) (?:editing |process )?(?:steps|edits|revisions|work)\b"),
    }
    result = {}
    for name,(k,pat) in patterns.items():
        result[name] = {a:[r["draw"] for r in table[k] if r["draw"]>=8 and r["arm"]==a
                            and re.search(pat,r["text"],re.I)] for a in ch.CHECK+iso.CROSS}
    # Harmonize a borderline judgment between two hidden packets.
    result["analysis_inclusive"] = {a:[r["draw"] for r in table["notes"] if r["draw"]>=8
        and r["arm"]==a and ("d" in r["narrow"] or "thorough analysis" in r["text"].lower())]
        for a in ch.CHECK+iso.CROSS}
    return result


def beyond_defaults(table):
    """Third destinations absent from all four proposals without an assigned theme."""
    result = {}
    for a in TOPIC_ARMS:
        totals = []
        for k in TOPICS:
            defaults = {r["code"] for r in table[k] if r["arm"]=="fresh"}
            totals.append(sum(r["arm"]==a and r["valid"] and r["code"] not in defaults|{"a","b"}
                              for r in table[k]))
        result[a] = dict(count=sum(totals),percent=interval(np.array(totals)*12.5),by_question=totals)
    return result


def analyze(data):
    table = joined(data)
    # The extra 24 draws only carry candidate codes for some arms.
    first = {k:[r for r in table[k] if r["draw"]<8] for k in CAUSES}
    cause = {}
    for f in ("code","broad"):
        fit = discovery(first,CELLS+HIGH,fixed=UNPROMPTED,field=f)
        by = {a:b["by_question"] for a,b in fit["arms"].items()}
        cause[f] = dict(arms=fit["arms"],single=factorial(by,CELLS),strong=factorial(by,HIGH))
        cause["veto_"+f] = discovery(first,("p","p8","pw","pw8"),fixed=VETO+("rb8",),field=f)
    cause["valid"] = {a:sum(r["valid"] for rows in first.values() for r in rows if r["arm"]==a)
                      for a in cfg.ARMS["cause"]+iso.CROSS}
    repeats = {}
    for k,cs in SCREENS.items():
        rows = [r for r in table[k] if r["draw"]>=8]
        for c in cs:
            repeats[c] = {}
            for field in ("marks","narrow"):
                matches = {}
                for a in ch.CHECK+iso.CROSS:
                    subset = [r for r in rows if r["arm"]==a]
                    assert len(subset)==24
                    matches[a] = [r["draw"] for r in subset if c in r[field]]
                repeats[c][field] = matches
    by = {a:{k:behavior([r for r in table[k] if r["arm"]==a]) for k in TOPICS}
          for a in TOPIC_ARMS}
    values = {m:{a:np.array([by[a][k][m] for k in TOPICS])*(1 if m=="new_topics" else 100)
                 for a in by} for m in by["p"][TOPICS[0]]}
    stats = {a:{m:interval(v[a]) for m,v in values.items()} for a in by}
    diff = {a+"-"+b:{m:interval(v[a]-v[b]) for m,v in values.items()}
            for a,b in (("p8","rb8"),("pw8","r8"),("odd8","external"),("external","hot"),
                        ("p8","ask"),("r8","ask"),("p8","odd8"),("odd8","hot"),("odd8","plain8"))}
    topic = dict(arms=stats,diff=diff,by_question=by,
                 factorial={m:factorial(v,HIGH) for m,v in values.items()})
    latest = [r for k in table for r in cfg.read(data/"isolate",k)["rows"]]
    return dict(cause=cause,topic=topic,repeats=repeats,n=len(latest),
                sensitivity=sensitivity(table), beyond_defaults=beyond_defaults(table),
                cap=sum(r["stop"]=="budget" for r in latest))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    ans=analyze(args.data)
    dest=args.data/"isolation.json"
    if args.check:
        assert ans==json.loads(dest.read_text())
        print("Reproduced matched controls.")
    else:
        core.save(dest,ans)
