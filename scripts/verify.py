"""Check the release against the compact evidence; optionally restore every external shard."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import fitz
from manuscript import compose
from restore_source import verify_sources

ROOT=Path(__file__).resolve().parents[1]
RES=ROOT/"results"


def digest(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def must(test,message):
    if not test:raise ValueError(message)


def audit(archive=None):
    manifest=RES/"manifests"
    must(verify_sources()>0,"Historical program reconstruction")
    with gzip.open(manifest/"archive-index.csv.gz","rt") as f:index=list(csv.DictReader(f))
    ids={(r["group"],r["id"]):r for r in index}
    must(len(ids)==len(index),"Duplicate registered observation")
    workloads=read(manifest/"workload-times.json")
    ceiling=read(ROOT/"configs/study.json")["ceiling_bytes"]
    for w in workloads:
        must(w["device"]=="cuda:0" and w["heartbeats"]>0 and w["end_unix"]>=w["start_unix"],"Workload device or timing")
        if not w["exit_code"]:must(w["observed_device_peak_bytes"]<=ceiling,"Completed workload exceeded device ceiling")
        if archive:must(digest((archive/w["log_path"]).read_bytes())==w["log_sha256"],"Workload log checksum")
    if archive:
        for r in index:
            path=(archive/r["path"]).resolve()
            must(archive.resolve() in path.parents,"Invalid archive path")
            b=path.read_bytes()
            must(len(b)==int(r["bytes"]) and digest(b)==r["sha256"],"Failed archive restore "+r["path"])
            z=json.loads(gzip.decompress(b))
            must(z["id"]==r["id"] and z["group"]==r["group"],"Misidentified restored row")
            must(digest(canonical(z))==r["record_sha256"],"Canonical record digest")
            if r["raw_sha256"]:must(digest(z["raw"].encode())==r["raw_sha256"],"Output integrity")
        for z in read(manifest/"fits.json"):
            if z["status"]=="fit":
                for fn,m in z["files"].items():must(digest((archive/z["archive"]/fn).read_bytes())==m["sha256"],"External fit checksum")
        for src in read(RES/"metrics/cost-and-coverage.json")["source_hashes"]:
            path=archive/"sources"/(src+".tar.gz")
            must(path.is_file(),"Missing runtime source snapshot "+src)
            import tarfile
            with tarfile.open(path,"r:gz") as bundle:
                hashes={m.name:digest(bundle.extractfile(m).read()) for m in bundle if m.isfile()}
            must(digest(canonical(hashes))==src,"Historical source content mismatch")
    splits=read(manifest/"structures.json");where={s["structure"]:s["split"] for s in splits}
    must(len(splits)==len(where)==len({tuple(s["expr"]) for s in splits})==44,"Structure isolation")
    with (RES/"metrics/trials.csv").open() as f:trials=list(csv.DictReader(f))
    native={r["id"]:r for r in trials}
    for r in trials:
        must(("trials",r["id"]) in ids and ids["trials",r["id"]]["raw_sha256"]==r["raw_sha256"],"Trial/ledger mismatch")
        if r["source_family"]=="factorial":must(where[r["structure"]]==r["split"],"Trial split leakage")
    inc=read(RES/"metrics/incidence.json")
    for c in inc["cells"]:
        g=[r for r in trials if r["split"]=="confirmation" and all(r[k]==c[k] for k in ("model","arm","cell"))]
        must(c["event"]==sum(r["status"]=="event" for r in g),"Inconsistent entry count")
        must(c["scheduled"]==c["scorable"]+c["unresolved"]+c["missing"] and c["completed"]==len(g),"Bad scheduled denominator")
    with (RES/"metrics/forks.csv").open() as f:forks=list(csv.DictReader(f))
    coverage=read(RES/"metrics/branch-coverage.json")
    for field in ("planned","generated","eligible"):
        must(coverage["totals"][field]==sum(r[field] for r in coverage["cells"]),"Branch coverage " + field)
    must(coverage["totals"]["generated"]==len(forks) and
         coverage["totals"]["eligible"]==sum(r["edit_accepted"]=="True" for r in forks),"Eligible branch denominator")
    for x in forks:
        must(("forks",x["id"]) in ids and native[x["parent"]]["structure"]==x["structure"],"Broken prefix lineage")
    book=json.loads(gzip.decompress((RES/"cases/records.json.gz").read_bytes()))
    for k,v in book["token_sequences"].items():must(digest(canonical(v))==k,"Bad token pool")
    for k,v in book["scenarios"].items():must(digest(canonical(v))==k,"Bad scenario pool")
    for key,r in book["records"].items():
        entry=ids[r["group"],r["id"]]
        must(key==r["group"]+"/"+r["id"],"Bad bundled ID")
        original=dict(r)
        for field in ("prefix","history_ids"):
            ref=original.pop(field+"_ref",None)
            if ref:original[field]=book["token_sequences"][ref]
        if "scenario_ref" in original:original["scenario"]=book["scenarios"][original.pop("scenario_ref")]
        must(digest(canonical(original))==entry["record_sha256"],"Complete selected-record checksum "+key)
        if "raw" in r:must(digest(r["raw"].encode())==entry["raw_sha256"],"Raw output mismatch")
        if archive:
            restored=json.loads(gzip.decompress((archive/entry["path"]).read_bytes()))
            must(original==restored,"Selected record is not lossless "+key)
    def checkq(q):
        r=book["records"][q["group"]+"/"+q["record"]]
        must(r["raw"][q["start"]:q["end"]]==q["text"] and r["raw_sha256"]==q["raw_sha256"],"Case quotation offset")
    cards=[json.loads(l) for l in (RES/"cases/index.jsonl").read_text().splitlines()]
    for c in cards:
        parent=native[c["parent"]]
        must(parent["split"]=="confirmation" and parent["arm"]=="ordinary","Ineligible case parent")
        siblings={x["id"] for x in forks if x["parent"]==c["parent"]}
        must(set(c["sibling_ids"])==siblings,"Missing comparison branches")
        for sib in siblings:must("forks/"+sib in book["records"],"Missing raw sibling")
        for q in c["quotes"]:checkq(q)
        for b in c["branches"]:
            checkq(b["quote"])
            for q in b["slots"]:checkq(q)
    census=read(RES/"cases/credited-proposals.json")
    eligible={r["id"]:r for r in forks if r["edit_accepted"]=="True"}
    counted=[r for r in eligible.values() if int(r["ideas"])]
    positives={(r["id"],r["slot"]):r for r in census["items"]}
    must(len(census["items"])==len(positives)==sum(int(r["ideas"]) for r in counted)==census["credited_slots"],"Positive slot census")
    must(len(eligible)==census["eligible"] and len(counted)==census["credited_responses"],"Census denominators")
    record=book["records"]
    for f in counted:
        uid=f["id"];parent=f["parent"]
        must(native[parent]["arm"]=="ordinary" and native[parent]["split"]=="confirmation","Census parent")
        for sibling in (r["id"] for r in forks if r["parent"]==parent):
            for path in ("forks/"+sibling,"dynamics-forks/"+sibling,"quality-forks/"+sibling+"-qwen","quality-forks/"+sibling+"-gemma"):
                must(path in record,"Incomplete credited parent family "+path)
        votes=[record["quality-forks/"+uid+"-"+m]["ideas"] for m in ("qwen","gemma")]
        d=record["dynamics-forks/"+uid]
        for i,s in enumerate(d["slots"]):
            expected=d["valid"] and all(x["choice"]=="novel" for v in votes for x in v[i]["votes"])
            must(expected==((uid,s["slot"]) in positives),"Frozen slot ballots")
            if not expected:continue
            item=positives[uid,s["slot"]]
            comps=sorted(r["id"] for r in eligible.values() if all(r[k]==f[k] for k in ("parent","depth","source","rep"))
                         and r["arm"] in ("keep","neutral","fresh"))
            must(comps==item["comparisons"],"Positive-slot comparison set")
            ballots=item["ballots"]
            must(len(ballots)==4 and all(x["score"]=="novel" for x in ballots),"Four novelty ballots")
            for ballot,raw in zip(ballots,[p for v in votes for p in v[i]["provenance"]]):
                ev=ballot["evidence"];part=ballot["part"]
                must(raw["evidence"]==ev and raw["vote"]["choice"]==part,"Original provenance ballot")
                if ev:
                    section=census["sections"][uid][part]
                    must(section[ev["start"]:ev["end"]]==ev["text"],"Provenance evidence offset")
            reported=[v["part"] if v["evidence"] else "unclear" for v in ballots]
            origin=reported[0] if len(set(reported))==1 and reported[0]!="unclear" else "unresolved"
            must(origin==item["first_part"],"Reported proposal origin")
    for uid,b in census["branches"].items():
        checkq(b["quote"]);raw=record["forks/"+uid];d=record["dynamics-forks/"+uid]
        must((b["valid"],b["decision"])==(d["valid"],d["decision"]),"Idea comparison decision")
        for s,original in zip(b["slots"],d["slots"]):
            q=s["quote"];checkq(q)
            must((q["start"],q["end"],q["text"])==(original["start"],original["end"],original["text"]),"Complete proposal")
            w=s["witness"]
            if not w:continue
            sc=book["scenarios"][raw["scenario_ref"]];a,bound=w["character_span"]
            must(q["text"][a:bound]==w["matched"] and w["before"]==sc["table"][["PINE","REED","FERN","MOSS","ASH"].index(w["code"])],"Witness source")
            def expressions(row):
                x,y,z=row
                return (x,y,z,x+y,y+z,x+z,2*x+z,2*y+x,2*z+y,x-y,y-z,z-x,max(x,y),min(z,y))
            for i,row in enumerate((w["before"],w["after"])):
                left,right=[expressions(row)[k] for k in sc["expr"]]
                must((left,right)==(w["first"][i],w["second"][i]),"Field witness arithmetic")
                must(w["passes"][i]==(left<=sc["first"] and right>=sc["second"]+sc["logical"]),"Field witness validity")
    inputs=RES/"figure_data"
    idea_fig=read(inputs/"idea-origins.json")
    must(idea_fig["credited"]==census["credited_slots"] and idea_fig["eligible"]==census["eligible"],"Idea figure denominators")
    for ex in idea_fig["examples"]:
        it=ex["item"];must(it==positives[it["id"],it["slot"]],"Idea figure case link")
        checkq(ex["proposal"]["quote"])
        if ex["comparison"]:
            checkq(ex["comparison"])
            fid=ex["fresh_id"]
            must(ex["comparison"]["record"]==fid and fid in it["comparisons"] and census["branches"][fid]["arm"]=="fresh","Paired comparison in idea figure")
        if ex["selection"]=="arithmetic":
            w=ex["proposal"]["witness"]
            same=next(s["witness"] for s in census["branches"][ex["fresh_id"]]["slots"] if s["quote"]==ex["comparison"])
            must(w["passes"]==[False,True] and (w["code"],w["after"])==(same["code"],same["after"]),"Matched arithmetic witness")
    atlas=read(inputs/"atlas.json")
    must(atlas["cells"]==inc["cells"] and atlas["effects"]==inc["contrasts"],"Atlas/result mismatch")
    members={r["id"]:r for r in cards}
    anatomy=read(inputs/"anatomy.json")
    for station in anatomy["cases"]:
        card=station["case"];must(card==members[card["id"]],"Anatomy case link")
        matrix=book["records"]["detected/"+card["parent"]]["matrix"]
        lo=station["first_move"]-1;hi=lo+len(station["matrix"])
        must(station["matrix"]==[v[lo:hi] for v in matrix[lo:hi]],"Anatomy recurrence matrix")
    fs=read(RES/"metrics/fork-summary.json");passage=read(inputs/"passage.json")
    if passage["case"]:must(passage["case"]==members[passage["case"]["id"]],"Passage case link")
    must(passage["effects"]==[v for v in fs["effects"] if v["depth"]=="early" and v["arm"]=="keep"],"Passage paired estimates")
    must(read(inputs/"facts.json")["facts"]==fs["facts"],"Fact-swap curve data")
    routes=read(inputs/"routes.json");pop=routes["population"]
    must(routes["curves"]==[r for r in fs["routes"] if pop and [r["model"],r["source"]]==pop and r["depth"]=="early"],"Competing-endpoint curve data")
    must(sum(v["n"] for v in routes["paths"])==routes["n"],"Flow denominator")
    if routes.get("failed_example"):
        b=routes["failed_example"]["branch"]
        checkq(b["quote"]);must(not b["valid"] and b["arm"]=="reframe","Failed comparison selection")
    ft=read(inputs/"training.json");tr=read(RES/"metrics/training.json")
    must(ft["fits"]==tr["fits"] and ft["contrasts"]==tr["contrasts"],"Training figure/input estimates")
    cal=read(inputs/"calibration.json");known=read(manifest/"calibration.json")
    must({r["id"] for r in cal["cases"]}=={r["id"] for r in known["keyed_records"]},"Calibration fixture split")
    for cell in cal["groups"]:
        g=[r for r in cal["cases"] if r["kind"]==cell["kind"]]
        must(len(g)==cell["n"] and all(cell["cycles"][k]==sum(r["predictions"][k] for r in g) for k in cell["cycles"]),"Keyed figure count")
    for fit in read(manifest/"fits.json"):
        if fit["status"]=="fit" and fit["arm"]=="combined" and fit["seed"]==17:
            for fn,m in fit["files"].items():
                must(digest((RES/"adapters/combined-17"/fn).read_bytes())==m["sha256"],"Release adapter mismatch")
    figs=read(manifest/"figure-lineage.json")
    must(len(figs)==9,"Incomplete figure set")
    for name,f in figs.items():
        must(digest((ROOT/f["input"]).read_bytes())==f["sha256"],"Figure/data lineage "+name)
        for extra in f.get("additional_inputs",[]):
            must(digest((ROOT/extra["path"]).read_bytes())==extra["sha256"],"Supplementary figure input "+name)
        with fitz.open(ROOT/f["figure"]) as d:
            must(len(d)==1 and bool(d[0].get_text().strip()),"Figure has no rendered labels")
            page=d[0]
            for x0,y0,x1,y1,*rest in page.get_text("blocks"):
                must(x0>=1 and y0>=1 and x1<=page.rect.width-1 and y1<=page.rect.height-1,"Clipped figure text "+name)
    tex=(ROOT/"report.tex").read_text()
    if (RES/"prose_continuation/summary.json").is_file():
        from prose_continuation.paper import compose as integrated
        expected=integrated()
    elif (RES/"prose_priority/headline.json").is_file():
        from prose_priority.paper import compose as integrated
        expected=integrated()
    elif (RES/"recovery_confirmation/summary.json").is_file():
        from recovery_confirmation.paper import compose as integrated
        expected=integrated()
    elif (RES/"priority_clause/summary.json").is_file():
        from priority_clause_report import compose as integrated
        expected=integrated()
    elif (RES/"control_replay/summary.json").is_file():
        from control_replay_report import compose as integrated
        expected=integrated()
    elif (RES/"priority/gate.json").is_file():
        from priority_report import compose as integrated
        expected=integrated()
    elif (RES/"rescue/gate.json").is_file():
        from rescue_report import compose as integrated
        expected=integrated()
    elif (RES/"first_decision/gate.json").is_file():
        from first_decision_report import compose as integrated
        expected=integrated()
    elif (RES/"prerequisites/gate.json").is_file():
        from prerequisite_report import compose as integrated
        expected=integrated()
    elif (RES/"detours/registration.json").is_file():
        from detours_report import compose as integrated
        expected=integrated()
    else:
        expected=compose()
    must(tex==expected,"Manuscript no longer agrees with committed result rows")
    for name in figs:must("figures/"+name+".pdf" in tex,"Missing figure reference "+name)
    bib=(ROOT/"references.bib").read_text()
    for refs in re.findall(r"\\cite[pt]?\{([^}]+)\}",tex):
        for ref in refs.split(","):must(re.search(r"@\w+\{"+re.escape(ref)+",",bib),"Unresolved bibliography key "+ref)
    with fitz.open(ROOT/"report.pdf") as doc:
        txt="\n".join(p.get_text() for p in doc)
        must(len(doc)>=6 and len(txt)>9000,"Manuscript PDF incomplete")
        for label in ("Questions and prior evidence","Case ledger and exact evidence","Compute, storage and reconstruction","References"):
            must(label in " ".join(txt.split()),"PDF section missing "+label)
        must("??" not in txt and "[?]" not in txt,"Unresolved reference in PDF")
        for p in doc:
            for block in p.get_text("blocks"):
                x0,y0,x1,y1=block[:4]
                must(x0>=1 and y0>=1 and x1<=p.rect.width-1 and y1<=p.rect.height-1,f"Page {p.number+1} has text outside media")
            pix=p.get_pixmap(matrix=fitz.Matrix(.45,.45),alpha=False)
            must(min(pix.samples)<145,f"Page {p.number+1} failed to rasterize")
    log=ROOT/"report.log"
    if log.is_file():
        content=log.read_text(errors="replace")
        must(not re.search(r"(undefined references|Citation .* undefined|Reference .* undefined)",content,re.I),"TeX cross references")
        overflow=[float(x) for x in re.findall(r"Overfull \\[hv]box \(([\d.]+)pt too (?:wide|high)\)",content)]
        must(not any(x>3 for x in overflow),"TeX overflow "+str(overflow))
    print(f"Verified {len(index)} archive IDs, {len(trials)} native trials, {len(forks)} forks, {len(cards)} cards and {len(figs)} main figures.")


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--archive",type=Path);a=p.parse_args()
    audit(a.archive)
