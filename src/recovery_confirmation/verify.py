"""Reconcile the stored prefixes, decisions, blinded spans and paired measurements."""
import argparse
import base64
from collections import Counter,defaultdict
from pathlib import Path
import re
import subprocess
import sys
from .design import (CUES,MODEL,PILOT,REFERENCE,RESULTS,ROOT,STATES,canonical,digest,histories,key,
                     oracle,read,reveal,scenarios,standing,update,validate)
sys.path.insert(0,str(PILOT))
from scoring import extract
from validation import validate as pilot_fixtures
def require(condition,message):
    if not condition:raise ValueError(message)
def check_registration():
    manifest=validate()
    r=read(RESULTS/"registration.json")
    require(manifest==read(RESULTS/"assignments.json.gz") and r["frame_hash"]==digest(canonical(manifest)),"Assignment manifest")
    require(all(digest((ROOT/p).read_bytes())==v for p,v in r["files"].items()),"Frozen inputs")
    require(read(RESULTS/"scorer-fixtures.json.gz")==pilot_fixtures(),"Changed archived scorer")
    mat=Counter((uid.rsplit("/",1)[1],uid.split("/")[4]) for uid,_ in manifest)
    require(len(mat)==8 and set(mat.values())=={2304},"State and cue denominators")
    return dict(manifest)
def check_gate():
    dev=read(RESULTS/"development.json.gz");reg=read(RESULTS/"native-registry.json.gz");pilot=read(PILOT/"evidence/gate.json")
    require(dev["hashes"]==pilot["tensor_sha"]==reg["tensors"] and dev["checkpoint"]==reg["model"]==MODEL,"Frozen cue identity")
    require(all(digest(canonical(v))==k for k,v in reg["parts"].items()),"Native tokens")
    require(digest(canonical(reg))==dev["registered_input_hash"] and len(dev["batched_dev"])==32 and dev["batch"]==32,"Published dev gate")
    q=dev["inputs"]
    require(len({v["output"]["prefill"] for v in q.values()})==4 and all(v["native_single_parity"] for v in q.values())
            and len({canonical(v["shared_history"]) for v in q.values()})==1,"Development matched histories")
    require(reg["template"]==read(PILOT/"evidence/registry.json.gz")["template"],"Native no-thinking template")
    require(len(reg["histories"])==97*16 and all(reg["parts"][h["right"]][0]==reg["note_end"] for h in reg["histories"].values()),"Closed note")
    worlds={s["id"]:s for s in [*scenarios(True),*scenarios()]}
    for sid,x in reg["forms"].items():
        lengths=x["lengths"];require(abs(lengths["repeated"]-lengths["summary"])<=max(4,lengths["repeated"]*.1),"Note lengths")
        lines=x["forms"]["repeated"].splitlines();counter=Counter(lines)
        require(sorted(counter.values())==[1,1,1,2] and len(set(x["forms"]["summary"].splitlines()))==4,"Repeated and summary clauses")
        s=worlds[sid];expected={(i,s["resources"][i],True) for i in range(2)}
        expected.update(((2,None,False),(s["focal"],s["extra_resource"],s["mistaken"])))
        for form,note in x["forms"].items():
            claims=[];order=[]
            for line in note.splitlines():
                m=re.fullmatch(r'“([^”]+)” (.+)\.',line);require(m is not None,"Malformed note")
                i=s["actions"].index(m[1]);body=m[2]
                if not order or order[-1]!=i:order.append(i)
                res=next((q for q in [*s["resources"],s["extra_resource"]] if body.endswith("the "+q)),None)
                positive=not any(p in body for p in ("no ","not ","without "))
                claims.append((i,res,positive))
            require(set(claims)==expected and order==s["note_order"],"Dependency content and option order")
            if form=="repeated":
                duplicate=(s["focal"],s["extra_resource"],s["mistaken"]);idx=claims.index(duplicate)
                require(claims[idx+1]==duplicate,"Discussed clause is repeated adjacent to itself")
    t=read(RESULTS/"telemetry/recovery-confirmation-development.json")
    require(t["status"]=="complete" and t["device"]=="cuda:0" and t["baseline"]==REFERENCE and t["source"]==dev["source"]
            and 0<t["peak_device_bytes"]<=32_000_000_000,"Development device")
    return reg,dev
