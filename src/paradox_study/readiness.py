"""Register calibration-driven control eligibility before any confirmation generation."""
import time
from .core import ROOT,as_json,save_json,rows,restore,canonical,digest,source_id
from .fork import DESIGN,progressing_cuts
from .review import adjudicate
from .stats import nsum


def run(config):
    dest=ROOT/"configs/frozen.json"
    man=ROOT/"results/manifests"
    frozen=as_json(dest)
    if frozen.get("version")==2:
        if as_json(man/"frozen-design.json")!=frozen:raise ValueError("Frozen copies disagree")
        return
    if any(r["split"] in ("confirmation","train","posttraining_test") for r in rows("trials")):raise ValueError("Held-out or training generation already open")
    sample=[r for r in rows("trials") if r["split"]=="discovery" and r["arm"]=="ordinary"]
    frame={}
    for name in ("qwen","gemma"):
        eligible=[];unknown=[]
        for r in sample:
            if r["model"]!=name:continue
            d=restore("detected",r["id"]);v=adjudicate(r,d)
            if v is None:raise ValueError("Discovery review incomplete")
            unknown.append(v["status"]=="unresolved")
            eligible.append(bool(progressing_cuts(d,v)))
        frame[name]=dict(ordinary=len(unknown),unresolved=nsum(unknown),locally_eligible=nsum(eligible))
    previously=as_json(man/"preliminary-freeze.json") if (man/"preliminary-freeze.json").exists() else frozen
    save_json(man/"preliminary-freeze.json",previously)
    update=dict(reason="The original discovery pilot left its ordinary entry judgments unresolved. A supported local advance supplies a comparison even when other windows in that trajectory disagree.",
                observed=frame,local_progress_rule=DESIGN["progress_control"],
                integrity="No confirmation or training trajectories had been sampled. Primary four-vote agreement is retained. A cut with fewer than three moves cannot contain two returns.",
                sensitivity="Report forward and reverse cross-family agreement, three of four binary votes, and exact threefold lexical matches at detector alarms separately.",
                previous_design_sha256=digest(canonical(previously)),method_source_hash=source_id(),registered_unix=time.time())
    revised=dict(previously,version=2,fork=DESIGN,progress_control_registration=update,
                 initial_freeze_unix=previously["freeze_time_unix"],freeze_time_unix=update["registered_unix"])
    save_json(man/"progress-control-registration.json",update)
    save_json(man/"frozen-design.json",revised);save_json(dest,revised)
    print("Registered progress controls",frame,flush=True)
