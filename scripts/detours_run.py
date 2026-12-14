"""Execute detour-study work on the single assigned CUDA device."""
import argparse
import fcntl
import os
from pathlib import Path
from detours.runtime import CONFIG, OUT, gpu
from detours.watch import watch

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["development","confirmation","validate","validate-final","freeze","diagnose","review","branch","branch-pilot","endpoints","reduce"])
    p.add_argument("--model",choices=["qwen","gemma"])
    p.add_argument("--split",default="confirmation",choices=["confirmation","development","challenge","notices","replication"])
    args=p.parse_args()
    lock=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lock.open("a") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX)
        gpu(CONFIG)
        OUT.mkdir(parents=True,exist_ok=True)
        with watch("-".join([args.stage,args.model or "both",args.split])):
            execute(args)
        print("CLOSED",args.stage,flush=True)

def execute(args):
    if args.stage in ("development","confirmation"):
        from detours.runtime import generate
        generate(args.stage,args.model)
    elif args.stage=="freeze":
        from detours.registration import make
        make()
    elif args.stage=="validate-final":
        from detours.endpoints import validate_final
        validate_final()
    elif args.stage in ("validate","diagnose","review"):
        from detours.scoring import run
        run(args.stage,args.split)
    else:
        from detours.intervene import dispatch
        dispatch(args.stage)

if __name__=="__main__":
    main()
