"""Run one resumable phase of the registered prerequisite study on the assigned card."""
import argparse
import fcntl
import os
from pathlib import Path
from prerequisites.common import generate, watch

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["generate","baseline","extract","pairs","trace","verify","audit","calibrate","freeze","outcomes","fork","reduce"])
    p.add_argument("split",choices=["archive","pilot","heldout","fixtures","all"])
    p.add_argument("--model",choices=["qwen","gemma"])
    a=p.parse_args()
    lock=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lock.open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        with watch("-".join([a.stage,a.split,a.model or "both"])):
            if a.split=="heldout":
                from prerequisites.freeze import check
                check()
            if a.stage=="generate":generate(a.split,a.model)
            elif a.stage in ("baseline","extract","pairs","trace"):
                from prerequisites.detect import detect
                detect(a.stage,a.split)
            elif a.stage in ("verify","audit","calibrate"):
                from prerequisites.verify import execute
                execute(a.stage,a.split)
            elif a.stage=="freeze":
                from prerequisites.freeze import register
                register()
            elif a.stage in ("outcomes","fork"):
                from prerequisites.follow import follow
                follow(a.stage,a.split)
            else:
                from prerequisites.analysis import reduce
                reduce()
    print("CLOSED",a.stage,a.split,a.model,flush=True)
if __name__=="__main__":main()
