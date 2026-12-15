"""Prospectively enumerate prompts, labels, costs, ordering and independent paired seeds."""
import json
from .design import ROOT,OUT,SPEC,ARMS,assignments,own_assignments,frame,world,sha
def source_hashes():
    paths=list((ROOT/"src/first_decision").glob("*.py"))+list((ROOT/"configs/first_decision").glob("*"))+list((ROOT/"prompts/first_decision").glob("*"))
    paths += [ROOT/p for p in ("scripts/first_decision_run.py","src/paradox_study/core.py","src/revisit/readers.py")]
    return {str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in sorted(paths)}
def manifest():
    from .checks import verify_design
    if verify_design()!=512:raise ValueError("Unexpected held-out decision budget")
    blocks=list(assignments("heldout"));notes=list(own_assignments("heldout"))
    frames={};worlds={}
    for b in blocks:
        key=f"{b['key']}-m{b['mapping']}-o{b['order']}"
        fr=frames.setdefault(key,frame(b["key"],b["mapping"],b["order"]))
        wid=key+f"-t{b['target']}a{b['available']}p{b['prefer']}"
        w=worlds.setdefault(wid,world(fr,b["target"],b["available"],b["prefer"]))
        if w["sensitive"]!=(not b["available"] and b["prefer"]==1) or w["best"] not in w["feasible"]:
            raise ValueError("Counterfactual oracle")
        b["world"]=wid
    return dict(protocol=SPEC,source=source_hashes(),frames=frames,worlds=worlds,assignments=blocks,spontaneous_notes=notes,
                checkpoints=json.loads((ROOT/"configs/study.json").read_bytes())["models"])
def require_gate():
    saved=(OUT/"registration.json").read_bytes()
    gate=json.loads((OUT/"gate.json").read_bytes())
    released=json.loads(saved);development=released.pop("development")
    if sha(saved)!=gate["sha256"] or released!=manifest():raise ValueError("Held-out registration changed")
    if any(sha((OUT/p).read_bytes())!=h for p,h in development.items()):raise ValueError("Development evidence changed")
    return gate
