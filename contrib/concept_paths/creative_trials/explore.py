"""Build the self-contained, final-answer-only comparison viewer."""
import argparse,json
from pathlib import Path
import trial as cfg
from trial import HERE, ARMS, DRAWS
import blind, machines as sim, crossover as x, validate, analyze_trials as an


def dataset(data):
    import full_batch
    orig,new,votes,_=full_batch.read(data)
    s=json.loads((data/"summary.json").read_text())
    ext=json.loads((data/"matched"/"summary.json").read_text())
    machine=validate.records(data,"machines")
    reviews={**s["per_task"]["uses"],**s["per_task"]["causes"]}
    warm=json.loads((data/"warm_review.json").read_text())["per_task"]
    notes={}
    for family,file in [("Uses","functions.json"),("Hypotheses","causes.json")]:
        labels=json.loads((HERE/file).read_text())
        for k,texts in blind.blinded(data,family).items():
            notes[k]=dict(zip(texts,labels[k],strict=True))
    tasks={}
    for k,b in orig.items():
        task=b["task"]
        record=dict(title=task["question"],sub=task["family"]+" · "+k,anchor=task["anchor"],
                    primary={},extra={},review=reviews.get(k,{}),warm=warm.get(k,{}))
        def row(r,screened):
            a=r["arm"]
            v=votes[k][r["text"]]
            audit=notes[k][r["text"]] if screened and k in notes and a in blind.REVIEW else None
            if not screened and k in warm and a in ("base","p8"):
                audit=[warm[k][a]["labels"][r["draw"]],"Additional shuffled reading at answer temperature 1.1."]
            return [r["text"],an.linked(r,v),audit,(v[0]>0)!=(v[1]>0)]
        for a in ARMS:
            record["primary"][a]=[row(r,True) for r in b["rows"] if r["arm"]==a]
        for a in x.CROSS[:-1]:
            record["extra"][a]=[row(r,False) for r in new[k] if r["arm"]==a]
        tasks[k]=record
    machines={}
    for k,b in machine.items():
        t=b["task"]
        record=dict(title=t["event"].capitalize()+" → "+t["goal"],sub=k,anchor=sim.decode(t,t["default"]),
                    info=t["prompt"])
        for ed in sim.EDITIONS:
            record[ed]={}
            ref={tuple(r[ed]["path"]) for r in b["rows"] if r["arm"]=="ref"}
            for a in ARMS:
                values=[]
                for r in b["rows"]:
                    if a!=r["arm"]:
                        continue
                    p=r[ed]["path"]
                    tag="Usual route" if p==t["default"] else ("Reference" if a=="ref" else
                        ("In heat pool" if tuple(p) in ref else "Outside heat pool"))
                    values.append([sim.decode(t,p),tag,r[ed]["letters"]])
                record[ed][a]=values
        machines[k]=record
    modes={}
    for ed in ["open","cool","warm","blocked","stock"]:
        source=ext if ed in ("cool","warm") else s
        def numbers(chunk):
            return {a:[v["groups"],v["new"]] for a,v in chunk.items()}
        modes[ed]=dict(macro=numbers(source[ed]),detail={k:numbers(v) for k,v in source["per_task"][ed].items()})
    return dict(tasks=tasks,machines=machines,modes=modes,arms=cfg.NAMES)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--data",type=Path,default=HERE/"data")
    args=p.parse_args()
    raw=json.dumps(dataset(args.data),ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    args.output.write_text((HERE/"reader.html").read_text().replace("__DATA__",raw))


if __name__=="__main__":
    main()
