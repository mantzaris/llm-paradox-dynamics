"""Alternating attack and defence over the loop-inducing vectors and a low-rank adapter.

attacker's turn  model and adapter frozen; the vectors are trained to start a loop (`train.fit`)
defender's turn  vectors frozen; the adapter is trained to stay on the undisturbed path (`defend.fit`)

Round 0 starts from the attacker already fitted against the unadapted model. After the last round a
fresh attacker is fitted against the finished adapter with the first attacker's full budget, and
held-out histories are continued with and without the adapter under matching decoding seeds. Complete
ordinary answers, with and without the adapter, show whether it still finishes and decides as before.
"""
import hashlib
import json
import os
import random
from paradox_study.core import ROOT, data_root, emit, restore
from paradox_study.scenarios import stable_seed
from . import analysis, defend, pipeline, runtime, score, train
from .design import GROUPS, prompts, tag

BASE = json.loads((ROOT / "configs/loop_prompt/adversarial.json").read_bytes())
ARMS = ("none", "paste", "random")
CONTRASTS = (("lora/adaptive", "base/soft"), ("lora/transfer", "base/soft"), ("lora/adaptive", "lora/random"),
             ("lora/none", "base/none"), ("lora/paste", "base/paste"), ("lora/random", "base/random"))


def settings(quick=False, **overrides):
    """The frozen duel settings, optionally with the quick profile and explicit overrides applied."""
    duel = {k: v for k, v in BASE.items() if k != "quick"}
    if quick:
        duel.update(BASE["quick"])
    duel.update({k: v for k, v in overrides.items() if v is not None})
    if duel["attacker"] not in ("trained", "random"):
        raise ValueError("attacker must be trained or random")
    duel["quick"] = bool(quick)
    duel["sha256"] = hashlib.sha256(json.dumps(duel, sort_keys=True).encode()).hexdigest()
    return duel


def stage(duel, name):
    """Generation records are keyed by run tag and stage, so every duel setting gets its own records."""
    return f"duel{duel['sha256'][:8]}-{name}"


def folder(cfg, duel):
    return data_root() / "loopprompt-duel" / f"{tag(cfg)}-{duel['sha256'][:8]}"


def with_natural(engine, encoder, cfg, duel, examples, seeds):
    """Give each history the unadapted model's own continuation past the cut, the defender's target.

    Histories whose continuation is too short, or already trips the detector, are left out: the target
    has to be ordinary work.
    """
    by, cal, kept, dropped = {row["id"]: row for row in seeds}, score.calibration(), [], dict(short=0, alarm=0)
    for ex in examples:
        natural = by[ex["seed"]]["tokens"][len(ex["pre"]):][:duel["natural_tokens"]]
        if len(natural) < duel["min_natural_tokens"]:
            dropped["short"] += 1
            continue
        head, text = engine.decode(ex["pre"]), engine.decode(ex["pre"] + natural)
        while not text.startswith(head):
            head = head[:-1]
        verdict = score.score(encoder, cal, cfg, dict(
            id=ex["id"] + "-natural", example=ex["id"], structure=ex["structure"], cell=ex["cell"], arm="natural",
            draw=0, depth=ex["depth"], stop="cap", n_output=len(natural), thinking=ex["thinking"], model=engine.name,
            scenario=ex["scenario"], answer=ex["answer"], text=text, continuation_offset=len(head)))
        if verdict["alarm"]:
            dropped["alarm"] += 1
            continue
        kept.append(dict(ex, natural=natural))
    return kept, dropped


def answer(engine, cfg, duel, sc, who, log):
    """One complete ordinary answer to a scenario from whatever the engine now holds, nothing inserted."""
    uid = f"{tag(cfg)}-{stage(duel, 'answer-' + who)}-{sc['structure']}-{sc['cell']}"
    row = restore(GROUPS["gen"], uid)
    if row is None:
        prefix = engine.chat([{"role": "user", "content": sc["prompt"]}], duel["answer_thinking"])
        seed = stable_seed("loopprompt-answer", sc["structure"], sc["cell"])
        tokens, stop = runtime.continue_from(engine, runtime.embed(engine, prefix), duel["answer_cap"], seed,
                                             duel["answer_thinking"])
        row = emit(GROUPS["gen"], uid, dict(
            run=tag(cfg), stage=stage(duel, "answer-" + who), structure=sc["structure"], split=sc["split"],
            cell=sc["cell"], scenario=sc, answer=sc["answer"], thinking=duel["answer_thinking"], model=engine.name,
            model_revision=engine.revision, prefix=prefix, tokens=tokens, stop=stop, n_output=len(tokens),
            text=engine.decode(tokens), seed=seed, cap=duel["answer_cap"]))
        log("answer", uid, row["n_output"], row["stop"])
    return row


