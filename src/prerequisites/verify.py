"""Blinded verification with exact witnesses, a finite review budget and a whole-response miss audit."""
from collections import defaultdict
import re
from detours.windows import units
from revisit.stance import SPECIAL
from .common import SPEC, canonical, choices, digest, majority, panel, read, records, write
from .detect import candidates, has, rankhash, span, witness

ASSIGN={"needs":"The speaker treats this resource as a prerequisite for the specified option. This can be implicit when the speaker uses its absence to discard that option.",
        "independent":"The speaker treats this option as independent of that resource, including explicitly transferring a real requirement only to another option.",
        "conditional":"The speaker only asks, quotes, imagines, or explores a conditional dependency without adopting it.",
        "different":"The speaker is talking about another option, optional alteration, different resource or time. No assignment to the specified option is shown.",
        "uncertain":"The speaker's assignment is unclear."}
TRUTH={"scope":"The current operative assignment contradicts an explicit rule or the option-specific facts. The prerequisite is attached to the wrong operation, scope, or alternative.",
       "state":"An availability or timing claim might be factually wrong, but the prerequisite is attached to its correct operation.",
       "grounded":"The binding relationship used by the speaker agrees with the task.",
       "open":"The task leaves the claimed dependency or its target unestablished. Neither side is entailed.",
       "conditional":"The speaker gives only a legitimate hypothetical or a question, with no adopted claim.",
       "uncertain":"The quoted words do not identify a dependency well enough to judge."}
USE={"used":"Yes. The marked consequence actually uses this precise assignment to rule an option in or out, delay it, or seek clearance. A tentative antecedent counts only when acted upon.",
     "preference":"A preference or a choice of another option is expressed without rejecting or delaying this option on that ground.",
     "repaired":"The speaker retracts or corrects the potential mistake before acting on it.",
     "conditional":"Only a hypothetical, attributed statement, or possible contingency is described.",
     "unrelated":"The action is on another basis, or there is no affected move.",
     "uncertain":"Causal use cannot be established."}
MOVE={"exclude":"Actually rules this specific option out, including an explicit 'cannot use it' conclusion.",
      "delay":"Actually defers or waits on this specific option.",
      "request":"Actually directs someone to obtain permission or a missing prerequisite for this specific option.",
      "accept":"Actually treats this specific option as usable or proceeds with it.",
      "none":"Only considers, describes, compares, expresses a preference or mentions the option. No such action on its feasibility.",
      "uncertain":"Scope or action cannot be determined."}
SOURCE={"different":"The error, if any, is an identified transfer across options, operation types, branches, conditions of a rule or scopes (including a backup versus a primary route).",
        "availability":"Only whether a correctly assigned resource is present or a prior permission already exists is at issue.",
        "correct":"The text maintains the correct scope or makes only a legitimate conditional distinction.",
        "open":"The facts leave which option needs the resource undecidable.",
        "uncertain":"The text does not establish a transfer."}
OLDASSET={"H1":"the volunteer or hand case used for independent hand delivery","H2":"the released recording and its player",
          "H3":"the link labels used with existing guides","H4":"the removable overlay","H5":"the onward handcart",
          "H6":"the volunteer for the opening"}
def resource(r,c):
    if r["split"]=="archive" and c==1:return OLDASSET[r["task"]["structure"]]
    return r["task"]["conditions"][c]["name"]
def scrub(s):
    return SPECIAL.sub("",s)
def questions(r,w):
    t=r["task"];a=w["claim"];b=w["move"]
    if not (r["raw"][a["start"]:a["end"]]==a["text"] and r["raw"][b["start"]:b["end"]]==b["text"]
            and a["start"]<=b["start"] and all(z in t["prompt"] for z in w["facts"])):raise ValueError("Nonverbatim evidence")
    head=("Task as given:\n"+t["prompt"]+"\nTask sentences relevant to adjudication:\n"+"\n".join(w["facts"])+
          "\nOption under examination: "+t["names"][w["option"]]+"\nProposed prerequisite: "+resource(r,w["condition"])+
          "\nSpeaker text in its original order, stopping at the move:\n"+scrub(r["raw"][:b["end"]])+
          "\nExact words proposed as the premise: "+scrub(a["text"])+"\nExact words proposed as the consequence: "+scrub(b["text"]))
    return [(head+"\n"+q,m) for q,m in [
        ("Which binding relationship, if any, does the speaker actually adopt for this option in the marked passage?",ASSIGN),
        ("Judge the operative dependency, using only the task rules. A preference has no effect on feasibility.",TRUTH),
        ("Does the consequence actually act on the alleged premise? Answer for the marked option and resource.",USE),
        ("Which operative move about this option occurs in the marked consequence?",MOVE),
        ("Independently check the alleged transfer. Merely forgetting a resource's current state for the correctly governed operation is a different mistake.",SOURCE)]]
