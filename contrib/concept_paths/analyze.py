"""Build auditable, paired summaries from the saved pilot without loading any model."""
import argparse
import csv
import gzip
import io
import math
import json
import random
from itertools import combinations
from pathlib import Path
from statistics import mean

from design import ARMS, HERE, PULSE, REV, SEED, sha
from evidence import masked, read

READ = ("related", "hot", "resolved", "base", "matched", "weak_loop", "anneal", "unrelated", "random", "init")
REPS = 10_000


def key(row):
    return row["task"], row["draw"], row["arm"]


def annotations(data, folder):
    """Verify every passage against the raw tokens' decoded text before revealing condition."""
    out = {}
    for extra, filename in [(False, "reading.json"), (True, "extra.json"), (2, "controls.json")]:
        ids = masked(data, extra)
        notes = json.loads((folder / filename).read_text())
        assert set(notes) == set(ids)
        for tag, r in ids.items():
            m = notes[tag]
            cat = m["category"]
            phrase, early = m["suffix_evidence"], m["bridge_evidence"]
            assert bool(phrase) == bool(cat) and (cat or not early)
            assert phrase in r["suffix"] and early in r["bridge"] and m["tension"] in r["text"], tag
            task = data[r["task"]]["history"]["task"]
            label = task["categories"][int(cat)-1] if cat in ("1", "2", "3", "4") else cat
            think = r["text"].partition("</think>")[0][len(r["bridge"]):]
            out[key(r)] = dict(packet=tag, method=label, new=int(bool(cat)),
                               both_windows=int(bool(early)),
                               in_reasoning=int(bool(phrase) and phrase in think),
                               borderline=int("borderline" in m["note"].lower()), **m)
    return out


def automated(data, folder):
    receipt = json.loads(gzip.decompress((folder / "ratings.json.gz").read_bytes()))
    assert receipt["model_revision"] == REV
    assert receipt["source"] == sha((HERE / "rate.py").read_bytes())
    assert receipt["shards"] == {k: (folder / (k+".sha256")).read_text().strip() for k in data}
    out = {}
    for name, ballot in receipt["ratings"].items():
        task, draw, arm = name.split("/")
        marks = {}
        for kind in ("early", "late", "constraint"):
            votes = ballot[kind]
            assert len(votes) == 2
            for v in votes:
                assert v["label"] == 1 + v["logits"].index(max(v["logits"]))
            a, b = [v["label"] for v in votes]
            marks[kind] = a if a == b else 0
        out[task, int(draw), arm] = dict(auto_new=int(1 <= marks["late"] <= 5),
              auto_agree=int(marks["late"] != 0), auto_same_method=int(1 <= marks["late"] <= 4
              and marks["late"] == marks["early"]), auto_observes=int(marks["constraint"] == 1),
              auto_conflict=int(marks["constraint"] == 2), **ballot["cosine"])
    return out


