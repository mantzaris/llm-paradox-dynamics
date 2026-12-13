"""Account for every branch assignment at the selected confirmation cuts."""
from collections import Counter, defaultdict
import csv

from .core import ROOT, as_json, restore, rows, save_json
from .stats import nsum


def branch_coverage():
    from .analysis import ARMS
    design = as_json(ROOT / "configs/forks.json")
    frames = as_json(ROOT / "results/manifests/fork-eligibility.json")
    with (ROOT / "results/metrics/forks.csv").open() as stream:
        completed = {r["id"]: r for r in csv.DictReader(stream)}
    exclusions = {r["id"]: r["reason"] for group in ("exclude-forks", "exclude-fresh")
                  for r in rows(group) if r["split"] == "confirmation"}
    assigned = set()
    cells = defaultdict(list)
    for model, frame in frames.items():
        for cut in frame["cuts"]:
            parent, source, depth = (cut[k] for k in ("parent", "source", "depth"))
            slots = [(depth, arm, rep) for arm in ARMS for rep in range(design["tails"])]
            probe_depths = ("prompt", "pre", "early") if depth == "early" else ("deep",)
            slots += [(d, f"fact-{mode}-{holder}", 0) for d in probe_depths
                      for mode in ("recall", "apply") for holder in ("Noor", "Eli")]
            if depth == "early" and restore("trials", parent)["scenario"]["affective"]:
                slots += [(depth, "priority-" + priority, 0) for priority in ("public", "quiet")]
            for level, arm, rep in slots:
                base = f"{parent}-{source}-{level}-"
                uid = base + arm + "-" + str(rep)
                if uid in assigned:
                    raise ValueError("Duplicate scheduled branch " + uid)
                assigned.add(uid)
                result = completed.get(uid)
                if result:
                    reason = "completed" if result["edit_accepted"] == "True" else "semantic equivalence gate"
                else:
                    alternate = "fact-swap" if arm.startswith("fact-") else "fresh-work" if arm == "fresh" else arm
                    reason = exclusions.get(base + arm) or exclusions.get(base + alternate)
                    if reason is None:
                        raise ValueError("Branch lacks a completed response or registered exclusion " + uid)
                cells[model, source, level, arm].append((result is not None, reason))
    if not completed.keys() <= assigned:
        raise ValueError("Generated branch outside an eligible assignment")
    summary = []
    for (model, source, depth, arm), records in sorted(cells.items()):
        summary.append(dict(model=model, source=source, depth=depth, arm=arm, planned=len(records),
                            generated=nsum(hit for hit, _ in records),
                            eligible=nsum(reason == "completed" for _, reason in records),
                            disposition=dict(Counter(reason for _, reason in records))))
    totals = {k: nsum(r[k] for r in summary) for k in ("planned", "generated", "eligible")}
    result = dict(unit="branch assignment at a selected cut, including paired seeds and both fact values",
                  totals=totals, cells=summary)
    save_json(ROOT / "results/metrics/branch-coverage.json", result)
    return totals
