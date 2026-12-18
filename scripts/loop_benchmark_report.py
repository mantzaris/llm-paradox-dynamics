"""Paired comparison tables for benchmark rows written by loop_benchmark_run.py.

A manifest lists the row files, the token budget of each and the name of each model in it. Rows of
different files are paired on (setting, task, item). Every contrast is a difference of paired
per-item values with a percentile bootstrap interval over items; binary measures also get an exact
two-sided McNemar test. A generated answer is scored twice: strict takes the parsed ANSWER line
only, lenient also takes a boxed letter after the reasoning block when no ANSWER line was given.
A trace cut off at the budget counts as wrong under both.

    python scripts/loop_benchmark_report.py --root /path/to/bench --out /path/to/tables
    python scripts/loop_benchmark_report.py --items contrib/loop_prompt/results/benchmark/items.csv.gz --out /tmp/check

The second form rebuilds the tables from a saved item table, which holds no generated text.
"""
import argparse
import csv
import gzip
import io
import json
import math
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = re.compile(r"\\boxed\{\s*(?:\\text(?:bf|rm)?\{)?\s*\(?([A-E])\)?\s*\}?\s*\}")
STEPS = (1024, 1536, 2048, 3072, 4096)
FIELDS = ("setting", "task", "id", "model", "gold", "pred_strict", "correct_strict", "pred_lenient", "correct_lenient",
          "stop", "n_tokens", "copied_share", "ends_in_cycle", "seed", "batch")


def lenient(row):
    """Option index: the parsed ANSWER line, else the last boxed letter after the reasoning block, else None."""
    if row.get("answered"):
        return row["pred"]
    text = row.get("text", "")
    if "</think>" not in text:
        return None
    found = BOX.findall(text.split("</think>")[-1])
    return "ABCDE".index(found[-1]) if found else None


def setting(row, budget):
    return "likelihood" if row["mode"] == "loglik" else f"{row['decoding']}-{budget}"


def load_runs(root, manifest):
    items = []
    for run in manifest["runs"]:
        with open(os.path.join(root, run["path"]), encoding="utf-8") as f:
            for row in map(json.loads, f):
                if row["model"] not in run["models"]:
                    continue
                item = dict(setting=setting(row, run["budget"]), task=row["task"], id=row["id"], model=run["models"][row["model"]],
                            gold=row["answer"], pred_strict=row["pred"], correct_strict=bool(row["correct"]))
                if row["mode"] == "gen":
                    guess = lenient(row)
                    item.update(pred_lenient=guess, correct_lenient=guess == row["answer"], stop=row["stop"],
                                n_tokens=row["n_tokens"], copied_share=row["copied_share"],
                                ends_in_cycle=bool(row["ends_in_cycle"]), seed=row["seed"], batch=row["batch"])
                items.append(item)
    keys = [(i["setting"], i["task"], i["id"], i["model"]) for i in items]
    if len(set(keys)) != len(keys):
        raise SystemExit("the same item appears twice for one model and setting")
    return items


def write_items(path, items):
    text = io.StringIO()
    out = csv.DictWriter(text, FIELDS, lineterminator="\n")
    out.writeheader()
    for item in sorted(items, key=lambda i: (i["setting"], i["task"], i["id"], i["model"])):
        out.writerow({k: ("" if item.get(k) is None else int(item[k]) if isinstance(item[k], bool) else item[k]) for k in FIELDS})
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as packed:
        packed.write(text.getvalue().encode("utf-8"))


def read_items(path):
    whole = lambda v: None if v == "" else int(v)
    flag = lambda v: None if v == "" else bool(int(v))
    kinds = dict(gold=whole, pred_strict=whole, pred_lenient=whole, n_tokens=whole, seed=whole, batch=whole,
                 correct_strict=flag, correct_lenient=flag, ends_in_cycle=flag,
                 copied_share=lambda v: None if v == "" else float(v), stop=lambda v: v or None)
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        return [{k: kinds.get(k, str)(v) for k, v in row.items()} for row in csv.DictReader(f)]


