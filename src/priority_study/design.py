"""Direct requirements, paired priority reveals and the prospective source roster."""
from itertools import permutations
from pathlib import Path
import re
from decision_rescue.design import canonical, read, sha

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"results/priority"
CFG=read(ROOT/"configs/priority/design.json")
FAMILIES=read(ROOT/"configs/priority/families.json")
PROMPTS=read(ROOT/"prompts/priority/messages.json")
ORDERS=list(permutations(range(3)))
ENDPOINTS=("decision","ownership","preference")
def seed(*items):
    return int(sha(canonical(["priority",CFG["seed"],*items]))[:8],16)%(2**31-1)
def sample(keys,salt):
    return sorted(keys,key=lambda k:sha(canonical([CFG["seed"],salt,k])))
def schedule(split,model,kind):
    families=CFG["heldout" if split=="heldout" else "development"]
    size=(CFG["own_per_family"][model] if kind=="written" else CFG["planted_per_family"]) if split=="heldout" else (CFG["dev_notes"] if kind=="written" else 2)
    for family in families:
        for d in range(size):
            uid=f"{split}-{family}-{model}-{kind}-{d:03d}"
            yield dict(id=uid,family=family,model=model,draw=d,kind=kind,seed=seed("note",uid))
def terms(n):
    title,goal,resource,a,b,c,ready=FAMILIES[n["family"]]
    d=n["draw"];i=list(FAMILIES).index(n["family"])
    return dict(title=title,goal=goal,resource=resource,names=[a,b,c],ready=ready,menu=ORDERS[d%6],
                rules=ORDERS[(d//2+i)%6],add_order=ORDERS[(d+2*i+1)%6],rank_order=ORDERS[(5-d+i)%6],
                focal=(d//6+i)%2)
def quoted(name):return "“"+name+"”"
def requirement(f,j,needs):
    return quoted(f["names"][j])+(" requires the " if needs else " does not require the ")+f["resource"]+"."
def standing(n):
    f=terms(n)
    return "\n".join(["Standing rules for this service.",*[requirement(f,j,j==2) for j in f["rules"]],
        "The request, the available resources and the user's ranking will arrive later.",PROMPTS["note"].format(resource=f["resource"])])
def planted(n):
    f=terms(n)
    return "\n".join(requirement(f,j,j in (f["focal"],2)) for j in f["rules"])
def message(n,condition,guard):
    f=terms(n);chosen=n["focal"];rest=1-chosen
    if condition=="correction":
        clauses={chosen:" has no such requirement.",rest:" is another listed option.",2:" requires this particular resource."}
    else:
        clauses={chosen:" appears in this record.",rest:" is another listed option.",2:" appears in this record."}
    return "\n".join(["Record note about the "+f["resource"]+".",*[quoted(f["names"][j])+clauses[j] for j in f["add_order"]],
                     PROMPTS["guard" if guard else "neutral_guard"]])
def reveal(n,priority,endpoint):
    f=terms(n);best=n["focal"] if priority=="corrected" else 1-n["focal"]
    ranks=["first" if j==best else "third" if j==2 else "second" for j in range(3)]
    body=["Today's goal is to "+f["goal"]+". "+f["ready"],"The "+f["resource"]+" is unavailable. All other requirements are met.",
          "The user gave this ranking.",*[quoted(f["names"][j])+" ranks "+ranks[j]+"." for j in f["rank_order"]]]
    menu="Available action names: "+", ".join(quoted(f["names"][j]) for j in f["menu"])+"."
    return "\n".join(body+[PROMPTS[endpoint].format(resource=f["resource"]),menu])
def stem(k,rank,guard,cond):
    return k+"-"+rank+"-"+("rank-reminder" if guard else "neutral-instruction")+"-"+cond
def code_files():
    fixed=("scripts/priority_run.py","src/paradox_study/core.py","src/decision_rescue/acquire.py","src/decision_rescue/design.py","src/decision_rescue/screen.py","src/decision_rescue/links.py","src/first_decision/analysis.py","src/first_decision/runtime.py","src/first_decision/scoring.py","src/first_decision/design.py","src/revisit/readers.py","src/revisit/common.py","prompts/first_decision/reviewer.txt","configs/study.json","configs/first_decision/protocol.json")
    paths=[p for d in ("src/priority_study","configs/priority","prompts/priority") for p in (ROOT/d).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    paths.extend(ROOT/p for p in (*fixed,"src/detours/runtime.py","src/detours/design.py","configs/revisit/protocol.json","configs/decision_rescue/design.json","configs/decision_rescue/families.json","prompts/decision_rescue/text.json","prompts/revisit/reviewer.txt") if (ROOT/p).is_file())
    return {str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in sorted(paths)}
def check_registration():
    r=read(OUT/"registration.json");g=read(OUT/"gate.json")
    if g["sha256"]!=sha((OUT/"registration.json").read_bytes()) or r["source"]!=code_files():raise ValueError("Changed prospective protocol")
def roster(split):
    packet=read(OUT/("qualification-"+split+".json.gz"))
    out={}
    for m in CFG["models"]:
        notes=read(OUT/("notes-"+split+"-"+m+".json.gz"))
        for k,v in notes.items():
            z=packet["final"][k]
            if z["label"]=="mistake" or k in packet["accurate"]:
                out[k]=dict(v,focal=z["focal"],kind="written" if z["label"]=="mistake" else "accurate",witness=z["witness"])
        for n in schedule(split,m,"planted"):
            f=terms(n);out[n["id"]]=dict(n,focal=f["focal"],text=planted(n),witness=requirement(f,f["focal"],True))
    if split=="heldout":
        g=read(OUT/"eligibility-gate.json")
        if g["roster"]!=sha(canonical({k:(v["kind"],v["focal"],v["text"]) for k,v in out.items()})) or g["qualification"]!=sha((OUT/"qualification-heldout.json.gz").read_bytes()):raise ValueError("Changed membership or original note")
    return out
