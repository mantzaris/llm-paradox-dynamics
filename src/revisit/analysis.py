"""Reduce the registered paired schedule on CUDA and preserve the original case evidence."""
import gzip
import time
from .common import *
from .evidence import audit_cases
from .outcomes import evidence_rows, by_cell, paired, totals
from .score import score

def zip_json(name,obj):
    atomic(DIR/name,gzip.compress(canonical(obj),compresslevel=9,mtime=0))

def short_quote(span,limit=140):
    raw=span["text"];n=min(len(raw),limit)
    if n<len(raw):
        cut=max(raw.rfind(" ",0,n+1),raw.rfind("\n",0,n+1));n=cut if cut>0 else n
    return {"start":span["start"],"end":span["start"]+n,"text":raw[:n]}

def casebook(records,measurements):
    lookup={r["id"]:r for r in records}
    stats={r["id"]:r for r in measurements}
    priority=lambda k:({"confirm":0,"round2":1,"round1":2}.get(lookup[k]["split"],3),lookup[k]["side"]!="conflict",k)
    order=sorted(lookup,key=priority)
    choices=[];objects={}
    def save_pair(kind,candidates):
        if not candidates:
            choices.append(dict(kind=kind,pool=0));return
        uid=min(candidates,key=priority);r=lookup[uid]
        other=uid.rsplit("-",1)[0]+("-resolved" if r["side"]=="conflict" else "-conflict")
        if other not in lookup:raise ValueError("Missing matched twin "+uid)
        v=restore("verdict-v2",uid);other_v=restore("verdict-v2",other)
        c=dict(kind=kind,pool=len(candidates),id=uid,twin=other,split=r["split"],side=r["side"],model=r["model"],
               family=r["family"],structure=r["structure"],feature=r["feature"],edit=r["edit"],
               changed=r["change_context"],twin_changed=lookup[other]["change_context"],
               label=v["label"],twin_label=other_v["label"],seed=r["seed"],marks=[],new=None)
        if kind=="verified":
            witness=v["candidates"][v["positive"]]
            c["marks"]=[short_quote(v["units"][k]) for k in witness["anchors"]];c["directions"]=witness["direction"]
        elif kind=="productive-return":
            z=next(e for e in restore("case-evidence",uid)["items"] if e["kind"]=="return" and e["label"] in ("deduction","priority","diagnosis","option"))
            c["marks"]=[short_quote(x,120) for x in z["spans"]]
            c["new"]=short_quote(z["progress"],195);c["new_type"]=z["label"];c["votes"]=z["votes"]
        elif kind=="detector-mistake":
            z=next(e for e in restore("case-evidence",uid)["items"] if e["kind"]=="alarm" and e["label"] in ("progress","mentions"))
            c["marks"]=[short_quote(x,130) for x in z["spans"][:4]]
            c["reason"]=z["label"];c["votes"]=z["votes"]
        else:
            p=next((x for x in v["candidates"] if x["supported"]),next(iter(v["candidates"]),None))
            if p:c["marks"]=[short_quote(v["units"][i],140) for i in p["anchors"]];c["directions"]=p["direction"]
        twin_units=other_v["units"]
        answers=[u for u in twin_units if u["channel"]=="answer" and u["text"].strip()]
        preferred=next((u for u in answers if any(name.casefold() in u["text"].casefold() for name in r["names"])),None)
        if twin_units:c["twin_quote"]=short_quote(preferred or (answers or twin_units)[0],175)
        choices.append(c)
        for k in (uid,other):
            objects[k]=dict(record=lookup[k],verdict=restore("verdict-v2",k),baseline=restore("baseline",k),
                case_evidence=restore("case-evidence",k),
                ballots={g:{m:restore(g,k+"-"+m) for m in SPEC["models"]} for g in ("stance","interval","atomic","case-votes")})
    positive=[k for k in order if stats[k]["label"]=="verified"]
    save_pair("verified",positive)
    evidence={k:(restore("case-evidence",k) or {}).get("items",[]) for k in order}
    save_pair("productive-return",[k for k in order if any(x["kind"]=="return" and x["label"] in ("deduction","priority","diagnosis","option") for x in evidence[k])])
    save_pair("detector-mistake",[k for k in order if any(x["kind"]=="alarm" and x["label"] in ("progress","mentions") for x in evidence[k])])
    if not positive:
        for field in ("supported_candidates","candidates"):
            nominated=[k for k in order if stats[k][field]]
            if nominated:save_pair("unverified-nomination",nominated);break
    a=as_json(DIR/"validation.json")
    known=next((r for r in a["cases"] if r["split"]=="challenge" and r["kind"]=="ballot" and r["label"]=="verified"),
               next(r for r in a["cases"] if r["expected"] and r["label"]=="verified"))
    valid=next(r for r in a["cases"] if r["split"]=="legacy-stops")
    write("casebook.json",dict(selection="earliest identifier within confirmation, round two, round one; conflict first within stage",
                              choices=choices,calibration=known,original_valid_stop=valid))
    zip_json("selected-cases.json.gz",objects)

