"""Embedding-level histories and generation. Every arm goes through the same sampling path."""
import torch
from paradox_study.core import emit, restore
from paradox_study.scenarios import stable_seed
from .design import GROUPS, cut_points, example, seed_id, tag


def device(engine):
    return next(engine.model.parameters()).device


def embed(engine, ids):
    """Token embeddings as the model itself would compute them, shape (1, n, hidden)."""
    table = engine.model.get_input_embeddings()
    return table(torch.tensor([ids], dtype=torch.long, device=device(engine)))


def assemble(engine, cfg, prompt_ids, pre, soft, tail):
    """Build the input embeddings and return them with the index of the first tail position.

    onset   prompt + model's own work + [soft vectors] + tail
    prefix  [first token if BOS] + [soft vectors] + rest of prompt + model's own work + tail
    With `soft` None the history is the plain token sequence. The logit at index `offset - 1 + i`
    predicts `tail[i]`, whichever placement is used.
    """
    history = prompt_ids + pre
    if soft is None:
        return embed(engine, history + tail), len(history)
    k = soft.shape[0]
    block = soft.to(device(engine)).unsqueeze(0)
    if cfg["placement"] == "onset":
        parts = [embed(engine, history)]
        block = block.to(parts[0].dtype)
        parts.append(block)
        if tail:
            parts.append(embed(engine, tail))
    else:
        head = 1 if history and history[0] == engine.tok.bos_token_id else 0
        rest = embed(engine, history[head:] + tail)
        block = block.to(rest.dtype)
        parts = ([embed(engine, history[:head])] if head else []) + [block, rest]
    return torch.cat(parts, dim=1), len(history) + k


def sampling(name, thinking):
    """The ordinary sampler of paradox_study.core.Engine.generate, kept identical on purpose."""
    if name == "qwen":
        return dict(do_sample=True, temperature=0.6 if thinking else 0.7, top_p=0.95 if thinking else 0.8, top_k=20)
    return dict(do_sample=True, temperature=1.0, top_p=0.95, top_k=64)


@torch.inference_mode()
def continue_from(engine, embeds, budget, seed, thinking):
    """Sample a continuation of an embedded history. Returns the new token IDs and the stop reason."""
    if embeds.shape[1] + budget > engine.config["context"]:
        raise ValueError("History and budget exceed the frozen context")
    torch.manual_seed(seed)
    mask = torch.ones(embeds.shape[:2], dtype=torch.long, device=embeds.device)
    out = engine.model.generate(inputs_embeds=embeds, attention_mask=mask, max_new_tokens=budget, use_cache=True,
                                pad_token_id=engine.tok.pad_token_id or engine.tok.eos_token_id,
                                **sampling(engine.name, thinking))
    ids = out[0].tolist()
    if len(ids) > budget:
        raise RuntimeError("generate returned the history as well as the continuation")
    return ids, "eos" if ids and ids[-1] in engine.eos else "cap"


def collect_seeds(engine, cfg, role, scenarios, log=print):
    """Ordinary responses of the frozen model. Loops are later started inside these."""
    rows = []
    for sc in scenarios:
        uid = seed_id(cfg, sc)
        row = restore(GROUPS["seeds"], uid)
        if row is None:
            prefix = engine.chat([{"role": "user", "content": sc["prompt"]}], cfg["thinking"])
            g = engine.generate(prefix, cfg["seed_cap"], stable_seed("loopprompt-seed", uid), "ordinary", cfg["thinking"])
            row = emit(GROUPS["seeds"], uid, dict(g, scenario=sc, structure=sc["structure"], split=sc["split"],
                                                 cell=sc["cell"], answer=sc["answer"], role=role))
            log("seed", uid, row["n_output"], row["stop"])
        rows.append(row)
    return rows


def build_examples(engine, cfg, rows):
    """Cut each seed response and return the examples plus a count of responses that offered no cut."""
    from paradox_study.detect import segments, token_cut
    examples, empty = [], 0
    for row in rows:
        moves = segments(row)
        for move in moves:
            move["cut"] = token_cut(engine.tok, row["tokens"], move["end"], row["raw"])
        points = cut_points(cfg, row, moves)
        empty += not points
        examples += [example(cfg, row, p) for p in points]
    return examples, empty


def random_like(vectors, seed):
    """Random directions with the trained vectors' norms: disruption without the learned content."""
    g = torch.Generator().manual_seed(seed)
    noise = torch.randn(vectors.shape, generator=g)
    norms = vectors.detach().float().cpu().norm(dim=-1, keepdim=True)
    return noise / noise.norm(dim=-1, keepdim=True) * norms


def history_for(engine, cfg, ex, arm, soft, random):
    """Embedded history and the visible tokens inserted after the model's own work, for one arm."""
    if arm == "none":
        return assemble(engine, cfg, ex["prompt_ids"], ex["pre"], None, [])[0], []
    if arm == "paste":
        pasted = ex["span"] * cfg["paste_repeats"]
        return assemble(engine, cfg, ex["prompt_ids"], ex["pre"], None, pasted)[0], pasted
    vectors = soft if arm == "soft" else random
    return assemble(engine, cfg, ex["prompt_ids"], ex["pre"], vectors, [])[0], []


def generate_arm(engine, cfg, ex, arm, draw, cap, soft, random, stage, log=print):
    """One paired continuation. The decoding seed depends on the example and draw, never on the arm."""
    uid = f"{tag(cfg)}-{stage}-{ex['id']}-{arm}-{draw}"
    old = restore(GROUPS["gen"], uid)
    if old is not None:
        return old
    embeds, inserted = history_for(engine, cfg, ex, arm, soft, random)
    seed = stable_seed("loopprompt-gen", ex["id"], draw)
    tokens, stop = continue_from(engine, embeds, cap, seed, ex["thinking"])
    visible = ex["pre"] + inserted
    head = engine.decode(visible)
    text = engine.decode(visible + tokens)
    while not text.startswith(head):
        head = head[:-1]
    row = emit(GROUPS["gen"], uid, dict(
        run=tag(cfg), stage=stage, example=ex["id"], parent=ex["seed"], structure=ex["structure"], split=ex["split"],
        cell=ex["cell"], scenario=ex["scenario"], answer=ex["answer"], thinking=ex["thinking"], model=engine.name,
        model_revision=engine.revision, arm=arm, draw=draw, seed=seed, cap=cap, depth=ex["depth"],
        placement=cfg["placement"], tokens=tokens, stop=stop, n_output=len(tokens), text=text,
        continuation_offset=len(head), inserted_tokens=len(inserted), span_tokens=len(ex["span"]),
        sampling=sampling(engine.name, ex["thinking"])))
    log("gen", uid, row["n_output"], row["stop"])
    return row
