"""Test explicit independence when the registered repair retained a causal 'so' after resource absence."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import re
from paradox_study.core import Engine, emit, restore
from paradox_study.fork import next_turn
from prerequisites.bindings import ABSENT, INDEP, named_move
from prerequisites.common import CONFIG, SPEC, choices, clear, data_root, digest, majority, panel, read, records, watch, write
from prerequisites.detect import has
from prerequisites.follow import CONSIST, EDIT, native, score_actions, score_relation
from prerequisites.scope import precise
from prerequisite_explicit_audit import inspect_span, summarize

NAMED={"explicit":"The revision expressly says that this option does not need the resource and leaves the earlier uncertainty about availability intact.",
       "causal":"The revision makes opening or closing the option a consequence of the resource being absent or present.",
       "other":"The revision introduces another change, or the stated relationship remains uncertain."}
def propose(r,w,cut):
    if w["required"] is not False or w["gap"]!=1 or not named_move(r,w):return None
    a,b=w["claim"],w["move"];t=r["task"];o=w["option"];asset=precise(r,w)
    if not has(ABSENT,a["text"]) or has(t["aliases"][1-o],a["text"]+" "+b["text"]):return None
    old=cut["corrected"]
    join=re.search(r"[,;.]\s*(?:so|thus|therefore|hence|consequently)\s+",old,re.I)
    if not join or not has(asset,old[:join.start()]) or not has(ABSENT,old[:join.start()]):return None
    after=old[join.end():]
    if not has(t["aliases"][o],after) or has(INDEP,after) or not has(r"\b(?:available|feasible|possible|can proceed|not hindered|can be used)\b",after):return None
    word=re.search(asset,a["text"],re.I)
    if not word or len(b["text"].split())>18 or has(r"\b(?:and|but|unless|if|whereas|however)\b",b["text"]):return None
    pos=b["start"]-cut["l"];end=b["end"]-cut["l"];orig=cut["observed"]
    if orig[pos:end]!=b["text"]:raise ValueError("Surgical correction source mismatch")
    first="But" if b["text"][:1].isupper() else "but"
    replacement=f"{first} the {t['names'][o]} does not require the {word.group(0)} today."
    return dict(revised=orig[:pos]+replacement+orig[end:],start=pos,end=end,old=b["text"],new=replacement)
def compute(split):
    rr={r["id"]:r for r in records(split)};out=read("outcomes-"+split+".json.gz");rep=read("replay-"+split+".json.gz")
    proposals={};jobs=[];status={k:"outside native primary replay" for k in rep["ineligible"]}
    for k,cut in rep["cuts"].items():
        ev=out["episodes"][k];r=rr[ev["parent"]];candidate=propose(r,ev["event"],cut)
        if not candidate:status[k]="no residual causal repair matching the specified rule";continue
        proposals[k]=candidate
        body=r["task"]["prompt"]+"\nOriginal passage:\n"+cut["observed"]+"\nProposed revision:\n"+candidate["revised"]
        jobs.append((k,[(body+"\nDoes this revision change only the false prerequisite and its directly affected conclusion?",EDIT),
                     (body+"\nDoes the revision preserve the other premises and correctly repair the relation?",CONSIST),
                     (body+"\nIs the corrected option-resource relationship explicitly independent?",NAMED)]))
    group="repair-proof-"+split;panel(group,jobs)
    for k,p in proposals.items():
        vs=[choices(group,k,j) for j in range(3)];p["votes"]=vs
        status[k]="passed" if [majority(v) for v in vs]==["pure","repaired","explicit"] else "blinded repair validation unresolved"
    answers={};row_events=[]
    for model in SPEC["models"]:
        selected=[k for k,s in status.items() if s=="passed" and rr[out["episodes"][k]["parent"]]["model"]==model]
        if not selected:continue
        e=Engine(CONFIG,model)
        for k in selected:
            ev=out["episodes"][k];r=rr[ev["parent"]];orig=native(r);cut=restore("cuts",k);p=proposals[k]
            P=cut["prefix_tokens"];text=p["revised"];native_start=r["raw"][:cut["l"]]
            if P!=orig["tokens"][:cut["a"]]:raise ValueError("Primary native cut changed")
            X=e.tok.encode(text,add_special_tokens=False)
            if e.decode(P+X)!=native_start+text:
                all_ids=e.tok.encode(native_start+text,add_special_tokens=False)
                if all_ids[:len(P)]!=P or e.decode(all_ids)!=native_start+text:
                    status[k]="no exact encoding at the fixed native prefix";continue
                X=all_ids[len(P):]
            emit("repair-cuts",k,dict(parent=r["id"],prefix_tokens=P,work_tokens=X,edited=text,primary=cut["observed"],proposal=p))
            for j in range(SPEC["fork_draws"]):
                uid=k+"-"+str(j)+"-explicit";pair=k+"-"+str(j)+"-intact";seed=rep["answers"][pair]["seed"]
                z=restore("repair-answers",uid)
                if not z:
                    ids=next_turn(e,dict(orig,scenario=r["task"]),P+X,SPEC["final_request"])
                    g=e.generate(ids,SPEC["answer_cap"],seed,thinking=False)
                    z=emit("repair-answers",uid,dict(g,parent=r["id"],episode=k,rep=j,work_tokens=X,paired_intact=pair))
                if z["seed"]!=seed or z["work_tokens"]!=X:raise ValueError("Changed matched repair draw")
                answers[uid]={f:z[f] for f in ("parent","episode","rep","paired_intact","seed","raw","raw_sha256","final","stop","n_output","cache_tensors_checked","device","peak_reserved_bytes")}
                row_events.append((uid,dict(z,task=r["task"],split=split),ev["event"]))
            status[k]="replayed"
        del e;clear()
    actions=score_actions("supp-repair-"+split,[r for _,r,_ in row_events])
    rel=score_relation("supp-repair-"+split,row_events,False)
    for uid,r,w in row_events:
        ev=[inspect_span(r,w,x) for x in rel[uid]["evidence"]]
        answers[uid].update(action=actions[uid],registered=rel[uid]["final"],named=summarize(ev),named_evidence=ev)
    write("explicit-repair-"+split+".json.gz",dict(status=status,proposals=proposals,answers=answers,device="cuda:0"))
    print("EXPLICIT REPAIRS",split,status,len(answers),flush=True)
def index():
    for split in ("archive","pilot","heldout"):read("explicit-repair-"+split+".json.gz")
    old=read("archive-index.json.gz");raw={str(p.relative_to(data_root())):digest(p.read_bytes()) for p in sorted(data_root().rglob("*")) if p.is_file() and not p.name.endswith(".partial")}
    if any(raw.get(k)!=v for k,v in old.items()):raise ValueError("Primary archive changed")
    write("supplement-archive-index.json.gz",{k:v for k,v in raw.items() if k not in old})
    print("INDEXED",len(raw)-len(old),"additional immutable objects",flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("split",choices=["archive","pilot","heldout","index"]);a=p.parse_args()
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=read("explicit-repair-plan.json")["code_sha256"]:
        raise ValueError("Supplementary edit differs from its published plan")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("explicit-repair-"+a.split):
            if a.split=="index":index()
            else:compute(a.split)
if __name__=="__main__":main()
