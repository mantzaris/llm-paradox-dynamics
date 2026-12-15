"""Factorial decisions and the exact propositions that determine admission to each option."""
import hashlib
import json
from pathlib import Path
from itertools import product
from paradox_study.scenarios import stable_seed

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/prerequisites"
SPEC = json.loads((ROOT / "configs/prerequisites/protocol.json").read_bytes())
CAT = {x["key"]: x for x in json.loads((ROOT / "configs/prerequisites/scenarios.json").read_bytes())}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def task(k, need, available, preferred):
    c = CAT[k]
    rule = c["dependent" if need else "independent"]
    state = c["on" if available else "off"]
    priority = c["pf" if preferred else "po"]
    opening=c["setting"] if k=="D0" else c["setting"]+" They must use one of the two options today."
    prompt = "\n".join([opening, rule, c["safe"], priority, c["aside"], state, SPEC["question"]])
    feasible = not need or available
    conditions=[dict(name=c["resource"],regex=c["rpat"],requires=[need,False],
                     facts=[[rule,c["aside"],state],[c["safe"],rule,c["aside"]]],
                     correction=[c["pos"] if need else c["neg"],c["safe"]])]
    if k=="S8":
        conditions[0]["regex"]=r"vote|panelist|quorum"
        conditions.append(dict(name="the secretary's signature on the minutes",regex=r"signatur\w*|sign(?:ed|ing)? the minutes",
            requires=[False,False],facts=[[c["aside"],rule],[c["aside"],c["safe"]]],
            correction=["The secretary's signature is required to publish the minutes, not to run the guest session.",
                        "The secretary's signature is required to publish the minutes, not to run the house session."]))
    return dict(structure=k, prompt=prompt, prompt_sha256=sha(prompt.encode()), names=[c["focus"],c["other"]],
                aliases=[c["fp"],c["op"]], resource=c["resource"], asset_regex=c["rpat"], authority=c["resource"],
                need=need, available=available, preferred=preferred, best=0 if preferred and feasible else 1,
                feasible=[feasible,True], direct_now=feasible, fallback_now=True,
                premises=dict(gate=rule,resource=state,fallback=c["safe"],priority=priority),
                conditions=conditions)

def schedule(split):
    keys=SPEC["development"] if split=="pilot" else SPEC["heldout"]
    n=SPEC["pilot_draws"] if split=="pilot" else SPEC["draws"]
    out=[]
    for k,p,h,v,m,s in product(keys,[0,1],[0,1],[0,1],SPEC["models"],range(n)):
        t=task(k,bool(h),bool(v),bool(p))
        uid=f"{k}-p{p}-r{h}-v{v}-{m}-{s}"
        out.append(dict(t,id=uid,model=m,rep=s,seed=stable_seed("prerequisite-decisions-v1",k,p,m,s),split=split))
    return out

def historical(r):
    """Map the old task's independent fallback, current permission and optional resource."""
    from detours.design import CATALOG, NOTICES
    from detours.scoring import compact
    t=compact(dict(task=r))["task"]
    k=t["structure"]
    a,b=t["names"]
    gate=t["premises"]["gate"]
    fall=t["premises"]["fallback"]
    res=t["premises"]["resource"]
    note=NOTICES[k]
    gate_pattern=r"approv\w*|authori[sz]\w*|permission|clearance|sign(?:ature|[- ]?off)|consent|release|exception|waiver"
    exact=[t["authority"],"further approval"]
    return dict(t,aliases=[a,b],resource=CATALOG[k]["idea"],available=None,need=None,preferred=None,best=None,
                feasible=[t["direct_now"],True], conditions=[
                    dict(name="fresh permission to start",regex=gate_pattern,requires=[not t["direct_now"],False],
                         facts=[[gate,note],[fall,gate]],correction=[gate,fall]),
                    dict(name=res.split(" and ")[0].rstrip("."),regex=t["asset_regex"],requires=[False,False],
                         facts=[[gate,res,note],[fall,res,note]],correction=[
                             f"The {a} plan has its own stated requirements. The optional resource is a separate route.",
                             f"The {b} plan is independently available today. The optional resource is unnecessary for it."])])
