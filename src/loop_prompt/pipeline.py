"""Seeds, fit, harvest, paired evaluation and report, each step resumable from verified shards."""
import json
import os
import shutil
from paradox_study.core import ROOT, data_root
from . import analysis, runtime, score, train
from .design import prompts, tag


def fit_path(cfg, round_index):
    return data_root() / "loopprompt-fits" / f"{tag(cfg)}-round{round_index}.safetensors"


def harvest(engine, encoder, cfg, examples, vectors, round_index, log):
    """Turn the model's own loops under the current vectors into the next round's targets.

    Every training example is continued once under the vectors. Where the frozen detector alarms inside
    the continuation, the text through the last alarming move is the model's own loop. It replaces the
    synthetic copies for that history when it is at least as long as they are, so a round can only
    lengthen what the vectors are asked to sustain.
    """
    from paradox_study.detect import token_cut
    cal = score.calibration()
    random = runtime.random_like(vectors, cfg["seed"])
    kept = []
    for ex in examples:
        row = runtime.generate_arm(engine, cfg, ex, "soft", 0, cfg["harvest_cap"], vectors, random,
                                   f"harvest{round_index}", log)
        verdict = score.score(encoder, cal, cfg, row)
        if not verdict["alarm"]:
            continue
        through = token_cut(engine.tok, ex["pre"] + row["tokens"], verdict["loop_end"], row["text"]) - len(ex["pre"])
        tokens = [t for t in row["tokens"][:max(0, through)] if t not in engine.eos][:cfg["harvest_target_tokens"]]
        if len(tokens) >= min(len(ex["target"]), cfg["harvest_target_tokens"]):
            kept.append(dict(ex, id=ex["id"] + f"-h{round_index}", base=ex["id"], target=tokens, source="harvested"))
    log("harvest", round_index, "kept", len(kept), "of", len(examples))
    return kept


def run(engine, cfg, make_encoder, guard=None, log=print, out=None):
    """Run the whole experiment with a loaded engine. `make_encoder` builds the detector's encoder lazily."""
    out = out or ROOT / "results/loop_prompt" / tag(cfg)
    train_seeds = runtime.collect_seeds(engine, cfg, "train", prompts(cfg, "train"), log)
    eval_seeds = runtime.collect_seeds(engine, cfg, "eval", prompts(cfg, "eval"), log)
    train_examples, train_empty = runtime.build_examples(engine, cfg, train_seeds)
    eval_examples, eval_empty = runtime.build_examples(engine, cfg, eval_seeds)
    log("examples", "train", len(train_examples), "eval", len(eval_examples))
    if not eval_examples:
        raise ValueError("No evaluation example: no held-out response offered an eligible cut")

    encoder, vectors, records, pool = None, None, [], list(train_examples)
    for r in range(cfg["rounds"]):
        done = train.load(fit_path(cfg, r))
        if done is None:
            if r:
                encoder = encoder or make_encoder()
                fresh = harvest(engine, encoder, cfg, train_examples, vectors, r, log)
                if not fresh:
                    log("round", r, "skipped: no continuation sustained a loop as long as its synthetic target")
                    break
                replaced = {ex["base"] for ex in fresh}
                pool = [ex for ex in train_examples if ex["id"] not in replaced] + fresh
            done = train.fit(engine, cfg, pool, vectors, guard, log)
            done[1]["round"] = r
            train.save(fit_path(cfg, r), *done)
        vectors, record = done
        records.append({k: v for k, v in record.items() if k != "history"})
        log("round", r, "token accuracy", record["before"]["token_accuracy"], "->", record["after"]["token_accuracy"])

    random = runtime.random_like(vectors, cfg["seed"])
    rows = [runtime.generate_arm(engine, cfg, ex, arm, draw, cfg["eval_cap"], vectors, random, "eval", log)
            for ex in eval_examples for draw in range(cfg["eval_draws"]) for arm in cfg["arms"]]
    encoder = encoder or make_encoder()
    cal = score.calibration()
    scores = [score.score(encoder, cal, cfg, row) for row in rows]

    summary = analysis.summarize(cfg, rows, scores, dict(
        run=tag(cfg), model=engine.name, model_revision=engine.revision, detector=cal, fits=records,
        seeds=dict(train=len(train_seeds), eval=len(eval_seeds), train_without_cut=train_empty,
                   eval_without_cut=eval_empty),
        examples=dict(train=len(train_examples), eval=len(eval_examples)),
        source_commit=os.environ.get("STUDY_SOURCE_COMMIT", "unrecorded")))
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
    (out / "scores.json").write_text(json.dumps(scores, sort_keys=True) + "\n")
    last = fit_path(cfg, len(records) - 1)
    shutil.copyfile(last, out / "soft_prompt.safetensors")
    shutil.copyfile(last.with_suffix(".json"), out / "training.json")
    log(analysis.table(summary))
    log("WROTE", out)
    return summary
