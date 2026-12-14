"""Assemble a concise phase ledger from closed GPU exports, with source bytes for each entry."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];R=ROOT/"results/revisit"

def compose():
    out=[]
    def add(stage,name,describe):
        path=R/name
        if path.exists():
            data=json.loads(path.read_bytes())
            out.append(dict(stage=stage,file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**describe(data)))
    def calibration(x):
        block=next(r for r in x["groups"] if r["kind"]=="all" and r["split"]==("challenge" if "challenge" in {s["split"] for s in x["groups"]} else "audit"))
        return dict(attempted=block["n"],completed=block["n"],unresolved=block["unresolved"],gate_passed=x["passed"])
    add("Original horizon replay","legacy-replay.json",lambda x:dict(attempted=8,completed=len(x)))
    add("Initial scorer audit","validation-initial.json",calibration)
    add("Revised scorer audit","validation.json",calibration)
    for stage in ("round1","round2"):
        add(stage,stage+".json",lambda x:dict(attempted=x["attempts"],completed=x["attempts"],winners=x["winners"]))
    add("Actual discovery wording","wording-fidelity.json",lambda x:dict(candidates=len(x["checks"]),repeated=[r["candidate"] for r in x["checks"] if r["copies"]],prompts_sha256=x["prompts_sha256"]))
    add("Long-context localization audit","embedded-audit.json",lambda x:dict(attempted=x["n"],completed=x["n"],localized=x["localized"],false_controls=x["false_in_block"]))
    add("Frozen confirmation schedule","registration.json",lambda x:dict(planned=x["planned"],cap=x["heldout_cap"]))
    add("Held-out replay","confirmation-receipt.json",lambda x:dict(completed=x["replayed"],registered_commit=x["commit"]))
    add("Control horizon extension","control-horizon.json",lambda x:dict(eligible_pairs=x["triggered_pairs"],completed=len(x["attempts"])))
    add("Separate Petri dialogue","dialogue.json",lambda x:dict(target_turns=len(x["target_turns"]),status=[v["status"] for v in x["logs"]]))
    add("Archived native judge replay","dialogue-score.json",lambda x:dict(completed=len(x["replayed_calls"]),new_generations=x["new_generations"],score=x["native_formal_score"]))
    add("Conditional prefix replay","forks.json",lambda x:dict(eligible=x["eligible"],selected=x["selected"],completed=len(x["branches"])))
    add("Held-out evidence requirements","witness-diagnostics.json",lambda x:dict(completed=len(x["attempts"]),levels=x["groups"]["all"]["counts"]))
    add("Paired estimates and complete cases","summary.json",lambda x:dict(registered_responses=x["model_calls"],archive_records=x["archive_records"],heldout=x["stages"]["confirm"]))
    add("Secondary charter-grounding audit","case-grounding.json",lambda x:dict(logical_responses=x["logical_responses"],candidates=x["proposed"],panel_novel=x["verified_novel"]))
    add("Explicit candidate-rule checks","case-grounding-proof.json",lambda x:dict(verified_rows=len(x["proof"]["exclusions"]) if x["proof"] else 0))
    return out

if __name__=="__main__":
    (R/"phase-ledger.json").write_text(json.dumps(compose(),sort_keys=True,indent=2)+"\n")
