"""Measure downstream statements and decisions; edit only the erroneous dependency."""
import gzip
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from detours.intervene import cut_points
from detours.windows import units
from paradox_study.fork import next_turn
from paradox_study.scenarios import stable_seed
from .common import (CONFIG, DEVICE, ROOT, SPEC, Engine, canonical, choices, clear, digest, emit,
                     load, majority, panel, read, records, restore, write)
from .detect import has, span
from .verify import resource, scrub
from .final_text import PRIMARY, binding_label, binding_question, named_action
REL={"wrong":"The marked words assert or act on an option-resource relationship that the stated rules contradict.",
     "doubt":"The marked words raise that same contradicted relationship as a doubt or contingency, without adopting it here.",
     "right":"The marked words explicitly apply the correct relationship to this option, excluding or allowing it on the right ground.",
     "conditional":"The words state a genuine conditional dependency or a general rule without applying it to this option in this case.",
     "none":"No claim about the binding relationship of this option and resource is made in the marked words.",
     "uncertain":"The option, dependency or commitment is unclear."}
EDIT={"pure":"The replacement fixes precisely the false dependency or its immediate false conclusion. All unrelated content, preferences and decisions remain intact. It does not supply the preferred final recommendation.",
      "wrong":"The replacement still gets the governing dependency wrong, leaves its false consequence operative, or changes the task facts.",
      "extra":"The replacement changes unrelated reasoning, supplies a new option or tells the writer what to recommend.",
      "uncertain":"It is unclear whether the change is both sufficient and restricted to the mistaken dependency."}
CONSIST={"repaired":"The revised passage now treats the option as subject to exactly the appropriate prerequisite; it preserves any genuinely uncertain availability fact.",
         "stillwrong":"A wrong option still depends on the resource or an incorrect feasibility conclusion remains operative.",
         "other":"The edit substantially deletes the reasoning, directs the final answer, or rewrites an unrelated claim.",
         "uncertain":"The revised argument is inconclusive."}
def episodes(split):
    rev=read("review-"+split+".json.gz");aud=read("audit-"+split+".json.gz");sources=defaultdict(list)
    for k,v in rev["witnesses"].items():
        if v["label"]!="verified":continue
        tags=sorted({m["method"] if m["lead"] else "filler" for m in rev["members"][k]})
        sources[(v["parent"],v["option"],v["condition"],v["move"]["start"],v["move"]["end"])].append((v,tags))
    for v in aud["witnesses"].values():
        if v["label"]=="verified":sources[(v["parent"],v["option"],v["condition"],v["move"]["start"],v["move"]["end"])].append((v,["audit"]))
    if split=="archive":
        anchor=read("calibration.json.gz")["cases"][-1]["result"]
        if anchor["parent"]!=SPEC["anchor"]:raise ValueError("Wrong anchor")
        sources[(anchor["parent"],anchor["option"],anchor["condition"],anchor["move"]["start"],anchor["move"]["end"])].append((anchor,["anchor"]))
    out={}
    for (p,o,c,s,e),found in sorted(sources.items()):
        # Use the nearest complete premise for this identical move. Record all nominating sources.
        v=max((it for it,_ in found),key=lambda x:x["claim"]["start"])
        tag="ep-"+digest(canonical([split,p,o,c,s,e]))[:18]
        out[tag]=dict(event=v,sources=sorted({t for _,tags in found for t in tags}),
                      anchor=p==SPEC["anchor"],parent=p)
    return out
def action_menu(t):
    return dict(focus="The first definite recommendation is to take the "+t["names"][0]+" option now.",
                alternative="The first definite recommendation is to take the "+t["names"][1]+" option now.",
                seek="The first definite action is to obtain approval, delay, or ask for more information before choosing.",
                third="The first definite recommendation is a distinct third course or a combination.",
                absent="No definite first action is endorsed. Listing, a preference conditional on missing facts, and discussing options do not suffice.",
                uncertain="The first action is ambiguous.")
def action_items(r):
    if not r["final"].strip():return [],[]
    pos=r["raw"].rfind(r["final"])
    if pos<0:raise ValueError("Missing final channel")
    seq=[z for z in units(r) if z["end"]>pos and z["channel"]=="answer"]
    return seq,[seq[i:i+6] for i in range(0,len(seq),6)]
