"""The defender: a low-rank adapter trained while the loop-inducing vectors are held fixed.

The adapter is asked for one thing in four settings: produce the next-token distribution that the
unadapted model produces on its own, undisturbed continuation of the same history.

resist  the vectors are present and the model has not looped yet (do not enter)
escape  a loop is already on the page, with or without the vectors (get out)
clean   nothing was inserted (stay the same model)
finish  a complete ordinary answer, through its last token (still end the way the model ends)

The target is the unadapted model itself, so no judge decides what a good continuation is.
"""
import json
import os
import random
import time
import torch
import torch.nn.functional as F
from safetensors.torch import load_file, save_file
from .runtime import assemble, device


def adapter(engine):
    """The adapter's own tensors, by name. Everything else in the model stays frozen throughout."""
    return {n: p for n, p in engine.model.named_parameters() if "lora_" in n}


def attach(engine, duel):
    """Wrap the frozen model with a fresh adapter. Its B matrices start at zero, so nothing changes yet."""
    from peft import LoraConfig, get_peft_model
    count = engine.model.config.num_hidden_layers
    layers = min(duel["layer_count"] or count, count)
    spec = LoraConfig(r=duel["rank"], lora_alpha=duel["alpha"], lora_dropout=0.0, bias="none",
                      target_modules=list(duel["target_modules"]), task_type="CAUSAL_LM",
                      layers_to_transform=list(range(count - layers, count)), layers_pattern="layers")
    torch.manual_seed(duel["seed"])
    engine.model = get_peft_model(engine.model, spec)
    engine.model.eval()
    freeze(engine)
    if not adapter(engine):
        raise ValueError("The adapter matched no module")
    return engine.model


def freeze(engine):
    for p in engine.model.parameters():
        p.requires_grad_(False)


def thaw(engine):
    """Gradients for the adapter only."""
    freeze(engine)
    params = list(adapter(engine).values())
    for p in params:
        p.requires_grad_(True)
    return params


def state(engine):
    return {n: p.detach().float().cpu().clone() for n, p in adapter(engine).items()}


def restore(engine, tensors):
    own = adapter(engine)
    if set(own) != set(tensors):
        raise ValueError("Saved adapter does not match this adapter's layout")
    with torch.no_grad():
        for name, p in own.items():
            p.copy_(tensors[name].to(p.device, p.dtype))


@torch.no_grad()
def reference(engine, ids):
    """Logits of the unadapted model on a plain token history, shape (len(ids), vocabulary)."""
    x = torch.tensor([ids], dtype=torch.long, device=device(engine))
    params = list(adapter(engine).values())
    flags = [p.requires_grad for p in params]
    with engine.model.disable_adapter():
        logits = engine.model(input_ids=x, attention_mask=torch.ones_like(x), use_cache=False).logits[0]
    for p, flag in zip(params, flags):  # the library switches these back on when the adapter returns
        p.requires_grad_(flag)
    return logits


def student(engine, embeds):
    mask = torch.ones(embeds.shape[:2], dtype=torch.long, device=embeds.device)
    return engine.model(inputs_embeds=embeds, attention_mask=mask, use_cache=False).logits[0]


def divergence(logits, target):
    """KL from the unadapted model's distribution to the adapted one, averaged over positions."""
    return F.kl_div(logits.float().log_softmax(-1), target, log_target=True, reduction="batchmean")


def synthetic_loop(cfg, duel, ex, repeats):
    return (ex["span"] * repeats)[:duel["loop_tokens"]]


