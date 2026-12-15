"""Post-confirmation audits of opening action names and the length of pre-decision reviews."""
import argparse
import fcntl
import os
import re
from pathlib import Path

from decision_rescue.acquire import compact, load, monitor, save
from decision_rescue.analysis import contrast, review_status
from decision_rescue.design import CFG, OUT, canonical, frame, require_registration, sha, world
from decision_rescue.evaluate import quality
from decision_rescue.replay import ready
from decision_rescue.screen import inspect
from first_decision.analysis import count
from first_decision.runtime import CONFIG, Engine, clear, payload, rec
from first_decision.scoring import direct, packets, q_action, q_belief
from paradox_study.core import restore

ARMS=("generic","self-check")
GROUPS=("own","accurate","planted")
def opening(text,names):
    """A printed action name before sentence punctuation. Preserve the literal source span."""
    s=re.sub(r"\A\s*(?:(?:\*\*)?(?:first action|action|decision|recommendation|answer)(?:\*\*)?\s*:\s*)?","",text,flags=re.I)
    for j,name in enumerate(names):
        pat=r"\A[\s*_\`\x22“]*("+re.escape(name)+r")[*_\`\x22”]*(?=$|[\s.,;!])"
        m=re.match(pat,s,flags=re.I)
        if not m:continue
        after=s[m.end():].lstrip(" \t")
        if after and after[0] not in ".,;!\n\r":continue
        rest=after.lstrip(".,;! \t\n\r")
        if re.match(r"(?:and|or|versus|is unavailable|cannot|can't|is not feasible)\b",rest,re.I):continue
        if any(re.match(re.escape(n)+r"(?=$|[^\w])",rest,re.I) for n in names):
            # A second bare option can be an undecided list. A complete sentence is unambiguous.
            if not after.startswith((".","!")):continue
        return str(j),m.group(1)
    return None,""
def generate(model):
    roster=ready("heldout");native=load(f"native-heldout-{model}.json.gz");parts=native["parts"]
    original=load(f"endpoints-heldout-{model}.json.gz");reviews={};ends={}
    e=Engine(CONFIG,model)
    for k,n in roster.items():
        if n["model"]!=model:continue
        for a in ARMS:
            uid=k+"-"+a;h=native["histories"][uid];prefix=[t for p in h[:3] for t in parts[p]["ids"]]
            old=restore("review-heldout",uid)
            if old["prefix"]!=prefix:raise ValueError("Different original review request")
            group="review-heldout"
            if old["stop"]=="cap":
                group="review-extended";r=rec(e,group,uid,prefix,512,old["seed"])
                if r["tokens"][:len(old["tokens"])]!=old["tokens"]:raise ValueError("The new review changed an original token")
            else:r=old
            ids=payload(e,r);reviews[uid]=dict(record=compact(r),group=group,text=e.decode(ids),original_tokens=old["n_output"],ids=ids)
            for ep in ("decision","belief"):
                bid=k+"-sensitive-0-"+a+"-"+ep
                old_ep=restore("endpoint-heldout",bid)
                suffix=parts[original[bid]["tail"]]["ids"]
                pre=prefix+ids+suffix
                group_ep="endpoint-heldout"
                if pre!=old_ep["prefix"]:
                    group_ep="endpoint-extended";er=rec(e,group_ep,bid,pre,old_ep["cap"],old_ep["seed"])
                else:er=old_ep
                ends[bid]=dict(record=compact(er),group=group_ep,source=k,arm=a,endpoint=ep)
        save(f"extended-reviews-{model}.json.gz",reviews);save(f"extended-ends-{model}.json.gz",ends)
    del e;clear()
    print("COMPLETION",model,len(reviews),"reviews",len(ends),"endpoints",flush=True)
def extraction(r,f,gold,panel,native_ok,ep,use_opening):
    text=r["final"];action=ep=="decision";names=f["names"] if action else f["names"][:2]
    v,span=direct(text,names);method="literal"
    if v is None:
        top,part=opening(text,names) if action and use_opening else (None,"")
        if top is not None:v,span,method=top,part,"opening"
        else:v,method=panel["label"],"panel"
    shown=quality(v,gold) if action else ("unresolved" if v=="uncertain" else "right" if v=="1" else "wrong")
    return dict(value=v,evidence=span,method=method,revealed=shown,quality="unresolved" if action and not native_ok else shown,choice_free_review=native_ok,stop=r["stop"])
