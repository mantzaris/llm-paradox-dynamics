"""Run one registered stage of the ordinary control audit on the authorized device."""
import argparse
import fcntl
import os
from pathlib import Path
from control_replay.common import monitor

def main():
    p=argparse.ArgumentParser()
    p.add_argument("profile",choices=["quick","full"])
    p.add_argument("stage",choices=["recurrence","priority","score","review-qwen","review-gemma","reduce"])
    a=p.parse_args()
    if a.profile=="quick" and a.stage not in ("recurrence","score"):
        p.error("The quick profile only checks ordinary generation and detection")
    path=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with path.open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor(a.profile,a.stage):
            if a.stage=="recurrence":
                from control_replay.generate import recurrence
                recurrence(a.profile)
            elif a.stage=="priority":
                from control_replay.generate import priority
                priority()
            elif a.stage=="score":
                from control_replay.audit import score
                score(a.profile)
            elif a.stage.startswith("review-"):
                from control_replay.audit import review
                review(a.stage.split("-")[1])
            else:
                from control_replay.analysis import reduce
                reduce()
    print("CLOSED",a.profile,a.stage,flush=True)
if __name__=="__main__":
    main()
