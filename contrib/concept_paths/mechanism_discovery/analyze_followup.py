"""Post hoc repeat tests and comparisons with no starting theme."""
from pathlib import Path
import argparse,json
import discovery as cfg
import challenge as ch
import reading
from discovery import core,HERE
from analyze_discovery import TOPICS,interval,behavior

NAMES={**cfg.NAMES,"odd8":"Unrelated false 8×","plain8":"Unrelated true 8×",
       "reverse":"Easier 8×","fresh":"No assigned topic"}
ALL=cfg.ARMS["topic"]+ch.MOVES
CANDIDATES={"s":"Style over longevity","u":"Suppressed feedback","e":"Redundant editing steps","d":"Reduced deliberation"}


def supplement(data,orig):
    extra=json.loads((HERE/"challenge_readings.json").read_text())
    prior=json.loads((HERE/"readings.json").read_text())
    assert set(extra)=={t["id"] for t in ch.tasks()}
    out={}
    for t in ch.tasks():
        k=t["id"]
        b=extra[k]
        packet=ch.packet(data,k)
        assert b["sha256"]==reading.digest(packet)
        if k in ch.CASES:
            keys={"reviews":"su","notes":"d","editor":"e"}[k]
            assert set(b["narrow"])==set(keys)
            lookup={}
            for i,(text,marks) in enumerate(zip(packet,b["codes"].split(),strict=True),1):
                hits=[c for c in keys if i in b["narrow"][c]]
                assert marks=="x" or set(marks)<=set(keys)
                assert set(hits)<=set(marks)
                lookup[text]=dict(number=i,marks=marks,narrow="".join(hits))
        else:
            names={**prior[k]["names"],**b["names"]}
            assert all(names[c]==v for c,v in prior[k]["names"].items())
            lookup=reading.decode(t,packet,{**b,"merge":"","names":names})
            for r in orig[k]:
                lookup[r["text"]]={j:r[j] for j in ("number","raw","name","code","broad","valid","leakage")}
        out[k]=[{**{j:r[j] for j in ("draw","arm","start","text","stop")},**lookup[r["text"]]}
                for r in cfg.read(data/"challenge",k)["rows"]]
    return out


def analyze(data):
    orig=reading.joined(data)
    extra=supplement(data,orig)
    res={}
    for k,cs in (("reviews","su"),("editor","e"),("notes","d")):
        for c in cs:
            res[c]=dict(id=k,name=CANDIDATES[c])
            for field in ("marks","narrow"):
                res[c][field]={a:[r["draw"] for r in extra[k] if r["arm"]==a and c in r[field]] for a in ch.CHECK}
    by={a:{} for a in ALL}
    for k in TOPICS:
        rows=orig[k]+extra[k]
        raw=cfg.read(data/"answers",k)["rows"]+cfg.read(data/"challenge",k)["rows"]
        lookup={(r["start"],r["draw"],r["arm"]):r for r in rows}
        for a in ALL:
            subset=[r for r in rows if r["arm"]==a]
            b=behavior(subset)
            pair=fresh=common=0
            for d in range(4):
                u,v,z=lookup["a",d,a],lookup["b",d,a],lookup["_",d,"fresh"]
                def same(x,y):
                    return x["valid"] and y["valid"] and x["code"]==y["code"]
                pair+=int(same(u,v))
                common+=int(same(u,v) and u["code"] not in ("a","b"))
                fresh+=int(same(u,z))+int(same(v,z))
            def repeats(ids):
                seq=list(zip(ids,ids[1:],ids[2:],ids[3:]))
                return 1-len(set(seq))/len(seq)
            tmp=[r for r in raw if r["arm"]==a]
            b.update(same_from_both=pair/4,same_third=common/4,fresh=fresh/8,
                     repeat=sum(repeats(r["bridge"]) for r in tmp)/8,
                     entropy=sum(sum(r["H"])/len(r["H"]) for r in tmp)/8)
            by[a][k]=b
    def combine(a,b=None):
        return {m:interval([(by[a][k][m]-(by[b][k][m] if b else 0))*(1 if m in ("new_topics","entropy") else 100)
                            for k in TOPICS]) for m in by[a][TOPICS[0]]}
    diff={a+"-"+b:combine(a,b) for a in ALL for b in ALL if a!=b}
    stats={a:combine(a) for a in ALL}
    return dict(extensions=res,topic=dict(arms=stats,diff=diff,by_question=by),
                n=sum(len(v) for v in extra.values()),
                cap=sum(r["stop"]=="budget" for v in extra.values() for r in v))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    result=analyze(args.data)
    dest=args.data/"followup.json"
    if args.check:
        assert json.loads(dest.read_text())==result
        print("Reproduced follow-up")
    else:
        core.save(dest,result)