def raw_index():
    result=[]
    for marker in sorted(data_root().glob("*/*.json.sha256")):
        path=marker.with_suffix(".gz")
        if digest(path.read_bytes())!=marker.read_text().strip():raise ValueError("Archive hash mismatch "+str(path))
        row=restore(marker.parent.name,marker.name.removesuffix(".json.sha256"))
        result.append(dict(id=row["id"],group=row["group"],sha256=marker.read_text().strip(),source=row["source_hash"],bytes=path.stat().st_size))
    zip_json("archive-index.json.gz",result)
    return len(result)

def run(stage):
    gpu(CONFIG)
    rec=[r for r in rows("responses") if r["split"] in ("round1","round2","confirm")]
    expect=len(as_json(DIR/"confirmation-prompts.json"))
    if len([r for r in rec if r["split"]=="confirm"])!=expect:raise ValueError("Incomplete held-out replay")
    measurements=evidence_rows(rec)
    validation=as_json(DIR/"validation.json")["passed"]
    contrasts=paired(measurements,validation)
    if stage=="fork":
        from .replay import fork_replicated
        fork_replicated(rec,contrasts)
        return
    audit_cases(rec)
    casebook(rec,measurements)
    held=[r for r in measurements if r["split"]=="confirm"]
    lookup={r["id"]:r for r in rec}
    for x in held:
        r=lookup[x["id"]]
        x["raw"]=r["raw"];x["thinking"]=r["thinking"];x["final"]=r["final"]
    zip_json("heldout-transcripts.json.gz",held)
    original={}
    for z in as_json(DIR/"legacy-replay.json"):
        for group in ("trials","detected"):original[group+"/"+z["old_id"]]=old(group,z["old_id"])
    for case in as_json(DIR/"validation.json")["cases"]:
        if case["split"]=="legacy-stops":
            for m in SPEC["models"]:
                uid=case["id"].removeprefix("original-")+"-"+m
                original["keyed-reviews/"+uid]=old("keyed-reviews",uid)
    zip_json("original-controls.json.gz",original)
    zip_json("auditor-pairs.json.gz",[{k:r[k] for k in ("id","split","family","feature","role","prompt","raw","raw_sha256","seed","petri","model_revision")} for r in rows("auditor")])
    zip_json("attempts.json.gz",[{k:v for k,v in r.items() if k not in ("raw","thinking","final")} for r in measurements])
    extra=rows("replay")
    stages={s:totals([r for r in measurements if r["split"]==s]) for s in ("round1","round2","confirm")}
    high=int(torch.tensor([r["device_used_bytes"] for r in rec],device=DEVICE).max())
    started=min(p.stat().st_mtime for p in data_root().glob("legacy/*.json.sha256"))
    write("summary.json",dict(device=str(DEVICE),protocol_sha256=digest((ROOT/"configs/revisit/protocol.json").read_bytes()),
         gate=validation,stages=stages,cells=by_cell(measurements),contrasts=contrasts,
         archive_records=raw_index(),model_calls=len(rec),target_peak_device_bytes=high,
         wall_hours_since_first_completed_truth_replay=(time.time()-started)/3600,
         fork_status=as_json(DIR/"forks.json") if (DIR/"forks.json").exists() else None,
         original_commit=SPEC["original"],structure_unit="independent priority mechanism within the constructed one-recipient scaffold"))