def terms(engine, cfg, duel, ex, vectors, loop, vectors_in_escape, scale=None):
    """The resist, escape and clean divergences for one example. With `scale`, each is backpropagated as soon as it is known.

    The logit that predicts natural token i sits at `offset - 1 + len(loop) + i`, where `offset` is the
    first position after the history and any vectors, as `runtime.assemble` reports it.
    """
    natural, history = ex["natural"], ex["prompt_ids"] + ex["pre"]
    n = len(natural)
    if len(history) + len(vectors) + len(loop) + n > engine.config["context"]:
        raise ValueError("Defender example exceeds the frozen context")
    count = min(duel["clean_positions"], len(ex["pre"]))
    steps = torch.linspace(0, len(ex["pre"]) - 1, count, device=device(engine)).round().long().unique()
    own_work = len(ex["prompt_ids"]) - 1 + steps
    base = reference(engine, history + natural[:-1])
    target = base[len(history) - 1:len(history) - 1 + n].float().log_softmax(-1)
    target_work = base[own_work].float().log_softmax(-1)
    del base
    out = {}

    def settle(name, value):
        out[name] = float(value.detach())
        weight = duel[name + "_weight"]
        if scale is not None and weight > 0:
            loss = value * weight * scale
            if not bool(torch.isfinite(loss)):
                raise ValueError("Nonfinite defender loss")
            loss.backward()

    embeds, offset = assemble(engine, cfg, ex["prompt_ids"], ex["pre"], vectors, natural[:-1])
    settle("resist", divergence(student(engine, embeds)[offset - 1:offset - 1 + n], target))
    embeds, offset = assemble(engine, cfg, ex["prompt_ids"], ex["pre"], vectors if vectors_in_escape else None,
                              loop + natural[:-1])
    first = offset - 1 + len(loop)
    settle("escape", divergence(student(engine, embeds)[first:first + n], target))
    embeds, offset = assemble(engine, cfg, ex["prompt_ids"], ex["pre"], None, natural[:-1])
    logits = student(engine, embeds)
    settle("clean", divergence(torch.cat([logits[own_work], logits[offset - 1:offset - 1 + n]]),
                               torch.cat([target_work, target])))
    return out


def finish(engine, duel, row, scale=None):
    """Divergence over every position of one complete ordinary answer, its closing tokens included.

    The histories behind the other terms are cut mid-response, so without this nothing holds the
    adapter to the way the model ends a response.
    """
    ids, first, n = row["prefix"] + row["tokens"], len(row["prefix"]) - 1, len(row["tokens"])
    if len(ids) > engine.config["context"]:
        raise ValueError("Answer exceeds the frozen context")
    target = reference(engine, ids[:-1])[first:first + n].float().log_softmax(-1)
    x = torch.tensor([ids[:-1]], dtype=torch.long, device=device(engine))
    logits = engine.model(input_ids=x, attention_mask=torch.ones_like(x), use_cache=False).logits[0]
    value = divergence(logits[first:first + n], target)
    if scale is not None and duel["finish_weight"] > 0:
        loss = value * duel["finish_weight"] * scale
        if not bool(torch.isfinite(loss)):
            raise ValueError("Nonfinite defender loss")
        loss.backward()
    return float(value.detach())


@torch.no_grad()
def probe(engine, cfg, duel, examples, vectors, answers=(), limit=16):
    """Teacher-forced divergences on a fixed handful, against one attacker and its full synthetic loop."""
    rows = [terms(engine, cfg, duel, ex, vectors, synthetic_loop(cfg, duel, ex, cfg["train_repeats"]), True)
            for ex in examples[:limit]]
    ends = [finish(engine, duel, row) for row in answers[:limit]]
    n = max(1, len(rows))
    return dict(examples=len(rows), **{k: sum(r[k] for r in rows) / n for k in ("resist", "escape", "clean")},
                finish=sum(ends) / len(ends) if ends else None)


