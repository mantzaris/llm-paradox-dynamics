"""Run the fixed priority clause experiment under the project's exclusive CUDA lock."""
import argparse
import fcntl
import os
from pathlib import Path
from control_replay.common import monitor,source
from priority_clause.design import BASE

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["parity","generate","analyze","reading"]);a=p.parse_args()
    if a.stage in ("parity","generate") and source()!=os.environ["STUDY_GENERATION_COMMIT"]:raise ValueError("Generation commit")
    profile="priority-clause-"+("parity" if a.stage=="parity" else "full")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor(profile,a.stage,baseline=BASE):
            if a.stage=="reading":
                from priority_clause.reading import run
                run()
            elif a.stage=="analyze":
                from priority_clause.analysis import run
                run()
            else:
                from priority_clause.acquire import collect,parity
                (parity if a.stage=="parity" else collect)()
    print("CLOSED",a.stage,flush=True)
if __name__=="__main__":main()
