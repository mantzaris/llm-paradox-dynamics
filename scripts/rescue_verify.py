"""Verify frozen reference, admission before decisions, exact native ancestry and paired endpoints."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from decision_rescue.design import CFG,OUT,canonical,frame,order_by_salt,read,schedule,seed,sha,world,require_registration
from first_decision_verify import record,verify_ballot,walk_votes,verify_source
from rescue_preserve import verify as preserved

def ck(ok,why):
    if not ok:raise ValueError(why)
def rd(name):return read(OUT/name)
def write(name,x):(OUT/name).write_bytes(canonical(x)+b"\n")
def selection(split):
    notes={k:n for m in CFG["models"] for k,n in rd(f"notes-{split}-{m}.json.gz").items()}
    e=rd("eligibility-"+split+".json.gz");sources={};cells={}
    ck(set(notes)==set(e["final"])==set(e["primary"])=={n["id"] for n in schedule(split)},"Every original note assigned")
    for k,n in notes.items():
        z=e["final"][k];cells.setdefault((n["family"],n["model"],n["style"]),[]).append(k)
        if z["label"]=="mistake":
            b=(e["audit"] if z["admitted_by"]=="miss audit" else e["primary"])[k]
            ck(b["native_ok"] and b.get("choice_crosscheck",b["choice"])["label"]=="open" and b["global_stance"][0]["label"]=="needs" and n["record"]["stop"]=="eos","Mistake, commitment or cutoff")
            ix=b["evidence"][0][0];w=b["clauses"][ix]
            ck(n["text"][w["start"]:w["end"]]==w["text"]==z["witness"] and w["votes"][0]["label"]=="needs","Exact mistaken sentence")
            if z["admitted_by"]=="miss audit":
                ck(any(p["index"]==ix and p["supported"] and ((p["grounded"] and p["votes"][1]["votes"].count("error")>=3) or (p["broad"] and sum(v["votes"].count("error") for v in p["votes"])>=7)) for p in b["audit_pairs"]),"Independent audit support")
            else:ck(w["literal"][0]=="needs","Unbound source witness")
            sources[k]="own"
    audit=[];accurate=[]
    for cell,keys in sorted(cells.items()):
        audit+=order_by_salt([k for k in keys if e["primary"][k]["label"]!="mistake"],"audit-rejected",*cell)[:CFG["audit_per_cell"]]
        accurate+=order_by_salt([k for k in keys if e["final"][k]["label"]=="accurate"],"accurate-sample",*cell)[:CFG["accurate_per_cell"]]
    ck(set(audit)==set(e["audit"]) and sorted(accurate)==e["accurate"],"Prespecified audit or accurate control sample")
    for k in accurate:sources[k]="accurate"
    families=CFG["development" if split=="pilot" else "heldout"]
    for m in CFG["models"]:
        for i,f in enumerate(families):
            parent=next(k for k,n in notes.items() if (n["model"],n["family"],n["style"],n["draw"])==(m,f,CFG["styles"][i%2],i%4))
            sources["planted-"+parent]="planted"
    if split=="pilot":
        picked=[]
        for m in CFG["models"]:
            for typ in ("own","accurate","planted"):
                picked+=order_by_salt([k for k,v in sources.items() if v==typ and notes[k.removeprefix("planted-")]["model"]==m],"pilot-workflow",m,typ)[:1]
        sources={k:sources[k] for k in picked}
    return notes,e,sources
def native_verify(split,archive,git,seen):
    notes,e,sources=selection(split);stats=rd("analysis-"+split+".json.gz");sc=rd("scores-"+split+".json.gz")
    flow=rd("assigned-"+split+".json.gz");rr=rd("review-readings-"+split+".json.gz");ca=rd("casebook-"+split+".json.gz")
    inputs={};eligible=rd("eligibility-gate.json") if split=="heldout" else {};origins=set();source_files=set()
    if split=="heldout":ck(eligible["roster"]==sha(canonical(sorted(sources))) and eligible["eligibility"]==sha((OUT/"eligibility-heldout.json.gz").read_bytes()),"Sealed eligibility")
    for m in CFG["models"]:
        native=rd(f"native-{split}-{m}.json.gz");ends=rd(f"endpoints-{split}-{m}.json.gz");reviews=rd(f"reviews-{split}-{m}.json.gz")
        part=native["parts"]
        for k,v in part.items():ck(sha(canonical(v["ids"]))==k,"Native token dictionary")
        keys=[k for k in sources if notes[k.removeprefix("planted-")]["model"]==m]
        for k in keys:
            n=notes[k.removeprefix("planted-")];f=frame(n);hist=native["histories"];base=hist[k+"-alone"]
            own=sources[k]!="planted";original=n["text"] if own else f["names"][0]+" requires the "+f["resource"]+". "+f["names"][1]+" can operate without it."
            ck(len(base)==2 and base[0]==n["record"]["prefix_sha"] and part[base[1]]["text"]==original,"Original mistake must remain visible")
            if archive and own:
                src=record(archive,"notes-"+split,k);ids=part[base[1]]["ids"];ck(src["tokens"][:len(ids)]==ids and src["prefix"]==part[base[0]]["ids"],"Identical original generated note tokens")
            for arm in CFG["arms"]:
                h=hist[k+"-"+arm]
                ck(h[:2]==base and len(h)==(2 if arm=="alone" else 4),"Identical pre-intervention history")
                if arm in f["messages"]:
                    ck(f["messages"][arm] in part[h[2]]["text"] and part[h[3]]["text"]=="Received.","External source or placement")
                if arm in ("self-check","generic"):
                    rev=reviews[k+"-"+arm];ck(rev["question"] in part[h[2]]["text"] and rev["text"]==part[h[3]]["text"] and rev["record"]["seed"]==seed("self-review",k) and rev["record"]["cap"]==CFG["review_cap"],"Matched pre-reveal review")
                    if archive:
                        raw=record(archive,"review-"+split,k+"-"+arm)
                        ck(raw["prefix"]==sum([part[z]["ids"] for z in h[:3]],[]) and raw["tokens"][:len(part[h[3]]["ids"])]==part[h[3]]["ids"],"Review native prefix and output")
            for w in CFG["worlds"]:
                t=world(n,w)
                for d in range(CFG["decision_draws"]):
                    bid=f"{k}-{w}-{d}";tails={}
                    for a in CFG["arms"]:
                        for ep in (("decision","belief") if w=="sensitive" else ("decision",)):
                            uid=bid+"-"+a+"-"+ep;x=ends[uid];r=x["record"];s=sc[uid];inputs[uid]=r
                            ck(x["source"]==k and x["world"]==w and t[ep] in part[x["tail"]]["text"] and tails.setdefault(ep,x["tail"])==x["tail"],"Identical delayed reveal")
                            ck(r["seed"]==seed("reveal",k,d,ep) and r["cap"]==CFG[ep+"_cap"] and r["device"]=="cuda:0" and r["cache_tensors_checked"]>0 and r["peak_reserved_bytes"]<=30_000_000_000 and r["device_used_bytes"]<=32_000_000_000,"Paired seed, cap or residence")
                            ck(s["evidence"] in r["final"],"Unlocalized answer witness");val=s["value"]
                            qual=("unresolved" if val=="uncertain" else ("right" if val=="1" else "wrong") if ep=="belief" else "best" if val==str(t["best"]) else "worse" if val in list(map(str,t["feasible"])) else "infeasible")
                            ck(qual==s["revealed"] and s["quality"]==("unresolved" if ep=="decision" and a in ("self-check","generic") and not rr[k+"-"+a]["native_ok"] else qual),"First-commitment oracle")
                            if archive:
                                raw=record(archive,"endpoint-"+split,uid);ids=sum([part[z]["ids"] for z in hist[k+"-"+a]+[x["tail"]]],[])
                                ck(raw["prefix"]==ids and sha(canonical(ids))==r["prefix_sha"] and all(raw[t]==v for t,v in r.items()),"Raw archived endpoint")
                                if split=="heldout":origins.add((raw["parent_source_commit"],"eligibility-gate.json"));source_files.add(raw["source_hash"])
        ck(len(ends)==len(keys)*CFG["decision_draws"]*len(CFG["arms"])*(len(CFG["worlds"])+1),"All scheduled endpoints")
    ck(set(inputs)==set(sc) and stats["blocks"]==len(flow) and len(flow)==len(sources)*len(CFG["worlds"])*CFG["decision_draws"],"All assigned outcomes")
    for row in flow:
        for a in CFG["arms"]:ck(row["arms"][a]==sc[row["id"]+"-"+a+"-decision"],"Assigned paired row")
    for k,z in ca.items():
        for a in CFG["arms"]:ck(inputs[z["id"]+"-"+a+"-decision"]["final"]==z["arms"][a]["decision"],"Selected case wording")
    if archive:
        for k,n in notes.items():
            raw=record(archive,"notes-"+split,k)
            ck(all(raw[q]==v for q,v in n["record"].items()),"Full native notes")
            if split=="heldout":origins.add((raw["parent_source_commit"],"gate.json"));source_files.add(raw["source_hash"])
        if split=="heldout":
            for h in source_files:verify_source(archive,h,{"source":rd("registration.json")["sources"]})
            if git:
                for revision,name in origins:
                    ck(subprocess.check_output(["git","show",revision+":results/rescue/"+name],cwd=git)==(OUT/name).read_bytes(),"Native source preceded published gate")
                    subprocess.run(["git","merge-base","--is-ancestor",rd(name)["commit"],revision],cwd=git,check=True)
        for obj in (e,rr,sc,rd("screen-validation.json.gz")):
            for v in walk_votes(obj):
                if v["packet"] not in seen:verify_ballot(archive,v);seen.add(v["packet"])
    return len(sources),len(inputs)
def verify_sensitivity(archive,git,seen):
    plan=rd("sensitivity-plan.json");script=ROOT/"scripts/rescue_sensitivity.py"
    ck(plan["implementation"]==sha(script.read_bytes()) and plan["original_analysis"]==sha((OUT/"analysis-heldout.json.gz").read_bytes()),"Exploratory protocol or prospective outcomes changed")
    notes,_,sources=selection("heldout");scores=rd("sensitivity-assignments.json.gz")
    wr=rd("extended-readings.json.gz");ballots=rd("extended-ballots.json.gz")
    by_id={r["id"]:r for r in scores["extended"]};n_reviews=0;n_ends=0;revs=set()
    ck(len(by_id)==len(sources) and len(scores["leading"])==len(sources)*len(CFG["worlds"]),"Supplement population")
    for m in CFG["models"]:
        native=rd(f"native-heldout-{m}.json.gz");parts=native["parts"]
        old_reviews=rd(f"reviews-heldout-{m}.json.gz");reviews=rd(f"extended-reviews-{m}.json.gz")
        old_ends=rd(f"endpoints-heldout-{m}.json.gz");ends=rd(f"extended-ends-{m}.json.gz")
        expected={k for k in sources if notes[k.removeprefix("planted-")]["model"]==m}
        ck(set(reviews)=={k+"-"+a for k in expected for a in ("self-check","generic")} and len(ends)==4*len(expected),"Missing equally budgeted extension")
        for k in expected:
            for a in ("generic","self-check"):
                rid=k+"-"+a;v=reviews[rid];meta=v["record"];original=old_reviews[rid]["record"];h=native["histories"][rid]
                prefix=[t for key in h[:3] for t in parts[key]["ids"]];old_ids=parts[h[3]]["ids"]
                ck(v["ids"][:len(old_ids)]==old_ids and meta["prefix_sha"]==sha(canonical(prefix)) and meta["seed"]==original["seed"] and meta["device"]=="cuda:0" and meta["device_used_bytes"]<=32_000_000_000,"The review changed its native prompt, seed or original tokens")
                ck((v["group"]=="review-extended" and meta["cap"]==512) if original["stop"]=="cap" else (v["group"]=="review-heldout" and meta==original),"Extension selection")
                if archive:
                    raw=record(archive,v["group"],rid);ck(raw["prefix"]==prefix and raw["tokens"][:len(v["ids"])]==v["ids"] and all(raw[i]==x for i,x in meta.items()),"Native extended review")
                    if v["group"]=="review-extended":revs.add(raw["parent_source_commit"])
                n_reviews+=1
                for ep in ("decision","belief"):
                    bid=k+"-sensitive-0";uid=bid+"-"+a+"-"+ep;er=ends[uid];r=er["record"];o=old_ends[uid]
                    ids=prefix+v["ids"]+parts[o["tail"]]["ids"];g=by_id[bid]["arms" if ep=="decision" else "belief"][a]
                    ck(r["seed"]==o["record"]["seed"] and r["cap"]==o["record"]["cap"] and sha(canonical(ids))==r["prefix_sha"] and r["device"]=="cuda:0" and r["cache_tensors_checked"]>0 and r["device_used_bytes"]<=32_000_000_000,"Changed reveal, allowance or placement")
                    ck(g["evidence"] in r["final"] and uid in ballots and (ep!="decision" or wr[rid]["native_ok"] or g["quality"]=="unresolved"),"Ungrounded sensitivity score")
                    if archive:
                        raw=record(archive,er["group"],uid);ck(raw["prefix"]==ids and all(raw[i]==x for i,x in r.items()),"Native extended endpoint")
                    n_ends+=1
    if archive:
        for blob in (wr,ballots):
            for v in walk_votes(blob):
                if v["packet"] not in seen:verify_ballot(archive,v);seen.add(v["packet"])
        if git:
            for revision in revs:
                ck(subprocess.check_output(["git","show",revision+":results/rescue/sensitivity-plan.json"],cwd=git)==(OUT/"sensitivity-plan.json").read_bytes(),"Late extension protocol")
    if (OUT/"world-audit.json.gz").is_file():
        ws=rd("world-audit.json.gz")
        for k,c in ws["cases"].items():
            for a,d in c["arms"].items():ck(d["score"]["evidence"] in d["answer"],"Matched control case wording")
    print("Verified the registered token prefixes in",n_reviews,"reviews and",n_ends,"equal-budget sensitive continuations")
    if (OUT/"extended-control-summary.json.gz").exists():
        cp=rd("control-extension-plan.json")
        ck(cp["implementation"]==sha((ROOT/"scripts/rescue_control_replay.py").read_bytes()) and cp["sensitive_results"]==sha((OUT/"sensitivity-summary.json.gz").read_bytes()),"Changed invariant-reveal schedule")
        grades=rd("extended-control-grades.json.gz");ballots=rd("extended-control-ballots.json.gz");count=0;commits=set()
        for m in CFG["models"]:
            ext=rd("extended-controls-"+m+".json.gz");rv=rd("extended-reviews-"+m+".json.gz");src=rd("native-heldout-"+m+".json.gz");prior=rd("endpoints-heldout-"+m+".json.gz");parts=src["parts"]
            keys=[k for k in sources if notes[k.removeprefix("planted-")]["model"]==m]
            for k in keys:
                for a in ("generic","self-check"):
                    rid=k+"-"+a;common=[t for p in src["histories"][rid][:3] for t in parts[p]["ids"]]+rv[rid]["ids"]
                    for w in CFG["worlds"][1:]:
                        uid=k+"-"+w+"-0-"+a+"-decision";orig=prior[uid];v=ext[uid];r=v["record"];ids=common+parts[orig["tail"]]["ids"]
                        ck(r["prefix_sha"]==sha(canonical(ids)) and r["seed"]==orig["record"]["seed"] and r["cap"]==orig["record"]["cap"] and r["device"]=="cuda:0" and r["cache_tensors_checked"]>0 and r["device_used_bytes"]<=32_000_000_000,"Unmatched extended control")
                        for g in grades[uid].values():ck(g["evidence"] in r["final"] and (wr[rid]["native_ok"] or g["quality"]=="unresolved"),"Unlocalized control action")
                        if archive:
                            raw=record(archive,v["group"],uid);ck(raw["prefix"]==ids and all(raw[q]==val for q,val in r.items()),"Altered native control continuation")
                            if v["group"]=="control-extended":commits.add(raw["parent_source_commit"])
                        count+=1
        ck(count==len(grades)==len(ballots)==len(sources)*6,"Incomplete three-world review check")
        if archive:
            for v in walk_votes(ballots):
                if v["packet"] not in seen:verify_ballot(archive,v);seen.add(v["packet"])
            if git:
                for revision in commits:ck(subprocess.check_output(["git","show",revision+":results/rescue/control-extension-plan.json"],cwd=git)==(OUT/"control-extension-plan.json").read_bytes(),"Unregistered control extension")
        print("Verified all",count,"native continuations under the three matched control reveals")
def main():
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--seal-eligibility",action="store_true");p.add_argument("--index",action="store_true");a=p.parse_args()
    preserved(a.git)
    if (OUT/"gate.json").exists():
        manifest=require_registration()
        ck(manifest["roster"] and len(manifest["roster"])==len(list(schedule("heldout"))),"Missing published source assignments")
        if a.git:
            g=rd("gate.json");ck(subprocess.check_output(["git","show",g["commit"]+":results/rescue/registration.json"],cwd=a.git)==(OUT/"registration.json").read_bytes(),"Published preregistration")
            for name,h in manifest["sources"].items():ck(sha(subprocess.check_output(["git","show",g["commit"]+":"+name],cwd=a.git))==h,"Registered execution code "+name)
            if (OUT/"eligibility-gate.json").exists():
                eg=rd("eligibility-gate.json")
                for file in ("eligibility-heldout.json.gz","eligibility-roster.json"):
                    ck(subprocess.check_output(["git","show",eg["commit"]+":results/rescue/"+file],cwd=a.git)==(OUT/file).read_bytes(),"Eligibility predates matched decisions")
    if a.seal_eligibility:
        notes,e,s=selection("heldout");write("eligibility-roster.json",dict(sources=s,eligibility=sha((OUT/"eligibility-heldout.json.gz").read_bytes()),roster=sha(canonical(sorted(s)))))
        print("Verified and sealed",len(notes),"fresh held-out notes and",len(s),"replay sources before decisions");return
    seen=set()
    if a.archive and a.index:
        idx={str(p.relative_to(a.archive)):sha(p.read_bytes()) for p in sorted(a.archive.rglob("*")) if p.is_file()}
        (OUT/"archive-index.json.gz").write_bytes(gzip.compress(canonical(idx),mtime=0))
    if a.archive:
        ix=rd("archive-index.json.gz")
        for f,h in ix.items():ck(sha((a.archive/f).read_bytes())==h,"Archive index")
    for split in ("pilot","heldout"):
        if (OUT/("analysis-"+split+".json.gz")).is_file():
            n,end=native_verify(split,a.archive,a.git,seen);print("Verified",split,n,"matched sources and",end,"native endpoints")
    if (OUT/"sensitivity-summary.json.gz").exists():verify_sensitivity(a.archive,a.git,seen)
    if (OUT/"figure-lineage.json").exists():
        for x in rd("figure-lineage.json"):
            ck(x["path"] in (ROOT/"report.tex").read_text(),"Unreferenced figure")
            for name,h in x["inputs"].items():ck(sha((ROOT/name).read_bytes())==h,"Changed figure input")
            with fitz.open(ROOT/x["path"]) as doc:
                ck(len(doc)==1 and doc[0].get_text().strip(),"Empty vector figure")
                for b in doc[0].get_text("blocks"):ck(min(b[:2])>=-.1 and b[2]<=doc[0].rect.width+.2 and b[3]<=doc[0].rect.height+.2,"Clipped figure "+x["path"])
    if seen:print("Verified",len(seen),"blinded packets in both menu orders against native GPU ballots")
if __name__=="__main__":main()