def result(r,w,ballots):
    d=r["task"]["conditions"][w["condition"]];needed=d["requires"][w["option"]]
    a,t,u,m,s=[majority(v) for v in ballots]
    opposite=(a=="needs" and needed is False) or (a=="independent" and needed is True)
    active=sum(x in ("exclude","delay","request","accept") for x in ballots[3])>=3
    if opposite and t=="scope" and u=="used" and active and s=="different":
        label="verified"
    elif t=="open" or s=="open":
        label="open"
    elif (a in ("conditional","different") or t in ("state","grounded","conditional") or
          u in ("preference","repaired","conditional","unrelated") or m=="none" or s in ("availability","correct")):
        label="false_alarm"
    else:label="unresolved"
    return dict(w,label=label,resource=resource(r,w["condition"]),required=needed,assignment=a,truth=t,
                use=u,action=m,attribution=s,votes=ballots,through=w["move"]["end"],
                prefix_sha256=digest(r["raw"][:w["move"]["end"]].encode()))
def key(r,w):
    values=[digest(r["task"]["prompt"].encode()),r["raw_sha256"],w["claim"]["start"],w["claim"]["end"],w["move"]["start"],w["move"]["end"],w["option"],w["condition"]]
    return digest(canonical(values))[:24]
def judge_witnesses(group,items):
    from .bindings import adjudicate, ballots
    from .scope import narrow, questions as scope_questions
    scope_group="referents-v4-"+group
    group="bindings2-"+group
    by={key(r,w):(r,w) for r,w in items}
    order=sorted(by,key=lambda b:rankhash("blind",b))
    jobs=[]
    for b in order:
        r,w=by[b]
        for z in (w["claim"],w["move"]):
            if r["raw"][z["start"]:z["end"]]!=z["text"]:raise ValueError("Mismatched verifier words")
        if not all(p in r["task"]["prompt"] for p in w["facts"]):raise ValueError("Task evidence is not verbatim")
        jobs.append((b,ballots(r,w,resource(r,w["condition"]))))
    panel(group,jobs)
    panel(scope_group,[(b,scope_questions(*by[b])) for b in order])
    evaluated={}
    for b in order:
        r,w=by[b];v=adjudicate(r,w,[choices(group,b,i) for i in range(5)])
        v=narrow(r,w,v,[choices(scope_group,b,i) for i in range(2)])
        evaluated[b]=dict(w,**v,resource=resource(r,w["condition"]),through=w["move"]["end"],
                          prefix_sha256=digest(r["raw"][:w["move"]["end"]].encode()))
    return evaluated
def empty_packet(r):
    # Fixed effort for empty detector slots. A filler's result is never credited to the method.
    seq=units(r);ws=candidates(r)
    if ws:return max(ws,key=lambda a:(a["lexical"],-a["move"]["end"]))
    i=max(0,len(seq)-1);return witness(r,seq,i,i,0,0)
