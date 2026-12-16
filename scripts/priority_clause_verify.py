"""Reconcile frozen native prompts, fresh output bytes, raw GPU receipts and figure inputs."""
import argparse
import gzip
from pathlib import Path
import subprocess
import sys
import fitz
from control_replay_verify import archive_index, require, sha, source_files
from priority_clause_preserve import ROOT, verify as preserve
sys.path.insert(0, str(ROOT / "src"))
from priority_clause.design import BASE, OUT, PARITY, addition, registration, sources
from priority_study.design import ENDPOINTS, canonical, read, seed, stem, terms
from priority_study.scoring import printed

def product(name):
    return read(OUT / name)

def raw_output(r, ids, expected, revision):
    require(r["prefix"] == ids and sha(canonical(ids)) == r["prefix_sha"], "Raw native token history")
    require(r["model_revision"] == revision and r["model"] == "qwen" and r["dtype"] == "bfloat16",
            "Checkpoint or model dtype")
    require(r["device"] == "cuda:0" and r["cache_tensors_checked"] > 0 and
            0 < r["device_used_bytes"] <= 32_000_000_000 and
            0 < r["peak_reserved_bytes"] <= 30_000_000_000, "Device or memory receipt")
    require(r["n_output"] == len(r["tokens"]) and 0 < r["n_output"] <= r["cap"], "Output token budget")
    require(r["stop"] in ("cap","eos") and (r["stop"] != "cap" or r["n_output"] == r["cap"]), "Stopping rule")
    require(sha(r["raw"].encode()) == expected == r["raw_sha256"], "Raw output digest")
    endings = ("<|im_end|>","<|endoftext|>") if r["stop"] == "eos" else ("",)
    require(any(r["final"] + suffix == r["raw"] for suffix in endings), "Generated text boundary")

