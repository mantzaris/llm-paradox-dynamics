"""Alternate a loop-inducing soft prompt against a low-rank adapter on the single assigned GPU.

Exploratory and unregistered. The soft prompt trains with the model and adapter frozen; the adapter
trains with the soft prompt frozen. The first experiment (scripts/loop_prompt_run.py) is run or resumed
first, with the same options, because the duel starts from its attacker and compares against its rows.
"""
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
    p.add_argument("--quick", action="store_true", help="small sanity pass of both experiments")
    p.add_argument("--placement", choices=("onset", "prefix"), help="where the vectors sit (default: onset)")
    p.add_argument("--virtual-tokens", type=int, dest="virtual_tokens", help="number of trained vectors")
    p.add_argument("--attacker", choices=("trained", "random"),
                   help="random: the adapter meets untrained vectors of matched norm (noise control)")
    p.add_argument("--rounds", type=int, help="attack and defence rounds")
    p.add_argument("--layers", type=int, dest="layer_count", help="adapt the last N layers; 0 adapts all of them")
    p.add_argument("--rank", type=int, help="adapter rank")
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
    from paradox_study.core import Engine, as_json, audit_model, device_used
    from paradox_study.detect import Encoder
    from loop_prompt.adversarial import run, settings
    from loop_prompt.design import config

    cfg = config(a.quick, placement=a.placement, virtual_tokens=a.virtual_tokens)
    duel = settings(a.quick, attacker=a.attacker, rounds=a.rounds, layer_count=a.layer_count, rank=a.rank)
    study = as_json(ROOT / "configs/study.json")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"]) / "research-gpu.lock").open("a") as lock:
        # The study's other runners take the same lock, so this waits for a running stage to finish.
        fcntl.flock(lock, fcntl.LOCK_EX)
        engine = Engine(study, cfg["model"])
        run(engine, cfg, duel, Encoder, guard=lambda: device_used(study), audit=audit_model,
            log=lambda *x: print(*x, flush=True))
        del engine
        gc.collect()
        torch.cuda.empty_cache()
    print("CLOSED loop-adversarial", "quick" if a.quick else "full", flush=True)


if __name__ == "__main__":
    main()
