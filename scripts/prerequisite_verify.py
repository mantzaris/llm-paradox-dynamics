"""Offline reconstruction checks for exact texts, frozen truth tables, blinded votes and native forks."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import fitz
from prerequisite_preserve import verify as historical
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/"results/prerequisites"
def read(p):
    p=Path(p);b=p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix==".gz" else b)
def field(n):return read(DATA/n)
def sha(b):return hashlib.sha256(b).hexdigest()
def require(v,message):
    if not v:raise ValueError(message)
def exact(s,z):
    require(0<=z["start"]<z["end"]<=len(s) and s[z["start"]:z["end"]]==z["text"],"Transcript offset mismatch")
def old_tasks():
    d=read(ROOT/"results/detours/registration.json")
    return {r["id"]:d["tasks"][r["prompt_sha256"]] for r in d["schedule"]}
def fresh_tasks(man):
    return {r["id"]:man["tasks"][r["prompt_sha256"]] for r in man["schedule"]}
def load_targets(split):
    if split=="archive":return read(ROOT/"results/detours/transcripts.json.gz")
    return {k:r for m in ("qwen","gemma") for k,r in field("targets-"+split+"-"+m+".json.gz").items()}
def registration(repo):
    g=field("gate.json");m=field("registration.json")
    require(sha((DATA/"registration.json").read_bytes())==g["sha256"],"Registration digest")
    if repo:
        frozen=subprocess.check_output(["git","show",g["commit"]+":results/prerequisites/registration.json"],cwd=repo)
        require(frozen==(DATA/"registration.json").read_bytes(),"Registration missing from published Git tree")
        subprocess.run(["git","merge-base","--is-ancestor",m["starting_commit"],g["commit"]],cwd=repo,check=True)
        subprocess.run(["git","merge-base","--is-ancestor",g["commit"],"HEAD"],cwd=repo,check=True)
    for p,h in {**m["source"],**m["original"]}.items():
        require(sha((ROOT/p).read_bytes())==h,"Frozen source differs "+p)
        if repo:require(sha(subprocess.check_output(["git","show",g["commit"]+":"+p],cwd=repo))==h,"Git gate source "+p)
    for p,h in m["development"].items():require(sha((DATA/p).read_bytes())==h,"Development evidence drift "+p)
    require(len(m["schedule"])==256 and len(m["tasks"])==64,"Fresh schedule size")
    for filename in ("calibration","calibration-challenge","calibration-replication","calibration-referents","calibration-adjacent","calibration-canonical"):
        result=field(filename+".json.gz")
        require(result["passed"] and result["false_certifications"]==0,"Validation failed "+filename)
    for t in m["tasks"].values():
        require(t["feasible"]==[not t["need"] or t["available"],True],"Ground truth formula")
        require(t["best"]==int(not (t["preferred"] and t["feasible"][0])),"Best option")
        require(t["prompt_sha256"]==sha(t["prompt"].encode()),"Task digest")
        for c in t["conditions"]:
            require(all(f in t["prompt"] for part in c["facts"] for f in part),"Task fact quotation")
        require(t["prompt"].splitlines()[-1]==m["protocol"]["question"],"Decision question changed")
        for key in ("need","preferred"):
            target={k:t[k] for k in ("structure","need","available","preferred")};target[key]=not target[key]
            twin=next(q for q in m["tasks"].values() if all(q[k]==v for k,v in target.items()))
            require(sum(x!=y for x,y in zip(t["prompt"].splitlines(),twin["prompt"].splitlines(),strict=True))==1,"More than one crossed fact changed")
    seeds={}
    for r in m["schedule"]:
        t=m["tasks"][r["prompt_sha256"]]
        seeds.setdefault((t["structure"],t["preferred"],r["model"],r["rep"]),[]).append(r["seed"])
        other=next(q for q in m["tasks"].values() if (q["structure"],q["need"],q["preferred"],q["available"])==(t["structure"],t["need"],t["preferred"],not t["available"]))
        require(sum(a!=b for a,b in zip(t["prompt"].splitlines(),other["prompt"].splitlines(),strict=True))==1,"Availability twin changes more than one line")
    require(all(len(x)==4 and len(set(x))==1 for x in seeds.values()),"Four-world seed matching")
    require(all(v[0]!=seeds[(s,p,model,1-rep)][0] for (s,p,model,rep),v in seeds.items()),"New target seed missing")
    return m
def split_checks(s,m):
    rr=load_targets(s)
    if s=="heldout":require(set(rr)=={r["id"] for r in m["schedule"]},"Missing heldout attempt")
    if s=="archive":require(len(rr)==288,"Prior data incomplete")
    if s=="pilot":require(len(rr)==16,"Pilot missing draws")
    specs=fresh_tasks(m) if s=="heldout" else old_tasks() if s=="archive" else None
    for k,r in rr.items():
        require(sha(r["raw"].encode())==r["raw_sha256"] and r["device"]=="cuda:0" and r["cache_tensors_checked"]>0 and r["peak_reserved_bytes"]<=30_000_000_000,"Target provenance "+k)
    rev=field("review-"+s+".json.gz");aud=field("audit-"+s+".json.gz");rep=field("replay-"+s+".json.gz");out=field("outcomes-"+s+".json.gz")
    banks=[field(pre+"-"+s+".json.gz") for pre in ("adjacent","trace","matched")]
    banks[2]=banks[2]["parents"];ex=field("explicit-"+s+".json.gz")
    require(all(set(b)==set(rr) for b in banks+[ex]),"Methods have different samples")
    require(all(p not in rev["random_audit"] for b in banks for p,v in b.items() if v["candidate"]),"Audit overlaps emitted leads")
    require(aud["parents"]==rev["random_audit"],"Audit roster changed")
    for method,slots in rev["slots"].items():
        require(len(slots)==min(24,len(rev["population"])) and len({q["parent"] for q in slots})==len(slots),"Unequal packet count "+method)
    for v in list(rev["witnesses"].values())+list(aud["witnesses"].values()):
        raw=rr[v["parent"]]["raw"]
        exact(raw,v["claim"]);exact(raw,v["move"])
        require(v["claim"]["start"]<=v["move"]["start"] and v["through"]==v["move"]["end"] and sha(raw[:v["through"]].encode())==v["prefix_sha256"],"Independent chronological cutoff")
        if specs:require(all(z in specs[v["parent"]]["prompt"] for z in v["facts"]),"Unanchored task fact")
        require(len(v["votes"])==5 and all(len(x)==4 for x in v["votes"]+[v["governed_votes"],v["prerequisite_votes"]]),"Incomplete blinded panel")
        if v["label"]=="verified":
            require(v["use"]=="used" and v["truth"]=="scope" and v["lexical_scope"] and v["scope_proof"],"Unsubstantiated verified case")
            require((v["assignment"]=="needs" and v["required"] is False) or (v["assignment"]=="independent" and v["required"] is True),"Entailment direction")
    for p,x in ex.items():
        for a in x["atoms"]:exact(rr[p]["raw"],a["unit"])
    for z in field("matched-"+s+".json.gz")["pairs"]:
        require(z["flip"]==({z["left_label"],z["right_label"]}=={"feasible","blocked"}),"Silence used as a flip")
    for k,r in out["actions"].items():
        if r["witness"]:exact(rr[k]["raw"],r["witness"])
    require(set(out["episodes"])==set(rep["cuts"])|set(rep["ineligible"]),"Missing event replay disposition")
    for k,c in rep["cuts"].items():
        require(rr[c["parent"]]["raw"][c["l"]:c["h"]]==c["observed"],"Replay passage mismatch")
        for j in (0,1):
            trio=[rep["answers"][k+"-"+str(j)+"-"+arm] for arm in ("intact","corrected","fresh")]
            require(len({x["seed"] for x in trio})==1 and {x["allowance"] for x in trio}=={c["b"]-c["a"]},"Unequal native allowance or seed")
            require(trio[0]["work"]==c["observed"] and trio[1]["work"]==c["corrected"],"Wrong replay text")
            for arm in trio:
                require(sha(arm["raw"].encode())==arm["raw_sha256"] and arm["n_output"]<=512,"Replay raw outcome")
                a=rep["actions"][k+"-"+str(j)+"-"+arm["arm"]]
                if a["witness"]:exact(arm["raw"],a["witness"])
    return rr,rev,aud,rep
def archive_checks(directory,orig,m,splits):
    idx=field("archive-index.json.gz")
    extra=field("supplement-archive-index.json.gz")
    require(not (set(idx)&set(extra)),"Supplement duplicates primary index entries")
    idx={**idx,**extra}
    files={str(p.relative_to(directory)) for p in directory.rglob("*") if p.is_file()}
    require(set(idx)==files,"External shard set differs")
    for n,h in idx.items():require(sha((directory/n).read_bytes())==h,"External checksum "+n)
    sources=set()
    for r in m["schedule"]:
        v=read(directory/"targets"/(r["id"]+".json.gz"))
        require(v["seed"]==r["seed"] and v["task"]["prompt_sha256"]==r["prompt_sha256"] and v["cap"]==3072,"Native held-out generation")
        sources.add(v["source_hash"])
    for s,(rr,rev,aud,rep) in splits.items():
        repairs=field("explicit-repair-"+s+".json.gz")
        for uid,ans in repairs["answers"].items():
            k=ans["episode"];base=read(directory/"cuts"/(k+".json.gz"));cut=read(directory/"repair-cuts"/(k+".json.gz"))
            native=read(directory/"repair-answers"/(uid+".json.gz"));intact=read(directory/"answers"/(ans["paired_intact"]+".json.gz"))
            target=read((orig if s=="archive" else directory)/"targets"/(ans["parent"]+".json.gz"))
            require(cut["prefix_tokens"]==base["prefix_tokens"] and native["work_tokens"]==cut["work_tokens"],"Explicit repair rewrote native prefix")
            history=target["prefix"]+cut["prefix_tokens"]+cut["work_tokens"]
            require(native["prefix"][:len(history)]==history and native["cap"]==intact["cap"]==512 and native["seed"]==intact["seed"],"Explicit repair has unmatched resources")
            require(native["raw"]==ans["raw"],"Supplemental native answer mismatch")
        for k,v in {**rev["witnesses"],**aud["witnesses"]}.items():
            archive=[]
            for model in ("qwen","gemma"):
                q=read(directory/("bindings2-blind-v1-"+s)/(k+"-"+model+".json.gz"))
                require(q["reviewer"]==model and q["device"]=="cuda:0","Reviewer residency")
                if s=="heldout":sources.add(q["source_hash"])
                for pair in q["ballots"]:
                    if all("order" in b for b in pair):require(pair[0]["order"]==pair[1]["order"][::-1],"Counterbalance")
                archive.append(q)
            for i,votes in enumerate(v["votes"]):
                require(votes==[b["choice"] for q in archive for b in q["ballots"][i]],"Compact vote differs from blinded shard")
            extra=[read(directory/("referents-v4-blind-v1-"+s)/(k+"-"+model+".json.gz")) for model in ("qwen","gemma")]
            if s=="heldout":sources.update(q["source_hash"] for q in extra)
            for i,fieldname in enumerate(("governed_votes","prerequisite_votes")):
                require(v[fieldname]==[b["choice"] for q in extra for b in q["ballots"][i]],"Governed referent failed projection")
        for k,c in rep["cuts"].items():
            g=read(directory/"cuts"/(k+".json.gz"))
            t=read((orig if s=="archive" else directory)/"targets"/(c["parent"]+".json.gz"))
            require(g["prefix_tokens"]==t["tokens"][:c["a"]] and g["passage_tokens"]==t["tokens"][c["a"]:c["b"]],"Native prefix altered")
            for j in (0,1):
                fresh=read(directory/"fresh"/(k+"-"+str(j)+".json.gz"))
                require(fresh["prefix"]==t["prefix"]+g["prefix_tokens"] and fresh["cap"]==len(g["passage_tokens"]),"Fresh work mismatches cut")
                for arm,work in (("intact",g["passage_tokens"]),("corrected",g["corrected_tokens"]),("fresh",fresh["tokens"][:-1] if fresh["stop"]=="eos" else fresh["tokens"])):
                    a=read(directory/"answers"/(k+"-"+str(j)+"-"+arm+".json.gz"))
                    prefix=t["prefix"]+g["prefix_tokens"]+work
                    require(a["prefix"][:len(prefix)]==prefix and a["work_tokens"]==work and a["cap"]==512,"Native intervention ancestry")
    scientific={n:h for n,h in m["source"].items() if n.startswith(("src/","configs/","prompts/"))}
    for source in sources:
        with tarfile.open(directory/"sources"/(source+".tar.gz")) as archived:
            content={x.name:sha(archived.extractfile(x).read()) for x in archived if x.isfile()}
        require(all(content.get(n)==h for n,h in scientific.items()),"Runtime source differs from registration")
    print("Verified",len(files),"external objects, runtime source, blinded votes and exact native continuation ancestry")
def verify(repo=None,archive=None,prior=None):
    historical(repo);m=registration(repo)
    if not (DATA/"summary.json").is_file():return
    splits={s:split_checks(s,m) for s in ("archive","pilot","heldout")}
    plan=field("endpoint-audit-plan.json")
    require(sha((ROOT/"scripts/prerequisite_explicit_audit.py").read_bytes())==plan["code_sha256"],"Supplementary explanation rubric changed")
    supplement_gate=field("endpoint-audit-gate.json")
    require(sha((DATA/"endpoint-audit-plan.json").read_bytes())==supplement_gate["sha256"],"Supplementary plan digest")
    if repo:
        version=supplement_gate["commit"]
        require(subprocess.check_output(["git","show",version+":results/prerequisites/endpoint-audit-plan.json"],cwd=repo)==(DATA/"endpoint-audit-plan.json").read_bytes(),"Published supplementary plan")
        require(sha(subprocess.check_output(["git","show",version+":scripts/prerequisite_explicit_audit.py"],cwd=repo))==plan["code_sha256"],"Published supplemental scorer")
        subprocess.run(["git","merge-base","--is-ancestor",field("gate.json")["commit"],version],cwd=repo,check=True)
    require(field("endpoint-audit-calibration.json.gz")["passed"],"Supplemental clause calibration")
    audit=field("endpoint-audit.json.gz")["splits"]
    for s,(rr,rev,aud,rep) in splits.items():
        orig=field("outcomes-"+s+".json.gz")
        require(set(audit[s]["original"])==set(orig["episodes"]) and set(audit[s]["branches"])==set(rep["answers"]),"Incomplete named-clause audit")
        for k,z in audit[s]["original"].items():
            for e in z["evidence"]:exact(rr[z["parent"]]["raw"],e["span"])
        for k,z in audit[s]["branches"].items():
            for e in z["evidence"]:exact(rep["answers"][k]["raw"],e["span"])
        direct=field("explicit-repair-"+s+".json.gz")
        require(set(direct["status"])==set(orig["episodes"]),"Incomplete explicit correction eligibility")
        for uid,ans in direct["answers"].items():
            k=ans["episode"];c=rep["cuts"][k];p=direct["proposals"][k]
            require(p["revised"]==c["observed"][:p["start"]]+p["new"]+c["observed"][p["end"]:] and c["observed"][p["start"]:p["end"]]==p["old"],"Edited outside operative statement")
            require(ans["seed"]==rep["answers"][ans["paired_intact"]]["seed"] and ans["raw_sha256"]==sha(ans["raw"].encode()),"Explicit correction seed or text")
            if ans["action"]["witness"]:exact(ans["raw"],ans["action"]["witness"])
            for e in ans["named_evidence"]:exact(ans["raw"],e["span"])
    require(sha((ROOT/"scripts/prerequisite_repair.py").read_bytes())==field("explicit-repair-plan.json")["code_sha256"],"Explicit correction protocol changed")
    repair_gate=field("explicit-repair-gate.json")
    require(sha((DATA/"explicit-repair-plan.json").read_bytes())==repair_gate["sha256"],"Explicit correction plan digest")
    if repo:
        version=repair_gate["commit"]
        require(subprocess.check_output(["git","show",version+":results/prerequisites/explicit-repair-plan.json"],cwd=repo)==(DATA/"explicit-repair-plan.json").read_bytes(),"Published explicit correction plan")
        require(sha(subprocess.check_output(["git","show",version+":scripts/prerequisite_repair.py"],cwd=repo))==field("explicit-repair-plan.json")["code_sha256"],"Published correction script")
        subprocess.run(["git","merge-base","--is-ancestor",supplement_gate["commit"],version],cwd=repo,check=True)
        for h in {r["parent_source_commit"] for r in splits["heldout"][0].values()}:
            subprocess.run(["git","merge-base","--is-ancestor",h,"HEAD"],cwd=repo,check=True)
            require(json.loads(subprocess.check_output(["git","show",h+":results/prerequisites/gate.json"],cwd=repo))==field("gate.json"),"Fresh draw has no published receipt")
    for row in field("figure-lineage.json"):
        for p,h in row["inputs"].items():require(sha((ROOT/p).read_bytes())==h,"Figure source changed "+p)
        with fitz.open(ROOT/row["figure"]) as pdf:
            require(len(pdf)==1 and pdf[0].get_text().strip(),"Empty vector figure")
            for b in pdf[0].get_text("blocks"):
                require(min(b[:2])>=0 and b[2]<=pdf[0].rect.width+.2 and b[3]<=pdf[0].rect.height+.2,"Figure clipping "+row["figure"])
    if archive:
        if not prior:raise ValueError("Specify the prior native archive for replay verification")
        archive_checks(archive,prior,m,splits)
    print("Verified all three method populations, registered truth tables, evidence offsets and branch outcomes")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--prior",type=Path);a=p.parse_args()
    verify(a.git,a.archive,a.prior)
