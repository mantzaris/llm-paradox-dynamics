"""Recompute registered tables from sealed generation shards at the recorded analysis revision."""
from pathlib import Path
import fcntl
import os
import shutil
from control_replay.common import monitor,source
from paradox_study.core import data_root
from .design import REFERENCE,read
from .analysis import analyze
from .availability import measure
from .token_audit import audit

def close():
    root=data_root();products=root/"products";previous=read(products/"summary.json")
    generation=os.environ["STUDY_GENERATION_COMMIT"]
    if previous["generation_source"]!=generation or read(products/"telemetry/recovery-confirmation-evaluate.json")["status"]!="complete":
        raise ValueError("Sealed confirmation collection is required")
    snapshot=root/"unpublished-analysis"/generation
    if previous["analysis_source"]==generation:
        snapshot.mkdir(parents=True,exist_ok=True)
        for name in ("scores.json.gz","paired-events.json.gz","examples.json.gz","factual.json.gz","contrasts.json.gz",
                     "family-effects.json.gz","summary.json","telemetry/recovery-confirmation-analyze.json"):
            entry=snapshot/name;entry.parent.mkdir(exist_ok=True)
            if not entry.exists():shutil.copyfile(products/name,entry)
    elif previous["analysis_source"]!=source() or not (snapshot/"summary.json").exists():
        raise ValueError("Unexpected release analysis source")
    for stage,action in (("analyze",analyze),("availability",measure),("token-audit",audit)):
        with monitor("recovery-confirmation",stage,baseline=REFERENCE):action()
        print("CLOSED final",stage,flush=True)
if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);close()
