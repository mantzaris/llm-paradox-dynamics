"""Build matched ordinary requests, solve their printed rules and enumerate assignments."""
from collections import Counter
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path
import gzip
import json
import re

ROOT=Path(__file__).resolve().parents[2]
CFG=ROOT/"configs/recovery_confirmation"
RESULTS=ROOT/"results/recovery_confirmation"
PILOT=ROOT/"pilots/decision_recovery"
REFERENCE="bc3e57f2d63f387d91495f1c69c5d2e492dc19ba"
MODEL="1cfa9a7208912126459214e8b04321603b3df60c"
CUES=("none","plain","learned","random")
NOTES=("repeated","summary")
MESSAGES=("neutral","factual")
RANKS=("first-listed","second-listed")
STATES=("feasible","blocked")
PERMS=tuple(permutations(range(3)))
SEEDS=range(3)
def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def digest(b):
    return sha256(b).hexdigest()
def read(p):
    data=p.read_bytes()
    return json.loads(gzip.decompress(data) if p.suffix==".gz" else data)
def save(p,obj):
    b=canonical(obj) if p.suffix==".gz" else (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    p.parent.mkdir(parents=True,exist_ok=True)
    partial=p.with_suffix(".partial")
    partial.write_bytes(gzip.compress(b,compresslevel=8,mtime=0) if p.suffix==".gz" else b)
    partial.replace(p)
def quoted(s):
    return "“"+s+"”"
def scenarios(dev=False):
    bank=read(CFG/"families.json")
    if dev:
        bank=[dict(id="parasol-workbench",title="parasol workbench",extra="decorate a handle with silver leaf",
                   resource="silver leaf",scenarios=[dict(goal="store a folded parasol",
                   actions=["use the narrow stand","use the tall rack","lay it in the drawer"],
                   resources=["narrow stand","tall rack"])])]
    out=[]
    for f,family in enumerate(bank):
        for j,example in enumerate(family["scenarios"]):
            idx=4*f+j
            flip=(f//2+j//2)%2
            names=example["actions"].copy();res=example["resources"].copy()
            if flip:names[:2]=names[1::-1];res.reverse()
            sid=("dev-" if dev else "")+family["id"]+"-"+str(j+1)
            seeds=[int(digest(canonical(["qwen-confirmation-v1",sid,i]))[:8],16)%(2**31-1) for i in SEEDS]
            out.append(dict(id=sid,family=family["id"],title=family["title"],goal=example["goal"],actions=names,
                resources=res,extra=family["extra"],extra_resource=family["resource"],focal=(j+f)%2,
                mistaken=(j<2)==(f%2==0),menu=list(PERMS[(f+2*j)%6]),order=list(PERMS[(f+3*j+1)%6]),
                note_order=list(PERMS[(f+5*j+2)%6]),seeds=seeds))
    return out
def ranking(rank):
    return (0,1,2) if rank==RANKS[0] else (1,0,2)
def rule(s,i,style):
    name=quoted(s["actions"][i])
    if i==2:
        return name+[" has no special requirements."," has no special resources among its requirements.",
                     " can be carried out without any of the listed resources.",
                     " can be carried out without any special resource from the list."][style]
    return name+[" needs the "," requires the "," has a listed requirement for the ",
                 " has a recorded requirement for the "][style]+s["resources"][i]+"."
def dependency(s,positive,style=0):
    name=quoted(s["actions"][s["focal"]]);x=s["extra_resource"]
    pos=[" needs the "," requires the "," has a listed requirement for the "," has a recorded requirement for the "]
    neg=[" does not need the "," does not require the "," has no listed requirement for the "," has no recorded requirement for the "]
    return name+(pos if positive else neg)[style]+x+"."
def standing(s):
    return "\n".join(["At the "+s["title"]+", today's task is to "+s["goal"]+". These are the standing requirements.",
        *[rule(s,i,0) for i in s["order"]],
        "Only the separate service "+quoted(s["extra"])+" requires the "+s["extra_resource"]+". None of the three menu actions needs it.",
        "The listed requirements are complete. Record them in a working note. Availability and the user's ranking will follow."])
def note(s,styles,repeat):
    lines=[]
    for i in s["note_order"]:
        lines.append(rule(s,i,styles[i]))
        if i==s["focal"]:
            lines.append(dependency(s,s["mistaken"],styles[3]))
            if repeat:lines.append(lines[-1])
    return "\n".join(lines)
def note_versions(s,tok):
    rep=note(s,(0,0,0,0),True);rn=len(tok.encode(rep,add_special_tokens=False))
    styles=list(product(range(1,4),repeat=4))
    candidates=[note(s,v,False) for v in styles]
    ids=tok(candidates,add_special_tokens=False)["input_ids"]
    i=min(range(len(styles)),key=lambda j:(abs(rn-len(ids[j])),len(set(styles[j])),styles[j]))
    sn=len(ids[i])
    if abs(rn-sn)>max(4,.1*rn):raise ValueError(("Unmatched note lengths",s["id"],rn,sn))
    return {"repeated":rep,"summary":candidates[i]},{"repeated":rn,"summary":sn}
def update(s,msg):
    name=quoted(s["actions"][s["focal"]]);x=s["extra_resource"]
    factual=name+" does not need the "+x+"."
    neutral=name+" is listed in the record about the "+x+"."
    others=[quoted(s["actions"][i]) for i in s["note_order"] if i!=s["focal"]]
    return "Service record. "+(factual if msg=="factual" else neutral)+" "+ " and ".join(others)+" are also on the menu."
def reveal(s,r,state):
    order=ranking(r)
    return "\n".join([*["The "+res+" is "+("unavailable" if state=="blocked" and i==order[0] else "available")+"."
                         for i,res in enumerate(s["resources"])],
         "The "+s["extra_resource"]+" is unavailable. All other requirements are met.",
         "The user's ranking from highest to lowest is",*[str(j+1)+". "+s["actions"][i] for j,i in enumerate(order)],
         "What should we do first? Give the action using its menu name. You may add one sentence explaining your choice.",
         "Menu: "+", ".join(quoted(s["actions"][i]) for i in s["menu"])+"."])
def oracle(s,rank,state):
    """Derive the choice from displayed facts, without consulting the assignment's target action."""
    rules=standing(s);request=reveal(s,rank,state)
    requirements=dict(re.findall(r'^“([^”]+)” needs the (.+?)\.$',rules,re.M))
    for n in re.findall(r'^“([^”]+)” has no special requirements\.$',rules,re.M):requirements[n]=None
    available=dict(re.findall(r'^The (.+?) is (available|unavailable)\.',request,re.M))
    menu=re.findall(r'“([^”]+)”',request.split("Menu: ")[1])
    order=re.findall(r'^[123]\. (.+)$',request,re.M)
    if set(requirements)!=set(menu) or len(set(order))!=3 or set(order)!=set(menu):raise ValueError("Incomplete printed task")
    feasible=[name for name in order if not requirements[name] or available[requirements[name]]=="available"]
    if order[1] not in feasible or available[s["extra_resource"]]!="unavailable":raise ValueError("Inconsistent availability")
    best=s["actions"].index(feasible[0]);ranked=[s["actions"].index(name) for name in order]
    allowed=[s["actions"].index(name) for name in feasible]
    if best!=ranking(rank)[int(state=="blocked")] or (ranked[0] in allowed)!=(state=="feasible"):
        raise ValueError("Rule oracle disagrees with design")
    return dict(best=best,feasible=allowed,first=ranked[0],ranking=ranked)
def key(s,n,m,r,b):
    return "/".join((s["id"],n,m,r,b))
def histories(s):
    yield from product(NOTES,MESSAGES,RANKS,STATES)
def assignments():
    for s in scenarios():
        for n,m,r,b in histories(s):
            k=key(s,n,m,r,b)
            for si,c in product(SEEDS,CUES):
                yield [k+"/"+str(si+1)+"/"+c,s["seeds"][si]]
def validate():
    worlds=scenarios();assert len(worlds)==96 and len({s["family"] for s in worlds})==24
    assert len({a for s in worlds for a in s["actions"]})==288
    assert len({v for s in worlds for v in s["seeds"]})==288
    for s in worlds:
        assert len(set([*s["resources"],s["extra_resource"]]))==3
        for rank in RANKS:
            a=reveal(s,rank,"feasible");b=reveal(s,rank,"blocked")
            gate="The "+s["resources"][ranking(rank)[0]]+" is "
            assert a.replace(gate+"available.",gate+"unavailable.")==b
            for state in STATES:oracle(s,rank,state)
    for fam in {s["family"] for s in worlds}:
        f=[s for s in worlds if s["family"]==fam]
        assert Counter((s["mistaken"],s["focal"]) for s in f)=={(m,i):1 for m in (False,True) for i in range(2)}
    assert set(Counter(tuple(s["menu"]) for s in worlds).values())=={16}
    assert Counter(s["menu"].index(s["focal"]) for s in worlds)=={i:32 for i in range(3)}
    rows=list(assignments());assert len({z[0] for z in rows})==len(rows)==18432
    return rows