def comparison(a, b, data, scores, records, draws):
    counts = dict(a_only=0, b_only=0, both=0, neither=0, different_methods=0, identical_text=0)
    by_task = []
    only_a, only_b, common = 0, 0, 0
    js, overlap = [], []
    for task in data:
        # Pool the four draws to account for two arms finding the same idea on different draws.
        sets = [{scores[task, d, arm]["category"] for d in range(draws)} - {""} for arm in (a, b)]
        only_a += len(sets[0] - sets[1])
        only_b += len(sets[1] - sets[0])
        common += len(sets[0] & sets[1])
        first = data[task]["first"]
        p, q = [dict(zip(first[ARMS.index(arm)]["top20"], first[ARMS.index(arm)]["prob"]))
                for arm in (a, b)]
        overlap.append(len(p.keys() & q.keys()) / len(p))
        js.append(sum(v * math.log2(2*v / (v + other.get(i, 0))) / 2
                      for law, other in ((p, q), (q, p)) for i, v in law.items() if v))
        delta = 0
        for d in range(draws):
            ka, kb = (task, d, a), (task, d, b)
            x, y = scores[ka]["category"], scores[kb]["category"]
            counts["both" if x and y else "a_only" if x else "b_only" if y else "neither"] += 1
            counts["different_methods"] += int(bool(x and y and x != y))
            counts["identical_text"] += int(records[ka]["text"] == records[kb]["text"])
            delta += bool(x) - bool(y)
        by_task.append(delta)
    rng = random.Random(SEED)
    n = len(data)
    scale = 100 / (draws*n)
    boot = sorted(sum(rng.choices(by_task, k=n))*scale for _ in range(REPS))
    return dict(**counts, pooled_a_only=only_a, pooled_b_only=only_b, pooled_common=common,
                mean_first_overlap=round(mean(overlap), 6), mean_first_js=round(mean(js), 6),
                difference_pp=round(sum(by_task)*scale, 3),
                task_bootstrap_95_pp=[round(boot[i], 3) for i in (REPS//40, REPS*39//40-1)])


def mixed_budget(data, scores, draws):
    """Post hoc coverage if half the draws use heat, the rest use each tested arm."""
    out = {}
    for a in ARMS:
        totals = []
        for split in combinations(range(draws), draws//2):
            total = 0
            for t in data:
                methods = {scores[t, d, a if d in split else "hot"]["category"] for d in range(draws)}
                total += len(methods - {""})
            totals.append(total)
        out[a] = dict(mean=round(mean(totals), 6), by_split=totals)
    return out


def calculate(folder):
    data = read(folder)
    draws = len(next(iter(data.values()))["records"]) // len(ARMS)
    records = {key(r): r for b in data.values() for r in b["records"]}
    auto = automated(data, folder)
    scores = annotations(data, folder)
    assert set(auto) == set(records)
    assert set(scores) == {k for k in records if k[2] in READ}
    assert all(r["bridge"] + r["suffix"] == r["text"] for r in records.values())
    rows, diag, by_arm, by_task = [], {}, {}, {}
    for t in data:
        by_task[t] = {}
        for a in READ:
            marks = [scores[t, d, a] for d in range(draws)]
            by_task[t][a] = dict(new=sum(m["new"] for m in marks),
                unique=len({m["category"] for m in marks if m["new"]}))
    for a in ARMS:
        group = [k for k in records if k[2] == a]
        rs = [records[k] for k in group]
        first = [b["first"][ARMS.index(a)] for b in data.values()]
        diag[a] = dict(
            **{k: round(mean(x[k] for x in first), 6) for k in
               ("overlap", "sample_H", "sample_JS", "full_H", "full_JS")},
            **{s: sum(auto[k][s] for k in group) for s in
               ("auto_agree", "auto_new", "auto_same_method", "auto_observes", "auto_conflict")},
            **{s: round(mean(auto[k][s] for k in group), 6) for s in ("goal", "prefix", "diversity")},
            mean_bits_64=round(mean(mean(r["entropy"][:PULSE]) for r in rs), 6),
            capped=sum(r["stop"] == "cap" for r in rs),
            still_thinking=sum("</think>" not in r["text"] for r in rs),
            exact_cycles=sum(r["period"] is not None for r in rs),
            copied16=round(mean(r["copied"] for r in rs), 6))
        if a in READ:
            ms = [scores[k] for k in group]
            by_arm[a] = dict(n=len(ms), **{s: sum(m[s] for m in ms)
                for s in ("new", "both_windows", "in_reasoning", "borderline")},
                tensions=sum(bool(m["tension"]) for m in ms),
                clear_no_tension=sum(m["new"] and not m["borderline"] and not m["tension"] for m in ms),
                tasks_with_new=sum(v[a]["new"] > 0 for v in by_task.values()),
                distinct_task_methods=sum(v[a]["unique"] for v in by_task.values()))
        for k in group:
            r = records[k]
            rows.append(dict(task=k[0], draw=k[1]+1, arm=a, stop=r["stop"], tokens=len(r["tokens"]),
                             **scores.get(k, {}), **auto[k]))
    diffs = [abs(x-y) for k, r in records.items() if k[2] == "related"
             for x, y in zip(r["entropy"][:PULSE], records[k[0], k[1], "matched"]["entropy"][:PULSE])]
    pairs = {a+"-"+b: comparison(a, b, data, scores, records, draws)
             for a, b in [("related", b) for b in READ[1:]] +
             [("weak_loop", "base"), ("weak_loop", "init"), ("weak_loop", "hot")]}
    agree = [k for k in scores if auto[k]["auto_agree"]]
    copies = {}
    for k, mark in scores.items():
        same = copies.setdefault((k[0], records[k]["text"]), mark["category"])
        assert same == mark["category"], "Identical outputs received different categories"
    summary = dict(tasks=len(data), draws=draws, rows=len(records), distinct_texts=len(copies), direct=by_arm,
                   comparisons=pairs, by_task=by_task, diagnostics=diag,
                   half_hot=mixed_budget(data, scores, draws),
                   calibrated_steps=len(diffs), mean_abs_bits=round(mean(diffs), 6),
                   abs_error_over_0_1_bits=sum(e > .1 for e in diffs),
                   reviewed_with_stable_auto_category=len(agree),
                   stable_auto_binary_matches=sum(auto[k]["auto_new"] == scores[k]["new"] for k in agree),
                   bootstrap=dict(task_resamples=REPS, seed=SEED))
    table = io.StringIO()
    writer = csv.DictWriter(table, fieldnames=list(dict.fromkeys(f for row in rows for f in row)),
                            lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return {"summary.json": json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
            "audit.csv": table.getvalue()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, nargs="?", default=HERE / "pilot")
    p.add_argument("--check", action="store_true", help="Recompute both tables without writing")
    args = p.parse_args()
    for name, content in calculate(args.folder).items():
        path = args.folder / name
        if args.check:
            if path.read_text() != content:
                raise ValueError("Stale output: " + str(path))
            print("Verified", path)
        else:
            path.write_text(content)
            print("Saved", path)
