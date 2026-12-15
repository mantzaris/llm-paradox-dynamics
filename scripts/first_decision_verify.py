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
def main():
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--index",action="store_true");args=p.parse_args()
    if args.index:
        if not args.archive:raise ValueError("External archive required")
        idx=archive_index(args.archive);(OUT/"archive-index.json.gz").write_bytes(gzip.compress(canonical(idx),mtime=0))
    preserved(args.git);gate=require_gate();m=rd("registration.json")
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