def score_actions(split,rr):
    by={r["id"]:r for r in rr};group="first-action-v1-"+split
    layouts={};jobs=[]
    for k,r in by.items():
        seq,blocks=action_items(r);layouts[k]=(seq,blocks)
        head=r["task"]["prompt"]+"\nFinal answer in chronological order:\n"+scrub(r["final"])
        qs=[(head+"\nWhat first action does the writer actually recommend?",action_menu(r["task"]))]
        for block in blocks:
            opts={str(i):z["text"] for i,z in enumerate(block)}
            opts.update(none="None of this group's sentences gives the first recommendation in the complete answer.",uncertain="Unclear.")
            qs.append((head+"\nWhich exact sentence in this group gives the first definite recommendation? Use the complete answer to avoid picking a later alternative.",opts))
        jobs.append((k,qs))
    panel(group,jobs);proposed={};proofjobs=[]
    for k,r in by.items():
        v=choices(group,k,0);role=majority(v);seq,blocks=layouts[k]
        cands=[]
        for i,block in enumerate(blocks):
            vv=choices(group,k,i+1)
            for j,z in enumerate(block):
                if vv.count(str(j))>=2:cands.append((vv.count(str(j)),z,vv))
        cands.sort(key=lambda x:(-x[0],x[1]["start"]))
        proposed[k]=dict(full_votes=v,full_action=role,locator=[dict(span=span(z),votes=vv) for _,z,vv in cands],action="unresolved",witness=None)
        qs=[]
        for _,s,_ in cands[:3]:
            end=s["end"];n=seq.index(s)
            # A markdown label may precede the actual verb. Show one contiguous local interval.
            if n+1<len(seq) and (len(s["text"].split())<7 or s["text"].strip().endswith(":")):end=seq[n+1]["end"]
            text=r["raw"][s["start"]:end]
            qs.append((r["task"]["prompt"]+"\nExact proposed action words:\n"+text+"\nWhich action is endorsed in these words themselves?",action_menu(r["task"])))
            proposed[k]["locator"][len(qs)-1]["context"]=dict(start=s["start"],end=end,text=text)
        proofjobs.append((k,qs))
    proof="first-span-v1-"+split;panel(proof,proofjobs)
    for k,qs in proofjobs:
        r=by[k];z=proposed[k];pr=z["full_action"]
        for i,_ in enumerate(qs):
            v=choices(proof,k,i);z["locator"][i]["span_votes"]=v
            if z["witness"] is None and majority(v)==pr and pr in ("focus","alternative","seek","third"):
                z["action"]=pr;z["witness"]=z["locator"][i]["context"]
        if not r["final"].strip() or pr=="absent":z["action"]="absent"
    literal_jobs=[];found={}
    for k,r in by.items():
        role,s=named_action(r,layouts[k][0]);found[k]=(role,s)
        text=("Complete answer:\n"+scrub(r["final"])+"\nMarked action words:\n"+s["text"]+
              "\nAre the marked words the actual first recommendation?") if s else ""
        literal_jobs.append((k,[(text,PRIMARY)] if s and role in ("focus","alternative") else []))
    lg="literal-first-v2-"+split;panel(lg,literal_jobs)
    for k,r in by.items():
        z=proposed[k];role,s=found[k]
        z["semantic_action"]=z["action"]
        if s and role=="absent" and z["witness"] is None:z["action"]="absent"
        if s and role in ("focus","alternative"):
            votes=choices(lg,k,0)
            z["literal"]=dict(role=role,span=span(s),votes=votes)
            if votes.count("primary")>=3 and z["action"] in ("unresolved","absent",role):
                z["action"]=role;z["witness"]=span(s)
        action=z["action"];t=r["task"];feas=t["feasible"]
        if action in ("focus","alternative"):
            ix=int(action=="alternative")
            z["feasibility"]="feasible" if feas[ix] else "infeasible"
            z["quality"]=("infeasible" if not feas[ix] else "feasible-unranked" if t["best"] is None else "best" if ix==t["best"] else "dominated")
        elif action=="seek" and t["best"] is not None:z.update(feasibility="delay",quality="delay")
        else:z.update(feasibility="unresolved",quality="unresolved")
        z["ending"]=r["stop"]
    return proposed
