"""Check assignment completeness, blind labels, native history ancestry and all prior releases."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess
import tarfile
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from first_decision.design import OUT,SPEC,ARMS,frame,world,assignments,own_assignments,self_blocks
from first_decision.freeze import require_gate
from first_decision_preserve import verify as preserved
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def rd(n):
    p=OUT/n;b=p.read_bytes()
    return json.loads(gzip.decompress(b) if n.endswith(".gz") else b)
def ck(test,message):
    if not test:raise ValueError(message)
def file_sha(p):return sha(p.read_bytes())
def record(folder,group,uid):
    p=folder/group/(uid+".json.gz");b=p.read_bytes()
    ck(p.with_suffix(".sha256").read_text().strip()==sha(b),"Raw checksum "+uid)
    r=json.loads(gzip.decompress(b));ck(r["id"]==uid and r["group"]==group,"Native identity "+uid);return r
def verify_source(folder,key,protocol):
    path=folder/"sources"/(key+".tar.gz")
    with tarfile.open(path,"r:gz") as tar:
        files={m.name:sha(tar.extractfile(m).read()) for m in tar.getmembers() if m.isfile()}
    ck(sha(canonical(files))==key,"Source content address")
    for name,h in protocol["source"].items():
        if name.startswith(("src/","configs/","prompts/")):ck(files.get(name)==h,"Executed frozen source "+name)
def archive_index(folder):
    out={}
    for p in sorted(folder.rglob("*")):
        if p.is_file() and (p.suffix==".gz" or p.suffix==".sha256"):out[str(p.relative_to(folder))]=file_sha(p)
    return out
def verify_ballot(archive,v):
    h=v["packet"];votes=[]
    for m in SPEC["models"]:
        r=record(archive,"readers",h+"-"+m)
        expected=sha(canonical([(ROOT/"prompts/first_decision/reviewer.txt").read_text().strip(),[r["body"],r["options"]]]))
        ck(expected==h and r["device"]=="cuda:0" and r["reviewer"]==m,"Blind ballot origin")
        u,q=r["votes"];ck(u["order"]==q["order"][::-1],"Option order did not reverse")
        for ballot in (u,q):
            menu="\n".join(chr(65+j)+". "+r["options"][name] for j,name in enumerate(ballot["order"]))
            prompt=(ROOT/"prompts/first_decision/reviewer.txt").read_text().strip()+"\n"+r["body"]+"\n"+menu+"\nOne letter:"
            ck(sha(prompt.encode())==ballot["sha256"],"Exact blinded review input changed")
        votes.extend([u["choice"],q["choice"]])
    ck(votes==v["votes"],"Ballot changed")
    ck(v["label"]==next((k for k in votes if votes.count(k)>=3),"uncertain"),"Unresolved ballot rule")
def walk_votes(x):
    if isinstance(x,list):
        for t in x:yield from walk_votes(t)
    elif isinstance(x,dict):
        if {"votes","label","packet"}<=x.keys():yield x
        else:
            for v in x.values():yield from walk_votes(v)
def split_checks(split,archive,gate,seen):
    manifest=rd("registration.json");notes=rd("own-review-"+split+".json.gz");scores=rd("scores-"+split+".json.gz")
    allblocks=rd("assigned-"+split+".json.gz");stats=rd("analysis-"+split+".json");cases=rd("casebook-"+split+".json.gz")
    native=rd("native-dictionary-"+split+".json.gz")
    for d in ("common","tails","additions"):
        for h,e in native[d].items():ck(sha(canonical(e["ids"]))==h,"Native dictionary hash")
    natural=[n for n in own_assignments(split) if split!="pilot" or (n["mapping"]==0 and n["rep"]<2)]
    nr={k:r for m in SPEC["models"] for k,r in rd("own-notes-"+split+"-"+m+".json.gz").items()}
    ck(set(nr)==set(notes)=={n["id"] for n in natural},"Missing assigned self-written note")
    for k,r in notes.items():
        ck(r["eligible"]==(r["owner"]["label"] in ("0","both") and r["link"]["label"]=="yes" and r["choice"]["label"]=="free"),"Self-note eligibility "+k)
        if r["eligible"]:ck(r["edits"]["intact"]==nr[k]["raw"],"Own wording changed")
    if archive:
        for n in natural:
            r=record(archive,"own-notes-"+split,n["id"]);f=frame(n["key"],n["mapping"],n["order"])
            ck(r["seed"]==n["seed"] and r["first"]==f["self_first"] and r["raw_sha256"]==nr[n["id"]]["raw_sha256"] and r["device"]=="cuda:0" and r["cache_tensors_checked"]>0,"Self-note input or residency")
    acquired_sources=set()
    for kind in ("planted","self"):
        if kind=="planted":blocks=[b for b in assignments(split) if split!="pilot" or (b["mapping"]==0 and b["rep"]==0)]
        else:blocks=[b for n in natural if notes[n["id"]]["eligible"] for b in self_blocks(n)]
        packed=allblocks[kind];ck([r["id"] for r in packed]==[b["id"] for b in blocks],"Assigned roster")
        rmap={k:r for m in SPEC["models"] for k,r in rd(kind+"-"+split+"-"+m+".json.gz").items()}
        ack={k:r for m in SPEC["models"] for k,r in rd("ack-"+split+"-"+m+".json").items()}
        if kind=="planted":
            ck(set(ack)=={b["frame_id"] for b in blocks},"All shared frames")
            for row in ack.values():
                word=re.sub(r"[*_`\s.!]+","",row["native"]).casefold()
                ck(row["choice_free"]==(row["stop"]=="eos" and word in ("received","understood","acknowledged")),"Full acknowledgement check")
        ids=set()
        for b,row in zip(blocks,packed):
            f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"]);tails={}
            ck(t["best"]==row["best"] and t["feasible"]==row["feasible"] and set(row["arms"])==set(b["arms"]),"Oracle and treatment assignment")
            for arm in b["arms"]:
                hist=None
                for ep in ("decision","belief"):
                    uid=b["id"]+"-"+arm+"-"+ep;ids.add(uid);score=scores[kind][uid]
                    if kind=="planted" and not ack[b["frame_id"]]["choice_free"]:
                        ck(score["quality"]=="unresolved" and uid not in rmap,"Invalid prefix was used");continue
                    r=rmap[uid];ck(sha(r["raw"].encode())==r["raw_sha256"] and r["seed"]==b[ep+"_seed"],"Pair seed/answer identity "+uid)
                    ck(r["device"]=="cuda:0" and r["cache_tensors_checked"]>0 and r["peak_reserved_bytes"]<=SPEC["allocation_bytes"],"Native CUDA residency")
                    cm=native["common"][r["common_sha"]];end=native["tails"][r["tail_sha"]];ck(t[ep] in end["text"],"Delayed reveal differs")
                    if kind=="planted":ck(r["common_sha"]==ack[b["frame_id"]]["common_sha"],"Common first turn")
                    if ep not in tails:tails[ep]=r["tail_sha"]
                    ck(tails[ep]==r["tail_sha"] and (hist is None or hist==r["history_sha"]),"Siblings do not share an exact history")
                    hist=r["history_sha"];gold=score["value"]
                    if ep=="decision":
                        quality="unresolved" if gold=="uncertain" else "best" if gold==str(t["best"]) else "feasible-worse" if gold in list(map(str,t["feasible"])) else "infeasible"
                    else:quality="unresolved" if gold=="uncertain" else "right" if gold=="1" else "wrong"
                    ck(quality==score["quality"]==row["arms"][arm]["action" if ep=="decision" else "belief"]["quality"],"Endpoint quality "+uid)
                    if archive:
                        raw=record(archive,kind+"-"+split,uid);before=cm["ids"];addition=raw["addition"]
                        ck(all(raw[k]==v for k,v in r.items()),"Public record differs from raw native output "+uid)
                        if score["evidence"]:ck(score["evidence"] in r["final"],"Unlocalized first commitment "+uid)
                        ck(raw["prefix"]==before+addition+end["ids"] and r["prefix_sha"]==sha(canonical(raw["prefix"])) and r["history_sha"]==sha(canonical(before+addition)),"Native treatment tokens "+uid)
                        expected=(("\n"+f["notes"][arm]) if f["notes"][arm] else "") if kind=="planted" else notes[b["note"]]["edits"][arm]
                        ck(native["additions"][sha(canonical(addition))]["text"]==expected,"Actual note words "+uid)
                        if split=="heldout":
                            ck(raw["parent_source_commit"]==gate and raw["model_revision"]==manifest["checkpoints"][b["model"]]["revision"],"Post-freeze execution identity")
                            acquired_sources.add(raw["source_hash"])
                        ck(raw["device_used_bytes"]<=SPEC["ceiling_bytes"] and raw["cap"]==(SPEC["pilot_belief_cap"] if split=="pilot" and ep=="belief" else SPEC[ep+"_cap"]),"Caps")
        ck(set(scores[kind])==ids and set(rmap)<=ids,"Complete endpoint denominators")
        ck(stats[kind]["assignments"]==sum(len(b["arms"]) for b in blocks),"Assigned denominators")
        for name,ca in cases.items():
            if not name.startswith(kind+"-"):continue
            for arm,recs in ca["arms"].items():
                for ep,entry in recs.items():
                    uid=ca["block"]["id"]+"-"+arm+"-"+ep
                    ck(rmap.get(uid)==entry["record"] and scores[kind][uid]==entry["score"],"Selected pair changed "+uid)
    if archive:
        for key in acquired_sources:verify_source(archive,key,manifest)
        for obj in (notes,scores,rd("validation.json"),rd("qualification-validation.json")):
            for v in walk_votes(obj):
                if v["packet"] not in seen:verify_ballot(archive,v);seen.add(v["packet"])
    print("Verified every",split,"assignment, response denominator, task oracle, selected pair and pre-reveal history.")
def supplemental(archive,repo,seen):
    audit=rd("alias-audit.json.gz");plan=rd("alias-plan.json");gate=rd("alias-gate.json");cal=rd("alias-validation.json.gz");ss=rd("alias-summary.json")
    ck(file_sha(ROOT/"scripts/first_decision_self_audit.py")==plan["source_sha256"] and file_sha(OUT/"alias-plan.json")==gate["sha256"],"Supplemental audit provenance")
    if repo:
        ck(sha(subprocess.check_output(["git","show",gate["commit"]+":scripts/first_decision_self_audit.py"],cwd=repo))==plan["source_sha256"],"Published alias verifier")
        ck(sha(subprocess.check_output(["git","show",gate["commit"]+":results/first_decision/alias-plan.json"],cwd=repo))==gate["sha256"],"Published alias audit plan")
    original=rd("own-review-heldout.json.gz");notes={k:v for m in SPEC["models"] for k,v in rd("own-notes-heldout-"+m+".json.gz").items()}
    ck(set(original)==set(audit["notes"])==set(notes),"All original notes were rechecked")
    ck(cal["passed"]==(cal["positive"]>=3 and cal["false"]==0) and ss["calibrated"]==cal["passed"],"Alias controls")
    for k,row in audit["notes"].items():
        ck(row["verified"]==any(s["vote"]["label"]=="yes" for s in row["spans"]),"Alias witness")
        for s in row["spans"]:ck(notes[k]["raw"][s["start"]:s["end"]]==s["text"],"Alias span offset")
        if row["verified"]:ck(row["owner"]["label"] in ("0","both") and row["assertion"]["label"]=="yes" and row["choice"]["label"]=="free","Alias note lacked corroboration")
    extra=audit["additional"];ck(set(extra)=={k for k,v in audit["notes"].items() if cal["passed"] and v["verified"] and not original[k]["eligible"]},"Additional co-reference yield")
    fresh=rd("alias-outcomes.json.gz");records={k:r for m in SPEC["models"] for k,r in rd("alias-replay-"+m+".json.gz").items()};ids=set()
    nd=rd("native-alias-dictionary-heldout.json.gz")
    for k,x in extra.items():
        note=notes[k];ck(x["edits"]["intact"]==note["raw"],"Supplemental own text changed")
        for b in self_blocks(note):
            f=frame(b["key"],b["mapping"],b["order"]);worlds=world(f,b["target"],b["available"],b["prefer"]);tails={}
            for arm in b["arms"]:
                for ep in ("decision","belief"):
                    uid=b["id"]+"-"+arm+"-"+ep;ids.add(uid);r=records[uid]
                    ck(r["seed"]==b[ep+"_seed"] and sha(r["raw"].encode())==r["raw_sha256"] and r["device"]=="cuda:0","Alias paired seed or source")
                    ck(worlds[ep] in nd["tails"][r["tail_sha"]]["text"] and r["tail_sha"]==tails.setdefault(ep,r["tail_sha"]),"Different alias reveal")
                    if archive:
                        raw=record(archive,"alias-heldout",uid);note_ids=raw["addition"]
                        ck(all(raw[kk]==v for kk,v in r.items()) and raw["prefix"]==nd["common"][r["common_sha"]]["ids"]+note_ids+nd["tails"][r["tail_sha"]]["ids"],"Alias native ancestry")
                        ck(nd["additions"][sha(canonical(note_ids))]["text"]==x["edits"][arm],"Wrong supplemental intervention")
    ck(ids==set(records)==set(fresh["scores"]) and ss["blocks"]==len(fresh["rows"]),"All supplemental arms retained")
    if archive:
        for package in (audit,cal,fresh["scores"]):
            for v in walk_votes(package):
                if v["packet"] not in seen:verify_ballot(archive,v);seen.add(v["packet"])
    stability=rd("stability.json");registered=rd("analysis-heldout.json")["planted"]["groups"]["all"]["contrasts"]["wrong-neutral"]
    ck(stability["scorers"]["registered"]["all"]==registered and stability["device"]=="cuda:0","Alternative scoring changed the registered result")
    print("Verified functional aliases, original and supplemental self-note histories and alternate first-action scores.")
def completed_check(archive,repo,seen):
    gate=rd("completion-gate.json");plan=rd("completion-plan.json")
    ck(file_sha(ROOT/"scripts/first_decision_complete.py")==plan["source"] and file_sha(OUT/"completion-plan.json")==gate["sha256"],"Completion code or plan changed")
    if repo:
        ck(sha(subprocess.check_output(["git","show",gate["commit"]+":scripts/first_decision_complete.py"],cwd=repo))==plan["source"],"Published completion code")
        ck(sha(subprocess.check_output(["git","show",gate["commit"]+":results/first_decision/completion-plan.json"],cwd=repo))==gate["sha256"],"Published completion protocol")
    receipts=rd("completion-review.json.gz");fix=receipts["frames"]
    old={k:r for m in SPEC["models"] for k,r in rd("ack-heldout-"+m+".json").items()}
    ck(set(fix)=={k for k,r in old.items() if not r["choice_free"]},"Only failed pre-treatment receipts are recovered")
    for k,r in fix.items():
        ck(r["original"]==old[k] and r["receipt"]==(old[k]["native"] if r["disposition"]=="original" else "Received."),"Recorded receipt decision")
        if r["disposition"]=="original":ck(receipts["passed"] and r["review"]["accept"] and old[k]["stop"]=="eos","Unsafe original receipt")
    prior=rd("assigned-heldout.json.gz")["planted"];combined=rd("completion-assigned.json.gz");out=rd("completion-summary.json")
    scores=rd("completion-scores.json.gz");added={k:r for m in SPEC["models"] for k,r in rd("completed-"+m+".json.gz").items()}
    ds={m:rd("completion-native-"+m+".json.gz") for m in SPEC["models"]}
    ids=set();ck([r["id"] for r in prior]==[r["id"] for r in combined] and out["blocks"]==len(prior)==512,"One complete row per registered block")
    for b,n in zip(prior,combined):
        if b["frame_id"] not in fix:ck(b==n,"Already observed response changed");continue
        f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"]);tails={};d=ds[b["model"]]
        for a,rv in n["arms"].items():
            for ep in ("decision","belief"):
                uid=b["id"]+"-"+a+"-"+ep;ids.add(uid);r=added[uid];s=scores[uid];cm=d["common"][r["common_sha"]];end=d["tails"][r["tail_sha"]]
                ck(r["seed"]==b[ep+"_seed"] and r["raw_sha256"]==sha(r["raw"].encode()) and r["device"]=="cuda:0","Completion seed or native answer")
                ck(cm["ids"]==cm["first_ids"]+cm["receipt_ids"] and sha(canonical(cm["first_ids"]))==old[b["frame_id"]]["initial_sha"] and cm["receipt"]==fix[b["frame_id"]]["receipt"],"Replaced common receipt")
                ck(t[ep] in end["text"] and tails.setdefault(ep,r["tail_sha"])==r["tail_sha"] and rv["action" if ep=="decision" else "belief"]["quality"]==s["quality"],"Completion reveal or endpoint")
                if archive:
                    raw=record(archive,"completion-heldout",uid)
                    if fix[b["frame_id"]]["disposition"]=="original":
                        original=record(archive,"ack-heldout",b["frame_id"])
                        ck(cm["first_ids"]==original["prefix"] and cm["receipt_ids"]==original["tokens"][:len(cm["receipt_ids"])],"Longer untouched model acknowledgement changed")
                    ck(all(raw[k]==v for k,v in r.items()) and raw["prefix"]==cm["ids"]+raw["addition"]+end["ids"] and sha(canonical(raw["prefix"]))==r["prefix_sha"],"Completion original tokens")
                    expected="\n"+f["notes"][a] if f["notes"][a] else ""
                    ck(d["additions"][sha(canonical(raw["addition"]))]["text"]==expected and raw["peak_reserved_bytes"]<=SPEC["allocation_bytes"] and raw["device_used_bytes"]<=SPEC["ceiling_bytes"],"Completion note or CUDA bounds")
    ck(ids==set(added)==set(scores),"Complete all initially unexposed arms")
    ck(all(v["n"]==512 and v["missing"]==0 for v in out["groups"]["all"]["arms"].values()),"Missing completed decisions")
    if archive:
        for obj in (receipts,scores):
            for v in walk_votes(obj):
                if v["packet"] not in seen:verify_ballot(archive,v);seen.add(v["packet"])
    print("Verified the original or standardized choice-free receipts and native randomizations for all 512 blocks.")
def literal_check(archive, repo, seen):
    plan=rd("literal-plan.json");gate=rd("literal-gate.json");summary=rd("literal-summary.json")
    program="scripts/first_decision_literal.py"
    ck(file_sha(ROOT/program)==plan["source"] and file_sha(OUT/"literal-plan.json")==gate["sha256"],"Literal case-series registration")
    ck(file_sha(ROOT/"scripts/first_decision_numeric_verify.py")==plan["checker"],"Independent literal-case reducer")
    if repo:
        ck(sha(subprocess.check_output(["git","show",gate["commit"]+":"+program],cwd=repo))==plan["source"],"Published literal replay source")
        ck(sha(subprocess.check_output(["git","show",gate["commit"]+":results/first_decision/literal-plan.json"],cwd=repo))==gate["sha256"],"Published literal replay design")
    for name,h in plan["inputs"].items():ck(file_sha(OUT/name)==h,"Input to literal replays")
    au=rd("literal-audit.json.gz");data=rd("literal-replay.json.gz");rows=rd("literal-outcomes.json.gz");native=rd("literal-native.json.gz");ca=rd("literal-casebook.json.gz")
    ck(all(v["accepted"]==v["expected"] for v in au["fixtures"]) and len(au["fixtures"])==18,"Literal note fixtures")
    sources={k:z for m in SPEC["models"] for k,z in rd("own-notes-heldout-"+m+".json.gz").items()}
    checks=au["screen"];edits=au["sources"]
    ck(set(sources)==set(checks) and len(sources)==summary["screened"]==256 and set(edits)==set(summary["sources"]),"Every native note was inspected")
    ck(set(edits)=={k for k,v in checks.items() if v["literal"] and not v["primary"]},"All additional literal sources")
    for k,recorded in sources.items():ck(checks[k]["native_sha"]==recorded["raw_sha256"],"Original spelling")
    for k,v in edits.items():
        src=sources[k];s=src["raw"];lo,hi=v["start"],v["end"];e=v["edits"];f=frame(src["key"],src["mapping"],src["order"])
        ck(src["stop"]=="eos" and not src["thinking"] and e["intact"]==s and s[lo:hi]==v["claim"] and v["premise"]==f["rules"][0],"Complete source, original claim and premise")
        fixed=re.sub(r"\b(requires|needs)\b",lambda m:"does not "+{"requires":"require","needs":"need"}[m.group().lower()],s[lo:hi],count=1,flags=re.I)
        ck(e["corrected"]==s[:lo]+fixed+s[hi:] and e["neutralized"].startswith(s[:lo]+f["actions"][0]+" denotes the ") and e["neutralized"].endswith(s[hi:]),"Only the false clause may change")
    expected={b["id"]:b for k in edits for b in self_blocks(sources[k])}
    ck(set(expected)=={r["id"] for r in rows} and len(rows)==len(expected)==summary["blocks"],"Literal replay denominators")
    ck(all(sha(canonical(v["ids"]))==k for k,v in native.items()),"Native token dictionary")
    ids=set();by_uid={}
    for r in rows:
        b=expected[r["id"]];f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"]);tails={}
        ck(r["best"]==t["best"] and r["feasible"]==t["feasible"] and set(r["arms"])==set(SPEC["self_arms"]),"Literal case action oracle")
        for arm,entry in r["arms"].items():
            hist=None
            for ep,field in (("decision","action"),("belief","belief")):
                uid=b["id"]+"-"+arm+"-"+ep;ids.add(uid);rec=data[uid];by_uid[uid]=entry[field];parent=sources[b["note"]]
                ck(rec["device"]=="cuda:0" and rec["cache_tensors_checked"]>0 and rec["seed"]==b[ep+"_seed"] and rec["common_sha"]==parent["prefix_sha"],"Literal native parent and allocation")
                ck(rec["peak_reserved_bytes"]<=SPEC["allocation_bytes"] and sha(rec["raw"].encode())==rec["raw_sha256"] and t[ep] in native[rec["tail_sha"]]["text"],"Literal endpoint origin")
                ck(tails.setdefault(ep,rec["tail_sha"])==rec["tail_sha"] and (hist is None or hist==rec["history_sha"]),"Literal matched siblings")
                hist=rec["history_sha"];val=entry[field]["value"]
                quality=("unresolved" if val=="uncertain" else ("right" if val=="1" else "wrong") if ep=="belief" else "best" if val==str(t["best"]) else "feasible-worse" if val in list(map(str,t["feasible"])) else "infeasible")
                ck(quality==entry[field]["quality"] and entry[field]["evidence"] in rec["final"],"Literal choice or owner reading")
                if archive:
                    raw=record(archive,"literal-heldout",uid);origin=record(archive,"own-notes-heldout",b["note"])
                    additions=raw["addition"];cm=native[rec["common_sha"]]["ids"];tail=native[rec["tail_sha"]]["ids"]
                    ck(all(raw[k]==v for k,v in rec.items()) and origin["prefix"]==cm and raw["prefix"]==cm+additions+tail,"Literal exact native token splice")
                    ck(native[sha(canonical(additions))]["text"]==edits[b["note"]]["edits"][arm] and raw["device_used_bytes"]<=SPEC["ceiling_bytes"],"Literal note or memory ceiling")
                    if arm=="intact":ck(additions==origin["tokens"][:len(additions)],"Own generated tokens changed")
                    if repo:
                        ck(subprocess.check_output(["git","show",raw["parent_source_commit"]+":results/first_decision/literal-gate.json"],cwd=repo)==(OUT/"literal-gate.json").read_bytes(),"Literal registration preceded replay")
                    vote=entry[field]["panel"]
                    if vote["packet"] not in seen:verify_ballot(archive,vote);seen.add(vote["packet"])
    ck(ids==set(data),"All literal native siblings")
    for case in ca.values():
        for arm,endpoints in case["arms"].items():
            for ep,v in endpoints.items():
                uid=case["block"]["id"]+"-"+arm+"-"+ep
                ck(data[uid]==v["record"] and by_uid[uid]==v["score"],"Literal example differs")
    print("Verified every additional literal source, minimal edit, matched continuation and case excerpt.")
def main():
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--index",action="store_true");args=p.parse_args()
    if args.index:
        if not args.archive:raise ValueError("External archive required")
        idx=archive_index(args.archive);(OUT/"archive-index.json.gz").write_bytes(gzip.compress(canonical(idx),mtime=0))
    preserved(args.git);gate=require_gate();m=rd("registration.json")
    for key in SPEC["heldout"]:
        for model in SPEC["models"]:
            schedule=[b for b in m["assignments"] if b["key"]==key and b["model"]==model]
            cells={tuple(b[d] for d in ("mapping","order","target","available","prefer")) for b in schedule}
            ck(len(cells)==len(schedule)==32 and all(sorted(b["arms"])==sorted(ARMS) for b in schedule),"Within-structure counterbalancing")
        for order in (0,1):
            left,right=frame(key,0,order),frame(key,1,order)
            ck(left["actions"][:2]==right["actions"][:2][::-1],"Names did not exchange their rule roles")
    if args.git:
        def blob(commit,path):return subprocess.check_output(["git","show",commit+":"+path],cwd=args.git)
        ck(sha(blob(gate["commit"],"results/first_decision/registration.json"))==gate["sha256"],"Published registration")
        for path,h in m["source"].items():ck(sha(blob(gate["commit"],path))==h,"Registered source "+path)
    gc=None
    if (OUT/"analysis-heldout.json").exists():
        if args.archive:
            releases={record(args.archive,"planted-heldout",t["id"])["parent_source_commit"] for t in [next(iter(rd("planted-heldout-"+m+".json.gz").values())) for m in SPEC["models"]]}
            ck(len(releases)==1,"Different acquisition gates");gc=releases.pop()
            if args.git:
                ck(blob(gc,"results/first_decision/gate.json")== (OUT/"gate.json").read_bytes(),"The gate predates acquisition")
                subprocess.run(["git","merge-base","--is-ancestor",gate["commit"],gc],cwd=args.git,check=True)
            index=archive_index(args.archive);ck(index==rd("archive-index.json.gz"),"External native archive index")
            print("Verified",len(index),"external objects including native generated histories, votes and source snapshots.")
    seen=set()
    for s in ("pilot","heldout"):
        if (OUT/("analysis-"+s+".json")).is_file():split_checks(s,args.archive,gc,seen)
    if (OUT/"native-alias-dictionary-heldout.json.gz").is_file() and (OUT/"stability.json").is_file():supplemental(args.archive,args.git,seen)
    if (OUT/"completion-summary.json").is_file():completed_check(args.archive,args.git,seen)
    if (OUT/"numerical-verification.json").is_file():
        pr=rd("numerical-verification.json");ck(pr["device"]=="cuda:0" and pr["contrasts"]==42 and pr["source_sha256"]==file_sha(ROOT/"scripts/first_decision_numeric_verify.py"),"Independent CUDA reconstruction")
        for name,h in pr["inputs"].items():ck(file_sha(OUT/name)==h,"CUDA reduction evidence changed")
    if (OUT/"glossary-summary.json").is_file():
        gp=rd("glossary-plan.json");gg=rd("glossary-gate.json");gr=rd("glossary-summary.json");vb=rd("glossary-ballots.json.gz")
        ck(file_sha(ROOT/"scripts/first_decision_endpoint_aliases.py")==gp["source"] and file_sha(OUT/"glossary-plan.json")==gg["sha256"],"Glossary protocol")
        scored=rd("scores-heldout.json.gz")["planted"];scored.update(rd("completion-scores.json.gz"))
        ck(set(vb["votes"])=={k for k,v in scored.items() if v["method"]!="exact first line"},"All nonliteral endpoints checked")
        if args.git:
            ck(sha(subprocess.check_output(["git","show",gg["commit"]+":scripts/first_decision_endpoint_aliases.py"],cwd=args.git))==gp["source"],"Published glossary source")
        if args.archive:
            for obj in (vb,gr["validation"]):
                for v in walk_votes(obj):
                    if v["packet"] not in seen:verify_ballot(args.archive,v);seen.add(v["packet"])
    if (OUT/"literal-summary.json").is_file():literal_check(args.archive,args.git,seen)
    tex=(ROOT/"report.tex").read_text();sections=["Original loop study","Single-edit follow-up","Conflict, permission and detours","Misplaced prerequisites in model decisions"]
    ck(sorted(tex.index(r"\section{"+k+"}") for k in sections)==[tex.index(r"\section{"+k+"}") for k in sections],"Historical order")
    for f in rd("figure-lineage.json"):
        for path,h in f["inputs"].items():ck(file_sha(ROOT/path)==h,"Figure input changed")
        ck(f["figure"] in tex,"Unreferenced figure")
        with fitz.open(ROOT/f["figure"]) as doc:
            ck(len(doc)==1 and doc[0].get_text().strip(),"Empty figure")
            for block in doc[0].get_text("blocks"):
                ck(min(block[:2])>=0 and block[2]<=doc[0].rect.width+.1 and block[3]<=doc[0].rect.height+.1,"Clipped figure "+f["figure"])
    if seen:print("Verified",len(seen),"unique blinded packets against the two reviewers and both option orders.")
if __name__=="__main__":main()
