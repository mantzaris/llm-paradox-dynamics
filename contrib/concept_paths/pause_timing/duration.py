"""Post hoc tests of timing and persistence. All differences use the same questions."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import numpy as np
import design_timing as cfg
from analyze_timing import collect, weights, band, KEYS, LAGS


def compare(blocks, summary):
    assert [b[0] for b in blocks] == summary["tasks"]
    w = weights(len(blocks))
    # Each row contains one question. Order all outcomes before resampling.
    changes = {}
    for key in KEYS:
        delta = np.array([
            [[r["paused"][lag] - r["continued"][lag] for lag in LAGS]
             for r in items[key]] for _, _, items in blocks
        ])
        assert delta.shape == (len(blocks), 4, 6)
        per_question = delta.mean(axis=1)
        v = summary["items"][key]
        for j, lag in enumerate(LAGS):
            assert delta[:, :, j].sum() == v["paused"][lag] - v["continued"][lag]
        early, middle, late = per_question.reshape(len(blocks), 3, 2).sum(axis=2).T
        changes[key] = dict(early=early, middle=middle, late=late,
                            decline=early-late, six=early+middle+late)
        for name, saved in (("late", "tail"), ("six", "six")):
            assert np.isclose(changes[key][name].mean(), v["effect"][saved][0], atol=1e-7)
    # One family of 30 direct tests, including overlap among exposure schedules.
    pairs = {}
    for i, j in combinations(cfg.BREAKS, 2):
        for name in ("late", "decline", "six"):
            pairs[f"{i}-{j}_{name}"] = changes[f"p_{i}"][name] - changes[f"p_{j}"][name]
    assert len(pairs) == 30
    result = {"timing": band(w, pairs)}
    for group, cuts in (("all", cfg.BREAKS), ("without8", (2, 4, 6, 10))):
        avg = {f: {name: np.mean([changes[f"{f}_{i}"][name] for i in cuts], axis=0)
                   for name in ("early", "middle", "late", "decline")}
               for f in cfg.FAMILIES}
        main = {f"{f}_{k}": a for f, vals in avg.items() for k, a in vals.items()}
        for f in ("r", "t"):
            main["p-"+f+"_decline"] = avg["p"]["decline"] - avg[f]["decline"]
        assert len(main) == 14
        result[group] = band(w, main)
    return result


def analyze(data):
    groups = {part: list(collect(data, part)) for part in cfg.GROUPS}
    groups["pooled"] = groups["fresh"] + groups["prior"]
    s = json.loads((data / "summary.json").read_text())
    return {k: compare(blocks, s[k]) for k, blocks in groups.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=cfg.DATA)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = analyze(args.data)
    output = args.data / "duration.json"
    if args.check:
        assert json.loads(output.read_text()) == result
        print("Timing and persistence contrasts reproduced")
    else:
        cfg.base.core.save(output, result)
