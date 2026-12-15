"""Commit to the oracle, verbatim worlds, all methods and replay selection before confirmation."""
import re
from .common import CONFIG, OUT, ROOT, SPEC, canonical, digest, read, restore, write
from .design import schedule

def inventory():
    files=set()
    for d in ("src/prerequisites","src/detours","src/revisit","src/paradox_study","configs/prerequisites","prompts/prerequisites"):
        files.update(p for p in (ROOT/d).glob("*") if p.is_file())
    files.update(ROOT/p for p in ("scripts/prerequisite_run.py","configs/study.json","configs/revisit/protocol.json","configs/detours/protocol.json","configs/detours/scenarios.json","configs/detours/notices.json","prompts/detours/reviewer.txt","prompts/revisit/reviewer.txt"))
    return {str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in sorted(files)}
def historical_hashes():
    return {str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in
            (ROOT/"results/detours"/name for name in ("transcripts.json.gz","entry-confirmation.json.gz","registration.json"))}
def register():
    cases=read("calibration.json.gz");challenge=read("calibration-challenge.json.gz")
    if not all(x["passed"] for x in (cases,challenge,read("calibration-replication.json.gz"),read("calibration-referents.json.gz"))):raise ValueError("Report the failed calibration before registering the final verifier")
    if not read("calibration-adjacent.json.gz")["passed"]:raise ValueError("Unvalidated adjacent scope")
    if not read("calibration-canonical.json.gz")["passed"]:raise ValueError("Unvalidated single-sentence scope")
    if any(read("review-"+s+".json.gz")["verifier"]!="governed-option-and-resource-v6" for s in ("archive","pilot")):raise ValueError("Incomplete scope discovery")
    rows=schedule("heldout")
    if any(restore("targets",r["id"]) for r in rows):raise ValueError("A held-out target already exists")
    tasks={r["prompt_sha256"]:{k:v for k,v in r.items() if k not in ("id","model","rep","seed")} for r in rows}
    cells=[{k:r[k] for k in ("id","model","seed","rep","prompt_sha256")} for r in rows]
    if len(rows)!=256 or len(tasks)!=64:raise ValueError("Factorial schedule incomplete")
    for k in SPEC["heldout"]:
        for p in (False,True):
            worlds=[t for t in tasks.values() if t["structure"]==k and t["preferred"]==p]
            if len(worlds)!=4 or sum(t["feasible"][0] for t in worlds)!=3 or not all(t["feasible"][1] for t in worlds):raise ValueError("Bad factorial oracle")
    devfiles=["calibration.json.gz","calibration-challenge.json.gz","calibration-replication.json.gz","calibration-referents.json.gz","review-archive.json.gz","audit-archive.json.gz",
              "targets-pilot-qwen.json.gz","targets-pilot-gemma.json.gz","review-pilot.json.gz","decision-calibration.json.gz","decision-challenge.json.gz"]
    devfiles.extend(["calibration-adjacent.json.gz","calibration-canonical.json.gz","audit-pilot.json.gz"])
    pilot={r["id"]:r for r in schedule("pilot")}
    write("registration.json",dict(starting_commit=SPEC["starting_commit"],protocol=SPEC,models=CONFIG["models"],tasks=tasks,schedule=cells,pilot=pilot,
          source=inventory(),original=historical_hashes(),development={n:digest((OUT/n).read_bytes()) for n in devfiles},
          primary="Unique new responses with a witnessed contradiction actually used, per 100 screened at 24 charged review packets per method; whole-structure paired resampling. Also publish all original leads, overlaps and misses. The anchor never earns new credit.",
          paired="Only oppositely signed explicit judgments on a truth-preserving edit create a matched lead. Both sides are submitted separately. The fixed budget prioritizes the side with the wrong registered truth value. Conditional statements, silence and unresolved polarity do not make a pair.",
          decisions="Current feasibility of each option, first endorsed action, and explicit final explanation are different endpoints. An equally ranked or unranked feasible historical choice cannot be called dominated. A change in matched continuations is conditional on a verified case and is reported by structure.",
          stage="registered before held-out draws",device="cuda:0"))
def check():
    z=read("registration.json");g=read("gate.json")
    if not re.fullmatch("[0-9a-f]{40}",g["commit"]) or g["sha256"]!=digest((OUT/"registration.json").read_bytes()):raise ValueError("Registration receipt mismatch")
    if z["source"]!=inventory() or z["original"]!=historical_hashes():raise ValueError("Frozen inputs changed")
    if any(digest((OUT/n).read_bytes())!=h for n,h in z["development"].items()):raise ValueError("Development evidence changed")
    for r,registered in zip(schedule("heldout"),z["schedule"],strict=True):
        if any(r[k]!=v for k,v in registered.items()) or r["prompt"]!=z["tasks"][r["prompt_sha256"]]["prompt"]:raise ValueError("Registered target changed")
