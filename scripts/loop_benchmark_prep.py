"""Turn the three benchmark splits into the item files that loop_benchmark_run.py reads.

    python scripts/loop_benchmark_prep.py /path/to/bench

The folder must hold data/arc.parquet (ARC-Challenge, test split), data/winogrande.parquet (WinoGrande,
validation split) and data/logiqa.parquet (LogiQA, test split). It writes items/<task>.jsonl with one
item per line and marks a fixed random sample of 400 items per task for the generation modes. This is
the only script here that needs pandas and pyarrow.
"""
import collections
import hashlib
import json
import os
import random
import sys

SEED, GENERATED = 20261217, 400


def main(bench):
    import pandas as pd
    raw = {k: pd.read_parquet(f"{bench}/data/{k}.parquet") for k in ("arc", "winogrande", "logiqa")}
    for k, df in raw.items():
        print(k, df.shape, list(df.columns), "| sha256", hashlib.sha256(open(f"{bench}/data/{k}.parquet", "rb").read()).hexdigest())
    items = {"arc": [], "winogrande": [], "logiqa": []}
    for i, row in raw["arc"].iterrows():
        labels, texts = [str(x) for x in row["choices"]["label"]], [str(t) for t in row["choices"]["text"]]
        items["arc"].append(dict(id=f"arc-{row['id']}", task="arc", question=str(row["question"]), options=texts,
                                 answer=labels.index(str(row["answerKey"]))))
    for i, row in raw["winogrande"].iterrows():
        items["winogrande"].append(dict(id=f"winogrande-{i}", task="winogrande", sentence=str(row["sentence"]),
                                        options=[str(row["option1"]), str(row["option2"])], answer=int(row["answer"]) - 1))
    for i, row in raw["logiqa"].iterrows():
        items["logiqa"].append(dict(id=f"logiqa-{i}", task="logiqa", passage=str(row["context"]), question=str(row["query"]),
                                    options=[str(o) for o in row["options"]], answer=int(row["correct_option"])))
    os.makedirs(f"{bench}/items", exist_ok=True)
    for k, rows in items.items():
        assert len({r["id"] for r in rows}) == len(rows)
        pick = set(random.Random(f"{SEED}-{k}").sample(range(len(rows)), GENERATED))
        for j, r in enumerate(rows):
            r["gen"] = j in pick
        with open(f"{bench}/items/{k}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(k, "items", len(rows), "| generation sample", sum(r["gen"] for r in rows), "| options per item",
              dict(collections.Counter(len(r["options"]) for r in rows)), "| answer positions",
              dict(sorted(collections.Counter(r["answer"] for r in rows).items())),
              "| sha256", hashlib.sha256(open(f"{bench}/items/{k}.jsonl", "rb").read()).hexdigest())
    print("total items:", sum(len(v) for v in items.values()))


if __name__ == "__main__":
    main(sys.argv[1])
