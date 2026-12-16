"""Provenance, memory accounting and immutable raw storage for untreated replays."""
import gzip
import json
import os
import re
import subprocess
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import torch
from paradox_study.core import ROOT, as_json, atomic, canonical, data_root, digest, gpu, restore, save_json

CFG = as_json(ROOT / "configs/study.json")
BASE = "21985784252fa47d7d1754a5a735de1c0e0f5780"

def write(name, value):
    path = data_root() / "products" / name
    if name.endswith(".gz"):
        atomic(path, gzip.compress(canonical(value), compresslevel=8, mtime=0))
    else:
        save_json(path, value)

def read(name):
    path = data_root() / "products" / name
    return json.loads(gzip.decompress(path.read_bytes())) if name.endswith(".gz") else as_json(path)

def verified(group, key):
    row = restore(group, key)
    if row and row["parent_source_commit"] != os.environ["STUDY_GENERATION_COMMIT"]:
        raise ValueError("Mismatched generation commit in this archive")
    return row

def source():
    value = os.environ["STUDY_SOURCE_COMMIT"]
    if not re.fullmatch("[0-9a-f]{40}", value) or ROOT.name != value:
        raise ValueError("Expected an immutable, commit-named source snapshot")
    return value

@contextmanager
def monitor(profile, stage, baseline=BASE):
    commit = source()
    root = data_root()
    generation = os.environ["STUDY_GENERATION_COMMIT"]
    if not re.fullmatch("[0-9a-f]{40}",generation) or root.name != "paradox-control-" + profile + "-" + generation[:12]:
        raise ValueError("Expected a separate archive per source and profile")
    if stage in ("recurrence","priority") and commit!=generation:
        raise ValueError("Native generation must run from the recorded generation commit")
    device = gpu(CFG)
    stop = threading.Event()
    record = dict(source=commit, generation_source=generation, baseline=baseline, profile=profile, stage=stage, gpu=device,
                  device="cuda:0", allocation_bytes=CFG["allocation_bytes"], ceiling_bytes=CFG["ceiling_bytes"],
                  torch=torch.__version__, transformers=__import__("transformers").__version__,
                  start=time.time(), samples=0, peak_device_bytes=0)
    def sample():
        raw = subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],timeout=8)
        used = int(raw.strip()) * 2**20
        record["samples"] += 1
        record["peak_device_bytes"] = max(record["peak_device_bytes"],used)
        if used > CFG["ceiling_bytes"]:
            raise RuntimeError("GPU exceeded 32 billion bytes")
    def watch():
        while not stop.wait(.8):
            try:
                sample()
            except Exception:
                write("telemetry/"+profile+"-"+stage+".json", dict(record,status="aborted"))
                os._exit(71)
    sample()
    thread = threading.Thread(target=watch,daemon=True)
    thread.start()
    ok = False
    try:
        yield
        ok = True
    finally:
        stop.set()
        thread.join()
        sample()
        write("telemetry/"+profile+"-"+stage+".json",dict(record,status="complete" if ok else "failed",end=time.time()))
