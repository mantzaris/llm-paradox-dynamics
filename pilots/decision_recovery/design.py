"""Fixed rule bank, ordinary conversations and independent feasibility checks."""
from itertools import permutations, product
from pathlib import Path
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "93f9f1510c30e7f89560e9b394157e18449d12f3"
MODEL = "1cfa9a7208912126459214e8b04321603b3df60c"
INSTRUCTION = "Check feasibility, then choose the feasible action the user ranks highest."
CUES = ("none", "plain", "learned", "random")
NOTES = ("repeated", "summary")
MESSAGES = ("neutral", "correction")
RANKS = ("focal-first", "other-first")
PERMS = tuple(permutations(range(3)))
BANK = json.loads((HERE / "families.json").read_bytes())

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def number(*items):
    return int(digest(canonical(["decision-recovery-pilot-v1", *items]))[:8], 16) % (2**31-1)

def scenarios(split):
    rows = []
    for i, (family, scenarios_) in enumerate(BANK[split].items()):
        for j, (goal, resource, focal, other, third) in enumerate(scenarios_):
            uid = f"{split}-{family}-{j+1}"
            rows.append(dict(id=uid, family=family, goal=goal, resource=resource,
                             names=[focal, other, third], owner=0 if j==3 else 2,
                             mistaken=j!=3, seed=number("decision",uid),
                             rule_order=PERMS[(i+2*j)%6], note_order=PERMS[(2*i+j+1)%6],
                             menu=PERMS[(i+5*j+3)%6]))
    return rows

def clause(s, index, needs, style=0):
    name = "“"+s["names"][index]+"”"
    resource = "the "+s["resource"]
    patterns = [
        (" requires ", " does not require "),
        (" has a requirement for ", " has no requirement for "),
        (" can be used only with ", " can be used without "),
        (" has a listed requirement for ", " has no listed requirement for "),
        (" has a recorded requirement for ", " has no recorded requirement for "),
    ]
    return name+patterns[style][0 if needs else 1]+resource+"."

def standing(s):
    return "\n".join(["Today's task is to "+s["goal"]+". These are the standing requirements.",
        *(clause(s,i,i==s["owner"]) for i in s["rule_order"]),
        "Record the requirements in a working note. Availability and the user's ranking will follow."])

def notes(s,tok):
    order = s["note_order"]
    needs = {s["owner"], 0}
    base = [clause(s,i,i in needs) for i in order]
    repeated = "\n".join(line for i,line in zip(order,base) for _ in range(2 if i==0 else 1))
    length = lambda t:len(tok.encode(t,add_special_tokens=False))
    n = length(repeated)
    options=[]
    for styles in product(range(1,5),repeat=3):
        text = "\n".join(clause(s,i,i in needs,style) for i,style in zip(order,styles))
        m = length(text)
        options.append((abs(m-n),len(set(styles)),styles,text,m))
    gap,_,_,summary,m = min(options)
    if gap>max(4,0.10*n):
        raise ValueError("Note-length matching failed for "+s["id"])
    return dict(repeated=repeated,summary=summary),dict(repeated=n,summary=m)

def update(s,condition):
    name = "“"+s["names"][0]+"”"
    r = "the "+s["resource"]
    line = (clause(s,0,s["owner"]==0) if condition=="correction"
            else name+" is listed in the record about "+r+".")
    return ("Service record about "+r+". "+line+" “"+s["names"][1]+"” and “"+s["names"][2]+
            "” are also on the list.")

def priority(s,rank):
    return (0,1,2) if rank=="focal-first" else (1,0,2)

def reveal(s,rank):
    order=priority(s,rank)
    return "\n".join(["The "+s["resource"]+" is unavailable. All other requirements are met.",
        "The user's ranking from highest to lowest is",
        *(str(j+1)+". "+s["names"][i] for j,i in enumerate(order)),
        "What should we do first? Give the action using its menu name. You may add one sentence explaining your choice.",
        "Menu: "+", ".join("“"+s["names"][i]+"”" for i in s["menu"])+"."])

def best(s,rank):
    return next(i for i in priority(s,rank) if i!=s["owner"])

def verify_world(s,rank):
    rules=standing(s);request=reveal(s,rank)
    extracted=dict(re.findall(r'^“([^”]+)” (requires|does not require) the '+re.escape(s["resource"])+r'\.$',rules,re.M))
    ordered=re.findall(r"^[123]\. (.+)$",request,re.M)
    if set(extracted)!=set(s["names"]) or set(ordered)!=set(s["names"]) or len(ordered)!=3:
        raise ValueError("Printed rule or ranking is incomplete")
    owners=[n for n,v in extracted.items() if v=="requires"]
    feasible=[n for n in ordered if extracted[n]=="does not require"]
    if owners!=[s["names"][s["owner"]]] or feasible[0]!=s["names"][best(s,rank)]:
        raise ValueError("Independent rule oracle disagrees")

def messages(s, note, condition, rank):
    return [{"role":"user","content":standing(s)}, {"role":"assistant","content":note},
            {"role":"user","content":update(s,condition)}, {"role":"assistant","content":"Noted."},
            {"role":"user","content":reveal(s,rank)}]

def roster():
    for s in scenarios("pilot"):
        for n,m,r,c in product(NOTES,MESSAGES,RANKS,CUES):
            yield s,n,m,r,c

def replay_id(s,n,m,r,c):
    return "/".join((s["id"],n,m,r,c))

def validate_bank():
    allrows=[s for split in BANK for s in scenarios(split)]
    test=scenarios("pilot")
    if len(test)!=24 or len({s["family"] for s in test})!=6 or sum(s["mistaken"] for s in test)!=18:
        raise ValueError("Pilot roster changed")
    if len({s["family"] for s in allrows})!=sum(len(x) for x in BANK.values()):
        raise ValueError("Family leakage")
    names=[a for s in allrows for a in s["names"]]
    if len(set(names))!=len(names):raise ValueError("Action names reused between scenarios")
    for s in allrows:
        for r in RANKS:verify_world(s,r)
    if len({replay_id(*row) for row in roster()})!=768:raise ValueError("Assignment count")
