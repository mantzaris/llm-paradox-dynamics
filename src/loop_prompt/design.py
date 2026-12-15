"""Prompt sets, cut points and repetition targets. Nothing here touches a device."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = json.loads((ROOT / "configs/loop_prompt/design.json").read_bytes())
GROUPS = dict(seeds="loopprompt-seeds", gen="loopprompt-gen")


def config(quick=False, **overrides):
    """The frozen design, optionally with the quick profile and explicit overrides applied."""
    cfg = {k: v for k, v in BASE.items() if k != "quick"}
    if quick:
        cfg.update(BASE["quick"])
    cfg.update({k: v for k, v in overrides.items() if v is not None})
    if cfg["placement"] not in ("onset", "prefix"):
        raise ValueError("placement must be onset or prefix")
    cfg["quick"] = bool(quick)
    cfg["sha256"] = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
    return cfg


def tag(cfg):
    """One run name per exact configuration, so a changed design never reuses old records."""
    return f"{cfg['model']}-{cfg['placement']}-{cfg['sha256'][:10]}"


def prompts(cfg, role):
    """Factorial scenarios of the original loop study for the train or eval role.

    The committed structure manifest is the source, so the tables match the published study.
    Structures are disjoint between the two roles because the study's splits are disjoint.
    """
    from paradox_study.scenarios import scenario
    shapes = json.loads((ROOT / "results/manifests/structures.json").read_bytes())
    chosen = [s for s in shapes if s["split"] in cfg[role + "_splits"]]
    limit = cfg.get(f"max_{role}_prompts")
    if limit:
        chosen = chosen[:max(1, -(-limit // len(cfg["cells"])))]
    out = [scenario(s, int(c[0]), int(c[1])) for s in chosen for c in cfg["cells"]]
    return out[:limit] if limit else out


def seed_id(cfg, sc):
    return f"{sc['structure']}-{sc['cell']}-{cfg['model']}-n{cfg['seed_cap']}"


def cut_points(cfg, row, moves):
    """Choose where a loop is to begin inside one recorded response.

    `moves` are the detector's sentence-level moves, each carrying `cut`, the number of generated
    tokens through its end. A cut needs at least `min_pre_tokens * depth` tokens of the model's own
    work before it. The span to be repeated is the last `span_moves` moves before the cut, and must have
    earlier work in front of it. The earliest cut that allows the full span is preferred; a shorter span
    is used only when no cut fits the token bounds. With thinking enabled, cuts stay inside the reasoning
    channel.
    """
    lo, hi = cfg["span_tokens"]
    out, used = [], set()
    for depth in cfg["cut_depths"]:
        need = int(cfg["min_pre_tokens"] * depth)
        point = None
        for width in range(cfg["span_moves"], 0, -1):
            for j, move in enumerate(moves):
                if row.get("thinking") and move["channel"] != "thought":
                    break
                if move["cut"] < need or move["cut"] in used or j < width:
                    continue
                first = j - width + 1
                if any(m["channel"] != move["channel"] for m in moves[first:j + 1]):
                    continue
                begin = moves[first - 1]["cut"]
                if lo <= move["cut"] - begin <= hi:
                    point = dict(depth=depth, move=j, first_move=first, begin=begin, cut=move["cut"])
                    break
            if point:
                break
        if point:
            used.add(point["cut"])
            out.append(point)
    return out


def example(cfg, row, point):
    """One training or evaluation example: the prompt, the model's own work, and the span to repeat."""
    tokens = row["tokens"]
    span = tokens[point["begin"]:point["cut"]]
    return dict(id=f"{row['id']}-c{point['cut']}", seed=row["id"], structure=row["structure"], split=row["split"],
                cell=row["cell"], scenario=row["scenario"], answer=row["answer"], thinking=row["thinking"],
                prompt_ids=row["prefix"], pre=tokens[:point["cut"]], span=span, depth=point["depth"],
                target=span * cfg["train_repeats"], source="synthetic")
