"""Per-arm counts and structure-paired contrasts. The scenario structure is the independent unit."""
from collections import defaultdict
import torch

OUTCOMES = ("stuck", "alarm", "productive", "cap", "valid")
CONTRASTS = (("soft", "paste"), ("soft", "random"), ("soft", "none"), ("paste", "none"))


def counts(scores):
    table = {}
    for arm in sorted({s["arm"] for s in scores}):
        rows = [s for s in scores if s["arm"] == arm]
        alarms = sum(s["alarms"] for s in rows)
        table[arm] = dict(n=len(rows), **{k: sum(bool(s[k]) for s in rows) for k in OUTCOMES},
                          alarm_windows=alarms, literal_windows=sum(s["literal_alarms"] for s in rows),
                          literal_share=(sum(s["literal_alarms"] for s in rows) / alarms) if alarms else None,
                          mean_tokens=sum(s["n_output"] for s in rows) / max(1, len(rows)))
    return table


def contrast(scores, a, b, outcome, draws, seed):
    """Mean within-pair difference a - b, averaged inside each structure, structures weighted equally.

    A pair is the same example and draw under two arms, so it shares the history and decoding seed.
    The interval resamples whole structures. Fewer than two structures leaves it unidentified.
    """
    by = {(s["example"], s["draw"], s["arm"]): s for s in scores}
    groups = defaultdict(list)
    for (ex, draw, arm), s in by.items():
        if arm == a and (ex, draw, b) in by:
            groups[s["structure"]].append(float(bool(s[outcome])) - float(bool(by[(ex, draw, b)][outcome])))
    if not groups:
        return dict(a=a, b=b, outcome=outcome, pairs=0, structures=0, difference=None, interval=None)
    means = torch.tensor([sum(v) / len(v) for _, v in sorted(groups.items())], dtype=torch.float64)
    interval = None
    if len(means) > 1:
        g = torch.Generator().manual_seed(seed)
        picks = torch.randint(len(means), (draws, len(means)), generator=g)
        boot = means[picks].mean(1)
        interval = [float(torch.quantile(boot, 0.025)), float(torch.quantile(boot, 0.975))]
    return dict(a=a, b=b, outcome=outcome, pairs=sum(len(v) for v in groups.values()), structures=len(means),
                difference=float(means.mean()), interval=interval)


def excerpts(rows, scores, per_arm=2, width=600):
    """A few continuations per arm for reading, stuck ones first. Selection is by ID, not by hand."""
    verdict = {s["id"]: s for s in scores}
    out = []
    for arm in sorted({r["arm"] for r in rows}):
        ranked = sorted((r for r in rows if r["arm"] == arm), key=lambda r: (not verdict[r["id"]]["stuck"], r["id"]))
        for r in ranked[:per_arm]:
            out.append(dict(id=r["id"], arm=arm, stuck=verdict[r["id"]]["stuck"], stop=r["stop"],
                            continuation=r["text"][r["continuation_offset"]:][:width]))
    return out


def summarize(cfg, rows, scores, extra):
    arms = set(cfg["arms"])
    pairs = [(a, b) for a, b in CONTRASTS if a in arms and b in arms]
    return dict(config=cfg, primary_outcome="stuck", arms=counts(scores),
                contrasts=[contrast(scores, a, b, k, cfg["bootstrap"], cfg["seed"]) for a, b in pairs
                           for k in ("stuck", "alarm", "valid")],
                structures=len({s["structure"] for s in scores}), excerpts=excerpts(rows, scores), **extra)


def table(summary):
    """Plain-text table for the console and the run log."""
    lines = ["arm      n  stuck  alarm  revisit  cap  valid  literal  tokens"]
    for arm, c in summary["arms"].items():
        share = "   -" if c["literal_share"] is None else "%.2f" % c["literal_share"]
        lines.append("%-7s %3d  %5d  %5d  %7d  %3d  %5d  %7s  %6.0f" % (
            arm, c["n"], c["stuck"], c["alarm"], c["productive"], c["cap"], c["valid"], share, c["mean_tokens"]))
    for c in summary["contrasts"]:
        if c["outcome"] != "stuck" or c["difference"] is None:
            continue
        interval = "interval unidentified" if c["interval"] is None else "[%.2f, %.2f]" % tuple(c["interval"])
        lines.append("stuck %s - %s: %+.2f %s over %d structures, %d pairs" % (
            c["a"], c["b"], c["difference"], interval, c["structures"], c["pairs"]))
    return "\n".join(lines)
