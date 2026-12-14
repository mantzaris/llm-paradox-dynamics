"""Close the ledger, enumerate immutable evidence and provide claim-to-row links."""
from collections import Counter,defaultdict
import csv
import gzip
import io
import json
import re
import time
import tarfile
import torch
from .core import ROOT,DEVICE,data_root,as_json,save_json,rows,restore,record_path,atomic,digest,canonical
from .stats import mean,nsum,vec
from .panels import run as panels

MAN=ROOT/"results/manifests"
MET=ROOT/"results/metrics"


def pack_sources(data,source_ids):
    paths=sorted(p for directory in ("src","configs","prompts") for p in (ROOT/directory).rglob("*")
                 if p.is_file() and "__pycache__" not in p.parts)
    current={digest(p.read_bytes()):p.relative_to(ROOT).as_posix() for p in paths}
    snapshots={};historical={};tracked={}
    for key in sorted(source_ids):
        manifest={}
        with tarfile.open(data/"sources"/(key+".tar.gz"),"r:gz") as bundle:
            for item in bundle:
                if not item.isfile():continue
                raw=bundle.extractfile(item).read()
                sha=digest(raw);manifest[item.name]=sha
                if sha in current:tracked[sha]=current[sha]
                else:historical[sha]=raw.decode()
        if digest(canonical(manifest))!=key:raise ValueError("Historical source mismatch "+key)
        snapshots[key]=manifest
    payload=dict(schema=1,snapshots=snapshots,historical_text=historical,tracked=tracked)
    atomic(MAN/"runtime-sources.json.gz",gzip.compress(canonical(payload),compresslevel=9,mtime=0))


