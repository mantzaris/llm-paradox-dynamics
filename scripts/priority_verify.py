"""Check sealed enrollment, canonical names, native siblings and compact published evidence."""
import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from priority_study.design import CFG,ENDPOINTS,OUT,canonical,check_registration,message,planted,read,reveal,roster,sample,schedule,seed,sha,standing,stem,terms
from priority_study.scoring import fixtures,printed
from first_decision_verify import ck,record,verify_ballot,verify_source,walk_votes
from priority_preserve import verify as preserved
def rd(name):return read(OUT/name)
MODEL_REVISIONS=read(ROOT/"configs/study.json")["models"]
def verify_decoding(raw,model):
    temperature,top_p,top_k=(1.0,.95,64) if model=="gemma" else (.7,.8,20)
    ck(raw["model"]==model and raw["model_revision"]==MODEL_REVISIONS[model]["revision"] and raw["dtype"]=="bfloat16","Changed target checkpoint")
    ck(raw["sampler"]=="ordinary" and raw["thinking"] is False and raw["sampling"]==dict(do_sample=True,temperature=temperature,top_p=top_p,top_k=top_k),"Changed target sampling")
def verify_pairs(summary,assigned):
    for population,study in summary["study"].items():
        model,kind=population.split("/")
        rows=[r for r in assigned.values() if r["model"]==model and r["kind"]==kind]
        ck(len(rows)==study["n"],"Missing matched source")
        for key,comparison in study["comparisons"].items():
            rank,guard,_=key.split("/");before=rank+"/"+guard+"/neutral";after=rank+"/"+guard+"/correction"
            expected={label:set() for label in ("rescue","regression","unchanged","changed-bad","unresolved")}
            displaced=set()
            for r in rows:
                a=r["arms"][before]["decision"];b=r["arms"][after]["decision"]
                if "unresolved" in (a["grade"],b["grade"]):label="unresolved"
                elif a["value"]==b["value"]:label="unchanged"
                elif a["grade"]=="best":label="regression"
                elif b["grade"]=="best":label="rescue"
                else:label="changed-bad"
                expected[label].add(r["id"])
                if label=="regression" and b["value"]==r["focal"]:displaced.add(r["id"])
            for label,ids in expected.items():
                support=comparison["flows"][label]
                ck(set(support["ids"])==ids and support["n"]==len(ids),"Paired source ledger differs")
            ck(set(comparison["to_corrected"]["ids"])==displaced,"Unverified displacement")
        for flag,guard in (("False","neutral"),("True","ranking")):
            plus=study["comparisons"]["corrected/"+guard+"/paired"]["flows"]["rescue"]
            minus=study["comparisons"]["alternative/"+guard+"/paired"]["to_corrected"]
            ck(set(study["behavior"][flag]["crossover"]["ids"])==set(plus["ids"]).intersection(minus["ids"]),"Unverified same-note crossover")
