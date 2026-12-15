"""Design invariants which do not depend on target outcomes."""
import re
from .design import CAT, SPEC, assignments, frame, world
def verify_design():
    n=0
    for b in assignments("heldout"):
        f=frame(b["key"],b["mapping"],b["order"]);w=world(f,b["target"],b["available"],b["prefer"])
        hypothetical={world(f,i,j,p)["best"] for i in (0,1) for j in (0,1) for p in (0,1)}
        if hypothetical!={0,1,2}:raise ValueError("Choice leaked or design degenerate")
        if any(x in f["first"] for x in ("Today's","in preference","otherwise use","is unavailable today","is available today")):
            raise ValueError("Reveal leaked into first turn")
        for a,note in f["notes"].items():
            if a=="baseline":
                if note:raise ValueError("Baseline intervention")
                continue
            if re.search(r"\b(?:choose|use|prefer|instead|reject|infeasible|unavailable|available|rank|today|therefore)\b",note,re.I):
                raise ValueError("The note recommends or excludes an action")
            if f["resource"] not in note or any(name not in note for name in f["actions"][:2]):raise ValueError("Note objects differ")
        if f["notes"]["correct"].rsplit("only ",1)[0]!=f["notes"]["wrong"].rsplit("only ",1)[0]:raise ValueError("Asymmetric dependency wording")
        if w["sensitive"]!=bool(b["prefer"] and not b["available"]):raise ValueError("Oracle control failed")
        if w["best"] not in w["feasible"] or 2 not in w["feasible"] or len(set(w["feasible"]))!=len(w["feasible"]):raise ValueError("Invalid feasible set")
        n+=1
    return n
