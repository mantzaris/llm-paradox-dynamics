"""Score continuations with the original study's frozen recurrence detector."""
import re
from paradox_study import detect
from paradox_study.core import ROOT, as_json
from paradox_study.pilot import terminal


def calibration():
    """Threshold and window frozen by the original study's keyed calibration."""
    return as_json(ROOT / "results/manifests/calibration.json")["chosen"]


def normal(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def score(encoder, cal, cfg, row):
    """Detector outcomes for one generated continuation.

    The detector reads the model's own earlier work, any pasted copies and the continuation together,
    as the original fork analysis did, so a return to pre-cut text counts. Only alarms that fire inside
    the continuation are credited to the arm. `stuck` is the primary outcome: the budget ran out while
    the detector was still alarming within the last `tail_moves` moves, with no new checked milestone.
    """
    moves, sim = detect.prepare(encoder, dict(raw=row["text"], thinking=row["thinking"], model=row["model"],
                                              scenario=row["scenario"], answer=row["answer"]))
    alarms, productive = detect.evaluate(moves, sim, cal["threshold"], cal["window"])
    first = next((i for i, m in enumerate(moves) if m["start"] >= row["continuation_offset"]), len(moves))
    inside = [a for a in alarms if a["at"] >= first]
    revisits = [a for a in productive if a["at"] >= first]
    literal = sum(normal(moves[a["at"]]["text"]) == normal(moves[a["at"] - a["lag"]]["text"]) for a in inside)
    continuation = row["text"][row["continuation_offset"]:]
    final = continuation
    if row["thinking"] and row["model"] == "qwen":
        _, closed, final = continuation.partition("</think>")
        final = final if closed else ""
    decision = terminal(final, row["scenario"]["family"])
    tail = len(moves) - cfg["tail_moves"]
    return dict(id=row["id"], example=row["example"], structure=row["structure"], cell=row["cell"], arm=row["arm"],
                draw=row["draw"], depth=row["depth"], stop=row["stop"], n_output=row["n_output"],
                moves=len(moves) - first, alarms=len(inside), alarm=bool(inside), productive=bool(revisits),
                literal_alarms=literal, paraphrase_alarms=len(inside) - literal,
                first_alarm_move=inside[0]["at"] - first if inside else None,
                loop_end=max(moves[a["at"]]["end"] for a in inside) if inside else None,
                stuck=row["stop"] == "cap" and any(a["at"] >= tail for a in inside),
                cap=row["stop"] == "cap", decision=decision, valid=decision == row["answer"])
