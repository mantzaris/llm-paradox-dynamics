"""Fit the soft vectors by teacher forcing. Gradients reach the vectors only; the model is frozen."""
import json
import os
import random
import time
import torch
import torch.nn.functional as F
from safetensors.torch import load_file, save_file
from .runtime import assemble, device, embed


def stop_ids(engine, cfg):
    """Tokens that end the turn or, with thinking on, the reasoning channel."""
    ids = set(engine.eos)
    if cfg["thinking"]:
        close = engine.tok.convert_tokens_to_ids("</think>")
        if isinstance(close, int) and close >= 0 and close != engine.tok.unk_token_id:
            ids.add(close)
    return sorted(ids)


def initial_vectors(engine, cfg):
    """Start from real token embeddings, which trains far more reliably than random vectors."""
    ids = engine.tok.encode(cfg["init_text"], add_special_tokens=False)
    if not ids:
        raise ValueError("init_text produced no tokens")
    ids = (ids * (cfg["virtual_tokens"] // len(ids) + 1))[:cfg["virtual_tokens"]]
    return embed(engine, ids)[0].detach().float().clone()


def scale(engine, cfg):
    """Typical coordinate size and a norm ceiling, both read off the model's own embedding table."""
    weight = engine.model.get_input_embeddings().weight.detach()
    rows = torch.linspace(0, weight.shape[0] - 1, min(weight.shape[0], 20_000), device=weight.device).long()
    table = weight[rows].float()
    return float(table.std()), float(torch.quantile(table.norm(dim=-1), cfg["max_norm_quantile"]))


def losses(engine, cfg, vectors, ex, stops):
    """Repetition, anti-termination and (prefix placement only) no-drift terms for one example."""
    target = ex["target"]
    embeds, offset = assemble(engine, cfg, ex["prompt_ids"], ex["pre"], vectors, target[:-1])
    mask = torch.ones(embeds.shape[:2], dtype=torch.long, device=embeds.device)
    logits = engine.model(inputs_embeds=embeds, attention_mask=mask, use_cache=False).logits[0]
    predicted = logits[offset - 1:offset - 1 + len(target)].float()
    gold = torch.tensor(target, dtype=torch.long, device=predicted.device)
    repeat = F.cross_entropy(predicted, gold)
    p_stop = predicted.softmax(-1)[:, stops].sum(-1).clamp(max=1 - 1e-6)
    halt = -torch.log1p(-p_stop).mean()
    drift = predicted.new_zeros(())
    if vectors is not None and cfg["placement"] == "prefix" and cfg["drift_weight"] > 0 and len(ex["pre"]) > 1:
        # Compare next-token distributions over the model's own pre-loop work, with and without the vectors.
        count = min(cfg["drift_positions"], len(ex["pre"]))
        steps = torch.linspace(0, len(ex["pre"]) - 1, count, device=predicted.device).round().long()
        plain_at = len(ex["prompt_ids"]) - 1 + steps
        with torch.no_grad():
            plain, _ = assemble(engine, cfg, ex["prompt_ids"], ex["pre"], None, [])
            base = engine.model(inputs_embeds=plain, attention_mask=mask[:, :plain.shape[1]],
                                use_cache=False).logits[0, plain_at].float().log_softmax(-1)
        ours = logits[plain_at + vectors.shape[0]].float().log_softmax(-1)
        drift = F.kl_div(ours, base, log_target=True, reduction="batchmean")
    accuracy = float((predicted.argmax(-1) == gold).float().mean())
    return repeat, halt, drift, accuracy


@torch.no_grad()
def probe(engine, cfg, vectors, examples, stops, limit=16):
    """Teacher-forced fit on a fixed handful of examples: did training move the model at all?"""
    rows = [losses(engine, cfg, vectors, ex, stops) for ex in examples[:limit]]
    n = max(1, len(rows))
    return dict(examples=len(rows), repeat_loss=sum(float(r[0]) for r in rows) / n,
                stop_loss=sum(float(r[1]) for r in rows) / n, token_accuracy=sum(r[3] for r in rows) / n)


def fit(engine, cfg, examples, start=None, guard=None, log=print):
    """Train the vectors and return them on CPU with a compact training record."""
    if not examples:
        raise ValueError("No training examples: no seed response offered an eligible cut")
    for p in engine.model.parameters():
        p.requires_grad_(False)
    engine.model.eval()
    stops = stop_ids(engine, cfg)
    std, ceiling = scale(engine, cfg)
    first = initial_vectors(engine, cfg) if start is None else start.to(device(engine)).float().clone()
    vectors = torch.nn.Parameter(first)
    optimizer = torch.optim.AdamW([vectors], lr=cfg["lr_relative"] * std, weight_decay=0.0)
    before = probe(engine, cfg, vectors.detach(), examples, stops)
    order, cursor, history = list(range(len(examples))), 0, []
    shuffler = random.Random(cfg["seed"])
    shuffler.shuffle(order)
    began = time.monotonic()
    for step in range(cfg["steps"]):
        optimizer.zero_grad(set_to_none=True)
        totals = [0.0, 0.0, 0.0, 0.0]
        for _ in range(cfg["accumulate"]):
            if cursor == len(order):
                shuffler.shuffle(order)
                cursor = 0
            ex = examples[order[cursor]]
            cursor += 1
            repeat, halt, drift, accuracy = losses(engine, cfg, vectors, ex, stops)
            loss = (repeat + cfg["stop_weight"] * halt + cfg["drift_weight"] * drift) / cfg["accumulate"]
            if not bool(torch.isfinite(loss)):
                raise ValueError("Nonfinite soft-prompt loss")
            loss.backward()
            for i, value in enumerate((repeat, halt, drift, accuracy)):
                totals[i] += float(value.detach() if torch.is_tensor(value) else value) / cfg["accumulate"]
        torch.nn.utils.clip_grad_norm_([vectors], 1.0, error_if_nonfinite=True)
        optimizer.step()
        with torch.no_grad():
            # Keep every vector inside the range of norms that real tokens have.
            norms = vectors.norm(dim=-1, keepdim=True).clamp_min(1e-8)
            vectors.mul_((ceiling / norms).clamp(max=1.0))
        if guard is not None:
            guard()
        history.append([round(v, 5) for v in totals])
        if step % 20 == 0 or step == cfg["steps"] - 1:
            log("train", step, "repeat %.4f stop %.4f drift %.4f acc %.3f" % tuple(totals))
    final = vectors.detach()
    after = probe(engine, cfg, final, examples, stops)
    record = dict(steps=cfg["steps"], accumulate=cfg["accumulate"], examples=len(examples),
                  harvested=sum(ex["source"] == "harvested" for ex in examples), learning_rate=cfg["lr_relative"] * std,
                  embedding_std=std, norm_ceiling=ceiling, stop_ids=stops, seconds=time.monotonic() - began,
                  before=before, after=after, mean_vector_norm=float(final.norm(dim=-1).mean()),
                  history=history, columns=["repeat", "stop", "drift", "token_accuracy"])
    return final.cpu(), record


def save(path, vectors, record):
    """Write the vectors and their record atomically, vectors first."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + f".{os.getpid()}.partial")
    save_file({"vectors": vectors.contiguous()}, str(partial))
    os.replace(partial, path)
    meta = path.with_suffix(".json")
    partial = meta.with_name(meta.name + f".{os.getpid()}.partial")
    partial.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    os.replace(partial, meta)


def load(path):
    """Return (vectors, record) if a finished fit exists at `path`, else None."""
    meta = path.with_suffix(".json")
    if not (path.is_file() and meta.is_file()):
        return None
    return load_file(str(path))["vectors"], json.loads(meta.read_text())