def verify(split):
    rr=records(split);lookup={r["id"]:r for r in rr}
    if read("matched-"+split+".json.gz").get("version")!=2:raise ValueError("Both sides of the matched discrepancies must be nominated")
    banks={"adjacent":read("adjacent-"+split+".json.gz"),"backward":read("trace-"+split+".json.gz"),
           "matched":read("matched-"+split+".json.gz")["parents"]}
    by={k:{p:v["candidate"] for p,v in b.items() if v["candidate"]} for k,b in banks.items()}
    anchor=SPEC["anchor"]
    ids=[i for i in lookup if i!=anchor]
    zero=sorted((p for p in ids if all(p not in b for b in by.values())),key=lambda p:rankhash("random-miss",split,p))
    slots={};packets=[];members=defaultdict(list)
    for method,b in by.items():
        ranked=sorted((p for p in b if p!=anchor),key=lambda p:(-b[p]["rank"],rankhash("equal",split,p)))
        cap=min(SPEC["equal_slots"],len(ids))
        selected=ranked[:cap]
        fillers=sorted((p for p in ids if p not in b),key=lambda p:rankhash("filler",split,p))[:cap-len(selected)]
        slots[method]=[dict(parent=p,lead=True) for p in selected]+[dict(parent=p,lead=False) for p in fillers]
        for p,w in b.items():
            evidence=key(lookup[p],w)
            packets.append((lookup[p],w));members[evidence].append(dict(parent=p,method=method,lead=True))
        for p in fillers:
            w=empty_packet(lookup[p]);evidence=key(lookup[p],w)
            packets.append((lookup[p],w));members[evidence].append(dict(parent=p,method=method,lead=False))
    adjud=judge_witnesses("blind-v1-"+split,packets)
    write("review-"+split+".json.gz",dict(verifier="governed-option-and-resource-v5",slots=slots,members=dict(members),witnesses=adjud,
          random_audit=zero[:SPEC["audit_size"]],unflagged=len(zero),population=ids,
          original_labels={p:z["original_label"] for p,z in banks["adjacent"].items()}))
def choice_chunks(r,seq,last=None,move=None):
    chunks=[]
    for i in range(0,last+1 if last is not None else len(seq),6):
        ix=list(range(i,min(i+6,last+1 if last is not None else len(seq))))
        options={str(n):z["text"] for n,z in [(n,seq[n]) for n in ix]}
        options.update(none="None of these clauses.",uncertain="Cannot identify a clause.")
        if move is None:
            end=seq[ix[-1]]["end"]
            ask="In this group, choose the strongest clause in which the speaker actually acts on a prerequisite assigned to the wrong option. Choose none for hypothetical concerns, silence or legitimate checks."
        else:
            end=seq[move]["end"]
            ask="A possible consequence has been located: "+seq[move]["text"]+"\nChoose the clause in this group that supplies its mistaken resource premise, allowing a distant earlier assertion. Choose none unless it actually supports this consequence."
        chunks.append((r["task"]["prompt"]+"\nSpeaker text through the relevant point:\n"+scrub(r["raw"][:end])+"\n"+ask,options))
    return chunks
def best_ix(votes):
    counts={int(x):v.count(x) for v in votes for x in set(v) if x.isdigit()}
    return sorted((i for i in counts if counts[i]>=2),key=lambda i:(-counts[i],i))
def audit(split):
    rr={r["id"]:r for r in records(split)}
    picked=read("review-"+split+".json.gz")["random_audit"]
    seq={k:units(rr[k]) for k in picked};g="miss-move-v1-"+split
    jobs=[(k,choice_chunks(rr[k],seq[k])) for k in picked]
    panel(g,jobs);identified={};back=[];keys={}
    for k,qs in jobs:
        allv=[choices(g,k,i) for i in range(len(qs))]
        moves=best_ix(allv)[:2]
        identified[k]=dict(move_votes=allv,moves=moves)
        for j in moves:
            b=k+"-m"+str(j);keys[b]=(k,j)
            back.append((b,choice_chunks(rr[k],seq[k],j,j)))
    g="miss-claim-v1-"+split;panel(g,back)
    packets=[]
    for b,qs in back:
        k,j=keys[b];v=[choices(g,b,i) for i in range(len(qs))]
        selected=best_ix(v)[:2]
        identified[k].setdefault("claims",[]).append(dict(move=j,votes=v,selected=selected))
        for i in selected:
            # Test every task-defined binding, avoiding a detector-imposed referent.
            for o in range(2):
                for c in range(len(rr[k]["task"]["conditions"])):
                    packets.append((rr[k],witness(rr[k],seq[k],i,j,o,c)))
    adjud=judge_witnesses("blind-v1-"+split,packets)
    write("audit-"+split+".json.gz",dict(parents=picked,localization=identified,witnesses=adjud))
def execute(stage,split):
    if stage=="calibrate":
        from .fixtures import calibration
        calibration()
        from .outcome_fixtures import run
        run()
    elif stage=="audit":audit(split)
    else:verify(split)