def blob(repo,commit,p):return subprocess.check_output(["git","show",commit+":"+p],cwd=repo)
def membership(split):
    q=rd("qualification-"+split+".json.gz");rows={};sources={};verified_accurate=[];audit=[]
    for m in CFG["models"]:
        ns=rd(f"notes-{split}-{m}.json.gz");keys={x["id"] for x in schedule(split,m,"written")};ck(set(ns)==keys,"Missing original notes");rows.update(ns)
        for k,n in ns.items():
            f=terms(n);r=n["record"];z=q["final"][k];v=(q["audit"] if z["admission"]=="reject audit" else q["primary"])[k]
            ck(r["seed"]==n["seed"]==seed("note",k) and r["cap"]==CFG["note_cap"] and r["device"]=="cuda:0" and r["cache_tensors_checked"]>0 and r["device_used_bytes"]<=32_000_000_000,"Original assignment or GPU")
            ck(z["label"]==v["label"] and z["witness"]==v["witness"] and z["focal"]==v["focal"],"Changed verdict")
            if z["label"]=="mistake":
                j=z["focal"];ck(r["stop"]=="eos" and v["name_fidelity"] and v["choice"]["label"]=="open" and v["whole"][j]["label"]=="needs","Ineligible original error")
                ck(any(w["option"]==j and w["text"]==z["witness"]==n["text"][w["start"]:w["end"]] and w["votes"]["label"]=="error" and (z["admission"]!="reject audit" or w["votes"]["votes"].count("error")==4) for w in v["readings"]),"Unverified exact mistake")
                sources[k]=("written",j,n["text"])
        for fam in CFG["heldout" if split=="heldout" else "development"]:
            ks=[k for k in keys if ns[k]["family"]==fam]
            audit+=sample([k for k in ks if q["primary"][k]["label"]!="mistake"],"reject-audit")[:CFG["audit_rejects_per_family"]]
            for j in (0,1):verified_accurate+=sample([k for k in ks if q["final"][k]["label"]=="accurate" and q["final"][k]["focal"]==j],"accurate-control")[:1]
        for n in schedule(split,m,"planted"):sources[n["id"]]=("planted",terms(n)["focal"],planted(n))
    ck(set(q["primary"])==set(q["final"])==set(rows) and set(q["audit"])==set(audit) and sorted(verified_accurate)==q["accurate"],"Changed fixed note or audit sample")
    for k in verified_accurate:
        z=q["primary"][k];ck(z["accurate_check"]["label"]=="accurate" and set(z["accurate_spans"])=={"0","1","2"},"Unverified accurate sample")
        sources[k]=("accurate",q["final"][k]["focal"],rows[k]["text"])
    return sources,rows,q