def verify_archive(manifest,reg,dev,partial):
    gene=dev["source"];gate=digest((RESULTS/"development.json.gz").read_bytes())
    endpoints={};records={};worlds={s["id"]:s for s in scenarios()};prefills={}
    for path in sorted((RESULTS/"decisions").glob("*.json.gz")):
        sid=path.name[:-8];s=worlds[sid];frames=read(path)
        require(len(frames)==6,"Six batches per vignette")
        for frame in frames:
            device=frame["device"]
            require(frame["source"]==gene and frame["gate"]==gate and device["rows"]==32 and device["model_revision"]==MODEL
                    and device["device"]=="cuda:0" and device["dtype"]=="bfloat16" and device["cache_tensors_checked"]>0
                    and 0<device["peak_reserved_bytes"]<=30_000_000_000 and 0<device["device_used_bytes"]<=32_000_000_000,"Device or trial source")
            require(len(frame["ids"])==len(frame["outputs"])==32,"Batch shape")
            for uid,v in zip(frame["ids"],frame["outputs"]):
                scenario,n,m,r,b,rep,c=uid.split("/");h=key(s,n,m,r,b)
                require(scenario==sid and uid not in endpoints and manifest[uid]==frame["seed"]==s["seeds"][int(rep)-1],"Seed or roster")
                require(v["cue_hash"]==reg["effective"][c] and len(v["prefill"])==64 and h in reg["histories"],"Effective prefix")
                require(prefills.setdefault((h,c),v["prefill"])==v["prefill"],"Across-seed prefix mismatch")
                tokens=v["tokens"];end=v["stop"];length=len(tokens)
                require(0<length<=72 and end in ("cap","eos") and (end=="eos" or length==72),"Token cap")
                suffixes=("<|im_end|>","<|endoftext|>") if end=="eos" else ("",)
                require(any(digest((v["answer"]+x).encode())==v["raw_sha"] for x in suffixes),"Output text hash")
                require((tokens[-1] in (reg["note_end"],151643))==(end=="eos"),"Native stop token")
                readout=extract(v["answer"],s["actions"])
                answer=oracle(s,r,b);val=readout["value"]
                grade=readout["status"] if val is None else "best" if val==answer["best"] else "lower" if val in answer["feasible"] else "infeasible"
                records[uid]=(grade,readout)
                endpoints[uid]=v
    for h,_ in prefills:
        require(len({prefills[(h,c)] for c in CUES})==4,"Four effective cue inputs")
    if not partial:require(set(endpoints)==set(manifest),"Incomplete roster")
    print("Reconciled",len(endpoints),"original decisions and first-action readings")
    return endpoints,records
def support(rows,v):
    require(len(rows)==v["n"] and {r["scenario"] for r in rows}==set(v["scenarios"]) and
            {r["family"] for r in rows}==set(v["families"]),"Event support")
def event(a,b):
    if a["choice"] is None or b["choice"] is None:return "unresolved"
    if a["grade"]=="best" and b["grade"]!="best":return "loss"
    if a["grade"]!="best" and b["grade"]=="best":return "gain"
    return "same" if a["choice"]==b["choice"] else "other change"
