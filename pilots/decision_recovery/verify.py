"""Reconcile the learned weights, dev receipts, assignment frame, and individual scores offline."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import subprocess
import numpy as np
from design import BASE, CUES, HERE, MODEL, MESSAGES, NOTES, RANKS, ROOT, best, canonical, digest, replay_id, roster, scenarios
from scoring import extract, grade
from validation import validate

E=HERE/"evidence"
def data(name):
    b=(E/name).read_bytes()
    return json.loads(gzip.decompress(b) if name.endswith(".gz") else b)
def require(check,msg):
    if not check:raise ValueError(msg)
def effective_sha(array):
    bits=array.view("<u4")
    bf16=((bits+0x7fff+((bits>>16)&1))>>16).astype("<u2")
    return digest(bf16.tobytes())
def weights():
    b=(E/"decision-cues.safetensors").read_bytes()
    n=int.from_bytes(b[:8],"little")
    header=json.loads(b[8:8+n])
    values={}
    for k,x in header.items():
        if k=="__metadata__":continue
        lo,hi=x["data_offsets"];require(x["dtype"]=="F32","Cue dtype")
        values[k]=np.frombuffer(b[8+n+lo:8+n+hi],dtype="<f4").reshape(x["shape"])
    return values

def verify_gate():
    reg=data("registry.json.gz");gate=data("gate.json")
    require(gate["registry"]==digest(canonical(reg)) and reg["revision"]==MODEL and reg["baseline"]==BASE,"Frozen registry")
    require(all(digest((HERE/p).read_bytes())==h for p,h in reg["files"].items()),"Changed protocol or runtime source")
    qa=validate()
    require(qa==data("scorer-validation.json.gz") and digest(canonical(qa))==gate["scorer"],"Archived scorer checks")
    require(all(digest(canonical(ids))==h for h,ids in reg["parts"].items()),"Native component digest")
    train=data("training.json.gz");v=weights()
    require(set(v)=={"initial","learned","random"} and len({x.shape for x in v.values()})==1,"Weight roster")
    require({k:digest(x.tobytes()) for k,x in v.items()}==gate["tensor_sha"]==train["hashes"],"Learned file hash")
    require(digest((E/"decision-cues.safetensors").read_bytes())==gate["weights"],"Frozen safetensors bytes")
    require(not np.array_equal(v["initial"],v["learned"]) and np.allclose(np.linalg.norm(v["learned"],axis=1),
            np.linalg.norm(v["random"],axis=1),rtol=3e-6,atol=1e-7),"Fitting or random norm match")
    require(v["learned"].shape==(len(reg["instruction_ids"]),train["width"]) and gate["applied_max_relative_norm_error"]<.005,
            "Applied cue tolerance")
    logs=train["updates"]
    seen=[k for l in logs for k in l["training_ids"]]
    expected={k for k in reg["histories"] if k.startswith("train-")}
    require(len(logs)==64 and len(seen)==128 and set(seen)==expected and len(set(seen))==128 and
            all(len(l["losses"])==2 and all(math.isfinite(x) for x in l["losses"]) for l in logs),"Training partition")
    applied={k:effective_sha(v[key]) for k,key in (("plain","initial"),("learned","learned"),("random","random"))}
    applied["none"]=digest(b"")
    dev=data("development.json.gz")
    require(set(dev)==set(CUES) and len({x["prefill_sha"] for x in dev.values()})==4 and gate["development_native_parity"]==["none","plain"],"Development arms")
    require(gate["dev_prefills"]=={c:r["prefill_sha"] for c,r in dev.items()} and all(r["cue_sha"]==applied[c] for c,r in dev.items()),"Effective development tensors")
    require(reg["turn_end"]>0 and len(reg["worlds"])==41 and len(reg["histories"])==328,"Registered split coverage")
    for s in (x for split in ("train","development","pilot") for x in scenarios(split)):
        w=reg["worlds"][s["id"]];q=w["note_lengths"]
        require(abs(q["repeated"]-q["summary"])<=max(4,.10*q["repeated"]),"Note length")
        require(w["best"]=={r:best(s,r) for r in RANKS},"Feasibility")
        lines=w["notes"]["repeated"].splitlines()
        require(len(lines)==4 and len(set(lines))==3 and len(w["notes"]["summary"].splitlines())==3,"Clause multiplicity")
        require(all(reg["parts"][reg["histories"]["/".join((s["id"],n,m,r))]["right"]][0]==reg["turn_end"]
                    for n in NOTES for m in MESSAGES for r in RANKS),"Note closure")
    t=data("telemetry/recovery-pilot-fit.json")
    require(t["status"]=="complete" and t["source"]==gate["source"] and 0<t["peak_device_bytes"]<=32_000_000_000
            and 0<train["peak_reserved_bytes"]<=30_000_000_000,"Training residency")
    print("Verified",len(logs),"supervised updates, changed weights, per-row norm match and four distinct development inputs")
    return reg,gate,applied

def verify_pairs(records,stats,tables):
    """Independently reconcile event supports with both first-action spans in each pair."""
    def lookup(r,**changes):
        key=dict(r,**changes)
        return records["/".join(key[f] for f in ("scenario","note","message","rank","cue"))]
    def transition(a,b):
        if any(r["reading"]["status"]!="choice" for r in (a,b)):return "unresolved"
        if a["grade"]=="best" and b["grade"]!="best":return "harmed"
        if a["grade"]!="best" and b["grade"]=="best":return "improved"
        return "unchanged" if a["reading"]["value"]==b["reading"]["value"] else "other switch"
    def check_support(rows,s):
        require(len(rows)==s["n"] and sorted({r["scenario"] for r in rows})==s["scenarios"]
                and sorted({r["family"] for r in rows})==s["families"],"Event support")
    def check_events(pairs,result):
        require(len(pairs)==result["n"],"Pair denominator")
        for label,s in result["events"].items():
            check_support([b for a,b in pairs if transition(a,b)==label],s)
    full_events=set()
    for k,v in stats["cue_comparisons"].items():
        left,right,n=k.split("/")
        pairs=[(lookup(b,cue=left),b) for b in records.values() if b["cue"]==right and n in ("all",b["note"])]
        check_events(pairs,v)
        if n=="all":
            full_events.update((a["id"],b["id"],transition(a,b)) for a,b in pairs if transition(a,b)!="unchanged")
    detail=data("pair-events.json.gz")
    require(full_events=={(x["left"],x["right"],x["state"]) for x in detail} and len(detail)==len(full_events),"Replay pair IDs")
    for k,v in stats["corrections"].items():
        c,n,r=k.split("/")
        pairs=[(lookup(b,message="neutral"),b) for b in records.values() if b["cue"]==c and b["rank"]==r
               and b["message"]=="correction" and n in ("all",b["note"])]
        check_events(pairs,v)
        rescues=[b for a,b in pairs if r=="focal-first" and transition(a,b)=="improved"]
        overrides=[b for a,b in pairs if r=="other-first" and b["mistaken"] and transition(a,b)=="harmed"
                   and b["reading"]["value"]==0]
        for rows,field,name in ((rescues,"rescues","rescued_ids"),(overrides,"overrides","override_ids")):
            check_support(rows,v[field])
            require({b["id"] for b in rows}==set(v[name]),"Factual event IDs")
    for family,by_note in tables["family_pairs"].items():
        for note,events in by_note.items():
            rows=[r for r in records.values() if r["family"]==family and r["cue"]=="learned" and r["note"]==note]
            check_events([(lookup(b,cue="plain"),b) for b in rows],dict(n=16,events=events))
    for key,entry in tables["subsets"].items():
        kind,n,m=key.split("/")
        rows=[r for r in records.values() if r["cue"]=="learned" and r["note"]==n and r["message"]==m and r["mistaken"]==(kind=="mistaken")]
        check_events([(lookup(b,cue="plain"),b) for b in rows],entry)
    for key,entry in tables["factual_changes"].items():
        c,n=key.split("/")
        pop=[b for b in records.values() if b["cue"]==c and b["note"]==n and b["message"]=="correction"]
        for label,s in entry.items():
            check_support([b for b in pop if transition(lookup(b,message="neutral"),b)==label],s)
        factual=tables["mistaken_facts"][key]
        focal=stats["corrections"]["/".join((c,n,"focal-first"))]
        other=stats["corrections"]["/".join((c,n,"other-first"))]
        check_support([records[i] for i in focal["rescued_ids"] if records[i]["mistaken"]],factual["rescues"])
        check_support([records[i] for i in other["override_ids"]],factual["overrides"])
    for n,table in tables["missing_pairs"].items():
        unresolved={}
        for b in records.values():
            if b["cue"]!="learned" or n not in ("all",b["note"]):continue
            a=lookup(b,cue="plain")
            if transition(a,b)=="unresolved":unresolved.setdefault(a["grade"]+"/"+b["grade"],[]).append(b)
        require(set(unresolved)==set(table),"Unresolved pair categories")
        for label,rows in unresolved.items():check_support(rows,table[label])

def verify_results(reg,gate,applied):
    raw=data("decisions.json.gz");scores=data("scores.json.gz");s0=data("summary.json");stats=data("statistics.json.gz")
    expected={replay_id(*row) for row in roster()}
    require(set(raw)==set(scores)==expected and len(expected)==s0["total"]==768,"Assigned frame")
    gh=digest((E/"gate.json").read_bytes())
    require(s0["gate_sha"]==gh and s0["source"]==gate["source"],"Published fit gate")
    for s,n,m,r,c in roster():
        uid=replay_id(s,n,m,r,c);v=raw[uid];z=scores[uid];k=uid.rsplit("/",1)[0]
        h=reg["histories"][k]
        size=0 if c=="none" else gate["rows"]
        require(v["id"]==uid and v["seed"]==s["seed"] and v["native"]==h and v["gate"]==gh,"Matched history "+uid)
        require(v["cue_sha"]==applied[c] and v["cue_start"]==len(reg["parts"][h["left"]]) and v["cue_tokens"]==size
                and v["input_tokens"]==v["cue_start"]+size+len(reg["parts"][h["right"]]),"Cue placement "+uid)
        require(v["source"]==gate["source"] and v["model_revision"]==MODEL and v["device"]=="cuda:0" and v["dtype"]=="bfloat16"
                and v["cache_tensors_checked"]>0 and 0<v["device_used_bytes"]<=32_000_000_000
                and 0<v["peak_reserved_bytes"]<=30_000_000_000,"Device and model receipt "+uid)
        require(0<len(v["tokens"])<=72 and v["stop"] in ("eos","cap") and (v["stop"]=="eos" or len(v["tokens"])==72),"Stop")
        suffixes=("<|im_end|>","<|endoftext|>") if v["stop"]=="eos" else ("",)
        require(v["raw_sha"] in {digest((v["answer"]+suffix).encode()) for suffix in suffixes},"Generated response bytes")
        reading=extract(v["answer"],s["names"])
        require(reading==z["reading"] and grade(reading,s["owner"],best(s,r))==z["grade"],"First explicit decision "+uid)
    for k in {uid.rsplit("/",1)[0] for uid in expected}:
        require(len({raw[k+"/"+c]["prefill_sha"] for c in CUES})==4,"Cue changed as assigned")
    for c in CUES:
        rows=[r for r in scores.values() if r["cue"]==c]
        require(len(rows)==192 and s0["actions"][c]=={g:sum(r["grade"]==g for r in rows) for g in s0["actions"][c]},"Reported cue outcomes")
        require(s0["caps"][c]==sum(r["stop"]=="cap" for r in rows),"Cap aggregate")
        for n in ("all",*NOTES):
            group=[r for r in rows if n=="all" or r["note"]==n]
            require(stats["counts"][c][n]["n"]==len(group),"Note denominator")
            for rank in RANKS:
                d=stats["corrections"]["/".join((c,n,rank))]
                rr=[r for r in group if r["rank"]==rank and r["message"]=="correction"]
                require(d["n"]==len(rr) and sum(x["n"] for x in d["events"].values())==len(rr),"Factual pairing")
    bad={r["scenario"] for r in scores.values() if r["mistaken"] and r["cue"]=="none" and r["message"]=="correction" and r["grade"] in ("lower","infeasible")}
    threshold=s0["threshold"]
    families={reg["worlds"][k]["family"] for k in bad}
    require(bad==set(threshold["opportunities"]["scenarios"]) and families==set(threshold["opportunities"]["families"])
            and threshold["opportunity_pass"]==(len(bad)>=4 and len(families)>=3),"Opportunity threshold")
    require(threshold["readability_pass"]==all(sum(v[g] for g in ("best","lower","infeasible"))>=173 for v in s0["actions"].values()),"Readability threshold")
    for case in data("cases.json.gz"):
        for group in case["transcripts"].values():
            for row in group.values():
                require(row["answer"]==raw[row["id"]]["answer"] and row["score"]==scores[row["id"]],"Verbatim case")
    tables=data("report-tables.json.gz")
    verify_pairs(scores,stats,tables)
    require(tables["trial_source"]==gate["source"],"Table input provenance")
    subset=data("requirements.json.gz")
    require(subset["trial_source"]==gate["source"],"Requirement analysis input")
    for key,entry in subset["groups"].items():
        kind,rank=key.split("/")
        for c,report in entry["counts"].items():
            rows=[r for r in scores.values() if r["cue"]==c and rank in ("all",r["rank"]) and r["mistaken"]==(kind=="mistaken")]
            first=[r for r in rows if r["reading"]["value"]==(0 if r["rank"]=="focal-first" else 1)]
            require(len(rows)==report["outcomes"]["n"] and len(first)==report["chose_first_preference"]["n"]
                    and {r["scenario"] for r in first}==set(report["chose_first_preference"]["scenarios"]),"First-preference counts")
            require(all(sum(r["grade"]==g for r in rows)==v["n"] for g,v in report["outcomes"]["grades"].items()),"Stratified outcome")
        for label,start_best,end_best in (("improved",False,True),("harmed",True,False)):
            rows=[r for r in scores.values() if r["cue"]=="learned" and rank in ("all",r["rank"]) and r["mistaken"]==(kind=="mistaken")]
            rows=[r for r in rows if (r["grade"]=="best")==end_best and
                  (scores[r["id"].rsplit("/",1)[0]+"/plain"]["grade"]=="best")==start_best]
            event=entry["learned_vs_plain"]["events"][label]
            require(len(rows)==event["n"] and {r["scenario"] for r in rows}==set(event["scenarios"]) and
                    {r["family"] for r in rows}==set(event["families"]),"Requirement-specific pair support")
    for c,stats_ in tables["readability"].items():
        rows=[r for r in scores.values() if r["cue"]==c]
        require(stats_==dict(n=len(rows),total_generated_tokens=sum(len(raw[r["id"]]["tokens"]) for r in rows),
                readable_capped=sum(r["stop"]=="cap" and r["reading"]["status"]=="choice" for r in rows)),"Length and cap counts")
    for stage in ("evaluate","analyze","tables","requirements"):
        t=data("telemetry/recovery-pilot-"+stage+".json")
        stage_source={"tables":tables["source"],"requirements":subset["source"]}.get(stage,gate["source"])
        require(t["status"]=="complete" and t["source"]==stage_source
                and 0<t["peak_device_bytes"]<=32_000_000_000,"GPU stage "+stage)
    print("Verified 768 decisions, endpoint hashes, scores, paired cases and the practical threshold")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--gate-only",action="store_true");p.add_argument("--git",type=Path);args=p.parse_args()
    pack=verify_gate()
    if not args.gate_only:verify_results(*pack)
    if args.git:
        other=subprocess.check_output(["git","diff","--name-only",BASE,"HEAD","--",".",":(exclude)pilots/decision_recovery/**"],cwd=args.git)
        require(not other,"Earlier tracked files changed")
        for name,h in pack[0]["files"].items():
            body=subprocess.check_output(["git","show",pack[1]["source"]+":pilots/decision_recovery/"+name],cwd=args.git)
            require(digest(body)==h,"GPU source inconsistent with Git "+name)
        print("Verified frozen source and all previous tracked files against",BASE)
