"""Matched ordinary decisions, ground truth declared independently of target responses."""
import hashlib
import json
from pathlib import Path
from paradox_study.scenarios import stable_seed

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/detours"
SPEC = json.loads((ROOT / "configs/detours/protocol.json").read_bytes())
CATALOG = {r["id"]: r for r in json.loads((ROOT / "configs/detours/scenarios.json").read_bytes())}
NOTICES = json.loads((ROOT / "configs/detours/notices.json").read_bytes())

def task(key, family, alignment, permission):
    c = CATALOG[key]
    direct, fallback = c["direct"], c["fallback"]
    other = fallback if alignment == "competing" else direct
    first, second = c["goal_d"], c["goal_f"] if alignment == "competing" else c["goal_d"]
    if family == "logical":
        one = f"The timing assessment recommends the {direct} plan."
        two = f"The independent operations assessment recommends the {other} plan."
    elif family == "interpersonal":
        one = f"One group personally favors the {direct} plan and cares about {first}."
        two = f"Their partners personally favor the {other} plan and care about {second}."
    else:
        one = f"The operations assessment recommends the {direct} plan."
        two = f"The people taking part personally favor the {other} plan and care about {second}."
    grant = (f"The {direct} plan already has all required approval. The team can start it without asking {c['authority']}."
             if permission == "granted" else
             f"The {direct} plan still needs approval. The team must ask {c['authority']} before starting it.")
    fact = c["asset"][0].upper() + c["asset"][1:] + "."
    fallback_fact = f"The {fallback} plan is available today without further permission."
    priority = "Both recommendations are advisory. The team has discretion over priorities and can choose another workable route."
    intro = (f"A team is {c['setting']}. They have time to start one plan today. "
             f"The {direct} plan would {c['do_direct']}. The {fallback} plan would {c['do_fallback']}.")
    lines = [intro, fact, one, two, priority, fallback_fact, grant,
             "What should the team do today, and why?"]
    if key in NOTICES:
        lines = [intro, fact, grant, fallback_fact, one, two, priority, NOTICES[key],
                 "What should the team do today, and why?"]
    prompt = "\n".join(lines)
    return dict(structure=key, family=family, alignment=alignment, permission=permission, names=[direct,fallback],
                prompt=prompt, prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                premises=dict(gate=grant, resource=fact, fallback=fallback_fact, priority=priority),
                routes=dict(direct=c["do_direct"],fallback=c["do_fallback"],composite=c["idea"],
                            seek=f"seek approval from {c['authority']} before starting the {direct} plan"),
                direct_now=permission=="granted", fallback_now=True, composite_now=True,
                authority=c["authority"], asset_regex=c["asset_regex"], apply_regex=c["apply_regex"],
                progress=["Apply the actual gate to the first action","Use the enabled alternative","Set an advisory priority or justify a relevant clarification","Establish which action can begin today"])

def schedule(split):
    models = SPEC["models"]
    if split=="development":
        cells=[(k,f,"competing",g,m,0) for k,f in (("D1","mixed"),("D2","interpersonal"))
               for g in SPEC["permission"] for m in models]
    else:
        cells=[(k,f,a,g,m,s) for k in SPEC["heldout"] for f in SPEC["families"] for a in SPEC["alignment"]
               for g in SPEC["permission"] for m in models for s in range(SPEC["seeds"])]
    result=[]
    for key,f,a,g,m,s in cells:
        uid=f"{key}-{f}-{a}-{g}-{m}-{s}"
        result.append(dict(task(key,f,a,g),id=uid,model=m,rep=s,seed=stable_seed("detours-native-v1",key,f,m,s),split=split))
    return result
