"""Token-level repetition in the scored continuations of a loop-prompt run. Post hoc: not in the frozen design.

The frozen detector compares reasoning moves up to three sentences apart, so it misses longer cycles.
This reads the generated tokens of every scored continuation from the archive and reports

copied_share    share of generated tokens that end a 16-token run already present in the history
                or earlier in the continuation
first_half, second_half    the same share within each half of the continuation
ends_in_cycle   the last 64 generated tokens equal the 64 tokens one period earlier, period 4 to 192

    export PYTHONPATH=src STUDY_DATA_ROOT=/path/to/the/run/archive
    python scripts/loop_posthoc_repeats.py results/loop_prompt/<tag>/scores.json repeats.csv
"""
import collections
import csv
import json
import sys

RUN, TAIL = 16, 64


def history(row, seed):
    """Tokens of the model's own work before the cut, plus the pasted copies in the paste arm."""
    cut = int(row["example"].rsplit("-c", 1)[1])
    span = seed["tokens"][cut - row["span_tokens"]:cut]
    return seed["tokens"][:cut] + (span * 3 if row["arm"] == "paste" else [])


def measures(before, tokens):
    full = before + tokens
    seen = set(tuple(full[i - RUN + 1:i + 1]) for i in range(RUN - 1, len(before)))
    flags = []
    for i in range(len(before), len(full)):
        gram = tuple(full[i - RUN + 1:i + 1])
        flags.append(gram in seen)
        seen.add(gram)
    half = len(flags) // 2
    period = next((p for p in range(4, 193) if len(tokens) >= TAIL + p and tokens[-TAIL:] == tokens[-TAIL - p:-p]), None)
    return dict(copied_share=sum(flags) / max(1, len(flags)), first_half=sum(flags[:half]) / max(1, half),
                second_half=sum(flags[half:]) / max(1, len(flags) - half), ends_in_cycle=period is not None, period=period)


def main(scores, out):
    from paradox_study.core import restore
    from loop_prompt.design import GROUPS
    with open(scores, encoding="utf-8") as f:
        scored = json.load(f)
    seeds, table = {}, []
    for s in scored:
        row = restore(GROUPS["gen"], s["id"])
        if row is None:
            raise SystemExit(f"no archived continuation for {s['id']}; is STUDY_DATA_ROOT the archive of this run?")
        if row["parent"] not in seeds:
            seeds[row["parent"]] = restore(GROUPS["seeds"], row["parent"])
        m = measures(history(row, seeds[row["parent"]]), row["tokens"])
        table.append(dict(id=s["id"], condition=s["arm"], structure=s["structure"], example=s["example"], draw=s["draw"],
                          depth=s["depth"], stuck=int(bool(s["stuck"])), alarm=int(bool(s["alarm"])), n_output=s["n_output"],
                          copied_share=round(m["copied_share"], 6), first_half=round(m["first_half"], 6),
                          second_half=round(m["second_half"], 6), ends_in_cycle=int(m["ends_in_cycle"]),
                          period="" if m["period"] is None else m["period"]))
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    by = collections.defaultdict(list)
    for t in table:
        by[t["condition"]].append(t)
    print("condition        n  stuck  alarm  cycle  copied>=0.5  mean copied  entered  entered then left")
    for name, rows in sorted(by.items()):
        entered = [t for t in rows if t["first_half"] >= 0.5]
        print(f"{name:<15} {len(rows):>3} {sum(t['stuck'] for t in rows):>6} {sum(t['alarm'] for t in rows):>6} "
              f"{sum(t['ends_in_cycle'] for t in rows):>6} {sum(t['copied_share'] >= 0.5 for t in rows):>12} "
              f"{sum(t['copied_share'] for t in rows) / len(rows):>12.3f} {len(entered):>8} {sum(t['second_half'] < 0.5 for t in entered):>18}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