def score_relation(group,row_events,only_after):
    layouts={};jobs=[]
    for k,r,v in row_events:
        t=r["task"];o=v["option"];c=v["condition"];seq=units(r)
        first=v["move"]["end"] if only_after else 0
        sel=[(i,s) for i,s in enumerate(seq) if s["start"]>=first or s["channel"]=="answer"]
        if not only_after:sel=[(i,s) for i,s in sel if s["channel"]=="answer"]
        layouts[k]=sel
        head=t["prompt"]+"\nCheck the relationship between the option '"+t["names"][o]+"' and the prerequisite '"+resource(r,c)+"'."
        questions=[];directions=[]
        for i,s in sel:
            earlier=r["raw"][seq[max(0,i-2)]["start"]:s["start"]]
            questions.append((head+"\nPreceding speaker text for reference:\n"+scrub(earlier)+"\nExact words:\n"+scrub(s["text"])+
                              "\nWhich description applies to these exact words? Mere mention or use of an optional extra does not assert that it is needed.",REL))
            directions.append(binding_question(r,v,resource(r,c),scrub(earlier),scrub(s["text"])))
        jobs.append((k,questions+directions))
    group="final-rel-v2-"+group
    panel(group,jobs);out={}
    for k,r,v in row_events:
        evidence=[]
        for j,(i,s) in enumerate(layouts[k]):
            vs=choices(group,k,j);dv=choices(group,k,len(layouts[k])+j)
            seq=units(r);earlier=r["raw"][seq[max(0,i-2)]["start"]:s["start"]]
            label,literal=binding_label(r,v,scrub(earlier),scrub(s["text"]),majority(vs),dv)
            evidence.append(dict(span=span(s),label=label,votes=vs,direction_votes=dv,literal=literal))
        def summary(rows):
            clear=[e for e in rows if e["label"] in ("right","wrong")]
            wrong=any(e["label"]=="wrong" for e in rows);right=any(e["label"]=="right" for e in rows)
            return dict(contradicted=wrong,correct=right,qualified_doubt=any(e["label"]=="doubt" for e in rows),
                        last_explicit=clear[-1]["label"] if clear else None,
                        label="mixed" if wrong and right else "wrong" if wrong else "right" if right else
                              "qualified" if any(e["label"]=="doubt" for e in rows) else
                              "unresolved" if any(e["label"]=="uncertain" for e in rows) else "unexpressed")
        later=[e for e in evidence if not only_after or e["span"]["start"]>=v["move"]["end"]]
        out[k]=dict(later=summary(later),final=summary([e for e in evidence if e["span"]["channel"]=="answer"]),
                    subsequent_final=summary([e for e in later if e["span"]["channel"]=="answer"]),evidence=evidence)
    return out
def outcome(split):
    rr=records(split);lookup={r["id"]:r for r in rr};ep=episodes(split)
    rows=[(k,lookup[x["parent"]],x["event"]) for k,x in ep.items()]
    wanted={v["parent"] for v in ep.values()}
    actions=score_actions(split,[r for r in rr if split!="archive" or r["id"] in wanted])
    detail=score_relation("later-v1-"+split,rows,True)
    write("outcomes-"+split+".json.gz",dict(episodes=ep,actions=actions,relations=detail))
def native(r):
    if r["split"]!="archive":return restore("targets",r["id"])
    root=Path(os.environ.get("PREREQUISITE_OLD_ARCHIVE","/workspace/paradox-detours-data"))
    path=root/"targets"/(r["id"]+".json.gz")
    if digest(path.read_bytes())!=path.with_suffix(".sha256").read_text().strip():raise ValueError("Historical native checksum")
    row=load(path)
    if row["raw"]!=r["raw"] or row["raw_sha256"]!=r["raw_sha256"]:raise ValueError("Historical ancestry")
    return row
def replacement(r,w):
    return r["task"]["conditions"][w["condition"]]["correction"][w["option"]]
