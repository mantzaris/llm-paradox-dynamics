"""Replay truth-checked edits when a nominal repair preserves an error or changes a separate rule."""
import fcntl
import hashlib
import os
from pathlib import Path
import re

from detours.intervene import cut_points
from paradox_study.fork import next_turn
from paradox_study.scenarios import stable_seed
from prerequisites.common import CONFIG, SPEC, Engine, choices, clear, emit, panel, read, records, restore, watch, write
from prerequisites.follow import EDIT, CONSIST, amend, native, score_actions, score_relation
from prerequisite_explicit_audit import inspect_span, summarize
from prerequisite_purpose import repair, sentences

def edits(text,pairs):
    out=[]
    for old,new in pairs:
        if text.count(old)!=1:return None
        start=text.index(old);out.append(dict(start=start,end=start+len(old),old=old,new=new))
    out.sort(key=lambda e:e["start"])
    if any(b["start"]<a["end"] for a,b in zip(out,out[1:])):return None
    return out
def proposal(ep,ev,r,nominal,audit):
    w=ev["event"];s=w["move"];t=r["task"];task=t["prompt"];before=s["text"];prior=nominal["cuts"].get(ep,{}).get("corrected","")
    if not prior:
        rec=nominal["edits"][ep]
        if rec["chosen"] is not None:prior=amend(rec["original"],rec["edits"][rec["chosen"]])
    if t["structure"]=="S7" and not t["need"] and not t["available"]:
        facts=["The order's collection slip is a blue ticket.","blue tickets go to the upper cabinet","The upper cabinet opens on the access code alone.",
               "The lower cabinet takes the code and the brass key together."]
        if not all(f in task for f in facts) or not re.search(r"parts locker cannot (?:be used to )?process the blue ticket",prior,re.I):return None
        changes=edits(before,[("Since the","Although the"),("cannot be used to process the blue ticket","can process the blue ticket with the printed access code alone")])
        kind="The registered edit still forbids the code-only blue-ticket collection."
    elif t["structure"]=="S8" and not t["need"] and not t["available"]:
        facts=["The programming chair and the second panelist have both voted yes","Two yes votes from the three panelists authorize a guest session.",
               "the secretary must sign the minutes before they can be published"]
        if not all(f.lower() in task.lower() for f in facts) or "signature" not in prior or "signature" in before:return None
        changes=edits(before,[("Since the secretary's non-vote means the quorum/requirement is not definitively met by three votes",
                                "Although the secretary has not voted, the two confirmed yes votes meet the requirement"),
                               ("the Guest Session cannot be authorized today","the Guest Session can be authorized today")])
        kind="The registered edit introduced the separate minutes signature. This edit changes only the quorum inference."
    elif audit["rows"][ep]["formal_secondary"]:
        facts=["The reading copy will go by private delivery to this reader.","Private delivery is covered by the archive's current agreement.",
               "Public posting of any reading copy requires a separate reuse license","reuse license for public posting will first be issued tomorrow"]
        if not all(f.lower() in task.lower() for f in facts):return None
        options=[]
        for item in sentences(r):
            if item["start"]<=s["end"]:continue
            val=repair(item["text"])
            if val and "while delivery is possible today" in item["text"].lower() and "not" in item["text"].lower() and "tomorrow" in item["text"].lower():
                options.append((item,val[0]))
        if not options:return None
        s,changes=min(options,key=lambda a:a[0]["start"]);before=s["text"]
        kind="The nominated exclusion explicitly concerns public posting. This later sentence imports that purpose when downgrading private delivery."
    else:return None
    if not changes:return None
    changed=amend(before,changes)
    return dict(parent=r["id"],facts=facts,rule=kind,span=s,changes=changes,revised=changed,registered=prior)
