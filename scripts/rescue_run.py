"""Single-device entry point for the correction study."""
import argparse
import fcntl
import os
from pathlib import Path
from decision_rescue.design import CFG,require_registration
from decision_rescue.acquire import collect,monitor
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["notes","screen","histories","evaluate","analyze"]);p.add_argument("split",choices=["pilot","heldout"]);p.add_argument("--model",choices=CFG["models"]);a=p.parse_args()
    if a.split=="heldout":require_registration()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("-".join((a.stage,a.split,a.model or "panel"))):
            if a.stage=="notes":collect(a.split,a.model)
            elif a.stage=="screen":
                from decision_rescue.screen import screen
                screen(a.split)
            elif a.stage=="histories":
                from decision_rescue.replay import run
                run(a.split,a.model)
            elif a.stage=="evaluate":
                from decision_rescue.evaluate import evaluate
                evaluate(a.split)
            else:
                from decision_rescue.analysis import analyze
                analyze(a.split)
    print("CLOSED",a.stage,a.split,a.model,flush=True)
if __name__=="__main__":main()