def verify(repo=None, archive=None, record=False):
    preserve(repo)
    spans = registration()
    notes = sources()
    s = product("summary.json")
    gate = product("parity.json")
    generation, analysis = s["generation_commit"], s["analysis_commit"]
    early = product("registration.json")
    require(s["baseline"] == BASE and gate["source"] == generation and
            gate["span_registry"] == sha((OUT / "registration.json").read_bytes()), "Frozen source")
    if repo:
        for a,b in ((BASE,"0f68577"),("0f68577",generation),(generation,analysis),(analysis,"HEAD")):
            subprocess.run(["git","merge-base","--is-ancestor",a,b],cwd=repo,check=True)
    profiles = ("parity","full")
    if record:
        require(archive is not None,"Raw archive needed to record its index")
        (OUT/"archive-index.json.gz").write_bytes(gzip.compress(canonical(archive_index(archive,profiles)),mtime=0))
    index = product("archive-index.json.gz")
    if archive:
        require(archive_index(archive,profiles) == index,"Raw ledger differs")
    if repo and archive:
        for commit,key in {(v[2],v[1]) for group in index.values() for v in group.values() if len(v)==3}:
            snapshot = subprocess.check_output(["git","archive",commit,"--","src","configs","prompts"],cwd=repo)
            require(sha(canonical(source_files(snapshot))) == key,"Runtime code differs from Git")
    required = {profile:set() for profile in profiles}
    def raw(profile,group,uid):
        key = group+"/"+uid+".json.gz"
        required[profile].add(key)
        h,src,commit = index[profile][key]
        require(len(h)==64 and commit==generation and "sources/"+src+".tar.gz" in index[profile],
                "Missing runtime source "+key)
        return read(archive/profile/key) if archive else None

    cfg = read(ROOT/"configs/study.json")
    revision = cfg["models"]["qwen"]["revision"]
    reading=product("reading-summary.json")
    for profile, stage in (("parity","parity"),("full","generate"),("full","analyze"),("full","reading")):
        t = product("telemetry/priority-clause-"+profile+"-"+stage+".json")
        require(t["status"]=="complete" and t["device"]=="cuda:0" and t["samples"]>0 and
                0<t["peak_device_bytes"]<=32_000_000_000 and t["allocation_bytes"]==30_000_000_000 and
                t["ceiling_bytes"]==32_000_000_000 and t["baseline"]==BASE and
                t["generation_source"]==generation and t["source"]==({"analyze":analysis,"reading":reading["source"]}.get(stage,generation)),
                "Telemetry "+stage)
    old = read(ROOT/"results/control_replay/priority-endpoints.json.gz")
    metadata = read(ROOT/"results/priority/endpoints-heldout-qwen.json.gz")
    native = read(ROOT/"results/priority/native-heldout-qwen.json.gz")
    adds = product("native-additions.json.gz")
    fresh = product("endpoints.json.gz")
    assigned = {v["id"]:v for v in product("assigned.json.gz")}
    contemporary = product("contemporaneous.json.gz") if gate["fresh_controls_required"] else None
    require(len(fresh)==early["assigned_endpoints"]==4032 and set(fresh)==set(metadata)==set(old) and
            set(assigned)==set(notes)==set(spans)==set(adds),"Assignment completeness")
    require(s["new_outputs"]==4032 and s["source_classes"]==early["sources"] and
            s["priority_outputs"]==dict(untreated=4032,clauses=4032,learned=None,random=None),"Priority coverage")
    h = read(ROOT/"results/control_replay/summary.json")["recurrence"]
    require(s["reasoning"]==dict(learned=None,random=None,pasted=None,untreated=dict(cuts=h["cuts"],
            terminal_candidates=h["full"]["tail_alarm"]["hits"],verified=h["full"]["verified_terminal"]["hits"],
            unresolved=h["strata"]["terminal"]["statuses"]["unresolved"])),"Reasoning frame")
    require(set(gate["checks"])=={k for k,v in metadata.items() if v["source"] in PARITY} and
            len(gate["checks"])==early["parity_endpoints"]==72,"Parity roster")
    require(gate["fresh_controls_required"]==any(z["native_diagnosis"] and not z["native_diagnosis"]["same"]
            for z in gate["checks"].values()),"Parity contingency")
    if contemporary is not None:require(set(contemporary)==set(fresh),"Contemporaneous control roster")
    ordinary=contemporary if contemporary is not None else old
    line_table=product("reading-lines.json.gz")
    for key,record in line_table.items():
        arm,uid=key.split("/",1)
        require(arm in ("untreated","clauses") and uid in fresh,"Reading audit identity")
        row=(ordinary if arm=="untreated" else fresh)[uid]
        require(record["first_line"]==row["printed"]["line"] and uid.endswith("-decision"),"First-line evidence")
        later=record["later_menu"]
        if later:
            require(row["printed"]["value"] is None and row["final"][later["start"]:later["end"]]==later["text"],"Later menu evidence")
    for kind,n in early["sources"].items():
        for arm,collection in (("untreated",ordinary),("clauses",fresh)):
            for ep in ENDPOINTS:
                subset=[r for k,r in collection.items() if metadata[k]["endpoint"]==ep and notes[metadata[k]["source"]]["kind"]==kind]
                group=reading["cells"]["/".join((kind,arm,ep))]
                require(group["n"]==len(subset)==n*8 and group["empty"]==sum(not v["final"].strip() for v in subset)
                        and group["tokens"]==sum(v["n_output"] for v in subset)
                        and group["unreadable"]==sum(v["printed"]["value"] is None for v in subset),"Reading audit aggregates")
    for k in adds:
        span = spans[k]
        require(bool(adds[k]) and all(isinstance(t,int) and t>=0 for t in adds[k]) and
                span["text"]==notes[k]["text"][span["start"]:span["end"]] and
                sha(addition(span["text"]).encode())==span["copied_sha256"],"Verbatim insertion "+k)
    for uid in sorted(fresh):
        item = metadata[uid]
        ep,k = item["endpoint"],item["source"]
        n = notes[k]
        refs = native["histories"][uid.rsplit("-",1)[0]]+[item["tail"]]
        original = [tid for key in refs for tid in native["parts"][key]["ids"]]
        ids = original + adds[k]
        ph = sha(canonical(original))
        r = fresh[uid]
        budget = 72 if ep=="decision" else 36
        rng = seed("endpoint",k,ep)
        require((ph,rng,budget)==(old[uid]["prefix_sha"],old[uid]["seed"],old[uid]["cap"]) and
                (r["untreated_prefix_sha"],r["seed"],r["cap"])==(ph,rng,budget) and
                r["prefix_sha"]==sha(canonical(ids)), "Changed native placement or decoding "+uid)
        require(r["parent_source_commit"]==generation and r["model_revision"]==revision and r["device"]=="cuda:0" and
                r["cache_tensors_checked"]>0 and 0<r["peak_reserved_bytes"]<=30_000_000_000 and
                0<r["device_used_bytes"]<=32_000_000_000 and r["n_output"]<=budget,"Endpoint provenance "+uid)
        require(all(r[f]==item[f] for f in ("source","priority","guard","condition","endpoint")),"Labels "+uid)
        reading = printed(r["final"],terms(n)["names"],ep)
        key = item["priority"]+"/"+("ranking" if item["guard"] else "neutral")+"/"+item["condition"]
        best = n["focal"] if item["priority"]=="corrected" else 1-n["focal"]
        val = reading["value"]
        if val is None: grade="unresolved"
        elif ep=="decision": grade="best" if val==best else "infeasible" if val==2 else "lower"
        else: grade="right" if val==(2 if ep=="ownership" else best) else "wrong"
        require(r["printed"]==reading and assigned[k]["arms"][key][ep]==dict(reading,grade=grade,stop=r["stop"]),
                "First new printed reading "+uid)
        v = raw("full","factual-clauses",uid)
        if v:
            raw_output(v,ids,r["raw_sha256"],revision)
            require(v["sampler"]=="ordinary" and v["thinking"] is False and not v["thinking_text"] and
                    v["sampling"]==dict(do_sample=True,temperature=.7,top_p=.8,top_k=20),
                    "Changed factual-clause sampler "+uid)
            require(v["addition_sha"]==sha(canonical(adds[k])) and v["note_source"]==k and
                    all(r[f]==v[f] for f in ("final","seed","cap","stop","n_output","untreated_prefix_sha")),
                    "Raw treatment fields "+uid)
        if contemporary is not None:
            v = raw("full","contemporary-ordinary",uid)
            if v:raw_output(v,original,contemporary[uid]["raw_sha256"],revision)
        if uid in gate["checks"]:
            z = gate["checks"][uid]
            require((z["prefix_sha"],z["seed"],z["cap"],z["archived_sha256"])==(ph,rng,budget,old[uid]["raw_sha256"])
                    and z["same"]==(z["raw_sha256"]==z["archived_sha256"] and z["stop"]==old[uid]["stop"]),
                    "Unmodified lookup "+uid)
            v=raw("parity","ordinary-lookup",uid)
            if v:raw_output(v,original,z["raw_sha256"],revision)
            if not z["same"]:
                require(z["native_diagnosis"] is not None,"Missing native lookup diagnosis")
                v=raw("parity","ordinary-native",uid)
                if v:raw_output(v,original,z["native_diagnosis"]["raw_sha256"],revision)
    for profile in profiles:
        require(required[profile]=={p for p in index[profile] if not p.startswith("sources/")},"Extra raw shards")
    for size in (1008,2016,3024):
        q=product("checkpoint-"+str(size)+".json")
        require(q["count"]==size and q["source"]==generation and
                q["sorted_output_digest"]==sha(canonical({k:fresh[k]["raw_sha256"] for k in sorted(fresh)[:size]})),
                "Interim output hashes")
    estimates=product("estimates.json.gz")
    for kind,n in early["sources"].items():
        for arm,data in estimates["arms"][kind].items():
            require(data["n"]==n and data["families"]==12 and sum(data["overall"].values())==8*n,
                    "Pooled denominators "+arm)
            for k,cell in data["comparisons"].items():
                require(cell["n"]==n and sum(v["n"] for v in cell["flows"].values())==n and
                        cell["gain"]["structures"]==12, "Paired denominators "+k)
                rank,instruction,_=k.split("/")
                group={label:[] for label in ("rescue","regression","unchanged","unresolved","changed-bad")}
                overrides=[]
                collection=ordinary if arm=="untreated" else fresh
                for uid,note in sorted(notes.items()):
                    if note["kind"]!=kind:continue
                    best=note["focal"] if rank=="corrected" else 1-note["focal"]
                    a,b=(collection[stem(uid,rank,instruction=="ranking",m)+"-decision"]["printed"]["value"]
                         for m in ("neutral","correction"))
                    if a is None or b is None:label="unresolved"
                    elif a!=best and b==best:label="rescue"
                    elif a==best and b!=best:label="regression"
                    elif a==b:label="unchanged"
                    else:label="changed-bad"
                    group[label].append(uid)
                    if label=="regression" and b==note["focal"]:overrides.append(uid)
                require(all(cell["flows"][label]["ids"]==ids for label,ids in group.items()) and
                        cell["to_corrected"]["ids"]==overrides,"Paired event evidence "+k)
    for case in product("cases.json.gz").values():
        require(case["note"]==notes[case["id"]]["text"] and case["span"]==spans[case["id"]],"Case history")
        for key,pair in case["variants"].items():
            for arm,data in (("untreated",contemporary if contemporary is not None else old),("clauses",fresh)):
                for ep,fields in pair["records"][arm].items():
                    require(fields=={f:data[pair["id"]+"-"+ep][f] for f in fields},"Case quotations")
    require({v for v in s["selection"].values() if v}==set(product("cases.json.gz")) and
            s["selection"]["theater"]==PARITY[0],"Case registry")
    from priority_clause_reading_case import packet
    require(product("reading-case.json.gz")==packet(),"Supplementary requirement-line example")
    manuscript=(ROOT/"report.tex").read_text()
    for name,inputs in product("figure-lineage.json").items():
        require(name in manuscript and all(sha((ROOT/k).read_bytes())==v for k,v in inputs.items()),"Figure lineage")
        with fitz.open(ROOT/name) as doc:
            page=doc[0]
            require(len(doc)==1 and page.get_text().strip(),"Blank figure")
            for box in page.get_text("blocks"):
                require(box[0]>=0 and box[1]>=0 and box[2]<=page.rect.width and box[3]<=page.rect.height,
                        "Clipped figure text "+name)
    print("Verified 4,032 factual-clause outputs, 72 parity checks, paired scores, raw receipts and prior evidence")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--archive",type=Path)
    p.add_argument("--record",action="store_true");a=p.parse_args();verify(a.git,a.archive,a.record)