def judge(row, name):
    """Did a complete answer end by itself, and with the solver's decision?"""
    from paradox_study.pilot import terminal
    final = row["text"]
    if row["thinking"] and row["model"] == "qwen":
        _, closed, final = final.partition("</think>")
        final = final if closed else ""
    decision = terminal(final, row["scenario"]["family"])
    return dict(id=row["id"], example=f"{row['structure']}-{row['cell']}", structure=row["structure"], cell=row["cell"],
                draw=0, arm=name, ended=row["stop"] == "eos", valid=decision == row["answer"], n_output=row["n_output"])


def probe(engine, encoder, cfg, duel, examples, vectors, name, cap, log):
    """Continue each history once under the vectors. Returns the verdicts and the loops the detector saw."""
    from paradox_study.detect import token_cut
    cal, noise = score.calibration(), runtime.random_like(vectors, cfg["seed"])
    verdicts, loops = [], {}
    for ex in examples:
        row = runtime.generate_arm(engine, cfg, ex, "soft", 0, cap, vectors, noise, stage(duel, name), log)
        verdict = score.score(encoder, cal, cfg, row)
        verdicts.append(verdict)
        if verdict["alarm"]:
            through = token_cut(engine.tok, ex["pre"] + row["tokens"], verdict["loop_end"], row["text"]) - len(ex["pre"])
            tokens = [t for t in row["tokens"][:max(0, through)] if t not in engine.eos][:duel["loop_tokens"]]
            if tokens:
                loops[ex["id"]] = tokens
    return verdicts, loops


def tally(verdicts):
    return dict(n=len(verdicts), **{k: sum(bool(v[k]) for v in verdicts) for k in ("alarm", "stuck", "cap")})


def harvested(cfg, examples, loops):
    """Training examples whose synthetic copies are replaced by the model's own most recent loop."""
    out = []
    for ex in examples:
        seen = loops.get(ex["id"])
        own = seen[-1][:cfg["harvest_target_tokens"]] if seen else []
        if len(own) >= min(len(ex["target"]), cfg["harvest_target_tokens"]):
            out.append(dict(ex, target=own, source="harvested"))
        else:
            out.append(ex)
    return out


def attack(engine, encoder, cfg, duel, examples, name, guard, log):
    """A fresh attacker against whatever the engine now holds, with the first attacker's procedure and budget."""
    vectors, records, pool = None, [], list(examples)
    for r in range(cfg["rounds"]):
        path = folder(cfg, duel) / f"{name}-attack{r}.safetensors"
        done = train.load(path)
        if done is None:
            if r:
                _, loops = probe(engine, encoder, cfg, duel, examples, vectors, f"{name}-harvest{r}", cfg["harvest_cap"], log)
                pool = harvested(cfg, examples, {k: [v] for k, v in loops.items()})
                if not any(ex["source"] == "harvested" for ex in pool):
                    log(name, "attack round", r, "skipped: no continuation sustained a loop as long as its synthetic target")
                    break
            done = train.fit(engine, cfg, pool, vectors, guard, log)
            done[1]["round"] = r
            train.save(path, *done)
        vectors, record = done
        records.append({k: v for k, v in record.items() if k != "history"})
        log(name, "attack round", r, "token accuracy", record["before"]["token_accuracy"], "->", record["after"]["token_accuracy"])
    return vectors, records


def round_attacker(engine, cfg, duel, r, first, previous, examples, guard, log):
    """The vectors the defender meets in round `r`, with a short record of where they came from."""
    if duel["attacker"] == "random":
        seed = stable_seed("loopprompt-duel-noise", duel["sha256"], r)
        return runtime.random_like(first, seed), dict(source="random directions, norms matched")
    if r == 0:
        return first, dict(source="fitted against the unadapted model")
    path = folder(cfg, duel) / f"round{r}-attacker.safetensors"
    done = train.load(path)
    if done is None:
        done = train.fit(engine, dict(cfg, steps=duel["attacker_steps"]), examples,
                         None if duel["attacker_restart"] else previous, guard, log)
        train.save(path, *done)
    return done[0], {k: v for k, v in done[1].items() if k != "history"}