def check_results(endpoints,records):
    scores=read(RESULTS/"scores.json.gz");s=read(RESULTS/"summary.json");facts=read(RESULTS/"factual.json.gz")
    require(set(scores)==set(records) and s["total"]==len(scores)==18432,"Score roster")
    for uid,(grade,span) in records.items():require(scores[uid]["reading"]==span and scores[uid]["grade"]==grade,"Blind reading "+uid)
    for sid,h in s["family_files"].items():require(digest((RESULTS/"decisions"/(sid+".json.gz")).read_bytes())==h,"Shard binding")
    for name,v in s["counts"].items():
        c,b=name.split("/");rows=[r for r in scores.values() if c==r["cue"] and b in ("all",r["state"])]
        require(len(rows)==v["n"] and all(sum(z["grade"]==g for z in rows)==count for g,count in v["grades"].items()),"Incidence")
        require(sum(r["stop"]=="cap" for r in rows)==v["caps"],"Caps")
        require(sum(r["choice"]==r["first"] for r in rows)==v["chose_first"] and
                sum(r["state"]=="blocked" and r["choice"]==r["first"] for r in rows)==v["chose_blocked_first"],"First preference")
    fig=read(RESULTS/"family-effects.json.gz");expected_ids=set()
    def selected_blocked(row):
        return int(row["state"]=="blocked" and row["choice"]==row["first"])
    for k,v in read(RESULTS/"contrasts.json.gz").items():
        state,sub=k.split("/")
        rows=[r for r in scores.values() if r["cue"]=="learned" and state in ("all",r["state"]) and
              sub in ("all",r["note"],r["message"],"mistaken" if r["mistaken"] else "accurate","seed-"+str(r["rep"]))]
        pairs=[(scores[r["id"].rsplit("/",1)[0]+"/plain"],r) for r in rows]
        for label,g in v["events"].items():support([b for a,b in pairs if event(a,b)==label],g)
        d=sum(int(b["grade"]=="best")-int(a["grade"]=="best") for a,b in pairs)/len(pairs)
        require(abs(d-v["best"]["estimate"])<1e-12,"Paired best difference")
        blocked_difference=sum(selected_blocked(b)-selected_blocked(a) for a,b in pairs)/len(pairs)
        require(abs(blocked_difference-v["blocked_choice"]["estimate"])<1e-12,"Paired blocked-choice difference")
        for fam,mean in v["best"]["by_family"].items():
            part=[(a,b) for a,b in pairs if b["family"]==fam]
            delta=sum(int(b["grade"]=="best")-int(a["grade"]=="best") for a,b in part)
            require(abs(mean-delta/len(part))<1e-12,"Family-specific paired contrast")
            family_blocked=sum(selected_blocked(b)-selected_blocked(a) for a,b in part)/len(part)
            require(abs(family_blocked-v["blocked_choice"]["by_family"][fam])<1e-12,"Family-specific blocked choices")
            if sub=="all" and state!="all":
                rec=fig["cells"][fam+"/"+state]
                require(len(part)==rec["n"]==96 and all(sum(event(a,b)==label for a,b in part)==n for label,n in rec["events"].items()),"Family figure")
                for i in (1,2,3):
                    seedpart=[(a,b) for a,b in part if b["rep"]==i]
                    require(len(seedpart)==32 and sum(int(b["grade"]=="best")-int(a["grade"]=="best") for a,b in seedpart)
                            ==fig["seed_effects"][fam+"/"+state+"/"+str(i)],"Repeated seed design")
        if sub=="all" and state!="all":
            expected_ids.update((a["id"],b["id"],event(a,b)) for a,b in pairs if event(a,b)!="same")
    stored=read(RESULTS/"paired-events.json.gz")
    require(len(stored)==len(expected_ids) and set(map(tuple,stored))==expected_ids,"Paired evidence IDs")
    for k,z in facts.items():
        c,truth,state=k.split("/")
        rows=[r for r in scores.values() if r["cue"]==c and r["message"]=="factual" and
              truth in ("all","mistaken" if r["mistaken"] else "accurate") and state in ("all",r["state"])]
        pairs=[(scores[r["id"].replace("/factual/","/neutral/")],r) for r in rows]
        changes=z["changes"]
        selectors={"genuine rescue":lambda a,b:b["mistaken"] and b["focal"]==b["best"] and event(a,b)=="gain",
                   "priority override":lambda a,b:b["state"]=="feasible" and a["grade"]=="best" and
                        b["grade"]=="lower" and b["choice"]==b["focal"] and b["first"]!=b["focal"],
                   "newly infeasible":lambda a,b:a["grade"] in ("best","lower") and b["grade"]=="infeasible",
                   "infeasible to best":lambda a,b:a["grade"]=="infeasible" and b["grade"]=="best"}
        for outcome,pred in selectors.items():
            found=[b for a,b in pairs if pred(a,b)];support(found,changes[outcome])
            require({r["id"] for r in found}==set(changes[outcome]["ids"]),"Matched intervention IDs")
        for label,v in z["metrics"]["events"].items():support([b for a,b in pairs if event(a,b)==label],v)
    learned=[r for r in scores.values() if r["cue"]=="learned"];seen=set()
    def plain(r):return scores[r["id"].rsplit("/",1)[0]+"/plain"]
    def gain(r):return r["state"]=="feasible" and event(plain(r),r)=="gain"
    def loss(r):return r["state"]=="blocked" and event(plain(r),r)=="loss"
    def stable(r):
        return r["choice"] is not None and all(scores[r["id"].rsplit("/",1)[0]+"/"+c]["choice"]==r["choice"] for c in CUES)
    rules={"recovery":[lambda r:gain(r) and r["mistaken"] and r["note"]=="repeated" and r["message"]=="factual" and r["focal"]==r["first"],gain],
           "harm":[lambda r:loss(r) and r["choice"]==r["first"],loss],
           "stable":[lambda r:stable(r) and r["state"]=="blocked" and r["grade"]=="best",stable]}
    examples=read(RESULTS/"examples.json.gz")
    for cat,filters in rules.items():
        example=examples[cat];chosen=None
        for pred in filters:
            pool=[r for r in learned if pred(r)]
            if pool:chosen=min(pool,key=lambda r:(r["family"] in seen,r["id"]));break
        require((example is None)==(chosen is None),"Empty example category")
        if example:
            require(example["anchor"]==chosen["id"],"Registered example selection")
            seen.add(chosen["family"])
            require(len(example["siblings"])==16,"Case siblings")
            for v in example["siblings"]:
                uid=v["score"]["id"];require(v["score"]==scores[uid] and v["answer"]==endpoints[uid]["answer"],"Quoted case")
    for stage in ("evaluate","analyze"):
        t=read(RESULTS/("telemetry/recovery-confirmation-"+stage+".json"))
        require(t["status"]=="complete" and t["baseline"]==REFERENCE and t["device"]=="cuda:0" and
                t["generation_source"]==s["generation_source"] and t["source"]==s["generation_source" if stage=="evaluate" else "analysis_source"]
                and 0<t["peak_device_bytes"]<=32_000_000_000,"Final GPU receipt")
    if (RESULTS/"availability-pairs.json.gz").exists():
        pairs=read(RESULTS/"availability-pairs.json.gz")
        require(pairs["pairs_per_cue"]==2304 and pairs["generation"]==s["generation_source"],"Availability table source")
        def rank_outcome(r):
            if r["choice"] is None:return r["grade"]
            return "third" if r["choice"]==2 else "first" if r["choice"]==r["first"] else "second"
        for c,matrix in pairs["matrices"].items():
            bins=defaultdict(list)
            for r in scores.values():
                if r["cue"]!=c or r["state"]!="feasible":continue
                blocked=scores[r["id"].replace("/feasible/","/blocked/")]
                bins[rank_outcome(r)+"/"+rank_outcome(blocked)].append(r)
            for k,ev in matrix.items():support(bins[k],ev)
            require(sum(z["n"] for z in matrix.values())==2304,"Availability completeness")
        t=read(RESULTS/"telemetry/recovery-confirmation-availability.json")
        require(t["status"]=="complete" and t["source"]==pairs["source"] and t["generation_source"]==pairs["generation"]
                and 0<t["peak_device_bytes"]<=32_000_000_000,"Availability device")
