"""Run a single registered priority-study stage with exclusive GPU ownership."""
import argparse
import fcntl
import os
from pathlib import Path
from priority_study.design import CFG,check_registration
from priority_study.runtime import collect,monitor

def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("notes","screen","replay","analyze"));p.add_argument("split",choices=("pilot","heldout"));p.add_argument("--model",choices=CFG["models"]);a=p.parse_args()
    if a.split=="heldout":check_registration()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("-".join((a.stage,a.split,a.model or "panel"))):
            if a.stage=="notes":collect(a.split,a.model)
            elif a.stage=="screen":
                from priority_study.screen import screen
                screen(a.split)
            elif a.stage=="replay":
                from priority_study.replay import run
                run(a.split,a.model)
            else:
                from priority_study.analysis import analyze
                analyze(a.split)
    print("CLOSED",a.stage,a.split,a.model,flush=True)
if __name__=="__main__":main()
