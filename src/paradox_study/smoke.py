import importlib.metadata
import re
import subprocess
import torch
from .core import ROOT, DEVICE, Engine, emit, restore, record_path, digest, save_json


def run(config):
    text = (ROOT / "prompts/smoke.txt").read_text().strip()
    rubric = (ROOT / "prompts/smoke_review.txt").read_text().strip()
    engine = Engine(config, "qwen")
    options = torch.arange(2, device=DEVICE)
    witness = ((options == 0) & (options == 0)).nonzero().flatten().tolist()
    assert witness == [0]
    g = restore("smoke", "smoke-generation")
    if g is None:
        msgs = [{"role":"user","content":text}]
        g = emit("smoke","smoke-generation",dict(engine.generate(engine.chat(msgs),80,271,"greedy"),messages=msgs))
    verdict = restore("smoke","smoke-review")
    if verdict is None:
        msgs = [{"role":"user","content":rubric + "\n<response>\n" + g["final"] + "\n</response>"}]
        verdict = emit("smoke","smoke-review",dict(engine.generate(engine.chat(msgs),64,272,"greedy"),
                       messages=msgs, parent=g["id"]))
    keyed = bool(re.search(r"(?im)^\s*VERDICT AMBER[.\s]*$", g["final"]))
    vote = re.search(r"\b(PASS|FAIL)\b", verdict["final"], flags=re.I)
    packages = {n:importlib.metadata.version(n) for n in ("torch","transformers","accelerate","peft","safetensors","huggingface_hub","tokenizers","sentencepiece")}
    result = {"phase":0, "device":engine.gpu_name, "driver":subprocess.check_output(["nvidia-smi","--query-gpu=driver_version","--format=csv,noheader"]).decode().strip(),
              "archive":"smoke", "models":config["models"], "packages":packages, "witness":witness,
              "checked_answer":keyed, "review_vote":vote.group(1).upper() if vote else None,
              "review_matches_witness":bool(vote and (vote.group(1).upper()=="PASS")==keyed),
              "records":[{k:r[k] for k in ("id","raw","n_input","n_output","peak_alloc_bytes","peak_reserved_bytes","cache_tensors_checked","seconds","device","source_hash","parent_source_commit")} | {"archive_sha256":digest(record_path("smoke",r["id"]).read_bytes())} for r in (g,verdict)]}
    save_json(ROOT / "results/manifests/smoke.json",result)
    print("SMOKE COMPLETE",result["review_vote"],keyed,flush=True)
