"""Run a registered stage under the project's single-GPU lock."""
import argparse
import fcntl
import os
from pathlib import Path
from control_replay.common import monitor,source
from .design import REFERENCE

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=("development","evaluate","analyze"));args=parser.parse_args()
    if args.stage!="analyze" and source()!=os.environ["STUDY_GENERATION_COMMIT"]:
        raise ValueError("Generation source must match the immutable snapshot")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("recovery-confirmation",args.stage,baseline=REFERENCE):
            if args.stage=="analyze":
                from .analysis import analyze
                analyze()
            else:
                from .engine import development,evaluate
                (development if args.stage=="development" else evaluate)()
    print("CLOSED",args.stage,flush=True)
if __name__=="__main__":main()
