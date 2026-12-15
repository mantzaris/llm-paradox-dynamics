"""Cross-tabulate the two registered sibling probes for poor actions and priority overrides.

This descriptive display uses the registered first-action and probe grades verbatim.
It covers every model, source type, ranking, factual message and ranking instruction.
Each subgroup retains all nine pairs of right, wrong and unresolved probe grades.
"""
import argparse
import fcntl
import os
from pathlib import Path

from first_decision.analysis import count
from priority_study.design import check_registration, sha
from priority_study.runtime import load, monitor, save

GRADES = ("right", "wrong", "unresolved")
BAD = {"lower", "infeasible"}


def joint_grades(arms):
    owner = [arm["ownership"]["grade"] for arm in arms]
    priority = [arm["preference"]["grade"] for arm in arms]
    table = {
        a + "/" + b: count([x == a and y == b for x, y in zip(owner, priority)])
        for a in GRADES for b in GRADES
    }
    if sum(table.values()) != len(arms):
        raise ValueError("A sibling probe grade is missing")
    return table


def tabulate(split):
    summary = load("analysis-" + split + ".json.gz")["study"]
    assigned = load("assigned-" + split + ".json.gz")
    cells = {}
    for population, results in summary.items():
        model, kind = population.split("/")
        sources = [s for s in assigned if s["model"] == model and s["kind"] == kind]
        cells[population] = {}
        for comparison, contrast in results["comparisons"].items():
            ranking, instruction, _ = comparison.split("/")
            for message in ("neutral", "correction"):
                arm_key = "/".join((ranking, instruction, message))
                poor = [s["arms"][arm_key] for s in sources if s["arms"][arm_key]["decision"]["grade"] in BAD]
                table = joint_grades(poor)
                registered = contrast["arms"][message]
                if len(poor) != sum(registered["grades"][g] for g in BAD) or table["right/right"] != registered["bad_with_both_right"]["n"]:
                    raise ValueError("Poor-action count differs from the registered analysis")
                entry = {"poor_actions": table}
                if ranking == "alternative" and message == "correction":
                    ids = set(contrast["to_corrected"]["ids"])
                    overrides = [s["arms"][arm_key] for s in sources if s["id"] in ids]
                    if len(overrides) != contrast["to_corrected"]["n"]:
                        raise ValueError("Missing registered override")
                    entry["observed_overrides"] = joint_grades(overrides)
                cells[population][arm_key] = entry
    save("probe-patterns-" + split + ".json.gz", {
        "source_commit": os.environ["STUDY_SOURCE_COMMIT"],
        "script_sha256": sha(Path(__file__).read_bytes()),
        "cells": cells,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("pilot", "heldout"))
    split = parser.parse_args().split
    if split == "heldout":
        check_registration()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"]) / "research-gpu.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with monitor("probe-patterns-" + split):
            tabulate(split)
    print("CLOSED probe patterns", split, flush=True)