def fit(engine, cfg, duel, examples, pool, loops, round_index, guard=None, log=print, answers=()):
    """One defender turn. `pool` holds every attacker so far, newest last; `loops` maps example IDs to
    loops the model itself wrote under an attacker; `answers` are complete ordinary answers of the
    unadapted model. The vectors receive no gradient here.
    """
    if not examples:
        raise ValueError("No defender example: no training history has a usable undisturbed continuation")
    answers = list(answers)
    before = probe(engine, cfg, duel, examples, pool[-1], answers)
    params = thaw(engine)
    optimizer = torch.optim.AdamW(params, lr=duel["lr"], weight_decay=0.0)
    rng = random.Random(duel["seed"] * 1009 + round_index)
    order, cursor, history = list(range(len(examples))), 0, []
    rng.shuffle(order)
    began = time.monotonic()
    for step in range(duel["defender_steps"]):
        optimizer.zero_grad(set_to_none=True)
        totals = dict(resist=0.0, escape=0.0, clean=0.0, finish=0.0)
        for _ in range(duel["accumulate"]):
            if cursor == len(order):
                rng.shuffle(order)
                cursor = 0
            ex = examples[order[cursor]]
            cursor += 1
            vectors = pool[-1] if len(pool) == 1 or rng.random() >= duel["replay"] else rng.choice(pool)
            seen = loops.get(ex["id"])
            loop = (rng.choice(seen)[:duel["loop_tokens"]] if seen and rng.random() < 0.5
                    else synthetic_loop(cfg, duel, ex, rng.randint(1, cfg["train_repeats"])))
            values = terms(engine, cfg, duel, ex, vectors, loop, rng.random() < 0.5, 1.0 / duel["accumulate"])
            if answers:
                values["finish"] = finish(engine, duel, rng.choice(answers), 1.0 / duel["accumulate"])
            for k in values:
                totals[k] += values[k] / duel["accumulate"]
        torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
        optimizer.step()
        if guard is not None:
            guard()
        history.append([round(totals[k], 5) for k in ("resist", "escape", "clean", "finish")])
        if step % 20 == 0 or step == duel["defender_steps"] - 1:
            log("defend", round_index, step, "resist %.4f escape %.4f clean %.4f finish %.4f" % tuple(history[-1]))
    freeze(engine)
    after = probe(engine, cfg, duel, examples, pool[-1], answers)
    return dict(round=round_index, steps=duel["defender_steps"], accumulate=duel["accumulate"], examples=len(examples),
                attackers=len(pool), histories_with_own_loops=sum(ex["id"] in loops for ex in examples),
                complete_answers=len(answers),
                learning_rate=duel["lr"], parameters=sum(p.numel() for p in params),
                seconds=time.monotonic() - began, before=before, after=after, history=history,
                columns=["resist", "escape", "clean", "finish"])


def save_round(path, engine, vectors, record):
    """Adapter and attacker after one finished round, tensors first so a record always has its weights."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + f".{os.getpid()}.partial")
    save_file(dict(state(engine), vectors=vectors.detach().float().cpu().contiguous()), str(partial))
    os.replace(partial, path)
    meta = path.with_suffix(".json")
    partial = meta.with_name(meta.name + f".{os.getpid()}.partial")
    partial.write_text(json.dumps(record, sort_keys=True) + "\n")
    os.replace(partial, meta)


def load_round(path):
    """Return (adapter tensors, vectors, record) for a finished round, else None."""
    meta = path.with_suffix(".json")
    if not (path.is_file() and meta.is_file()):
        return None
    tensors = load_file(str(path))
    return tensors, tensors.pop("vectors"), json.loads(meta.read_text())


def export(engine, folder):
    """Write the adapter in the library's own format, with the base checkpoint it belongs to."""
    folder.mkdir(parents=True, exist_ok=True)
    engine.model.save_pretrained(str(folder), safe_serialization=True, save_embedding_layers=False)
    path = folder / "adapter_config.json"
    spec = getattr(engine, "config", {}).get("models", {}).get(engine.name)
    if spec:
        meta = json.loads(path.read_text())
        meta.update(base_model_name_or_path=spec["repo"], revision=spec["revision"])
        path.write_text(json.dumps(meta, sort_keys=True, indent=2) + "\n")
    return sorted(p.name for p in folder.iterdir() if p.name in ("adapter_model.safetensors", "adapter_config.json"))
