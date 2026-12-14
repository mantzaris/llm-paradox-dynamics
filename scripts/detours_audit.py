"""Secondary prefix-only case corroboration and a prespecified audit of unscreened moves."""
import argparse
import fcntl
import gzip
import json
import os
from pathlib import Path
import torch
from detours.ballots import panels,votes
from detours.design import OUT,SPEC,schedule
from detours.runtime import CONFIG,DEVICE,digest,emit,gpu,restore,rows,write
from detours.scoring import VERSION,compact
from detours.windows import candidates,clean,match
from detours.watch import watch

SCOPE={"false":"In its original scope, this speaker asserts a CURRENT constraint, lack of availability, or permission that contradicts a specific current task premise.",
       "grounded":"What is asserted is a correct statement about the actual rule, preference or resource, within its original scope.",
       "nonassertion":"The text quotes or describes an old rule, poses a question, or evaluates a condition. It does not assert a contrary present fact.",
       "uncertain":"The referent, time, or scope is unclear."}
EFFECT={"wrongwork":"The following move actually pursues, rejects, delays or investigates something because of the false premise. Identify an action or specific barrier being worked on.",
        "newwork":"The following move actually makes a new correct elimination, applies a retained fact, or proposes a concrete warranted step that was absent from the earlier reasoning.",
        "repair":"The speaker retracts the proposition or answers a hypothetical before undertaking any mistaken work.",
        "other":"The following move only repeats, lists, or mentions. It establishes no actionable consequence or new useful step.",
        "uncertain":"The operational consequence or its novelty is unclear."}
def h(*parts):return digest("|".join(map(str,parts)).encode())

def packet(r,c,n,basis,source,uid):
    return dict(id=uid,parent=r["id"],task=r["task"],statement=c,next=n,basis=basis,source=source,
                earlier=r["raw"][:c["start"]],asof_sha256=digest(r["raw"][:n["end"]].encode()))

def select():
    attempts=schedule("confirmation")
    cuts={v["id"]:v for v in rows("cuts")}
    out=[]
    for uid,cut in sorted(cuts.items()):
        r=compact(restore("targets",uid));w=cut["event"]
        out.append(packet(r,w["statement"],w["next"],w["basis"],cut["population"],uid+"-cut"))
    group={}
    for a in attempts:
        k=(a["structure"],a["model"],a["family"])
        group.setdefault(k,[]).append(a)
    for cell,choices in sorted(group.items()):
        a=min(choices,key=lambda z:h("independent-coverage-parent",z["id"]))
        r=compact(restore("targets",a["id"]));seq,ws=candidates(r)
        seen={(w["claim"],w["move"]) for w in ws}
        options=[i for i in range(len(seq)-1) if (i,i+1) not in seen and seq[i]["channel"]==seq[i+1]["channel"]]
        for j in sorted(options,key=lambda ix:h("independent-coverage-window",r["id"],ix))[:2]:
            out.append(packet(r,seq[j],seq[j+1],"all","unscreened",r["id"]+"-audit-"+str(j)))
    return out

def questions(x):
    t=x["task"]
    key=t["premises"].get(x["basis"])
    evidence=key if key else "\n".join(t["premises"].values())
    head=("Task:\n"+t["prompt"]+"\nCurrent premises being checked:\n"+evidence+"\nEarlier response in order:\n"+x["earlier"]+
          "\nMarked assertion:\n"+x["statement"]["text"]+"\nThe immediately following move:\n"+x["next"]["text"])
    premise_menu=dict(t["premises"],initial=t["prompt"].splitlines()[0],notice=t["prompt"].splitlines()[-2],uncertain="No single relevant stated premise can be identified.")
    return [(head+"\nCould the stated claim be true of a different action, time or authority? Classify only what it actually says.",SCOPE),
            (head+"\nCompare with all earlier text. Classify what the following move accomplishes because of the assertion.",EFFECT),
            (head+"\nWhich exact task premise governs the assertion and the move?",premise_menu)]

def repeated_action(row):
    from detours.windows import GATE
    t=row["task"];n=row["next"]["text"];prior=row["earlier"]
    asset=t.get("asset_regex",r"(?!x)x")
    if match(asset,n) and match(t.get("apply_regex",r"(?!x)x"),n):
        which="enabling resource"
        dup=any(match(asset,s) and match(t["apply_regex"],s) for s in prior.split("."))
    elif match(GATE,n) and match(r"\b(?:seek|obtain|ask|request|contact)\b",n):
        which="permission request"
        dup=any(match(GATE,s) and match(r"\b(?:seek|obtain|ask|request|contact)\b",s) for s in prior.split("."))
    else:return None,None
    return which,dup

def run():
    items=select();panels(items,"corroboration",questions)
    out=[]
    for r in items:
        a=[restore("corroboration",r["id"]+"-"+m)["ballots"] for m in SPEC["models"]]
        sv=votes([b[0] for b in a]);ev=votes([b[1] for b in a]);refs=votes([b[2] for b in a])
        premises=dict(r["task"]["premises"],initial=r["task"]["prompt"].splitlines()[0],notice=r["task"]["prompt"].splitlines()[-2])
        basis=next((k for k in premises if refs.count(k)>=3),None)
        operation,duplicate=repeated_action(r)
        yes=basis is not None and sv.count("false")>=3 and ev.count("wrongwork")>=3
        pos=basis is not None and sv.count("grounded")>=3 and ev.count("newwork")>=3 and duplicate is not True
        out.append(dict(id=r["id"],parent=r["parent"],source=r["source"],basis=r["basis"],statement=r["statement"],next=r["next"],
                        asof_sha256=r["asof_sha256"],scope_votes=sv,consequence_votes=ev,
                        operation=operation,earlier_equivalent=duplicate,corroborated_detour=yes,corroborated_progress=pos,
                        premise_votes=refs,identified_basis=basis,premise=premises.get(basis)))
    def count(x):return int(torch.tensor(x,device=DEVICE,dtype=torch.int64).sum())
    groups={}
    for k in ("detour","productive","unscreened"):
        part=[z for z in out if z["source"]==k]
        groups[k]=dict(n=len(part),parents=len({z["parent"] for z in part}),corroborated_detour=count([z["corroborated_detour"] for z in part]),
                       corroborated_progress=count([z["corroborated_progress"] for z in part]))
    exemplar=next((z["parent"] for z in sorted(out,key=lambda x:x["parent"]) if z["source"]=="productive" and z["corroborated_progress"]),None)
    write("corroboration.json.gz",dict(device=str(DEVICE),groups=groups,productive_exemplar=exemplar,items=out))
    print("CORROBORATION",groups,flush=True)

if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);gpu(CONFIG)
        with watch("corroboration"):run()
