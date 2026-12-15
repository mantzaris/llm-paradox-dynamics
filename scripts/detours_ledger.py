"""Bind the compact scientific evidence to the completed device-monitor receipts."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]/"results/detours"
STAGES={
    "Development and calibration":(None,["acquisition-development.json","historical-development-d3.json.gz",
       "validation-development-d1.json.gz","validation-notices-d2.json.gz","validation-notices-d3.json.gz",
       "validation-challenge-d3.json.gz","validation-replication-d3.json.gz","outcome-validation.json",
       "outcome-validation-v2.json","outcome-challenge-v2.json","branch-pilot.json.gz"]),
    "Published registration":("freeze-both-confirmation",["registration.json","gate.json"]),
    "Qwen acquisition":("confirmation-qwen-confirmation",["acquisition-confirmation-qwen.json"]),
    "Gemma acquisition":("confirmation-gemma-confirmation",["acquisition-confirmation-gemma.json"]),
    "Qwen native effort":("native-effort-qwen",["native-effort-qwen.json"]),
    "Gemma native effort":("native-effort-gemma",["native-effort-gemma.json"]),
    "Entry and permission twins":("review-both-confirmation",["entry-confirmation.json.gz","same-move-twins.json.gz"]+
       ["review-checkpoints/"+p+"-"+m+".json" for p in ("windows","proof") for m in ("qwen","gemma")]),
    "Interim entry reduction":("entry-snapshot",["entry-snapshot.json"]),
    "Prefix interventions":("branch-both-confirmation",["eligibility.json","passages.json.gz","branch-transcripts.json.gz"]),
    "Final decisions and idea traces":("endpoints-both-confirmation",["final-decisions.json.gz","trace-evidence.json.gz","open-idea-matches.json.gz"]),
    "Primary reduction":("reduce-both-confirmation",["attempts.json.gz","transcripts.json.gz","branch-scores.json.gz",
       "matched-outcomes.json.gz","case-index.json","selected-cases.json.gz","summary.json","archive-index.json.gz"]),
    "Secondary prefix audit":("corroboration",["corroboration-plan.json","corroboration.json.gz"]),
    "Screen misses and secondary reduction":("supplement",["screen-miss-branches.json.gz","corroborated-case.json.gz","corroborated-detour-cases.json.gz",
       "supplement-summary.json","supplement-index.json.gz"]),
    "Post hoc text evidence audit":("text-audit",["text-audit-plan.json","text-audit-summary.json","text-audit.json.gz","text-example.json.gz","text-audit-index.json.gz"]),
    "Literal named first actions":("named-actions",["named-action-plan.json","named-action-summary.json","named-action-evidence.json.gz","named-action-index.json.gz"]),
}

def build():
    phases=[];monitors={}
    for file in sorted((OUT/"telemetry").glob("*.json")):
        obj=json.loads(file.read_bytes())
        if obj["status"]!="completed" or obj["max_device_bytes"]>32_000_000_000:
            raise ValueError("Device stage lacks a successful receipt: "+file.name)
        monitors[file.stem]=obj
    for name,(monitor,files) in STAGES.items():
        phase=dict(phase=name,artifacts={f:hashlib.sha256((OUT/f).read_bytes()).hexdigest() for f in files})
        if monitor:
            obs=monitors[monitor]
            phase.update(receipt="telemetry/"+monitor+".json",device=obs["device"],max_device_bytes=obs["max_device_bytes"],
                         start_unix=obs["start_unix"],end_unix=obs["end_unix"],monitor_samples=obs["samples"])
        phases.append(phase)
    gate=json.loads((OUT/"gate.json").read_bytes())
    return dict(registration_commit=gate["registration_commit"],phases=phases,
                acquisition_to_final_seconds=monitors["named-actions"]["end_unix"]-monitors["confirmation-qwen-confirmation"]["start_unix"],
                largest_observed_device_bytes=max(s["max_device_bytes"] for s in monitors.values()),
                additional_monitor_receipts=sorted(set(monitors)-{m for m,_ in STAGES.values()}))
if __name__=="__main__":
    (OUT/"phase-ledger.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n")
