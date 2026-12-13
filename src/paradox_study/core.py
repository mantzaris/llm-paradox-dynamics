"""Portable configuration, atomic shards and strict single-device execution."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import io
import tarfile
from functools import lru_cache
import torch
from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer

ROOT = Path(__file__).resolve().parents[2]
DEVICE = torch.device("cuda:0")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def as_json(path):
    return json.loads(Path(path).read_bytes())


def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + f".{os.getpid()}.partial")
    temp.write_bytes(data)
    os.replace(temp, path)


def save_json(path, value):
    atomic(path, json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode() + b"\n")


def data_root():
    p = Path(os.environ["STUDY_DATA_ROOT"]).resolve()
    if p == ROOT or ROOT in p.parents:
        raise ValueError("Archive root must be outside checkout")
    return p


@lru_cache(maxsize=1)
def source_id():
    files = sorted(p for folder in ("src", "configs", "prompts") for p in (ROOT / folder).rglob("*")
                   if p.is_file() and "__pycache__" not in p.parts)
    content = {str(p.relative_to(ROOT)): p.read_bytes() for p in files}
    key = digest(canonical({p:digest(b) for p,b in content.items()}))
    dest = data_root() / "sources" / (key + ".tar.gz")
    if not dest.is_file():
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            for p,b in content.items():
                info = tarfile.TarInfo(p)
                info.size = len(b)
                tar.addfile(info,io.BytesIO(b))
        atomic(dest,gzip.compress(buf.getvalue(),mtime=0))
    return key


def record_path(group, uid):
    if any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_." for c in group + uid):
        raise ValueError("Unsafe record ID")
    return data_root() / group / (uid + ".json.gz")


def restore(group, uid):
    p = record_path(group, uid)
    marker = p.with_suffix(".sha256")
    if not marker.exists():
        return None
    raw = p.read_bytes()
    if digest(raw) != marker.read_text().strip():
        raise ValueError(f"Damaged shard {group}/{uid}")
    row = json.loads(gzip.decompress(raw))
    if row["id"] != uid or row["group"] != group:
        raise ValueError(f"Misidentified record {uid}")
    return row


def rows(group):
    return [restore(group, p.name[:-12]) for p in sorted((data_root() / group).glob("*.json.sha256"))]


def emit(group, uid, fields):
    old = restore(group, uid)
    if old is not None:
        return old
    row = dict(fields, id=uid, group=group, source_hash=source_id(), schema=1,
               parent_source_commit=os.environ.get("STUDY_SOURCE_COMMIT", "unrecorded"))
    b = gzip.compress(canonical(row), compresslevel=6, mtime=0)
    p = record_path(group, uid)
    atomic(p, b)
    atomic(p.with_suffix(".sha256"), (digest(b) + "\n").encode())
    return restore(group, uid)


def gpu(config):
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "0" or torch.cuda.device_count() != 1:
        raise RuntimeError("Expected one visible CUDA device at index 0")
    torch.cuda.set_device(DEVICE)
    mem = torch.cuda.get_device_properties(DEVICE).total_memory
    torch.cuda.set_per_process_memory_fraction(min(config["allocation_bytes"] / mem, 1.0), 0)
    if (torch.arange(8, device=DEVICE).square().sum()).item() != 140:
        raise RuntimeError("CUDA arithmetic check failed")
    used = int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"]).decode().strip()) * 2**20
    if used > config["ceiling_bytes"]:
        raise RuntimeError("Device exceeds the VRAM ceiling")
    return torch.cuda.get_device_name(0)


def checked(t):
    if t.device != DEVICE:
        raise RuntimeError(f"Unexpected tensor placement {t.device}")
    return t


def device_used(config):
    free,total=torch.cuda.mem_get_info(DEVICE)
    used=total-free
    if used>config["ceiling_bytes"]:
        raise RuntimeError("Device-wide usage exceeds the frozen VRAM ceiling")
    return used


def audit_model(model):
    for param in model.parameters():
        checked(param)
    for buffer in model.buffers():
        checked(buffer)
    if any(str(v) not in ("0", "cuda", "cuda:0") for v in getattr(model, "hf_device_map", {}).values()):
        raise RuntimeError("Device map contains offload")


def audit_cache(cache):
    count = 0
    for layer in getattr(cache, "layers", ()):
        for name in ("keys", "values"):
            x = getattr(layer, name, None)
            if isinstance(x, torch.Tensor):
                checked(x)
                count += x.numel() > 0
    if not count:
        raise RuntimeError("Expected an inspectable nonempty on-device KV cache")
    return count


class Engine:
    def __init__(self, config, name):
        self.config, self.name = config, name
        self.gpu_name = gpu(config)
        spec = config["models"][name]
        self.revision = spec["revision"]
        kwargs = dict(revision=self.revision, local_files_only=True)
        self.tok = AutoTokenizer.from_pretrained(spec["repo"], **kwargs)
        cls = AutoModelForCausalLM if name == "qwen" else AutoModelForImageTextToText
        # The multimodal checkpoint includes an idle audio tower which requires eager attention.
        backend = "sdpa" if name == "qwen" else {"text_config":"sdpa","audio_config":"eager","vision_config":"eager"}
        self.model = cls.from_pretrained(spec["repo"], **kwargs, dtype=torch.bfloat16,
                                         device_map={"": "cuda:0"}, attn_implementation=backend)
        self.model.eval()
        audit_model(self.model)
        device_used(config)
        self.template = digest(str(self.tok.chat_template).encode())
        self.eos = self.model.generation_config.eos_token_id
        self.eos = {self.eos} if isinstance(self.eos, int) else set(self.eos or [self.tok.eos_token_id])
        self.cache_tensors = 0
        self.model.register_forward_hook(self._forward_guard)
        self.tokens_per_s = None

    def _forward_guard(self, module, args, output):
        if hasattr(output, "logits"):
            checked(output.logits)
        cache = getattr(output, "past_key_values", None)
        if cache is not None and not self.cache_tensors:
            self.cache_tensors = audit_cache(cache)

    def chat(self, messages, thinking=False):
        text = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                            enable_thinking=thinking)
        return self.tok.encode(text, add_special_tokens=False)

    def decode(self, ids):
        return self.tok.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

    def tensor(self, ids):
        return torch.tensor([ids], dtype=torch.long, device=DEVICE)

    def meta(self):
        return {"model": self.name, "model_revision": self.revision, "template_sha256": self.template,
                "device": str(DEVICE), "dtype": "bfloat16", "gpu": self.gpu_name,
                "cache_tensors_checked": self.cache_tensors,
                "device_used_bytes":device_used(self.config),
                "peak_alloc_bytes": torch.cuda.max_memory_allocated(),
                "peak_reserved_bytes": torch.cuda.max_memory_reserved()}

    @torch.inference_mode()
    def generate(self, prefix, budget, seed, sampler="ordinary", thinking=False):
        if len(prefix) + budget > self.config["context"] or not prefix:
            raise ValueError("Invalid context length")
        torch.cuda.reset_peak_memory_stats()
        torch.manual_seed(seed)
        ids = self.tensor(prefix)
        kw = {"do_sample": sampler != "greedy"}
        if kw["do_sample"]:
            temp = (0.6 if thinking else 0.7) if self.name == "qwen" else 1.0
            p = (0.95 if thinking else 0.8) if self.name == "qwen" else 0.95
            kw.update(temperature=0.7 if sampler == "shared" else temp,
                      top_p=0.95 if sampler == "shared" else p, top_k=20 if sampler == "shared" or self.name == "qwen" else 64)
        torch.cuda.synchronize()
        start = time.monotonic()
        out = self.model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=budget,
                                  use_cache=True, pad_token_id=self.tok.pad_token_id or self.tok.eos_token_id,
                                  **kw)
        generated = checked(out)[0, len(prefix):].tolist()
        torch.cuda.synchronize()
        elapsed = time.monotonic() - start
        if not self.cache_tensors or torch.cuda.max_memory_reserved() > self.config["allocation_bytes"]:
            raise RuntimeError("Failed residency or memory check")
        raw = self.decode(generated)
        visible = self.decode(generated[:-1] if generated[-1] in self.eos else generated)
        thought, final = "", visible
        if self.name == "qwen" and thinking:
            thought, sep, final = visible.partition("</think>")
            if not sep:
                final = ""
        if self.name == "gemma" and "<|channel>thought" in visible:
            thought, sep, final = visible.partition("<channel|>")
            if not sep:
                final = ""
        return dict(self.meta(), prefix=prefix, tokens=generated, raw=raw, raw_sha256=digest(raw.encode()),
                    thinking_text=thought, final=final, sampler=sampler, thinking=thinking, seed=seed,
                    cap=budget, sampling=kw, stop="eos" if generated[-1] in self.eos else "cap",
                    n_input=len(prefix), n_output=len(generated), seconds=elapsed)
