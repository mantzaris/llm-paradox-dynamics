"""Execute one follow-up milestone inside the isolated single-GPU environment."""
import argparse
import fcntl
import importlib
import os
from pathlib import Path
from revisit.common import CONFIG, DIR, gpu, data_root

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage", choices=("legacy","audit","round1","round2","freeze","confirm","dialogue","dialogue-receipt","reduce","fork"))
    args=parser.parse_args()
    DIR.mkdir(exist_ok=True,parents=True)
    data_root().mkdir(exist_ok=True,parents=True)
    lock=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lock.open("a") as stream:
        fcntl.flock(stream,fcntl.LOCK_EX)
        gpu(CONFIG)
        module={"legacy":"legacy","audit":"score","round1":"design","round2":"design","freeze":"design","confirm":"design","dialogue":"design","dialogue-receipt":"dialogue_receipt","reduce":"analysis","fork":"analysis"}[args.stage]
        run=importlib.import_module("revisit."+module).run
        run() if args.stage in ("legacy","audit","dialogue-receipt") else run(args.stage)
        print("CLOSED",args.stage,flush=True)