def native(split,archive,git,seen):
    expected,notes,q=membership(split);sources=roster(split);ck(set(sources)==set(expected),"Changed replay roster")
    scores=rd("scores-"+split+".json.gz");assigned=rd("assigned-"+split+".json.gz");summ=rd("analysis-"+split+".json.gz");casebook=rd("cases-"+split+".json.gz")
    assigned={r["id"]:r for r in assigned};checked={};origins={};snapshots=set()
    for m in CFG["models"]:
        native=rd(f"native-{split}-{m}.json.gz");part=native["parts"];ends=rd(f"endpoints-{split}-{m}.json.gz")
        for k,p in part.items():ck(sha(canonical(p["ids"]))==k,"Changed native dictionary")
        for k,n in sources.items():
            if n["model"]!=m:continue
            f=terms(n);base=native["bases"][k]
            ck(standing(n) in part[base[0]]["text"] and part[base[1]]["text"]==expected[k][2],"Changed original message or note")
            if n["kind"]!="planted":
                ck(notes[k]["record"]["prefix_sha"]==base[0],"Initial turn mismatch")
                if archive:
                    src=record(archive,"notes-"+split,k)
                    ck(src["prefix"]==part[base[0]]["ids"] and src["tokens"][:len(part[base[1]]["ids"])]==part[base[1]]["ids"],"Changed original generated note tokens")
            for rank in ("corrected","alternative"):
                best=n["focal"] if rank=="corrected" else 1-n["focal"];suffix={}
                for guard in (False,True):
                    for cond in ("neutral","correction"):
                        arm=stem(k,rank,guard,cond);h=native["histories"][arm];ak=rank+"/"+("ranking" if guard else "neutral")+"/"+cond
                        ck(h[:2]==base and len(h)==4 and message(n,cond,guard) in part[h[2]]["text"] and part[h[3]]["text"]=="Received.","Identical note, position or addendum")
                        for ep in ENDPOINTS:
                            uid=arm+"-"+ep;x=ends[uid];r=x["record"];s=scores[uid];checked[uid]=r["final"]
                            ck(suffix.setdefault(ep,x["tail"])==x["tail"] and reveal(n,rank,ep) in part[x["tail"]]["text"],"Changed matched reveal")
                            ids=[t for key in h+[x["tail"]] for t in part[key]["ids"]]
                            ck(sha(canonical(ids))==r["prefix_sha"] and r["seed"]==seed("endpoint",k,ep) and r["cap"]==CFG["decision_cap" if ep=="decision" else "probe_cap"],"Unpaired prefix, seed or budget")
                            ck(r["device"]=="cuda:0" and r["cache_tensors_checked"]>0 and r["peak_reserved_bytes"]<=30_000_000_000 and r["device_used_bytes"]<=32_000_000_000,"GPU placement")
                            parsed=printed(r["final"],f["names"],ep);v=parsed["value"]
                            grade="unresolved" if v is None else ("best" if v==best else "infeasible" if v==2 else "lower") if ep=="decision" else ("right" if v==(2 if ep=="ownership" else best) else "wrong")
                            ck(s==dict(parsed,grade=grade,stop=r["stop"])==assigned[k]["arms"][ak][ep],"First printed action or sibling grade changed")
                            if archive:
                                raw=record(archive,"endpoints-"+split,uid)
                                verify_decoding(raw,m)
                                ck(raw["prefix"]==ids and all(raw[z]==v for z,v in r.items()),"Archived native response")
                                if split=="heldout":origins[raw["parent_source_commit"]]="eligibility-gate.json";snapshots.add(raw["source_hash"])
        ck(len(ends)==sum(n["model"]==m for n in sources.values())*24,"Incomplete model acquisition")
    ck(set(scores)==set(checked) and len(scores)==summ["endpoints"]==24*len(sources) and len(assigned)==summ["sources"]==len(sources),"Incomplete factorial")
    verify_pairs(summ,assigned)
    expected_cases={}
    for population,s in summ["study"].items():
        b=s["behavior"]["False"];v=s["comparisons"]
        groups={"crossover":b["crossover"],"stable":b["stable"],
                "rescue":v["corrected/neutral/paired"]["flows"]["rescue"],
                "harm":v["alternative/neutral/paired"]["flows"]["regression"],
                "prevented":s["protection"]["harms"]["guarded_best"]}
        for tag,group in groups.items():
            if group["ids"]:expected_cases[population+"/"+tag]=min(group["ids"])
    ck({tag:c["id"] for tag,c in casebook.items()}==expected_cases,"Changed prospective case selection")
    for c in casebook.values():
        ck(c["note"]==expected[c["id"]][2],"Selected original note")
        for a in c["arms"].values():
            for ep in ENDPOINTS:ck(a["answers"][ep]==checked[a["replay"]+"-"+ep],"Case example differs")
    if archive:
        for k,n in notes.items():
            raw=record(archive,"notes-"+split,k);ck(all(raw[t]==val for t,val in n["record"].items()),"Native acquisition changed")
            verify_decoding(raw,n["model"])
            if split=="heldout":origins[raw["parent_source_commit"]]="gate.json";snapshots.add(raw["source_hash"])
        for item in (q,rd("validation.json.gz")):
            for packet in walk_votes(item):
                if packet["packet"] not in seen:verify_ballot(archive,packet);seen.add(packet["packet"])
        if split=="heldout":
            for key in snapshots:verify_source(archive,key,{"source":rd("registration.json")["source"]})
            if git:
                for revision,name in origins.items():
                    ck(blob(git,revision,"results/priority/"+name)==(OUT/name).read_bytes(),"GPU collection predates the required published gate")
                    subprocess.run(["git","merge-base","--is-ancestor",rd(name)["commit"],revision],cwd=git,check=True)
    print("Verified",split,len(notes),"original notes,",len(sources),"factorial sources and",len(scores),"native sibling endpoints.")
