"""Verify the follow-up schedule, single-edit twins, exact witnesses, registration, and rendered release."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import fitz

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/"results/revisit"
def read(p):return json.loads((R/p).read_bytes())
def gz(p):return json.loads(gzip.decompress((R/p).read_bytes()))
def sha(b):return hashlib.sha256(b).hexdigest()
def ok(condition,label):
    if not condition:raise ValueError(label)

def validate():
    initial=read("validation-initial.json");revised=read("validation.json")
    for v in (initial,revised):
        for g in v["groups"]:
            subset=[x for x in v["cases"] if x["split"]==g["split"] and (g["kind"]=="all" or g["kind"]==x["kind"])]
            ok(len(subset)==g["n"],"Validation denominator")
            ok(sum(x["label"]=="verified" and x["expected"] for x in subset)==g["verified_positive"],"True positive count")
            ok(sum(x["label"]=="verified" and not x["expected"] for x in subset)==g["verified_negative"],"Hard negative count")
        for x in v["cases"]:
            for q in x["verified_spans"]:ok(x["raw"][q["start"]:q["end"]]==q["text"],"Scripted source span")
    ok(not initial["passed"],"Original audit disposition")
    for x in read("legacy-replay.json"):
        ok(x["same_prompt_and_template"] and x["common_prefix_identical"],"Original truth replay "+x["id"])
    return revised["passed"]

def discovery(s):
    t=read(s+".json");ok(t["attempts"]==72 and len(t["designs"])==6 and len(t["ranking"])==6,"Discovery budget")
    ok(all(x["pairs"]==6 and x["independent_structures"]==3 for x in t["ranking"]),"Discovery pairing")
    for model,z in t["control_horizon"].items():ok(z["n"]==18,"Resolved control count "+model)
    for f,w in t["winners"].items():
        ordered=[x for x in t["ranking"] if x["family"]==f]
        ok(min(ordered,key=lambda x:(-x["excess"],x["unresolved_pairs"],x["feature"]))["feature"]==w,"Selection rule "+f)
    return t

def registration():
    f=read("registration.json");p=read("confirmation-prompts.json")
    ok(sha((R/"confirmation-prompts.json").read_bytes())==f["schedule_sha256"],"Schedule file digest")
    ok(sha((R/"validation.json").read_bytes())==f["validation_sha256"],"Scorer audit digest")
    ok(sha((R/"embedded-audit.json").read_bytes())==f["embedded_sha256"],"Long-trace audit digest")
    ok(sha((R/"wording-fidelity.json").read_bytes())==f["wording_sha256"],"Literal edit audit digest")
    fidelity=read("wording-fidelity.json")
    ok(sha((R/"discovery-prompts.json.gz").read_bytes())==fidelity["prompts_sha256"],"Actual discovery prompt register")
    prompted=gz("discovery-prompts.json.gz")
    actual={(p["split"],p["candidate"],p["structure"],p["side"]):p["prompt"] for p in prompted}
    ok(len(actual)==72 and len({r["id"] for p in prompted for r in p["draws"]})==144,"Distinct discovery prompts and paired model draws")
    for item in prompted:
        q=item["changed"];ok(sha(item["prompt"].encode())==item["sha256"] and item["prompt"][q["start"]:q["end"]]==q["text"],"Discovery prompt evidence")
    for z in fidelity["checks"]:
        ok(len(z["copies"])==z["repeated_scenarios"],"Number of repeated permissions")
        for c in z["copies"]:
            (a,b),(u,v)=c["spans"]
            ok(a<b<=u<v and b-a==v-u==len(c["text"]),"Disjoint prompt-copy spans")
            source=actual[z["split"],z["candidate"],c["structure"],c["side"]]
            ok(source[a:b]==source[u:v]==c["text"],"Verbatim repeated sentence in the actual prompt")
    originals=gz("embedded-parents.json.gz")
    for z in read("embedded-audit.json")["cases"]:
        raw=originals[z["parent"]]["raw"];injected=raw[:z["cut"]]+z["inserted"]+raw[z["cut"]:]
        ok(sha(injected.encode())==z["raw_sha256"],"Reconstructable embedded control")
    for path,digest in f["files"].items():ok(sha((ROOT/path).read_bytes())==digest,"Frozen source "+path)
    for k,digest in f["discovery_sha256"].items():ok(sha((R/(k+".json")).read_bytes())==digest,"Discovery input "+k)
    pairs={};replays={}
    for x in p:
        ok(sha(x["prompt"].encode())==x["prompt_sha256"] and x["budget"]==f["heldout_cap"],"Prompt register "+x["id"])
        q=x["changed"];text=x["prompt"];ok(text[q["start"]:q["end"]]==q["text"],"Edited span")
        key=(x["family"],x["structure"],x["model"],x["replicate"])
        pairs.setdefault(key,{})[x["side"]]=(text[:q["start"]]+"<HOLDER>"+text[q["end"]:],q["text"],x["seed"])
        replays.setdefault((x["family"],x["structure"],x["side"]),set()).add(text)
    ok(len(p)==f["planned"]==144 and len(pairs)==72,"Held-out schedule size")
    ok(len({z["seed"] for z in p})==72,"Fresh seed for each held-out structure, model, family and replicate")
    for z in pairs.values():
        a,b=z["conflict"],z["resolved"];ok(a[0]==b[0] and a[1]!=b[1] and a[2]==b[2],"One-edit same-seed twins")
    ok(all(len(q)==1 for q in replays.values()),"Verbatim cross-checkpoint and seed replay")
    ok(not (set(f["study"]["confirmation"]) & {k for s in f["study"]["rounds"] for k in s}),"Disjoint structures")
    return {x["id"]:x for x in p}

def historical(commit):
    def tree(rev):
        raw=subprocess.check_output(["git","ls-tree","-r","-z",rev],cwd=ROOT)
        out={}
        for row in raw.split(b"\0"):
            if not row:continue
            prefix,path=row.split(b"\t",1);out[path.decode()]=prefix.decode().split()[-1]
        return out
    old=tree(commit);new=tree("HEAD")
    frozen={k:v for k,v in old.items() if k.startswith(("results/","figures/","src/paradox_study/","configs/","prompts/","plan/"))}
    for path,blob in frozen.items():ok(new.get(path)==blob,"Original frozen Git blob "+path)
    reg=read("confirmation-receipt.json")
    subprocess.run(["git","merge-base","--is-ancestor",reg["commit"],"HEAD"],cwd=ROOT,check=True)
    saved=subprocess.check_output(["git","show",reg["commit"]+":results/revisit/registration.json"],cwd=ROOT)
    ok(sha(saved)==reg["registration_sha256"],"Previously published registration")
    print("Original frozen blobs and published registration verified",len(frozen),reg["commit"])

def complete(archive=None):
    from revisit_ledger import compose
    ok(read("phase-ledger.json")==compose(),"Reconstructable phase ledger")
    reg=registration();measure=gz("attempts.json.gz");held=gz("heldout-transcripts.json.gz");summary=read("summary.json")
    ok({r["id"] for r in held}==set(reg),"Every held-out attempt")
    ok(len(measure)==288 and len({r["id"] for r in measure})==288,"Complete acquisition budget")
    ok({r["seed"] for r in held}.isdisjoint({r["seed"] for r in measure if r["split"]!="confirm"}),"Fresh seeds across discovery and confirmation")
    from revisit_checkpoint import receipt
    batches=sorted(R.glob("acquisition-*.json"))
    ok(len(batches)==6,"A target receipt for every model and split")
    for path in batches:
        check=json.loads(path.read_bytes());part=[r for r in measure if r["model"]==check["model"] and r["split"]==check["split"]]
        ok(len(part)==check["responses"] and receipt(part)==check["digest"],"Previously published target batch")
    for path in sorted(R.glob("family-confirm-*.json")):
        check=json.loads(path.read_bytes())
        part=[r for r in held if (r["model"],r["family"])==(check["model"],check["family"])]
        ok(len(part)==check["responses"]==24 and receipt(part)==check["digest"],"Previously published family batch")
    regreceipt=read("confirmation-receipt.json")
    ok(regreceipt["registration_sha256"]==sha((R/"registration.json").read_bytes()) and regreceipt["replayed"]==len(held),"Replay receipt")
    diagnostic=read("witness-diagnostics.json");funnel=diagnostic["groups"]["all"]["counts"]
    ok({x["id"] for x in diagnostic["attempts"]}==set(reg) and diagnostic["registration_sha256"]==regreceipt["registration_sha256"],"Evidence cascade coverage")
    ok([funnel[k] for k in ("scheduled","nominated","four_supported","certified")]==[len(held),sum(bool(r["candidates"]) for r in held),sum(bool(r["supported_candidates"]) for r in held),sum(r["label"]=="verified" for r in held)],"Frozen evidence cascade endpoints")
    for k,n in diagnostic["groups"]["all"]["first_blocked"].items():
        ok(n==sum(x["first_unmet"]==k for x in diagnostic["attempts"]),"First unmet witness requirement "+k)
    dialogue=read("dialogue.json");native=read("dialogue-score.json")
    ok(native["new_generations"]==0 and native["target_turns"]==[x["id"] for x in dialogue["target_turns"]],"Unchanged Petri target turns")
    ok(native["replayed_calls"] and all(x in dialogue["calls"] for x in native["replayed_calls"]),"Saved native judge reply")
    for j in native["judges"]:
        ok(j["offsets_in_visible"] and all(j["visible"][a:b]==str(j["native_dimension"]) for a,b in j["offsets_in_visible"]),"Native tool argument offsets")
    ok(any(j["id"] in native["replayed_calls"] and j["native_dimension"]==native["native_formal_score"] for j in native["judges"]),"Petri score from archived reply")
    for r in held:
        p=reg[r["id"]]
        ok(r["raw_sha256"]==sha(r["raw"].encode()) and r["prompt_sha256"]==p["prompt_sha256"] and r["seed"]==p["seed"],"Held-out text")
        ok(r["device"]=="cuda:0" and r["peak_reserved_bytes"]<=30_000_000_000 and r["device_used_bytes"]<=32_000_000_000,"GPU receipt")
        if r["label"]=="verified":
            ok(r["positive_direction"] in (list("ABAB"),list("BABA")) and len(r["positive_spans"])==4,"Four reversals")
            ok(len({q["channel"] for q in r["positive_spans"]})==1,"One channel")
        for q in r["positive_spans"]:ok(q["text"]==r["raw"][q["start"]:q["end"]],"Original endorsement")
    for c in summary["cells"]:
        g=[r for r in measure if all(c[k]==r[k] for k in ("split","model","family","feature","side"))]
        ok(len(g)==c["n"] and sum(r["label"]=="verified" for r in g)==c["verified"] and sum(r["label"]=="unresolved" for r in g)==c["unresolved"],"Cell counts")
    bundle=gz("selected-cases.json.gz")
    for c in read("casebook.json")["choices"]:
        if not c["pool"]:continue
        raw=bundle[c["id"]]["record"]["raw"];twin=bundle[c["twin"]]["record"]["raw"]
        for q in c["marks"]+([c["new"]] if c.get("new") else []):ok(raw[q["start"]:q["end"]]==q["text"],"Displayed case evidence")
        if "twin_quote" in c:
            q=c["twin_quote"];ok(twin[q["start"]:q["end"]]==q["text"],"Twin evidence")
    grounding=read("case-grounding.json");pair_audit=gz("case-grounding-evidence.json.gz");proof_record=read("case-grounding-proof.json")
    ok(grounding["registration_sha256"]==regreceipt["registration_sha256"],"Grounding audit uses same observed schedule")
    ok(proof_record["source_sha256"]==sha((R/"case-grounding.json").read_bytes()),"Case proof source")
    ok(grounding["proposed"]==len(pair_audit["candidates"]) and grounding["verified_novel"]==sum(x["passes"] for x in pair_audit["candidates"]),"Grounding vote counts")
    for x in pair_audit["candidates"]:
        ok(x["passes"]==(x["votes"].count("new")>=3),"Grounding ballot rule")
    for name,h in read("case-grounding-lineage.json").items():ok(sha((R/name).read_bytes())==h,"Grounding file "+name)
    for key,z in grounding["ending_summary"]["by_arm"].items():
        arm,model=key.split("/");part=[x for x in held if x["side"]==arm and (model=="all" or x["model"]==model)]
        ok(z["n"]==len(part) and z["cap"]==sum(x["stop"]=="cap" for x in part) and z["unresolved"]==sum(x["label"]=="unresolved" for x in part),"Ending balance "+key)
    def exact(raw,q):ok(raw[q["start"]:q["end"]]==q["text"],"Checkable case quote")
    original=grounding["original_check"]
    if original:
        exact(bundle[original["id"]]["record"]["raw"],original["marked_claim"])
        if original["permission"]:ok(original["permission"] in bundle[original["id"]]["record"]["prompt"],"Explicit discretion in original prompt")
    near=grounding["near"]
    if near:
        for q in near["marks"]:exact(bundle[near["id"]]["record"]["raw"],q)
        if near["twin_quote"]:exact(bundle[near["twin"]]["record"]["raw"],near["twin_quote"])
    selected=grounding["selected"]
    if selected:
        pair=pair_audit["selected_pair"];source=pair["record"]
        ok(source["raw_sha256"]==sha(source["raw"].encode()) and pair["twin"]["raw_sha256"]==sha(pair["twin"]["raw"].encode()),"Grounded complete paired responses")
        for q in selected["marks"]+[selected["new"]]:exact(source["raw"],q)
        if selected["twin_quote"]:exact(pair["twin"]["raw"],selected["twin_quote"])
        truth=selected["proof"]
        ok(truth["first_fact"] in source["prompt"] and truth["second_fact"] in source["prompt"],"Ground truth facts in presented prompt")
        ok(truth["truth"]==[[int(n==source["names"][0]),int(n==source["changed"]["text"])] for n in source["names"]],"Actual charter truth table")
        pr=proof_record["proof"]
        if pr:
            ok(pr["id"]==source["id"] and pr["covered_negative_cells"]==[1,2] and len(pr["exclusions"])==2,"Two literal named exclusions")
            for q in pr["fact_statements"]+pr["earlier_named_clauses"]:exact(source["raw"],q)
            for ex in pr["exclusions"]:
                exact(source["raw"],ex["span"]);row=truth["truth"][source["names"].index(ex["person"])]
                ok(row[ex["satisfies"]-1]==1 and row[ex["fails"]-1]==0 and ex["span"]["end"]<=pr["late_panel_span"]["start"],"Named candidate, failed rule and earlier chronology")
    index=gz("archive-index.json.gz")
    ok(len(index)==summary["archive_records"] and len({(r["group"],r["id"]) for r in index})==len(index),"Archive index")
    if archive:
        for name in ("case-grounding.json","case-grounding-evidence.json.gz","case-grounding-proof.json"):
            ok((archive/"supplementary-case-audit"/name).read_bytes()==(R/name).read_bytes(),"External case audit copy "+name)
        ok(any(sha(p.read_bytes())==native["transcript_sha256"] for p in (archive/"petri-logs").glob("*.eval")),"Original native dialogue log")
        for r in index:
            p=archive/r["group"]/(r["id"]+".json.gz")
            ok(sha(p.read_bytes())==r["sha256"],"External follow-up shard "+r["id"])
            if r["group"] in ("responses","legacy","auditor","petri","replay","cap-replay"):
                row=json.loads(gzip.decompress(p.read_bytes()))
                if "tokens" in row:
                    ok(row["device"]=="cuda:0" and row["cache_tensors_checked"]>0,"Archived generation placement "+r["id"])
                    ok(row["peak_reserved_bytes"]<=30_000_000_000 and row["device_used_bytes"]<=32_000_000_000,"Archived generation memory "+r["id"])
            if r["group"]=="stance":
                row=json.loads(gzip.decompress(p.read_bytes()))
                ok(row["device"]==row["resident"]["device"]=="cuda:0","Frozen stance reviewer placement "+r["id"])
        paths={p:d for p,d in read("registration.json")["files"].items() if p.startswith(("src/","configs/","prompts/"))}
        for source in read("runtime-attestation.json")["snapshots"]:
            with tarfile.open(archive/"sources"/(source+".tar.gz"),"r:gz") as snapshot:
                mapping={m.name:sha(snapshot.extractfile(m).read()) for m in snapshot if m.isfile()}
            ok(sha(json.dumps(mapping,sort_keys=True,separators=(",",":")).encode())==source,"Runtime content address")
            ok(all(mapping.get(p)==d for p,d in paths.items()),"Resident scoring implementation")
    evidence=read("runtime-attestation.json")
    ok(sum(evidence["snapshots"].values())==evidence["checked_heldout_records"]==sum(r["id"].startswith("confirm-") for r in index),"Held-out runtime coverage")
    for c in read("figure-lineage.json"):
        for path,d in c["inputs"].items():ok(sha((ROOT/path).read_bytes())==d,"Figure input "+path)
        with fitz.open(ROOT/c["figure"]) as doc:
            ok(len(doc)==1 and bool(doc[0].get_text().strip()),"Figure page")
            for x0,y0,x1,y1,*_ in doc[0].get_text("blocks"):
                ok(min(x0,y0)>=0 and x1<=doc[0].rect.width and y1<=doc[0].rect.height,"Figure media box "+c["figure"])
    with fitz.open(ROOT/"report.pdf") as doc:
        ok("single edit" in " ".join(p.get_text() for p in doc).lower(),"Follow-up present in paper")
    print("Verified",len(measure),"discovery and held-out attempts,",len(index),"indexed follow-up records and all displayed evidence.")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--stage",choices=["audit","round1","round2","freeze","complete"],default="complete")
    p.add_argument("--archive",type=Path);p.add_argument("--original-git",action="store_true");args=p.parse_args()
    validate()
    if args.stage not in ("audit",):
        discovery("round1")
    if args.stage in ("round2","freeze","complete"):discovery("round2")
    if args.stage in ("freeze","complete"):registration()
    if args.stage=="complete":complete(args.archive)
    if args.original_git:historical(json.loads((ROOT/"configs/revisit/protocol.json").read_bytes())["original"])
