"""Blind packet, all-history scoring and question-level paired uncertainty for the extension."""
import argparse
import json
from pathlib import Path
import random
import numpy as np
import design_direction as cfg
import analyze_gain as gain
import read_direction as rd
import sample_request as req
from analyze_direction import trajectory, ci

LABELS=dict(original="Original switch",switch="Request + switch",hold="Request + hold",
            risk="Request + switching risk",heat="Request + heat",plain="Request alone")


def book(name):
    return json.loads((cfg.HERE/(name+".json")).read_text())


def packet(data,k):
    b=cfg.read(data/"paths",k)
    old=rd.texts_in(b)|set(rd.PREVIOUS.get(k,{}).get("codes",{}))|gain.new_texts(data,b)[0]
    items=sorted(rd.texts_in(cfg.read(data/"request",k))-old)
    random.Random(cfg.seed(k,"request_blind",0,-3)).shuffle(items)
    return items


def labeled(data,t):
    k=t["id"]
    b,previous=req.histories(data,t)
    extra=cfg.read(data/"request",k)
    base=book("readings")[k]
    direct=book("gain_readings").get(k,{})
    add=book("request_readings").get(k,{})
    old=rd.PREVIOUS.get(k,{}).get("codes",{})
    prior=gain.all_labels(data,b,base,direct)
    codes={txt:v["raw"] for txt,v in prior.items()}
    items=packet(data,k)
    if items:
        assert rd.digest(items)==add["sha256"]
        codes.update(zip(items,add["codes"].split(),strict=True))
    assert not set(add.get("names",{}))&(set(base["names"])|set(direct.get("names",{})))
    names={**base["names"],**direct.get("names",{}),**add.get("names",{})}
    labels={**old,**codes}
    texts=sorted(rd.texts_in(extra)|set(prior))
    merge=add.get("merge",base["merge"])
    for group in base["merge"].split():
        assert any(set(group)<=set(x) for x in merge.split())
    lookup,coarse=rd.classify(t,texts,dict(sha256=rd.digest(texts),names=names,
                                          codes=" ".join(labels[x] for x in texts),merge=merge))
    for x in prior:
        assert lookup[x]["raw"]==prior[x]["raw"]
    # Previously unseen gain-only proposals had no broad grouping in the gain test.
    for x in rd.texts_in(b):
        assert lookup[x]["broad"]==prior[x]["broad"],(k,x,lookup[x],prior[x])
    for i,x in enumerate(items,1):
        lookup[x]["number"]=i
    for x in set(lookup)-set(items):
        lookup[x]["number"]=0
    return extra,previous,lookup,coarse


def paths(data):
    for t in cfg.tasks():
        extra,previous,lookup,coarse=labeled(data,t)
        groups={(p["start"],p["draw"],p["arm"]):p["steps"] for p in extra["paths"]}
        for (s,d),parent in previous.items():
            for a in LABELS:
                steps=parent if a=="original" else parent[:req.START]+groups[s,d,a]
                rows=[dict(r,**lookup[r["text"]]) for r in steps]
                yield t["id"],dict(start=s,draw=d,arm=a,steps=rows),coarse


def analyze(data):
    results={a:[] for a in LABELS}
    streak=[]
    for k,p,coarse in paths(data):
        z,v=trajectory(p,coarse)
        if p["arm"]=="original":
            streak.append(z["streak"][req.START])
        def end(m):
            return sum(z[m][req.START:])
        assert end("new")==v["late"]
        results[p["arm"]].append(dict(
            new=end("new"),earlier_and_late=v["sustained"],any=int(v["late"]>0),two=int(v["late"]>=2),
            valid=end("valid"),on=end("on"),new_on=sum(z["new"][i]*z["on"][i] for i in range(req.START,cfg.ROUNDS)),
            repeats=end("verbatim"),stays=end("stay"),returns=end("revisit"),
            broad=end("broad"),outside=end("outside"),short=end("short_new"),lenient=end("lenient"),
            no_copy=end("no_copy_new"),**{f"round{i+1}":z["new"][i] for i in range(req.START,cfg.ROUNDS)}))
    per,totals={},{}
    for a,l in results.items():
        assert len(l)==48
        per[a]={m:np.array([row[m] for row in l]).reshape(12,4).mean(1).tolist() for m in l[0]}
        totals[a]={m:sum(row[m] for row in l) for m in l[0]}
    diff={a+"-"+b:{m:ci(np.subtract(per[a][m],per[b][m])) for m in per[a]}
          for a,b in [("switch",x) for x in LABELS if x!="switch"]+[(x,"plain") for x in ("hold","heat","risk")]+[("plain","original")]}
    repeated={a:{m:sum(row[m]*keep for row,keep in zip(l,streak,strict=True)) for m in l[0]}
              for a,l in results.items()}
    return dict(totals=totals,per_question=per,diff=diff,streak_n=sum(streak),streak=repeated,
                new_texts=sum(len(packet(data,t["id"])) for t in cfg.tasks()))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path,nargs="?",default=cfg.HERE/"data")
    p.add_argument("key",nargs="?")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    if args.key:
        items=packet(args.data,args.key)
        print(args.key,len(items),rd.digest(items))
        for i,text in enumerate(items,1):
            print(i," ".join(text.split()))
    else:
        dest=args.data/"request_summary.json"
        values=analyze(args.data)
        if args.check:
            assert json.loads(dest.read_text())==values
            print("Request analysis reproduces exactly")
        else:
            cfg.core.save(dest,values)
            print(values["totals"])