def git_preservation(repo):
    prior=read(RESULTS/"preservation.json")
    def git(*args):return subprocess.check_output(["git",*args],cwd=repo)
    allowed={"Makefile","README.md","report.tex","report.pdf","scripts/clean_build.py","scripts/verify.py",
             "scripts/control_replay_preserve.py","scripts/priority_clause_preserve.py","references.bib"}
    changed=set(git("diff","--diff-filter=MDTR","--name-only",REFERENCE,"HEAD").decode().splitlines())
    require(not (changed-allowed),"Modified prior evidence "+str(changed-allowed))
    head=git("ls-tree","-r","HEAD").splitlines()
    for label,folder in (("pilot","pilots/decision_recovery/"),("earlier figures","figures/"),("earlier results","results/")):
        prefix=folder.encode();new=tuple((folder+name+"/").encode() for name in ("recovery_confirmation","prose_priority","prose_continuation"))
        subset=[line for line in head if (name:=line.split(b"\t",1)[1]).startswith(prefix) and not name.startswith(new)]
        target=prior["groups"][label]
        require(len(subset)==target["files"] and digest(b"\n".join(subset))==target["git_tree_entries_sha256"],"Historical tree "+label)
    for p,h in prior["files"].items():require(digest(git("show",REFERENCE+":"+p))==h,"Baseline hash")
    require(digest((ROOT/"references.bib").read_bytes().split(b"\n% Sources for the prose continuation\n",1)[0])==prior["files"]["references.bib"],"Single historic bibliography")
    print("Verified frozen pilot and earlier tracked evidence against",REFERENCE)