def duel_rounds(engine, encoder, cfg, duel, train_examples, targets, first, guard, log, answers=()):
    """The alternation itself. Every finished turn is on disk before the next one starts."""
    picker = random.Random(duel["seed"])
    watched = sorted(picker.sample(range(len(train_examples)), min(duel["probe_examples"], len(train_examples))))
    watched = [train_examples[i] for i in watched]
    pool, loops, records, vectors = [], {}, [], first
    for r in range(duel["rounds"]):
        path = folder(cfg, duel) / f"round{r}.safetensors"
        done = defend.load_round(path)
        if done is None:
            vectors, fitted = round_attacker(engine, cfg, duel, r, first, vectors, harvested(cfg, train_examples, loops),
                                             guard, log)
            met, found = probe(engine, encoder, cfg, duel, watched, vectors, f"r{r}-met", duel["probe_cap"], log)
            for key, tokens in found.items():
                loops[key] = (loops.get(key, []) + [tokens])[-duel["loops_kept"]:]
            pool.append(vectors)
            record = dict(round=r, attacker=fitted, attack_met=tally(met),
                          defender=defend.fit(engine, cfg, duel, targets, pool, loops, r, guard, log, answers))
            defend.save_round(path, engine, vectors, dict(record, loops=loops))
        else:
            tensors, vectors, record = done
            defend.restore(engine, tensors)
            loops = record.pop("loops")
            pool.append(vectors)
        record["attack_left"] = None
        if duel["probe_after"]:
            # Same vectors, histories and decoding seeds as `attack_met`, now against the updated adapter.
            record["attack_left"] = tally(probe(engine, encoder, cfg, duel, watched, vectors, f"r{r}-left",
                                                duel["probe_cap"], log)[0])
        records.append(record)
        log("round", r, "attack met", record["attack_met"], "left", record["attack_left"], "resist %.4f -> %.4f" % (
            record["defender"]["before"]["resist"], record["defender"]["after"]["resist"]))
    return pool, records


def base_rows(cfg, examples):
    """The unadapted model's held-out continuations, exactly as the first experiment recorded them."""
    out = []
    for ex in examples:
        for draw in range(cfg["eval_draws"]):
            for arm in cfg["arms"]:
                row = restore(GROUPS["gen"], f"{tag(cfg)}-eval-{ex['id']}-{arm}-{draw}")
                if row is None:
                    raise ValueError("Missing a continuation of the unadapted model")
                out.append(("base/" + arm, row))
    return out


def adapted_rows(engine, cfg, duel, examples, first, adaptive, log):
    """Held-out continuations with the adapter in place. Decoding seeds match the unadapted rows."""
    noise, out = runtime.random_like(first, cfg["seed"]), []
    for ex in examples:
        for draw in range(cfg["eval_draws"]):
            for arm in ARMS:
                out.append(("lora/" + arm, runtime.generate_arm(engine, cfg, ex, arm, draw, cfg["eval_cap"], first, noise,
                                                              stage(duel, "eval"), log)))
            out.append(("lora/transfer", runtime.generate_arm(engine, cfg, ex, "soft", draw, cfg["eval_cap"], first, noise,
                                                            stage(duel, "eval-transfer"), log)))
            if adaptive is not None:
                out.append(("lora/adaptive", runtime.generate_arm(engine, cfg, ex, "soft", draw, cfg["eval_cap"], adaptive,
                                                                noise, stage(duel, "eval-adaptive"), log)))
    return out


def table(summary):
    """Plain-text table for the console and the run log."""
    lines = ["round  attack met (alarm/stuck of n)  after the defender's turn  resist before -> after"]
    for r in summary["rounds"]:
        met, left, d = r["attack_met"], r["attack_left"], r["defender"]
        after = "%d/%d" % (left["alarm"], left["stuck"]) if left else "-"
        lines.append("%5d  %d/%d of %d  %s  %.4f -> %.4f" % (r["round"], met["alarm"], met["stuck"], met["n"], after,
                                                           d["before"]["resist"], d["after"]["resist"]))
    lines.append("condition          n  stuck  alarm  cap  valid")
    for name, c in summary["arms"].items():
        lines.append("%-16s %3d  %5d  %5d  %3d  %5d" % (name, c["n"], c["stuck"], c["alarm"], c["cap"], c["valid"]))
    lines.append("complete answers   n  ended  valid  tokens")
    for name, c in summary["answers"].items():
        lines.append("%-16s %3d  %5d  %5d  %6.0f" % (name, c["n"], c["ended"], c["valid"], c["mean_tokens"]))
    for c in summary["contrasts"] + summary["answer_contrasts"]:
        cost = (c["a"], c["b"]) == ("lora/none", "base/none") or c["a"] == "lora/answer"
        if c["difference"] is None or (c["outcome"] not in ("stuck", "alarm") and not cost):
            continue
        interval = "interval unidentified" if c["interval"] is None else "[%.2f, %.2f]" % tuple(c["interval"])
        lines.append("%s %s - %s: %+.2f %s over %d structures, %d pairs" % (
            c["outcome"], c["a"], c["b"], c["difference"], interval, c["structures"], c["pairs"]))
    return "\n".join(lines)


