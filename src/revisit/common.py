"""The follow-up has its own immutable archive and uses the verified one-card engine."""
import gc
import hashlib
import json
import os
from pathlib import Path
import torch
from paradox_study.core import ROOT, DEVICE, Engine, as_json, atomic, canonical, data_root, digest, emit, gpu, restore, rows, save_json
from paradox_study.scenarios import stable_seed

DIR = ROOT / "results" / "revisit"
SPEC = as_json(ROOT / "configs/revisit/protocol.json")
CONFIG = {**as_json(ROOT / "configs/study.json"), **{k: SPEC[k] for k in ("context", "allocation_bytes", "ceiling_bytes")}}
LEGACY = Path(os.environ.get("REVISIT_ORIGINAL_DATA", "/workspace/paradox-data"))

def old(group, uid):
    import gzip
    path = LEGACY / group / (uid + ".json.gz")
    if digest(path.read_bytes()) != path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Original archive checksum: " + uid)
    return json.loads(gzip.decompress(path.read_bytes()))

def clear():
    gc.collect()
    torch.cuda.empty_cache()

def generate(engine, uid, group, prompt, seed, **fields):
    previous = restore(group, uid)
    if previous:
        if previous["prompt"] != prompt or previous["seed"] != seed:
            raise ValueError("Reused identifier with changed inputs: " + uid)
        return previous
    thinking = fields.pop("thinking", engine.name == "qwen")
    budget = fields.pop("budget", SPEC["budget"])
    messages = fields.pop("messages", [{"role":"user", "content":prompt}])
    prefix = engine.chat(messages, thinking)
    response = engine.generate(prefix, budget, seed, thinking=thinking)
    return emit(group, uid, dict(response, prompt=prompt, prompt_sha256=digest(prompt.encode()), messages=messages, **fields))

def sum_gpu(values):
    return int(torch.tensor(list(values), dtype=torch.int64, device=DEVICE).sum())

def write(name, obj):
    save_json(DIR / name, obj)