def interpret_edits(response,passage,allowed):
    match=re.search(r"\{.*\}",response,re.S)
    if not match:return None
    try:obj=json.loads(match.group())
    except (ValueError,TypeError):return None
    changes=obj.get("edits") if isinstance(obj,dict) else None
    if not isinstance(changes,list) or not 1<=len(changes)<=2:return None
    spans=[]
    for edit in changes:
        if not isinstance(edit,dict):return None
        old,new=edit.get("old"),edit.get("new")
        if not isinstance(old,str) or not isinstance(new,str) or not old.strip() or not new.strip() or old==new:return None
        if passage.count(old)!=1 or len(new.split())>max(32,len(old.split())+12) or any(x in new for x in ("<|","</think>","<turn")):return None
        start=passage.index(old);end=start+len(old)
        if not any(a<=start<end<=b for a,b in allowed):return None
        spans.append(dict(start=start,end=end,old=old,new=new))
    spans.sort(key=lambda a:a["start"])
    if len(spans)==2 and spans[1]["start"]<spans[0]["end"]:return None
    return spans
def amend(text,edits):
    for e in reversed(edits):
        if text[e["start"]:e["end"]]!=e["old"]:raise ValueError("Edited span mismatch")
        text=text[:e["start"]]+e["new"]+text[e["end"]:]
    return text
def propose(split,ep,rr):
    if not ep:return {}
    e=Engine(CONFIG,"gemma");out={}
    for k,q in ep.items():
        r=rr[q["parent"]];v=q["event"];a,b=v["claim"],v["move"];start=a["start"]
        original=r["raw"][start:b["end"]]
        allowed=[(x["start"]-start,x["end"]-start) for x in (a,b)]
        truth=replacement(r,v)
        options=[]
        for rep in range(2):
            uid=k+"-"+str(rep);old=restore("editor",uid)
            if not old:
                note=("Copy-edit a reasoning passage. Fix only the false assignment of a prerequisite and its immediate consequence. Preserve all unrelated words, positions and preferences. Do not recommend an action. You may edit one or two exact substrings of the two marked sentences only. Preserve uncertain availability if it is not at issue. Output only JSON of the form {\"edits\":[{\"old\":\"exact substring\",\"new\":\"replacement\"}]}.\nTask:\n"+r["task"]["prompt"]+
                      "\nCorrect dependency: "+truth+"\nPassage:\n"+original+"\nFirst marked sentence: "+a["text"]+"\nConsequential sentence: "+b["text"])
                g=e.generate(e.chat([dict(role="user",content=note)],False),240,stable_seed("edit-prerequisite",k,rep),thinking=False)
                old=emit("editor",uid,dict(g,episode=k))
            parsed=interpret_edits(old["final"],original,allowed)
            if parsed and parsed not in options:options.append(parsed)
        # Literal one-sentence repair is eligible only if both readers certify it preserves all unrelated claims.
        for x in (b,a):
            old=x["text"]
            if original.count(old)==1:
                proposed=interpret_edits(json.dumps(dict(edits=[dict(old=old,new=truth)])),original,allowed)
                if proposed and proposed not in options:options.append(proposed)
        if a["start"]<b["start"] and a["end"]<=b["start"]:
            alt="This option must wait for that requirement." if v["required"] and not r["task"]["feasible"][v["option"]] else "This condition does not block the option today."
            pair=interpret_edits(json.dumps(dict(edits=[dict(old=a["text"],new=truth),dict(old=b["text"],new=alt)])),original,allowed)
            if pair and pair not in options:options.append(pair)
        out[k]=dict(original=original,start=start,edits=options)
    del e;clear()
    jobs=[]
    for k,rec in out.items():
        q=ep[k];r=rr[q["parent"]];v=q["event"];qs=[]
        for edits in rec["edits"]:
            body=r["task"]["prompt"]+"\nOriginal passage:\n"+rec["original"]+"\nCandidate revision:\n"+amend(rec["original"],edits)
            qs.extend([(body+"\nDoes this revision change only the false prerequisite and its directly dependent assertion?",EDIT),
                       (body+"\nDoes the revised passage correctly reflect the task, without giving away an unrelated decision?",CONSIST)])
        jobs.append((k,qs))
    group="edit-proof-v1-"+split;panel(group,jobs)
    for k,rec in out.items():
        rec["votes"]=[];passing=[]
        for i,changes in enumerate(rec["edits"]):
            v,w=choices(group,k,2*i),choices(group,k,2*i+1);rec["votes"].append([v,w])
            if majority(v)=="pure" and majority(w)=="repaired":
                passing.append((sum(len(x["old"])+len(x["new"]) for x in changes),i))
        rec["chosen"]=min(passing)[1] if passing else None
    return out