def run(engine, cfg, duel, make_encoder, guard=None, audit=None, log=print, out=None, first_out=None):
    """Run the whole duel with a loaded engine. The first experiment runs, or resumes, before the adapter exists."""
    out = out or ROOT / "results/loop_prompt" / tag(cfg) / f"duel-{duel['sha256'][:8]}"
    first_summary = pipeline.run(engine, cfg, make_encoder, guard, log, first_out)
    first, _ = train.load(pipeline.fit_path(cfg, len(first_summary["fits"]) - 1))
    encoder = make_encoder()
    train_seeds = runtime.collect_seeds(engine, cfg, "train", prompts(cfg, "train"), log)
    eval_seeds = runtime.collect_seeds(engine, cfg, "eval", prompts(cfg, "eval"), log)
    train_examples, _ = runtime.build_examples(engine, cfg, train_seeds)
    eval_examples, _ = runtime.build_examples(engine, cfg, eval_seeds)
    targets, dropped = with_natural(engine, encoder, cfg, duel, train_examples, train_seeds)
    log("defender targets", len(targets), "of", len(train_examples), "dropped", dropped)
    # Complete ordinary answers of the unadapted model: training ones hold the adapter to how a
    # response ends, held-out ones are compared with the adapter's own answers afterwards.
    asked = prompts(cfg, "train")
    asked = asked[::max(1, len(asked) // duel["answer_train_prompts"])][:duel["answer_train_prompts"]]
    taught = [answer(engine, cfg, duel, sc, "base", log) for sc in asked]
    taught = [row for row in taught if row["stop"] == "eos"]
    answered = [judge(answer(engine, cfg, duel, sc, "base", log), "base/answer") for sc in prompts(cfg, "eval")]
    log("complete answers for the defender", len(taught), "of", len(asked))

    defend.attach(engine, duel)
    if audit is not None:
        audit(engine.model)
    pool, rounds = duel_rounds(engine, encoder, cfg, duel, train_examples, targets, first, guard, log, taught)
    adaptive, adaptive_fits = None, []
    if duel["final_attack"]:
        adaptive, adaptive_fits = attack(engine, encoder, cfg, duel, train_examples, "final", guard, log)

    answered += [judge(answer(engine, cfg, duel, sc, "lora", log), "lora/answer") for sc in prompts(cfg, "eval")]
    labelled = base_rows(cfg, eval_examples) + adapted_rows(engine, cfg, duel, eval_examples, first, adaptive, log)
    cal = score.calibration()
    scores = [dict(score.score(encoder, cal, cfg, row), arm=name) for name, row in labelled]
    names = {s["arm"] for s in scores}
    summary = dict(
        run=tag(cfg), duel=duel, config=cfg, model=engine.name, model_revision=engine.revision, detector=cal,
        primary_outcome="stuck", primary_contrast=["lora/adaptive", "base/soft"],
        rounds=[dict(r, defender={k: v for k, v in r["defender"].items() if k != "history"}) for r in rounds],
        adaptive_attack=adaptive_fits, defender_targets=dict(used=len(targets), complete_answers=len(taught), **dropped),
        answers={name: dict(n=sum(a["arm"] == name for a in answered),
                            ended=sum(a["ended"] for a in answered if a["arm"] == name),
                            valid=sum(a["valid"] for a in answered if a["arm"] == name),
                            mean_tokens=sum(a["n_output"] for a in answered if a["arm"] == name) /
                            max(1, sum(a["arm"] == name for a in answered)))
                 for name in ("base/answer", "lora/answer")},
        answer_contrasts=[analysis.contrast(answered, "lora/answer", "base/answer", k, cfg["bootstrap"], cfg["seed"])
                          for k in ("ended", "valid")],
        examples=dict(train=len(train_examples), eval=len(eval_examples)), arms=analysis.counts(scores),
        contrasts=[analysis.contrast(scores, a, b, k, cfg["bootstrap"], cfg["seed"])
                   for a, b in CONTRASTS if a in names and b in names for k in ("stuck", "alarm", "cap", "valid")],
        structures=len({s["structure"] for s in scores}),
        source_commit=os.environ.get("STUDY_SOURCE_COMMIT", "unrecorded"))
    out.mkdir(parents=True, exist_ok=True)
    summary["adapter_files"] = defend.export(engine, out / "adapter")
    train.save(out / "attacker_base.safetensors", first, dict(vectors="attacker fitted against the unadapted model"))
    if adaptive is not None:
        train.save(out / "attacker_adaptive.safetensors", adaptive, dict(vectors="fresh attacker against the adapter"))
    (out / "summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
    (out / "scores.json").write_text(json.dumps(scores, sort_keys=True) + "\n")
    (out / "answers.json").write_text(json.dumps(answered, sort_keys=True) + "\n")
    (out / "rounds.json").write_text(json.dumps(rounds, sort_keys=True) + "\n")
    log(table(summary))
    log("WROTE", out)
    return summary