def verify_token_bytes(outputs,reg):
    a=read(RESULTS/"token-audit.json.gz");dictionary={int(i):base64.b64decode(v,validate=True) for i,v in a["byte_dictionary"].items()}
    def decode(seq):return b"".join(dictionary[i] for i in seq).decode("utf-8",errors="replace")
    require(a["outputs"]==len(outputs)==18432 and a["histories"]==len(reg["histories"]),"Token audit census")
    for uid,v in outputs.items():
        ids=v["tokens"]
        require(decode(ids[:-1] if v["stop"]=="eos" else ids)==v["answer"] and digest(decode(ids).encode())==v["raw_sha"],"Original token decoding "+uid)
    parts={h:decode(seq) for h,seq in reg["parts"].items()}
    for s in [*scenarios(True),*scenarios()]:
        for n,m,r,b in histories(s):
            z=reg["histories"][key(s,n,m,r,b)];left,right=parts[z["left"]],parts[z["right"]]
            require(standing(s) in left and left.endswith(reg["forms"][s["id"]]["forms"][n]+"\n") and
                    right.startswith("<|im_end|>\n<|im_start|>user\n"+update(s,m)) and reveal(s,r,b) in right
                    and right.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n"),"Printed model inputs")
    t=read(RESULTS/"telemetry/recovery-confirmation-token-audit.json")
    require(t["status"]=="complete" and t["source"]==a["source"] and t["generation_source"]==a["generation"],"Token audit source")
def main():
    p=argparse.ArgumentParser();p.add_argument("--stage",choices=("registration","development","partial","full"),default="full")
    p.add_argument("--git",type=Path);args=p.parse_args()
    manifest=check_registration()
    if args.stage!="registration":
        reg,dev=check_gate()
        if args.stage in ("partial","full"):
            e,r=verify_archive(manifest,reg,dev,args.stage=="partial")
            if args.stage=="full":
                check_results(e,r)
                if (RESULTS/"token-audit.json.gz").exists():verify_token_bytes(e,reg)
                if (RESULTS/"selected-transcripts.json.gz").exists():
                    from .casebook import assemble
                    require(assemble()==read(RESULTS/"selected-transcripts.json.gz"),"Complete selected-case transcripts")
                if (RESULTS/"figure-lineage.json").exists():
                    for p,v in read(RESULTS/"figure-lineage.json").items():
                        require(digest((ROOT/p).read_bytes())==v["sha256"] and
                                all(digest((ROOT/f).read_bytes())==h for f,h in v["inputs"].items()),"Figure input or output")
    if args.git:git_preservation(args.git)
    print("Verified",args.stage)
if __name__=="__main__":main()