def main():
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--index",action="store_true");p.add_argument("--seal",action="store_true");a=p.parse_args()
    preserved(a.git);fixtures()
    if (OUT/"gate.json").exists():
        check_registration();r=rd("registration.json")
        for n,h in r["files"].items():ck(sha((OUT/n).read_bytes())==h,"Changed prospective input "+n)
        from priority_register import bank
        frames,draws=bank();ck(frames==rd("task-bank.json.gz") and draws==rd("source-roster.json.gz"),"Changed registered task strings, oracles or seeds")
        if a.git:
            g=rd("gate.json")
            ck(blob(a.git,g["commit"],"results/priority/registration.json")== (OUT/"registration.json").read_bytes(),"Unpublished preregistration")
            for n,h in r["source"].items():ck(sha(blob(a.git,g["commit"],n))==h,"Unpublished frozen code "+n)
            if (OUT/"eligibility-gate.json").exists():
                eg=rd("eligibility-gate.json")
                for n in ("qualification-heldout.json.gz","eligibility-roster.json"):ck(blob(a.git,eg["commit"],"results/priority/"+n)==(OUT/n).read_bytes(),"Roster published too late")
    if a.seal:
        expected,notes,q=membership("heldout");proof=dict(roster=sha(canonical(expected)),sources={k:{"kind":v[0],"focal":v[1],"note_sha":sha(v[2].encode())} for k,v in expected.items()},qualification=sha((OUT/"qualification-heldout.json.gz").read_bytes()))
        (OUT/"eligibility-roster.json").write_bytes(canonical(proof)+b"\n");print("Verified and sealed",len(notes),"notes and",len(expected),"replay sources.");return
    if a.archive and a.index:
        index={str(p.relative_to(a.archive)):sha(p.read_bytes()) for p in sorted(a.archive.rglob("*")) if p.is_file()}
        (OUT/"archive-index.json.gz").write_bytes(gzip.compress(canonical(index),mtime=0))
    if a.archive:
        for path,h in rd("archive-index.json.gz").items():ck(sha((a.archive/path).read_bytes())==h,"Archive checksum")
    seen=set()
    for split in ("pilot","heldout"):
        if (OUT/("analysis-"+split+".json.gz")).exists():native(split,a.archive,a.git,seen)
        table_path=OUT/("probe-patterns-"+split+".json.gz")
        if table_path.exists():
            tables=read(table_path);script="scripts/priority_probe_table.py"
            ck(tables["script_sha256"]==sha((ROOT/script).read_bytes()),"Changed probe display")
            if a.git:ck(tables["script_sha256"]==sha(blob(a.git,tables["source_commit"],script)),"Unpublished probe display")
            summary=rd("analysis-"+split+".json.gz")["study"]
            ck(set(summary)==set(tables["cells"]),"Missing probe population")
            for population,s in summary.items():
                data=tables["cells"][population];ck(len(data)==8,"Missing factorial probe display")
                for comparison,p in s["comparisons"].items():
                    rank,guard,_=comparison.split("/")
                    for message,z in p["arms"].items():
                        d=data["/".join((rank,guard,message))];t=d["poor_actions"]
                        ck(len(t)==9 and sum(t.values())==z["grades"]["lower"]+z["grades"]["infeasible"] and t["right/right"]==z["bad_with_both_right"]["n"],"Probe margins differ")
                        if rank=="alternative" and message=="correction":ck(sum(d["observed_overrides"].values())==p["to_corrected"]["n"],"Override probe margins differ")
    if (OUT/"figure-lineage.json").exists():
        for row in rd("figure-lineage.json"):
            ck(row["path"] in (ROOT/"report.tex").read_text(),"Unreferenced figure")
            for n,h in row["inputs"].items():ck(sha((ROOT/n).read_bytes())==h,"Changed figure input")
            with fitz.open(ROOT/row["path"]) as doc:
                ck(len(doc)==1 and doc[0].get_text().strip(),"Empty figure")
                for b in doc[0].get_text("blocks"):ck(min(b[:2])>=-.2 and b[2]<=doc[0].rect.width+.2 and b[3]<=doc[0].rect.height+.2,"Clipped figure "+row["path"])
    if seen:print("Verified",len(seen),"blind packets against the two GPU readers in both answer orders.")
if __name__=="__main__":main()
