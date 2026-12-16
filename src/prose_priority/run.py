"""Run the registered model and analysis stages on the authorized CUDA device."""
import argparse
import fcntl
import os
from pathlib import Path
from control_replay.common import monitor,source
from .design import REFERENCE

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=("development","evaluate","analyze"))
    stage=parser.parse_args().stage
    if stage!="analyze" and source()!=os.environ["STUDY_GENERATION_COMMIT"]:
        raise ValueError("Generation needs its immutable commit")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("prose-priority",stage,baseline=REFERENCE):
            if stage=="analyze":
                from .analysis import analyze
                analyze()
            else:
                from .gpu import development,evaluate
                (development if stage=="development" else evaluate)()
    print("CLOSED",stage,flush=True)
if __name__=="__main__":main()