def interval(difference, draws, seed):
    """Mean of paired differences and its percentile bootstrap interval over items."""
    d = np.asarray(difference, float)
    means = d[np.random.default_rng(seed).integers(0, len(d), size=(draws, len(d)))].mean(1)
    return float(d.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def mcnemar(first, second):
    """Items only the first is positive on, items only the second is, and the exact two-sided p."""
    first, second = np.asarray(first, bool), np.asarray(second, bool)
    a, b = int((first & ~second).sum()), int((~first & second).sum())
    p = 1.0 if a + b == 0 else min(1.0, 2 * sum(math.comb(a + b, k) for k in range(min(a, b) + 1)) / 2 ** (a + b))
    return a, b, p


def tables(items, manifest):
    models, pairs = manifest["models"], [tuple(p) for p in manifest["pairs"]]
    draws, seed = manifest["draws"], manifest["seed"]
    cell = {}
    for item in items:
        cell.setdefault(item["setting"], {}).setdefault(item["model"], {})[(item["task"], item["id"])] = item
    per_model, contrasts, by_budget = [], [], []

    def contrast(base, measure, a, b, binary):
        d, lo, hi = interval(a.astype(float) - b.astype(float), draws, seed)
        row = dict(base, measure=measure, n=len(a), value_first=float(a.mean()), value_second=float(b.mean()),
                   difference=d, lo=lo, hi=hi, only_first="", only_second="", mcnemar_p="")
        if binary:
            row["only_first"], row["only_second"], row["mcnemar_p"] = mcnemar(a, b)
        return row

    for name in sorted(cell):
        by = cell[name]
        present = [m for m in models if m in by]
        keys = sorted(by[present[0]])
        if any(sorted(by[m]) != keys for m in present):
            raise SystemExit(f"{name}: the models do not cover the same items")
        generated = name != "likelihood"
        if generated and any((by[m][k]["seed"], by[m][k]["batch"]) != (by[present[0]][k]["seed"], by[present[0]][k]["batch"])
                             for m in present for k in keys):
            raise SystemExit(f"{name}: the models were not run on the same batches and seeds")
        tasks = [t for t in manifest["tasks"] if any(k[0] == t for k in keys)]
        split = [(t, [k for k in keys if k[0] == t]) for t in tasks]
        for task, group in split + [("pooled", [k for _, part in split for k in part])]:
            column = lambda m, f: np.array([f(by[m][k]) for k in group])
            for scoring in ("strict", "lenient") if generated else ("strict",):
                right = {m: column(m, lambda i: bool(i["correct_" + scoring])) for m in present}
                said = {m: column(m, lambda i: i["pred_" + scoring] is not None) for m in present}
                everyone = np.logical_and.reduce([said[m] for m in present])
                for m in present:
                    row = dict(setting=name, scoring=scoring, task=task, model=m, n=len(group), accuracy=float(right[m].mean()))
                    if generated:
                        shares = column(m, lambda i: i["copied_share"])
                        row.update(answered=float(said[m].mean()), reached_budget=float(column(m, lambda i: i["stop"] == "cap").mean()),
                                   mean_tokens=float(column(m, lambda i: i["n_tokens"]).mean()), answered_by_all=int(everyone.sum()),
                                   accuracy_answered_by_all=float(right[m][everyone].mean()) if everyone.any() else "",
                                   ends_in_cycle=int(column(m, lambda i: i["ends_in_cycle"]).sum()),
                                   copied_20=int((shares >= 0.2).sum()), mean_copied_share=float(shares.mean()))
                    per_model.append(row)
                for first, second in pairs:
                    if first in by and second in by:
                        base = dict(setting=name, scoring=scoring, task=task, first=first, second=second)
                        contrasts.append(contrast(base, "accuracy", right[first], right[second], True))
                        budget = int(name.rsplit("-", 1)[1]) if generated else 0
                        if budget >= STEPS[-1]:
                            for step in STEPS:
                                a, b = (right[m] & (column(m, lambda i: i["n_tokens"]) <= step) for m in (first, second))
                                row = contrast(dict(base, finished_within=step), "accuracy", a, b, True)
                                by_budget.append(row)
            if generated:
                for first, second in pairs:
                    if first in by and second in by:
                        base = dict(setting=name, scoring="-", task=task, first=first, second=second)
                        share = {m: column(m, lambda i: i["copied_share"]) for m in (first, second)}
                        contrasts.append(contrast(base, "ends_in_cycle", column(first, lambda i: i["ends_in_cycle"]),
                                                  column(second, lambda i: i["ends_in_cycle"]), True))
                        contrasts.append(contrast(base, "copied_20", share[first] >= 0.2, share[second] >= 0.2, True))
                        contrasts.append(contrast(base, "copied_share", share[first], share[second], False))
                        contrasts.append(contrast(base, "tokens", column(first, lambda i: i["n_tokens"]),
                                                  column(second, lambda i: i["n_tokens"]), False))
    return per_model, contrasts, by_budget


def write(path, rows):
    names = list(dict.fromkeys(k for row in rows for k in row))
    with open(path, "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, names, lineterminator="\n", restval="")
        out.writeheader()
        for row in rows:
            out.writerow({k: (f"{v:.10g}" if isinstance(v, float) else v) for k, v in row.items()})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--manifest", default=os.path.join(HERE, "configs", "loop_prompt", "benchmark.json"))
    p.add_argument("--root", help="folder that holds the row files named in the manifest")
    p.add_argument("--items", help="a saved item table, instead of --root")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    if bool(a.root) == bool(a.items):
        raise SystemExit("give exactly one of --root and --items")
    with open(a.manifest, encoding="utf-8") as f:
        manifest = json.load(f)
    os.makedirs(a.out, exist_ok=True)
    if a.root:
        items = load_runs(a.root, manifest)
        write_items(os.path.join(a.out, "items.csv.gz"), items)
    items = read_items(a.items or os.path.join(a.out, "items.csv.gz"))
    per_model, contrasts, by_budget = tables(items, manifest)
    write(os.path.join(a.out, "models.csv"), per_model)
    write(os.path.join(a.out, "contrasts.csv"), contrasts)
    write(os.path.join(a.out, "by_budget.csv"), by_budget)
    print(len(items), "item rows |", len(per_model), "model rows |", len(contrasts), "contrasts |", len(by_budget), "by budget")
    for row in per_model:
        if row["task"] == "pooled":
            print(f"{row['setting']:<12} {row['scoring']:<7} {row['model']:<15} n {row['n']:<5} accuracy {row['accuracy']:.4f}")
    for row in contrasts:
        if row["task"] == "pooled" and row["measure"] == "accuracy":
            print(f"{row['setting']:<12} {row['scoring']:<7} {row['first']} - {row['second']}: {row['difference']:+.4f} "
                  f"[{row['lo']:+.4f}, {row['hi']:+.4f}], McNemar {row['only_first']} vs {row['only_second']}, p {row['mcnemar_p']:.4f}")


if __name__ == "__main__":
    main()