def run(config):
    panels(config)
    data=data_root()
    entries=[];groups=Counter();seconds=defaultdict(list);mem=defaultdict(list);sources=set()
    review_times=defaultdict(list);overlength=Counter()
    def collect_times(obj,name):
        if isinstance(obj,dict):
            if "seconds" in obj and "n_input" in obj:review_times[name].append(obj["seconds"])
            if obj.get("reason")=="over context limit":overlength[name]+=1
            for v in obj.values():
                if isinstance(v,(list,dict)):collect_times(v,name)
        elif isinstance(obj,list):
            for v in obj:
                if isinstance(v,(list,dict)):collect_times(v,name)
    for marker in sorted(data.glob("*/*.json.sha256")):
        group=marker.parent.name;uid=marker.name[:-12]
        r=restore(group,uid);p=record_path(group,uid)
        groups[group]+=1;sources.add(r["source_hash"])
        if "raw" in r and digest(r["raw"].encode())!=r["raw_sha256"]:
            raise ValueError("Output hash mismatch "+uid)
        if "device" in r and r["device"]!="cuda:0":raise ValueError("Off-device record "+uid)
        if r.get("peak_reserved_bytes",0)>config["ceiling_bytes"]:raise ValueError("Resource limit exceeded")
        entries.append([str(p.relative_to(data)),group,uid,r.get("parent",""),marker.read_text().strip(),p.stat().st_size,
                        r.get("raw_sha256",""),r["source_hash"],digest(canonical(r)),r["parent_source_commit"]])
        if "seconds" in r:seconds[group].append(r["seconds"])
        if "peak_alloc_bytes" in r:mem[group].append(r["peak_alloc_bytes"])
        if "reviewer" in r:collect_times(r,r["reviewer"])
    b=io.StringIO();w=csv.writer(b,lineterminator="\n")
    w.writerow(["path","group","id","parent","sha256","bytes","raw_sha256","source_hash","record_sha256","source_commit"]);w.writerows(entries)
    atomic(MAN/"archive-index.csv.gz",gzip.compress(b.getvalue().encode(),compresslevel=9,mtime=0))
    pack_sources(data,sources)
    metrics=as_json(MET/"incidence.json");ft=as_json(MET/"fork-summary.json");training=as_json(MET/"training.json")
    native=rows("trials");fs=rows("forks");fits=rows("fit")
    slices={}
    for sp in ("discovery","calibration","train","confirmation","posttraining_test"):
        g=[x for x in native if x["split"]==sp]
        slices[sp]={"n":len(g),"structures":len({x["structure"] for x in g}),"caps":nsum(x["stop"]=="cap" for x in g)}
    expected={"discovery":352,"calibration":32,"train":40,"confirmation":156,"posttraining_test":48}
    for sp,n in expected.items():
        if slices[sp]["n"]!=n:raise ValueError(f"Scheduled trials missing in {sp}")
    frozen_ids={r["id"] for r in as_json(MAN/"confirmation-schedule.json")}
    confirmation=[r for r in native if r["split"]=="confirmation"]
    if {r["id"] for r in confirmation}!=frozen_ids:
        raise ValueError("Confirmation IDs differ from registered schedule")
    bases=sorted({r["parent_source_commit"] for r in confirmation})
    starts=vec([record_path("trials",r["id"]).with_suffix(".sha256").stat().st_mtime-r["seconds"] for r in confirmation])
    frozen_at=as_json(MAN/"frozen-design.json")["freeze_time_unix"]
    if float(starts.min())<=frozen_at:raise ValueError("Unverified confirmation start")
    save_json(MAN/"confirmation-gate.json",dict(freeze_commit=confirmation[int(starts.argmin())]["parent_source_commit"],
              source_bases=bases,freeze_unix=frozen_at,
              earliest_generation_started_unix=float(starts.min()),time_basis="worker completion marker minus measured decoding seconds",
              frozen_sha256=digest((ROOT/"configs/frozen.json").read_bytes()),schedule_sha256=digest((MAN/"confirmation-schedule.json").read_bytes()),
              verified_trajectories=len(confirmation)))
    if len(rows("reviews"))!=2*len(native):raise ValueError("Incomplete native review coverage")
    if len(rows("enriched"))!=16 or len(rows("enriched-reviews"))!=32:raise ValueError("Incomplete separate discovery enrichment")
    if len(rows("quality-forks"))!=2*len(fs):raise ValueError("Incomplete fork reviews")
    if len(rows("quality-evaluation"))!=2*len(rows("evaluation")):raise ValueError("Incomplete held-out reviews")
    fresh_ids={r["id"] for r in rows("evaluation") if r["condition"]=="fresh"}
    if {r["parent"] for r in rows("trained-fresh-reviews")}!=fresh_ids or len(rows("trained-fresh-reviews"))!=2*len(fresh_ids):
        raise ValueError("Incomplete fresh-prompt incidence reviews")
    # Empty preference cells are recorded by fit arm and seed; they are never silently dropped.
    if len(fits)!=21:raise ValueError("Missing fit disposition")
    workload=[as_json(p) for p in sorted((data/"workloads").glob("*.json"))]
    save_json(MAN/"workload-times.json",workload)
    test_runs=[]
    for item in workload:
        if item["workload"]!="tests":continue
        log=(data/item["log_path"]).read_bytes()
        if digest(log)!=item["log_sha256"]:raise ValueError("Test log checksum mismatch")
        count=re.search(rb"Ran (\d+) tests? in ",gzip.decompress(log))
        test_runs.append(dict(stage=item["stage"],tests=int(count[1]) if count else None,exit_code=item["exit_code"],
                              log_sha256=item["log_sha256"]))
    if not any(r["stage"]=="analysis" and r["tests"] and r["exit_code"]==0 for r in test_runs):
        raise ValueError("Final on-device tests did not complete")
    storage=sum(p.stat().st_size for p in data.rglob("*") if p.is_file())
    costs=dict(device=str(DEVICE),archive_bytes=storage,immutable_shard_bytes=nsum(x[5] for x in entries),
               group_counts=dict(groups),generation_fit_seconds={g:float(vec(v).sum()) for g,v in seconds.items()},
               peaks={g:int(vec(v).max()) for g,v in mem.items()},splits=slices,source_hashes=sorted(sources),test_runs=test_runs,
               reviewer_cost={m:dict(measured_calls=len(v),seconds=float(vec(v).sum()),over_context=overlength[m]) for m,v in review_times.items()},
               elapsed_from_first_shard_hours=(time.time()-min(p.stat().st_mtime for p in (data/"smoke").glob("*.json.sha256")))/3600,
               workload_seconds=[dict(phase=r["workload"],stage=r["stage"],seconds=r["end_unix"]-r["start_unix"],exit_code=r["exit_code"]) for r in workload])
    save_json(MET/"cost-and-coverage.json",costs)
    excl=Counter((r["arm"],r["reason"]) for r in rows("exclude-forks"))
    save_json(MET/"edit-exclusions.json",[dict(arm=a,reason=b,n=n) for (a,b),n in sorted(excl.items())])
    book=as_json(ROOT/"results/cases/selection.json")
    unresolved=nsum(r["unresolved"] for r in metrics["cells"])
    rows_by_phase=[
        (0,"smoke generation and review",2,groups["smoke"],0,0,"manifests/smoke.json"),
        (1,"discovery generation",352,slices["discovery"]["n"],0,0,"metrics/generation-progress.json"),
        (2,"native calibration trajectories",32,slices["calibration"]["n"],0,0,"manifests/calibration.json"),
        (3,"confirmation trajectories",156,slices["confirmation"]["n"],0,unresolved,"metrics/incidence.json"),
        (4,"generated common-cue, uncued, priority and probe tails",len(fs),len(fs),0,nsum(r["outcome"]=="unresolved" for r in csv.DictReader((MET/"forks.csv").open())),"metrics/fork-summary.json"),
        (5,"planned recovery fits",12,sum(r["arm"] in ("placebo","onset","supervised","combined") for r in fits),0,
         sum(r["status"]!="fit" for r in fits if not r["arm"].startswith("task-")),"manifests/fits.json"),
        (6,"planned regularizer fits",9,sum(r["arm"].startswith("task-") for r in fits),0,
         sum(r["status"]!="fit" for r in fits if r["arm"].startswith("task-")),"metrics/representation.json"),
        (7,"registered empirical selection rules",len(book["choices"]),len(book["choices"]),0,
         sum(c["parent"] is None for c in book["choices"]),"cases/selection.json")]
    ledger=[dict(phase=p,unit=u,planned=n,attempted=m,completed=m,invalid=i,unresolved_or_empty=v,eligible=m-i,
                 evidence="results/"+e,status="measured",next="release reconstruction" if p==7 else f"phase {p+1}") for p,u,n,m,i,v,e in rows_by_phase]
    from .coverage import branch_coverage
    counts=branch_coverage()
    ledger[3]["eligible"]=ledger[3]["completed"]-unresolved
    ledger[3]["included_in_full_schedule_bounds"]=ledger[3]["completed"]
    with (MET/"forks.csv").open() as stream:
        unparsed_facts=nsum(r["arm"].startswith("fact-") and not r["fact_choice"] for r in csv.DictReader(stream))
    ledger[4].update(unit="branch assignment at a selected cut",planned=counts["planned"],attempted=counts["planned"],
                     completed=counts["generated"],eligible=counts["eligible"],
                     excluded_before_generation=counts["planned"]-counts["generated"],
                     excluded_by_semantic_review=counts["generated"]-counts["eligible"],unparsed_fact_responses=unparsed_facts,
                     evidence="results/metrics/branch-coverage.json")
    for phase in (5,6,7):
        ledger[phase]["eligible"]=ledger[phase]["completed"]-ledger[phase]["unresolved_or_empty"]
    save_json(MAN/"phase-ledger.json",ledger)
    keys={"entry_primary":{"file":"results/metrics/incidence.json","select":{"model":"qwen","arm":"ordinary","contrast":"mixed-neutral"}},
          "passage_primary":{"file":"results/metrics/fork-summary.json","select":{"model":"qwen","source":"natural","depth":"early","arm":"keep","control":"neutral"}},
          "context":{"file":"results/metrics/fork-summary.json","table":"facts"},
          "ideas":{"file":"results/metrics/fork-summary.json","table":"novelty"},
          "all_credited_slots":{"file":"results/cases/credited-proposals.json","table":"items","population":"supplementary census of eligible branches"},
          "recovery":{"file":"results/metrics/training.json","table":"contrasts"},
          "case_quotes":{"file":"results/cases/records.json.gz","index":"results/cases/index.jsonl"},
          "representation":{"file":"results/metrics/representation.json","table":"predictions"}}
    save_json(MAN/"claim-index.json",keys)
    print("research ledger closed",len(entries),"verified immutable records",flush=True)
