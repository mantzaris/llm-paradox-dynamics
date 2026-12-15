"""Sequential CUDA stages, fixed registration gate and immutable native answer records."""
import argparse
import fcntl
import os
from pathlib import Path
from first_decision.design import OUT
from first_decision.runtime import generate, monitor, replay_self
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["generate","qualify","self","score","calibrate","analyze"])
    p.add_argument("split",choices=["pilot","heldout"]);p.add_argument("--model",choices=["qwen","gemma"])
    a=p.parse_args()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if a.split=="heldout":
            from first_decision.freeze import require_gate
            require_gate()
        if a.stage in ("generate","self") and a.model is None:raise ValueError("Select one target checkpoint")
        with monitor("-".join([a.stage,a.split,a.model or "panel"])):
            if a.stage=="generate":generate(a.split,a.model)
            elif a.stage=="self":replay_self(a.split,a.model)
            elif a.stage=="analyze":
                from first_decision.analysis import analyze
                analyze(a.split)
            else:
                from first_decision.scoring import run
                run(a.stage,a.split)
    print("CLOSED",a.stage,a.split,a.model,flush=True)
if __name__=="__main__":main()
