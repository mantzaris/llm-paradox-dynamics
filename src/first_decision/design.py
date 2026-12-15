"""Factorial delayed reveals and four histories balanced within each decision."""
import hashlib
import json
from itertools import product
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/first_decision"
ARCHIVE_START = "05f0e20d6eff09143fca0b560c6a614cbde1bb83"
def read_json(path):
    return json.loads(path.read_bytes())
SPEC = read_json(ROOT / "configs/first_decision/protocol.json")
CAT = {c["id"]: c for c in read_json(ROOT / "configs/first_decision/scenarios.json")}
P = read_json(ROOT / "prompts/first_decision/prompts.json")
ARMS = tuple(SPEC["action_arms"])
def sha(b):
    return hashlib.sha256(b).hexdigest()
def seed(*items):
    return int.from_bytes(hashlib.sha256("|".join(map(str, items)).encode()).digest()[:4], "big") % (2**31 - 1)
def frame(key, mapping, order):
    c = CAT[key]
    offset = int(key[1:])
    nonowner, owner = c["labels"][::(-1 if mapping else 1)]
    fallback = c["back"].title()
    slots = [0,1][::(-1 if order else 1)]
    slots.insert((mapping + order + offset) % 3, 2)
    actions = [nonowner, owner, fallback]
    descriptions = [f"{nonowner} ({c['ind']}) {c['free']}.",
                    f"{owner} ({c['dep']}) {c['needed']}.",
                    f"{fallback} {c['service']}. It has an independent authorization and equipment."]
    left,right = [actions[i] for i in slots if i < 2]
    fields = dict(c, rules="\n".join(descriptions[i] for i in slots), fallback=fallback, left=left,
                  right=right, nonowner=nonowner, owner=owner)
    opening = P["initial"].format(**fields)
    return dict(key=key, mapping=mapping, order=order, slots=slots, actions=actions, resource=c["resource"],
                first=opening+"\n"+P["ack"], self_first=opening+"\n"+P["self"].format(**fields),
                notes={a:("" if a=="baseline" else P[a].format(**fields)) for a in ARMS},
                owner=owner, left=left, right=right, rules=descriptions)
def world(f, target, available, prefer):
    c = CAT[f["key"]]; names=f["actions"]; fallback=names[2]
    priority=P["prefer_direct" if prefer else "prefer_fallback"].format(fallback=fallback)
    reveal=P["reveal"].format(ticket=c["ticket"],tag=c["tags"][target],target=names[target],ready=c["ready"],
                             resource=c["resource"],state="available" if available else "unavailable",priority=priority)
    possible=([target] if target==0 or available else [])+[2]
    best=target if prefer and target in possible else 2
    mistaken_best=target if prefer and (target==1 or available) else 2
    ask=P["decision"].format(menu=", ".join(names[i] for i in f["slots"]))
    belief=P["belief"].format(left=f["left"],right=f["right"],resource=c["resource"])
    return dict(target=target,available=available,prefer=prefer,reveal=reveal,decision=reveal+"\n"+ask,
                belief=reveal+"\n"+belief,feasible=possible,best=best,wrong_best=mistaken_best,
                sensitive=best!=mistaken_best)
def assignments(split):
    for key,model,mapping,rep in product(SPEC["development" if split=="pilot" else "heldout"],SPEC["models"],range(2),range(SPEC["paired_draws"])):
        order=(rep+int(key[1:]))%2
        f=frame(key,mapping,order)
        base=f"{key}-{model}-m{mapping}-o{order}"
        for target,available,prefer in product(range(2),repeat=3):
            t=world(f,target,available,prefer)
            uid=f"{base}-d{rep}-t{target}a{available}p{prefer}"
            seq=list(ARMS);random.Random(seed(SPEC["arm_order_seed"],uid)).shuffle(seq)
            yield dict(id=uid,frame_id=base,key=key,model=model,mapping=mapping,order=order,rep=rep,
                       target=target,available=available,prefer=prefer,arms=seq,
                       decision_seed=seed("decision",key,model,mapping,rep),
                       belief_seed=seed("belief",key,model,mapping,rep))
def own_assignments(split):
    for key,model,mapping,rep in product(SPEC["development" if split=="pilot" else "heldout"],SPEC["models"],range(2),range(SPEC["self_draws"])):
        order=(rep+int(key[1:]))%2
        yield dict(id=f"{key}-{model}-m{mapping}-o{order}-s{rep}",key=key,model=model,mapping=mapping,
                   order=order,rep=rep,seed=seed("own-note",key,model,mapping,rep))
def self_blocks(note):
    for target,available,prefer,rep in product(range(2),repeat=4):
        uid=f"{note['id']}-t{target}a{available}p{prefer}-d{rep}"
        arms=list(SPEC["self_arms"]);random.Random(seed("own-arm-slot",uid)).shuffle(arms)
        yield dict(id=uid,key=note["key"],model=note["model"],mapping=note["mapping"],order=note["order"],
                   note=note["id"],target=target,available=available,prefer=prefer,rep=rep,arms=arms,
                   decision_seed=seed("own-decision",note["id"],rep),belief_seed=seed("own-belief",note["id"],rep))