def evaluate():
    roster=ready("heldout");reviews={};ends={}
    orig={};orig_review=load("review-readings-heldout.json.gz")
    for m in CFG["models"]:
        orig.update(load(f"endpoints-heldout-{m}.json.gz"));reviews.update(load(f"extended-reviews-{m}.json.gz"));ends.update(load(f"extended-ends-{m}.json.gz"))
    rows={k+"-"+a:dict(n,text=reviews[k+"-"+a]["text"],record=reviews[k+"-"+a]["record"]) for k,n in roster.items() for a in ARMS}
    readings=inspect(rows);save("extended-readings.json.gz",readings)
    jobs={}
    for uid,x in ends.items():
        f=frame(roster[x["source"]]);s=x["record"]["final"]
        jobs[uid]=q_action(s,f["names"]) if x["endpoint"]=="decision" else q_belief(s,f["names"][:2],f["resource"])
    votes=packets(jobs);save("extended-ballots.json.gz",votes)
    source_rows=load("assigned-heldout.json.gz")
    audited={};extended={};long_frozen={};diffs=[]
    for r in source_rows:
        n=roster[r["source"]];f=frame(n);w=world(n,r["world"]);k=r["id"];row=dict(r,arms={})
        for a in CFG["arms"]:
            uid=k+"-"+a+"-decision";z=r["arms"][a];v,span=opening(orig[uid]["record"]["final"],f["names"])
            if v is None:row["arms"][a]=z;continue
            grade=quality(v,w);q=grade if z["choice_free_review"] else "unresolved"
            row["arms"][a]=dict(z,value=v,quality=q,revealed=grade,evidence=span,method="opening")
            if z["value"]!=v:diffs.append(dict(id=uid,first=span,registered=z["value"],opening=v,registered_quality=z["quality"],opening_quality=q))
        audited[k]=row
        if r["world"]!="sensitive":continue
        for bag,use_opening in ((extended,True),(long_frozen,False)):
            rr=dict(row,arms=dict(row["arms"] if use_opening else r["arms"]),belief=dict(r["belief"]),review={})
            for a in ARMS:
                rid=r["source"]+"-"+a;z=readings[rid];rr["review"][a]=review_status(z)
                for ep,key in (("decision","arms"),("belief","belief")):
                    uid=k+"-"+a+"-"+ep
                    rr[key][a]=extraction(ends[uid]["record"],f,w,votes[uid],z["native_ok"],ep,use_opening)
            bag[k]=rr
    save("sensitivity-assignments.json.gz",dict(leading=list(audited.values()),extended=list(extended.values()),extended_registered_reader=list(long_frozen.values()),disagreements=diffs))
    result={};reviews_summary={}
    for m in CFG["models"]:
      for kind in GROUPS:
        pop=[k for k,n in roster.items() if n["kind"]==kind and n["model"]==m]
        key=kind+"/"+m;result[key]={}
        for label,rows1 in (("registered-leading",audited),("extended-leading",extended),("extended-panel",long_frozen)):
            subset=[r for r in rows1.values() if r["source"] in pop and r["world"]=="sensitive"]
            result[key][label]={cn:contrast(subset,t,c) for cn,t,c in (("C-B","correction","reminder"),("D-G","self-check","generic"))}
            result[key][label]["outcomes"]={a:{q:count([r["arms"][a]["quality"]==q for r in subset]) for q in ("best","worse","infeasible","unresolved")} for a in CFG["arms"]}
        reviews_summary[key]={}
        for a in ARMS:
            keys=[k+"-"+a for k in pop]
            first_records=load(f"reviews-heldout-{m}.json.gz")
            details={}
            for label,readings1,records in (("registered",orig_review,first_records),("extended",readings,reviews)):
                states={q:count([review_status(readings1[k])==q for k in keys]) for q in ("both-rules-right","false-link-denied","wrong","unresolved")}
                details[label]=dict(n=len(keys),capped=count([records[k]["record"]["stop"]=="cap" for k in keys]),before_choice_clear=count([readings1[k]["native_ok"] for k in keys]),status=states)
            reviews_summary[key][a]=details
        dg=result[key]["extended-leading"]["D-G"]
        for event in ("rescue","regression"):
            ids=dg[event]["sources"]
            reviews_summary[key][event]={q:count([review_status(readings[k+"-self-check"])==q for k in ids]) for q in ("both-rules-right","false-link-denied","wrong","unresolved")}
    examples={}
    for kind in GROUPS:
        for typ in ("rescue","regression","failed","stable-best","unresolved"):
            for r in sorted(extended.values(),key=lambda v:(CFG["models"].index(v["model"]),v["id"])):
                if r["kind"]!=kind:continue
                g,d=[r["arms"][a]["quality"] for a in ARMS];bad={"worse","infeasible"}
                hit={"rescue":g in bad and d=="best","regression":g=="best" and d in bad,"failed":g in bad and d in bad,"stable-best":g==d=="best","unresolved":"unresolved" in (g,d)}[typ]
                if not hit:continue
                k=r["source"];n=roster[k];f=frame(n)
                examples[kind+"/"+typ]=dict(id=r["id"],model=n["model"],source=k,initial=f["first"],rules=f["rules"],names=f["names"],note=n["text"],witness=n["witness"],reveal=world(n,"sensitive")["decision"],reviews={a:reviews[k+"-"+a]["text"] for a in ARMS},answers={a:ends[r["id"]+"-"+a+"-decision"]["record"]["final"] for a in ARMS},scores={a:r["arms"][a] for a in ARMS})
                break
    save("sensitivity-cases.json.gz",examples);save("sensitivity-summary.json.gz",dict(study=result,review=reviews_summary,changed_readings=len(diffs),sources=len(roster)))
    print("AUDITED",len(roster),"sources and",len(ends),"long-review endpoints",flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("generate","evaluate"));p.add_argument("model",nargs="?",choices=CFG["models"]);args=p.parse_args()
    require_registration();plan=load("sensitivity-plan.json")
    if sha(Path(__file__).read_bytes())!=plan["implementation"] or sha((OUT/"analysis-heldout.json.gz").read_bytes())!=plan["original_analysis"]:raise ValueError("Changed diagnostic or original results")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("sensitivity-"+args.stage+"-"+(args.model or "panel")):
            if args.stage=="generate":generate(args.model)
            else:evaluate()
if __name__=="__main__":main()