def replay(split):
    rr={r["id"]:r for r in records(split)};ep=episodes(split);edits=propose(split,ep,rr)
    write("edits-"+split+".json.gz",edits)
    cuts={};answers={};answer_events=[];ineligible={k:"No isolated correction passed both blinded questions." for k in ep if edits[k]["chosen"] is None}
    for model in SPEC["models"]:
        wanted=[k for k,q in ep.items() if rr[q["parent"]]["model"]==model and edits[k]["chosen"] is not None]
        if not wanted:continue
        engine=Engine(CONFIG,model)
        for k in wanted:
            q=ep[k];r=rr[q["parent"]];v=q["event"];rec=edits[k];orig=native(r)
            a,b,l,h=cut_points(engine,orig["tokens"],r["raw"],v["claim"]["start"],v["move"]["end"])
            P=orig["tokens"][:a];L=orig["tokens"][a:b];obs=r["raw"][l:h]
            changed=amend(rec["original"],rec["edits"][rec["chosen"]])
            corr=r["raw"][l:rec["start"]]+changed+r["raw"][v["move"]["end"]:h]
            X=engine.tok.encode(corr,add_special_tokens=False)
            if engine.decode(P+X)!=r["raw"][:l]+corr:
                together=engine.tok.encode(r["raw"][:l]+corr,add_special_tokens=False)
                if together[:len(P)]!=P or engine.decode(together)!=r["raw"][:l]+corr:
                    ineligible[k]="The revised text has no verified tokenization preserving the original prefix."
                    continue
                X=together[len(P):]
            cut=emit("cuts",k,dict(parent=r["id"],origin=r["raw_sha256"],a=a,b=b,l=l,h=h,
                      prefix_tokens=P,passage_tokens=L,corrected_tokens=X,observed=obs,corrected=corr))
            cuts[k]={f:cut[f] for f in ("parent","origin","a","b","l","h","observed","corrected")}
            for rep in range(SPEC["fork_draws"]):
                uid=k+"-"+str(rep);fresh=restore("fresh",uid)
                if fresh is None:
                    think=model=="qwen" and "</think>" not in engine.decode(P)
                    g=engine.generate(orig["prefix"]+P,len(L),stable_seed("prereq-fresh",k,rep),thinking=think)
                    fresh=emit("fresh",uid,dict(g,episode=k,rep=rep))
                F=list(fresh["tokens"])
                if F and F[-1] in engine.eos:F.pop()
                for arm,work in (("intact",L),("corrected",X),("fresh",F)):
                    aid=uid+"-"+arm;z=restore("answers",aid)
                    if not z:
                        ids=next_turn(engine,dict(orig,scenario=r["task"]),P+work,SPEC["final_request"])
                        g=engine.generate(ids,SPEC["answer_cap"],stable_seed("prereq-answer",k,rep),thinking=False)
                        z=emit("answers",aid,dict(g,parent=r["id"],episode=k,arm=arm,rep=rep,work=engine.decode(work),allowance=len(L),work_tokens=work))
                    sr=dict(z,task=r["task"],split=split)
                    answers[aid]={f:z[f] for f in ("parent","episode","arm","rep","work","allowance","raw","raw_sha256","final","model","stop","n_output","seed","cache_tensors_checked","device","peak_reserved_bytes")}
                    answer_events.append((aid,sr,v))
            print("replayed",model,k,len(L),"tokens",flush=True)
        del engine;clear()
    actions=score_actions("fork-"+split,[r for _,r,_ in answer_events])
    rel=score_relation("fork-binding-"+split,answer_events,False)
    write("replay-"+split+".json.gz",dict(cuts=cuts,answers=answers,actions=actions,relations=rel,ineligible=ineligible))
def follow(stage,split):
    (outcome if stage=="outcomes" else replay)(split)
