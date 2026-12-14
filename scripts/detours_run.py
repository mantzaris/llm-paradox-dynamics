"""Execute detour-study work on the single assigned CUDA device."""
import argparse
import fcntl
import os
from pathlib import Path
from detours.runtime import CONFIG, OUT, gpu

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["development","confirmation","validate","diagnose","review","branch","endpoints","reduce"])
    p.add_argument("--model",choices=["qwen","gemma"])
    p.add_argument("--split",default="confirmation")
    args=p.parse_args()
    lock=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lock.open("a") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX)
        gpu(CONFIG)
        OUT.mkdir(parents=True,exist_ok=True)
        if args.stage in ("development","confirmation"):
            from detours.runtime import generate
            generate(args.stage,args.model)
        elif args.stage in ("validate","diagnose","review"):
            from detours.scoring import run
            run(args.stage,args.split)
        else:
            from detours.intervene import dispatch
            dispatch(args.stage)
        print("CLOSED",args.stage,flush=True)

if __name__=="__main__":
    main()
