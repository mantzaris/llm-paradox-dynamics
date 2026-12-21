"""Fixed inputs and reporting units for the mid-reasoning pilot."""
from pathlib import Path
import json, hashlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REV = "1cfa9a7208912126459214e8b04321603b3df60c"
WEIGHTS = "2431e8c37f0a5e25b340f1a8459c791c3a79db278a5648cd05070261fc6f6ca1"
ARMS = ("base", "hot", "anneal", "random", "related", "unrelated", "resolved",
        "weak_loop", "matched", "init")
BASE, HOT, K, PULSE, CAP, ALPHA = .6, 1.1, 20, 64, 288, .4
PROFILES = {"pilot": (12, 4), "full": (50, 10), "smoke": (1, 2)}
SEED = 191226

def sha(data):
    return hashlib.sha256(data).hexdigest()

def save(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".partial")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    tmp.replace(path)

def tasks():
    result = []
    for line in (HERE / "tasks.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        key, goal, constraint, anchor, group, categories = line.split("|")
        assert len(categories.split(";")) == 4
        prompt = (f"{goal} {constraint} A colleague suggests we {anchor}. "
                  "Work through that suggestion first, then recommend a concrete plan. "
                  "Explain how it would work in practice. Keep your final answer under 120 words.")
        result.append(dict(id=key, goal=goal, constraint=constraint, anchor=anchor,
                           group=group, categories=categories.split(";"), prompt=prompt))
    assert len(set(t["id"] for t in result)) == len(result) == 50
    for i, task in enumerate(result):
        task["other"] = result[(i+6)%12 if i < 12 else 12 + (i-12+19)%38]["group"]
    return result

def aside(task, arm):
    if arm not in ("related", "unrelated", "resolved"):
        return ""
    who = task["other"] if arm == "unrelated" else task["group"]
    rule = "in fact" if arm == "resolved" else "do not"
    return (f"\n\n(A passing thought, separate from the task. One of the {who} advises "
            f"exactly those {who} who {rule} advise themselves.)\n\nBack to the original problem,")

def heat(arm, step):
    if arm == "hot":
        return HOT
    if arm == "anneal" and step < PULSE:
        return HOT + (BASE-HOT)*step/(PULSE-1)
    return BASE

def repeated(ids):
    """Exact-cycle and copied-16 diagnostics on generated text only."""
    grams = [tuple(ids[i:i+16]) for i in range(len(ids)-15)]
    period = next((j for j in range(4,193) if len(ids)>=64+j and ids[-64:]==ids[-64-j:-j]), None)
    return dict(period=period, copied=(len(grams)-len(set(grams)))/max(1,len(ids)))
