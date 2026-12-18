"""Run one registered stage, exclusively on the supplied CUDA device."""
import argparse
import fcntl
import os
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"src"))
from control_replay.common import monitor,source
from design import BASE

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("fit","evaluate","analyze"))
    stage=p.parse_args().stage
    if source()!=os.environ["STUDY_GENERATION_COMMIT"]:raise ValueError("Immutable project revision required")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("recovery-pilot",stage,baseline=BASE):
            if stage=="analyze":
                from analysis import run
                run()
            else:
                from engine import fit,evaluate
                (fit if stage=="fit" else evaluate)()
    print("CLOSED",stage,flush=True)

if __name__=="__main__":main()
