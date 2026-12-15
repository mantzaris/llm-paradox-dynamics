"""Collect phase provenance for the manuscript without recomputing the GPU estimates."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/"results/first_decision"
def main():
    records=[json.loads(p.read_bytes()) for p in sorted((OUT/"telemetry").glob("*.json"))]
    held={r["stage"] for r in records if r["status"]=="complete"}
    wanted={"generate-heldout-"+m for m in ("qwen","gemma")}|{"self-heldout-"+m for m in ("qwen","gemma")}|{s+"-heldout-panel" for s in ("qualify","score","analyze")}
    if not wanted<=held or any(r["device"]!="cuda:0" or r["peak_device_bytes"]>32_000_000_000 for r in records):raise ValueError("Missing phase or unexpected allocation")
    summary=dict(phases=len(records),samples=sum(r["samples"] for r in records),peak_bytes=max(r["peak_device_bytes"] for r in records),first=min(r["start"] for r in records),last=max(r["end"] for r in records))
    (OUT/"phase-summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":main()
