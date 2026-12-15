"""Train and test a loop-inducing soft prompt on the single assigned GPU. Exploratory and unregistered."""
import argparse
import fcntl
import gc
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--quick", action="store_true", help="small sanity pass: 12 training and 8 held-out prompts")
    p.add_argument("--placement", choices=("onset", "prefix"), help="where the vectors sit (default: onset)")
    p.add_argument("--rounds", type=int, help="fit rounds; rounds after the first train on harvested loops")
    p.add_argument("--virtual-tokens", type=int, dest="virtual_tokens", help="number of trained vectors")
    a = p.parse_args()

    for name in ("STUDY_DATA_ROOT", "STUDY_SCRATCH_ROOT"):
        if name not in os.environ:
            raise SystemExit(f"Set {name} to a directory outside the checkout")
        folder = Path(os.environ[name]).resolve()
        if folder == ROOT or ROOT in folder.parents:
            raise SystemExit(f"{name} belongs outside the checkout")
        folder.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

    import torch
    from paradox_study.core import Engine, as_json, device_used
    from paradox_study.detect import Encoder
    from loop_prompt.design import config
    from loop_prompt.pipeline import run

    cfg = config(a.quick, placement=a.placement, rounds=a.rounds, virtual_tokens=a.virtual_tokens)
    study = as_json(ROOT / "configs/study.json")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"]) / "research-gpu.lock").open("a") as lock:
        # The study's other runners take the same lock, so this waits for a running stage to finish.
        fcntl.flock(lock, fcntl.LOCK_EX)
        engine = Engine(study, cfg["model"])
        run(engine, cfg, Encoder, guard=lambda: device_used(study), log=lambda *x: print(*x, flush=True))
        del engine
        gc.collect()
        torch.cuda.empty_cache()
    print("CLOSED loop-prompt", "quick" if a.quick else "full", flush=True)


if __name__ == "__main__":
    main()