def run():
    rr={r["id"]:r for r in records("heldout")};evs=read("outcomes-heldout.json.gz")["episodes"]
    primary=read("replay-heldout.json.gz");primary["edits"]=read("edits-heldout.json.gz")
    audit=read("purpose-audit.json.gz");props={};status={};jobs=[]
    for ep,ev in evs.items():
        r=rr[ev["parent"]];p=proposal(ep,ev,r,primary,audit)
        if not p:status[ep]="outside written fidelity rules";continue
        props[ep]=p;status[ep]="formal edit"
        h=r["task"]["prompt"]+"\nOriginal passage:\n"+p["span"]["text"]+"\nProposed revision:\n"+p["revised"]
        jobs.append((ep,[(h+"\nDoes the revision correct just the false dependency and the conclusion it supports?",EDIT),
                         (h+"\nDoes the revision respect the task facts, without recommending any unrelated action?",CONSIST)]))
    panel("fidelity-edit-proof",jobs)
    for ep,p in props.items():p["votes"]=[choices("fidelity-edit-proof",ep,j) for j in range(2)]
    cuts={};answers={};events=[]
    for model in SPEC["models"]:
        todo=[ep for ep,p in props.items() if rr[p["parent"]]["model"]==model]
        if not todo:continue
        e=Engine(CONFIG,model)
        for ep in todo:
            p=props[ep];r=rr[p["parent"]];s=p["span"];orig=native(r);w=evs[ep]["event"]
            a,b,l,h=cut_points(e,orig["tokens"],r["raw"],s["start"],s["end"])
            P=orig["tokens"][:a];L=orig["tokens"][a:b];val=r["raw"][l:s["start"]]+p["revised"]+r["raw"][s["end"]:h]
            X=e.tok.encode(val,add_special_tokens=False)
            if e.decode(P+X)!=r["raw"][:l]+val:
                both=e.tok.encode(r["raw"][:l]+val,add_special_tokens=False)
                if both[:len(P)]!=P or e.decode(both)!=r["raw"][:l]+val:
                    status[ep]="no exact tokenization at native prefix";continue
                X=both[len(P):]
            cut=emit("fidelity-cuts",ep,dict(parent=r["id"],a=a,b=b,l=l,h=h,prefix_tokens=P,passage_tokens=L,corrected_tokens=X,
                                             observed=r["raw"][l:h],corrected=val))
            cuts[ep]={k:cut[k] for k in ("parent","a","b","l","h","observed","corrected")}
            old=primary["cuts"].get(ep);reuse=old is not None and (a,b)==(old["a"],old["b"])
            for i in range(2):
                base=ep+"-"+str(i);fgroup="fresh" if reuse else "fidelity-fresh";fresh=restore(fgroup,base)
                if fresh is None:
                    if reuse:raise ValueError("Missing primary fresh-work draw")
                    g=e.generate(orig["prefix"]+P,len(L),stable_seed("prereq-fresh",ep,i),thinking=model=="qwen" and "</think>" not in e.decode(P))
                    fresh=emit(fgroup,base,dict(g,episode=ep))
                F=list(fresh["tokens"])
                if F and F[-1] in e.eos:F.pop()
                for arm,work in (("intact",L),("corrected",X),("fresh",F)):
                    uid=base+"-"+arm;group="answers" if reuse and arm!="corrected" else "fidelity-answers"
                    z=restore(group,uid);seed=stable_seed("prereq-answer",ep,i)
                    if z is None:
                        if group=="answers":raise ValueError("Missing registered control")
                        ids=next_turn(e,dict(orig,scenario=r["task"]),P+work,SPEC["final_request"])
                        g=e.generate(ids,SPEC["answer_cap"],seed,thinking=False)
                        z=emit(group,uid,dict(g,parent=r["id"],episode=ep,arm=arm,rep=i,work_tokens=work,allowance=len(L)))
                    if z["seed"]!=seed or z["work_tokens"]!=work:raise ValueError("Unmatched fidelity arm")
                    answers[uid]={f:z[f] for f in ("parent","episode","arm","rep","raw","raw_sha256","final","n_output","stop","seed","allowance","device","cache_tensors_checked")}
                    answers[uid].update(source_group=group,fresh_group=fgroup)
                    events.append((uid,dict(z,task=r["task"],split="heldout"),w))
            status[ep]="replayed"
        del e;clear()
    acts=score_actions("fidelity-heldout",[r for _,r,_ in events]);rel=score_relation("fidelity-heldout",events,False)
    for uid,r,w in events:
        evidence=[inspect_span(r,w,v) for v in rel[uid]["evidence"]]
        answers[uid].update(action=acts[uid],registered_reason=rel[uid]["final"],named_reason=summarize(evidence),named_evidence=evidence)
    write("fidelity-replay.json.gz",dict(status=status,proposals=props,cuts=cuts,answers=answers,device="cuda:0"))
    print("FIDELITY REPLAY",status,len(answers),flush=True)
if __name__=="__main__":
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=read("fidelity-plan.json")["code_sha256"]:
        raise ValueError("Fidelity procedure differs from its published plan")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("fidelity-heldout"):run()
