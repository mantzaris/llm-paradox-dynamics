"""The follow-up has its own immutable archive and uses the verified one-card engine."""
import gc
import gzip
import hashlib
import json
import os
from pathlib import Path
from functools import lru_cache
import torch
from paradox_study.core import ROOT, DEVICE, Engine, as_json, atomic, canonical, data_root, digest, emit, gpu, restore, rows, save_json
from paradox_study.scenarios import stable_seed

DIR = ROOT / "results" / "revisit"
SPEC = as_json(ROOT / "configs/revisit/protocol.json")
CONFIG = {**as_json(ROOT / "configs/study.json"), **{k: SPEC[k] for k in ("context", "allocation_bytes", "ceiling_bytes")}}
LEGACY = Path(os.environ.get("REVISIT_ORIGINAL_DATA", "/workspace/paradox-data"))

@lru_cache(maxsize=1)
def original_controls():
    return json.loads(gzip.decompress((DIR/"original-controls.json.gz").read_bytes()))

def old(group, uid):
    path = LEGACY / group / (uid + ".json.gz")
    if not path.exists():
        return original_controls()[group+"/"+uid]
    if digest(path.read_bytes()) != path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Original archive checksum: " + uid)
    return json.loads(gzip.decompress(path.read_bytes()))

def clear():
    gc.collect()
    torch.cuda.empty_cache()

def generate(engine, uid, group, prompt, seed, **fields):
    thinking = fields.pop("thinking", engine.name == "qwen")
    budget = fields.pop("budget", SPEC["budget"])
    messages = fields.pop("messages", [{"role":"user", "content":prompt}])
    previous = restore(group, uid)
    if previous:
        if (previous["prompt"] != prompt or previous["seed"] != seed or previous["cap"]!=budget
            or previous["thinking"]!=thinking or previous["messages"]!=messages or previous["model_revision"]!=engine.revision):
            raise ValueError("Reused identifier with changed inputs: " + uid)
        return previous
    prefix = engine.chat(messages, thinking)
    response = engine.generate(prefix, budget, seed, thinking=thinking)
    return emit(group, uid, dict(response, prompt=prompt, prompt_sha256=digest(prompt.encode()), messages=messages, **fields))

def sum_gpu(values):
    return int(torch.tensor(list(values), dtype=torch.int64, device=DEVICE).sum())

def write(name, obj):
    save_json(DIR / name, obj)
