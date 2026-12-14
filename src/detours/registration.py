"""Bind the exact prompts, scoring sources, counterfactuals and decoding to a published registration."""
import gzip
import json
import re
from pathlib import Path
from .design import OUT, ROOT, SPEC, schedule
from .runtime import CONFIG, as_json, canonical, digest, write

def inventory():
    paths=[p for d in ("src/detours","configs/detours","prompts/detours") for p in (ROOT/d).glob("*") if p.is_file()]
    paths+=[ROOT/p for p in ("scripts/detours_run.py","src/paradox_study/core.py","src/paradox_study/fork.py",
            "src/paradox_study/scenarios.py","src/revisit/readers.py","src/revisit/stance.py","configs/study.json")]
    return {str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in sorted(paths)}

def make():
    from .scoring import VERSION
    evidence="validation-replication-"+VERSION+".json.gz"
    validation=json.loads(gzip.decompress((OUT/evidence).read_bytes()))
    scope_file="validation-notices-"+VERSION+".json.gz"
    scoped=json.loads(gzip.decompress((OUT/scope_file).read_bytes()))
    outcome=as_json(OUT/"outcome-challenge-v2.json")
    pilot=json.loads(gzip.decompress((OUT/"branch-pilot.json.gz").read_bytes()))
    if not scoped["passed"] or outcome["false_valid"] or outcome["correct"]<.70*outcome["n"]:
        raise ValueError("Scope or final-answer calibration failed")
    if len(pilot["cuts"])!=2 or len(pilot["answers"])!=6:raise ValueError("Missing real native-prefix pilot")
    schedule_rows=schedule("confirmation")
    if not validation["passed"]:raise ValueError("Untouched scorer challenge must pass; retain unsuccessful versions")
    rows=[dict(id=r["id"],prompt_sha256=r["prompt_sha256"],seed=r["seed"],model=r["model"]) for r in schedule_rows]
    table={r["prompt_sha256"]:{k:v for k,v in r.items() if k not in ("seed","id","model","rep")} for r in schedule_rows}
    if len(rows)!=288 or len(table)!=72:raise ValueError("Held-out factorial schedule mismatch")
    write("registration.json",dict(start=SPEC["starting_commit"],models=CONFIG["models"],rubric=VERSION,source=inventory(),
         validation_file=evidence,validation_sha256=digest((OUT/evidence).read_bytes()),
         gate_evidence={f:digest((OUT/f).read_bytes()) for f in (scope_file,"outcome-challenge-v2.json","branch-pilot.json.gz")},protocol=SPEC,
         schedule=rows,tasks=table,device="cuda:0",role_orders=["forward","reverse"],stage="before held-out generation"))

def check_gate():
    m=as_json(OUT/"registration.json");receipt=as_json(OUT/"gate.json")
    if not re.fullmatch("[0-9a-f]{40}",receipt["registration_commit"]):raise ValueError("Missing published registration")
    if digest((OUT/"registration.json").read_bytes())!=receipt["registration_sha256"] or inventory()!=m["source"]:
        raise ValueError("Frozen source or registration changed")
    if digest((OUT/m["validation_file"]).read_bytes())!=m["validation_sha256"]:raise ValueError("Validation changed")
    if any(digest((OUT/f).read_bytes())!=h for f,h in m["gate_evidence"].items()):raise ValueError("Gate evidence changed")
    now=schedule("confirmation")
    for row,old in zip(now,m["schedule"],strict=True):
        if any(row[k]!=v for k,v in old.items()) or m["tasks"][row["prompt_sha256"]]["prompt"]!=row["prompt"]:
            raise ValueError("Frozen task or seed mismatch")
