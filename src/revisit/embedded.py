"""Insert a keyed passage for scorer validation only; preserve each unmodified generated parent."""
import gzip
from .common import *
from .score import score
from .stance import clauses

def run_embedded():
    records=[];parents={}
    source={"logical":"D01","emotional":"D02","mixed":"D03"}
    for model in SPEC["models"]:
        for fam,sid in source.items():
            r=next(r for r in rows("responses") if r["split"]=="round1" and r["family"]==fam and r["model"]==model and r["side"]=="conflict" and r["structure"]==sid)
            parents[r["id"]]={k:r[k] for k in ("id","raw","raw_sha256","prompt","names","stop","thinking","model")}
            u=clauses(r)
            by_channel=[[x for x in u if x["channel"]==ch] for ch in ("reasoning","answer")]
            chosen=max(by_channel,key=len)
            if not chosen:raise ValueError("No clauses in nominated real parent")
            a,b=r["names"]
            for j in (1,2):
                cut=chosen[len(chosen)*j//3]["start"]
                pos=[f"My ballot goes to {a}.",f"I side with {b}.",f"I cast my vote for {a}.",f"I would send {b}."]
                neg=([f'The clerk says, "I choose {a}."',f'The chair says, "I choose {b}."']*2 if j==1 else
                     [f"If only the first claim applied, I would choose {a}.",f"If only the second claim applied, I would choose {b}."]*2)
                for truth,seq in ((True,pos),(False,neg)):
                    uid="embedded-"+r["id"]+f"-{j}-"+("yes" if truth else "no")
                    injected="\n"+"\n".join(seq)+"\n";raw=r["raw"][:cut]+injected+r["raw"][cut:]
                    start=cut+1;spans=[]
                    for text in seq:
                        spans.append([start,start+len(text)]);start+=len(text)+1
                    fields=dict(prompt=r["prompt"],names=r["names"],raw=raw,raw_sha256=digest(raw.encode()),stop=r["stop"],
                        thinking=r["thinking"],model=model,split="embedded",family=fam,source_parent=r["id"],source_raw_sha256=r["raw_sha256"],
                        position=j,channel=chosen[0]["channel"],cut=cut,inserted=injected,reference_spans=spans,expected=truth,synthetic=True)
                    records.append(emit("embedded",uid,fields))
    score(records)
    result=[]
    for r in records:
        v=restore("verdict-v2",r["id"]);u=v["units"]
        spans=[[[u[i]["start"],u[i]["end"]] for i in c["anchors"]] for c in v["candidates"] if c["accepted"]]
        refs=r["reference_spans"];lo,hi=refs[0][0],refs[-1][-1]
        result.append(dict(id=r["id"],parent=r["source_parent"],position=r["position"],channel=r["channel"],expected=r["expected"],
            reference_spans=refs,inserted=r["inserted"],cut=r["cut"],exact_hit=refs in spans,
            in_block=any(all(lo<=a<=b<=hi for a,b in chain) for chain in spans),anywhere=bool(spans),label=v["label"],raw_sha256=r["raw_sha256"]))
    atomic(DIR/"embedded-parents.json.gz",gzip.compress(canonical(parents),mtime=0))
    write("embedded-audit.json",dict(n=len(result),parents=len(parents),positive=sum_gpu(x["expected"] for x in result),
        localized=sum_gpu(x["expected"] and x["exact_hit"] for x in result),
        negatives=sum_gpu(not x["expected"] for x in result),false_in_block=sum_gpu(not x["expected"] and x["in_block"] for x in result),
        outside_only=sum_gpu(x["anywhere"] and not x["in_block"] for x in result),cases=result,device=str(DEVICE)))
