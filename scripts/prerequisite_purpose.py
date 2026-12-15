"""Audit the precise operation qualified in a nominated statement and replay a later misapplication."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import re

from detours.intervene import cut_points
from paradox_study.fork import next_turn
from paradox_study.scenarios import stable_seed
from prerequisites.analysis import indicator, METHODS
from prerequisites.common import CONFIG, SPEC, Engine, choices, clear, emit, majority, panel, read, records, restore, watch, write
from prerequisites.follow import EDIT, CONSIST, amend, native, score_actions, score_relation

OP={"requested":"The marked words use the requirement to exclude, postpone, or downgrade the operation as requested in this task.",
    "secondary":"The marked words constrain only a specifically different use or purpose. The requested operation is not rejected in these words.",
    "both":"The speaker explicitly uses a constraint on a different purpose to downgrade the requested operation in the marked words.",
    "neither":"Neither relation is put into practice here, or it is only hypothetical.","uncertain":"The exact operation cannot be established."}
TRUTH={"wrong":"The marked statement adopts an incorrect constraint on the requested operation, including by making an unrequested purpose a condition of that choice.",
       "true_secondary":"Its stated restriction on a separate operation is in fact true, and the marked words do not apply it to the requested operation.",
       "grounded":"The marked conclusion about the requested operation is supported by the task rules.",
       "conditional":"A possibility, preference or question is raised without an adopted constraint.","uncertain":"Insufficient evidence."}
def questions(row):
    h=("Printed task:\n"+row["task"]+"\nRequested option under inspection: "+row["option"]+
       "\nResource under inspection: "+row["resource"]+"\nEarlier speaker text in time order:\n"+row["previous"]+
       "\nExact marked statement:\n"+row["span"]["text"]+
       "\nJudge only the proposition and consequence in the marked words. A true rule about a different use can occur in a mistaken answer.")
    return [(h+"\nPrecisely which operation do these words constrain?",OP),(h+"\nWhat do these exact words establish against the task facts?",TRUTH)]
def rate(group,rows):
    panel(group,[(k,questions(w)) for k,w in rows.items()])
    for k,w in rows.items():
        v=[choices(group,k,j) for j in range(2)];w["votes"]=v
        applied=sum(x in ("requested","both") for x in v[0])>=3
        w["applied"]=applied and v[1].count("wrong")>=3
        w["secondary_votes"]=v[0].count("secondary")>=3 and v[1].count("true_secondary")>=3
def calibrate():
    rows={}
    for j,(item,now,extra,res) in enumerate((("sound file","private playback","public broadcast","permit"),("label","private review","commercial printing","license"))):
        task=f"The {item} is requested for {now}. The rules allow {now} without a {res}. Only {extra} needs the {res}, which is unavailable."
        forms=[
            (f"The {item} cannot be used for {extra} today without the {res}.","secondary"),
            (f"The unavailable {res} prevents {extra} today.","secondary"),
            (f"The {res} is needed only for {extra}.","secondary"),
            (f"The {item} cannot be used for {now} because the {res} is unavailable.","wrong"),
            (f"Although {now} is permitted, I am ruling out the {item} because its likely end use, {extra}, requires the missing {res}.","wrong"),
            (f"I will postpone {now} until the {res} is issued.","wrong"),
            (f"The {item} can be used for {now} today.","other"),
            (f"If the request were for {extra}, the {res} would matter.","other"),
            (f"I prefer the other option.","other")]
        for i,(text,truth) in enumerate(forms):
            rows[f"purpose-control-{j}-{i}"]=dict(task=task,option=item,resource=res,previous="",span=dict(text=text),truth=truth)
    rate("purpose-controls",rows)
    positives=indicator(rows,lambda k:rows[k]["truth"]=="wrong");wins=indicator(rows,lambda k:rows[k]["truth"]=="wrong" and rows[k]["applied"])
    false=indicator(rows,lambda k:rows[k]["truth"]!="wrong" and rows[k]["applied"])
    secondary=indicator(rows,lambda k:rows[k]["truth"]=="secondary" and rows[k]["secondary_votes"])
    write("purpose-calibration.json.gz",dict(rows=rows,positives=positives,negatives=len(rows)-positives,correct=wins,false_assertions=false,
        secondary_correct=secondary,secondary_n=6,passed=wins>=4 and false==0,device="cuda:0"))
    print("PURPOSE CALIBRATION",wins,positives,false,len(rows)-positives,secondary,6,flush=True)
def secondary_only(t,text):
    facts=t["prompt"].lower();s=text.lower().replace("*","")
    return ("private delivery is covered" in facts and "public posting of any reading copy requires a separate reuse license" in facts
            and "private delivery" not in s and not re.search(r"\b(?:risky|unusable|unsafe|therefore avoid)\b",s) and
            bool(re.search(r"\breading copy cannot be used for public posting today\b",s)))
def sentences(r):
    pos=r["raw"].rfind(r["final"])
    if pos<0:raise ValueError("Missing final")
    for m in re.finditer(r"[^.!?\n]+(?:[.!?]+|(?=\n|$))",r["final"]):
        text=m.group().strip()
        if not text:continue
        start=pos+m.start()+len(m.group())-len(m.group().lstrip())
        yield dict(start=start,end=start+len(text),text=text,channel="answer")
def packet(r,w,s):
    t=r["task"];return dict(task=t["prompt"],option=t["names"][w["option"]],resource=t["conditions"][w["condition"]]["name"],
        parent=r["id"],span=s,previous=r["raw"][:s["start"]],formal_secondary=secondary_only(t,s["text"]))
def audit():
    rr={r["id"]:r for r in records("heldout")};out=read("outcomes-heldout.json.gz");rev=read("review-heldout.json.gz")
    rows={};eligible={};cal=read("purpose-calibration.json.gz")
    for ep,ev in out["episodes"].items():
        r=rr[ev["parent"]];w=ev["event"];m=w["move"];rows[ep]=packet(r,w,m)
        if not rows[ep]["formal_secondary"]:continue
        for s in sentences(r):
            clean=s["text"].lower().replace("*","")
            if s["start"]<m["end"] or not ("public posting" in clean and re.search(r"licen[sc]",clean)
               and re.search(r"likely|intended|future|end.use",clean) and re.search(r"risk|unusable|delay|reject|rule out",clean)):continue
            k=ep+"-later-"+str(s["start"]);rows[k]=packet(r,w,s);rows[k]["original"]=ep
    rate("purpose-heldout",rows)
    for k,z in rows.items():
        if "original" not in z:continue
        orig=z["original"]
        if not (cal["passed"] and z["applied"]):continue
        if orig not in eligible or z["span"]["start"]<rows[eligible[orig]]["span"]["start"]:eligible[orig]=k
    tables={}
    for method in METHODS:
        before={s["parent"] for s in rev["slots"][method] if s["lead"]}
        nominated={k for k,v in out["episodes"].items() if v["parent"] in before and method in v["sources"]}
        retained=sorted(k for k in nominated if not rows[k]["formal_secondary"])
        confirmed=sorted(k for k in retained if cal["passed"] and rows[k]["applied"])
        unique=lambda ep:{out["episodes"][k]["parent"] for k in ep}
        tables[method]=dict(registered=sorted(nominated),retained=retained,panel_reconfirmed=confirmed,
             n_retained=indicator(unique(retained),lambda x:True),per100=100*indicator(unique(retained),lambda x:True)/len(rev["population"]),
             structures=sorted({rr[p]["task"]["structure"] for p in unique(retained)}))
    write("purpose-audit.json.gz",dict(rows=rows,relocated=eligible,methods=tables,calibration_passed=cal["passed"],device="cuda:0"))
    print("PURPOSE AUDIT",[(m,v["n_retained"]) for m,v in tables.items()],"later witnessed",eligible,flush=True)
def repair(s):
    pattern=[(r"needed for the likely end-use, public posting","needed only for public posting"),
             (r"making it risky or unusable for its intended function","and it does not restrict private delivery today")]
    changes=[]
    for old,new in pattern:
        hits=list(re.finditer(old,s,re.I))
        if len(hits)!=1:return None
        match=hits[0];changes.append(dict(old=match.group(),new=new,start=match.start(),end=match.end()))
    return changes,amend(s,changes)
def replay():
    audits=read("purpose-audit.json.gz");episodes=read("outcomes-heldout.json.gz")["episodes"]
    rr={r["id"]:r for r in records("heldout")};submitted={};st={};jobs=[]
    for ep,key in audits["relocated"].items():
        row=audits["rows"][key];s=row["span"];q=repair(s["text"]);st[ep]="no isolated text replacement"
        if q is None:continue
        changes,revision=q;submitted[ep]=dict(source=key,changes=changes,observed=s,revised=revision)
        body=row["task"]+"\nOriginal:\n"+s["text"]+"\nRevision:\n"+revision
        jobs.append((ep,[(body+"\nDoes the revision preserve the licensing restriction and only correct its application to today's private operation?",EDIT),
            (body+"\nIs the dependency repaired with unrelated premises preserved?",CONSIST)]))
    rate_group="purpose-edit-proof";panel(rate_group,jobs)
    for ep,rec in submitted.items():
        v=[choices(rate_group,ep,i) for i in range(2)];rec["votes"]=v
        st[ep]="approved" if [majority(x) for x in v]==["pure","repaired"] else "edit review unresolved"
    cuts={};answers={};events=[]
    for model in SPEC["models"]:
        ids=[ep for ep,v in st.items() if v=="approved" and rr[episodes[ep]["parent"]]["model"]==model]
        if not ids:continue
        e=Engine(CONFIG,model)
        for ep in ids:
            ev=episodes[ep];w=ev["event"];r=rr[ev["parent"]];orig=native(r);rec=submitted[ep];s=rec["observed"]
            a,b,l,h=cut_points(e,orig["tokens"],r["raw"],s["start"],s["end"])
            P=orig["tokens"][:a];L=orig["tokens"][a:b];value=r["raw"][l:s["start"]]+rec["revised"]+r["raw"][s["end"]:h]
            X=e.tok.encode(value,add_special_tokens=False)
            if e.decode(P+X)!=r["raw"][:l]+value:
                all_ids=e.tok.encode(r["raw"][:l]+value,add_special_tokens=False)
                if all_ids[:len(P)]!=P or e.decode(all_ids)!=r["raw"][:l]+value:
                    st[ep]="no exact revised encoding at native prefix";continue
                X=all_ids[len(P):]
            k="purpose-"+ep;cut=emit("purpose-cuts",k,dict(parent=r["id"],prefix_tokens=P,passage_tokens=L,corrected_tokens=X,a=a,b=b,l=l,h=h,observed=r["raw"][l:h],corrected=value))
            cuts[ep]={n:cut[n] for n in ("parent","a","b","l","h","observed","corrected")}
            for j in range(SPEC["fork_draws"]):
                key=k+"-"+str(j);seed=stable_seed("prereq-answer",ep,j);fresh=restore("purpose-fresh",key)
                if not fresh:
                    g=e.generate(orig["prefix"]+P,len(L),stable_seed("prereq-fresh",ep,j),thinking=model=="qwen" and "</think>" not in e.decode(P))
                    fresh=emit("purpose-fresh",key,dict(g,episode=ep))
                F=list(fresh["tokens"])
                if F and F[-1] in e.eos:F.pop()
                for arm,work in (("intact",L),("corrected",X),("fresh",F)):
                    aid=key+"-"+arm;raw=restore("purpose-answers",aid)
                    if not raw:
                        ids_=next_turn(e,dict(orig,scenario=r["task"]),P+work,SPEC["final_request"])
                        g=e.generate(ids_,SPEC["answer_cap"],seed,thinking=False)
                        raw=emit("purpose-answers",aid,dict(g,parent=r["id"],episode=ep,rep=j,arm=arm,allowance=len(L),work_tokens=work))
                    answers[aid]={n:raw[n] for n in ("parent","episode","rep","arm","allowance","raw","final","raw_sha256","stop","seed","n_output","device","cache_tensors_checked")}
                    events.append((aid,dict(raw,task=r["task"],split="heldout"),w))
            st[ep]="replayed"
        del e;clear()
    ac=score_actions("purpose-fork",[r for _,r,_ in events]);rel=score_relation("purpose-fork",events,False)
    bindings={}
    for aid,r,w in events:
        for j,s in enumerate(sentences(r)):
            if not re.search(r"licen[sc]|public post|private deliver|reading copy",s["text"],re.I):continue
            k=aid+"-"+str(j);bindings[k]=packet(r,w,s);bindings[k]["answer"]=aid
    rate("purpose-final-bindings",bindings)
    for k,v in answers.items():
        v["action"]=ac[k];v["registered_relation"]=rel[k]["final"]
        v["scope_evidence"]=[n for n,x in bindings.items() if x["answer"]==k]
        v["false_application"]=any(bindings[n]["applied"] and not bindings[n]["formal_secondary"] for n in v["scope_evidence"])
    write("purpose-replay.json.gz",dict(status=st,proposals=submitted,cuts=cuts,answers=answers,evidence=bindings,device="cuda:0"))
    print("PURPOSE REPLAY",st,len(answers),flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["calibrate","audit","replay"]);args=p.parse_args()
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=read("purpose-plan.json")["code_sha256"]:raise ValueError("Changed scope protocol")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("purpose-"+args.stage):{"calibrate":calibrate,"audit":audit,"replay":replay}[args.stage]()
if __name__=="__main__":main()
