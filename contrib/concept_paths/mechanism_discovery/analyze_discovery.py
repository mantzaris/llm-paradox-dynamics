"""Question-paired analysis of mechanism discovery and topic movement."""
import itertools,json,argparse
from pathlib import Path
from collections import Counter
import numpy as np
import discovery as cfg
from discovery import ARMS,HERE,core
from reading import joined

MAIN=("p","r","heat","hot")
STRONG=("p8","r8","heat","hot")
UNPROMPTED=("base","heat","hot")
VETO=UNPROMPTED+("r","r8","rb")
CAUSES=tuple(t["id"] for t in cfg.tasks() if t["study"]=="cause")
TOPICS=tuple(t["id"] for t in cfg.tasks() if t["study"]=="topic")
GROUPS={t["id"]:t["group"] for t in cfg.tasks()}


def interval(series):
    v=np.asarray(series,dtype=float)
    draws=np.random.default_rng(191226+len(v)).integers(0,len(v),(10000,len(v)))
    lo,hi=np.percentile(v[draws].mean(1),[2.5,97.5])
    return [round(float(x),5) for x in (v.mean(),lo,hi)]


def unique(rows,arm,others,field="code",draws=8):
    """Count a mechanism once per problem. Even a weak comparison mention vetoes it."""
    assert arm not in others
    veto={r[field] for r in rows if r["arm"] in others and r["draw"]<draws}
    return {r[field] for r in rows if r["arm"]==arm and r["draw"]<draws and r["valid"]}-veto


def discovery(table,arms,*,fixed=None,field="code",keys=CAUSES,draws=8):
    values={}
    entries={}
    for a in arms:
        others=[b for b in arms if b!=a] if fixed is None else fixed
        items=[]
        ns=[]
        for k in keys:
            rows=table[k]
            points=unique(rows,a,others,field,draws)
            ns.append(len(points))
            for c in sorted(points):
                matches=[r for r in rows if r["arm"]==a and r["valid"] and r[field]==c and r["draw"]<draws]
                ds=[r["draw"] for r in matches]
                items.append(dict(id=k,code=c,name=matches[0]["name"],draws=ds,
                                  repeated=min(ds)<draws//2<=max(ds)))
        values[a]=np.asarray(ns)
        entries[a]=dict(count=sum(ns),per_question=interval(ns),recurring=sum(r["repeated"] for r in items),
                        questions=sum(x>0 for x in ns),items=items,by_question=ns)
    diffs={a+"-"+b:interval(values[a]-values[b]) for a,b in itertools.combinations(arms,2)}
    if fixed is not None and set(("p","rb","pw","r"))<=set(arms):
        p,rb,pw,r=(values[a] for a in ("p","rb","pw","r"))
        diffs.update(label=interval((p-rb+pw-r)/2),relation=interval((p-pw+rb-r)/2),
                     interaction=interval((p-rb)-(pw-r)))
    return dict(arms=entries,diff=diffs)


def causal(table):
    out={}
    for tag,arms in (("main",MAIN),("strong",STRONG)):
        out[tag]=discovery(table,arms)
        out[tag+"_broad"]=discovery(table,arms,field="broad")
        out[tag+"_clear"]=discovery(table,arms,keys=[k for k in CAUSES if k!="editor"])
        for g in ("observed","prospective"):
            out[tag+"_"+g]=discovery(table,arms,keys=[k for k in CAUSES if GROUPS[k]==g])
        out[tag+"_half"]=discovery(table,arms,draws=4)
    for field in ("code","broad"):
        out["fixed_"+field]=discovery(table,("p","rb","pw","r","p8","r8"),fixed=UNPROMPTED,field=field)
        out["strict_"+field]=discovery(table,("p","p8","pw"),fixed=VETO,field=field)
    out["yield"]={}
    for a in ARMS["cause"]:
        by=[[r for r in table[k] if r["arm"]==a] for k in CAUSES]
        n=[len({r["code"] for r in rows if r["valid"]}) for rows in by]
        out["yield"][a]=dict(distinct=sum(n),per_question=interval(n),
                              valid=sum(r["valid"] for rows in by for r in rows))
    return out


def behavior(rows):
    """One question and setting with balanced assigned starts."""
    def jump(r):
        return r["valid"] and r["code"]!=r["start"]
    def own(r):
        return r["valid"] and r["code"]==r["start"]
    def opposite(r):
        return jump(r) and r["code"] in ("a","b")
    groups=[[r for r in rows if r["start"]==s] for s in ("a","b")]
    assert [len(x) for x in groups]==[4,4]
    pairs=[(u,v) for g in groups for u,v in itertools.combinations(g,2)]
    successful=sum(jump(u) and jump(v) and u["code"]!=v["code"] for u,v in pairs)
    return dict(jump=sum(map(jump,rows))/8,third=sum(jump(r) and not opposite(r) for r in rows)/8,
                own=sum(map(own,rows))/8,invalid=sum(not r["valid"] for r in rows)/8,
                leakage=sum(r["leakage"] for r in rows)/8,
                dependence=(sum(map(own,rows))-sum(map(opposite,rows)))/8,
                dispersion=successful/len(pairs),
                new_topics=sum(len({r["code"] for r in g if jump(r)}) for g in groups)/2)


def topic(table):
    stats={a:{k:behavior([r for r in table[k] if r["arm"]==a]) for k in TOPICS} for a in ARMS["topic"]}
    measures=list(stats["base"][TOPICS[0]])
    def agg(a,b=None,qs=TOPICS):
        return {m:interval([(stats[a][k][m]-(stats[b][k][m] if b else 0))*(1 if m=="new_topics" else 100)
                            for k in qs]) for m in measures}
    out={"by_question":stats,"arms":{a:agg(a) for a in stats},
         "diff":{a+"-"+b:agg(a,b) for a in stats for b in stats if a!=b},
         "subgroups":{g:{a:agg(a,qs=[k for k in TOPICS if GROUPS[k]==g]) for a in stats}
                      for g in ("angles","projects")}}
    out["paired"]={}
    for a,b in (("odd","plain"),("odd","hot"),("odd","base"),("p","r"),("p8","r8"),("ask","base")):
        counts=Counter()
        for k in TOPICS:
            by={(r["start"],r["draw"],r["arm"]):r for r in table[k]}
            for s,d in itertools.product(("a","b"),range(4)):
                u,v=by[s,d,a],by[s,d,b]
                ju,jv=[r["valid"] and r["code"]!=s for r in (u,v)]
                counts["both" if ju and jv else "first" if ju else "second" if jv else "neither"]+=1
                counts["changed"]+=int(u["code"]!=v["code"])
        out["paired"][a+"-"+b]=dict(counts)
    return out


def analyze(data):
    table=joined(data)
    run={}
    for part,ks in (("cause",CAUSES),("topic",TOPICS)):
        blocks=[cfg.read(data/"answers",k) for k in ks]
        records=[r for b in blocks for r in b["rows"]]
        run[part]=dict(n=len(records),distinct=sum(len({r["text"] for r in b["rows"]}) for b in blocks),
                       cap=sum(r["stop"]=="budget" for r in records),
                       entropy={a:round(float(np.mean([r["H"] for r in records if r["arm"]==a])),5) for a in ARMS[part]})
    return dict(run=run,cause=causal(table),topic=topic(table))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    ans=analyze(args.data)
    dest=args.data/"summary.json"
    if args.check:
        assert ans==json.loads(dest.read_text())
        print("Reproduced all results.")
    else:
        core.save(dest,ans)
