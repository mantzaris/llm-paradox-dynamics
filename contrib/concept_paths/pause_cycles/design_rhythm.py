"""Three pauses on equally long paths, with a two-answer continuation at each pause."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "pause_timing"
sys.path.insert(0, str(OLD))
import design_timing as parent_study
from design_timing import base, parent, GROUPS, FAMILIES, LABELS, draws, batch_jobs, STARTS

DATA = HERE / "data"
ROUNDS = 30
BATCH = 4
GAPS = (6, 8)
CYCLING = tuple(f + str(n) for f in FAMILIES for n in GAPS)
MAIN = ("plain",) + CYCLING
ARMS = MAIN + tuple(a + "_" + str(i) for a in CYCLING for i in (1, 2, 3))


def limit(j):
    # Keeping long padded histories within the previous sampler's memory cap.
    return 112 if j < 16 else 96 if j < 20 else 84 if j < 25 else 70


def keys(part):
    return [(s, d, a) for s in STARTS for d in draws(part) for a in ARMS]


def cut(a, i):
    """Number of completed rounds at the start of pause i (one based)."""
    return (int(a[1]) + 2) * i - 2


def length(a):
    return ROUNDS if a in MAIN else cut(a, int(a[-1])) + 2


def start(a):
    return 0 if a in MAIN else length(a) - 2


def active(a, j):
    """Return zero-based intervention number or None for ordinary generation."""
    assert a in ARMS and 0 <= j < length(a)
    if a == "plain":
        return None
    n = int(a[1])
    period, off = divmod(j, n + 2)
    if off >= n and (a in MAIN or j < start(a)):
        return None
    return period * n + off


def direction(t, s, d, a, j):
    k = active(a, j)
    if k is None:
        return base.BASE
    return "hot" if a[0] == "t" else a[0] + "." + parent.bank(t, s, d)[k % 4]


def sources():
    files = ("PROTOCOL.md", "design_rhythm.py", "sample_rhythm.py", "../pause_timing/ratings.json",
             "../pause_timing/data/fresh/manifest.json", "../pause_timing/data/prior/manifest.json")
    return {p: base.core.sha((HERE/p).read_bytes()) for p in files} | {
        "../pause_timing/" + k: v for k, v in parent_study.sources().items()}


def provenance(part):
    return {t["id"]: (OLD/"data"/part/(t["id"]+".sha256")).read_text().strip() for t in GROUPS[part]}


def started(part, t):
    b = base.read(OLD/"data"/part, t["id"])
    assert b["task"] == t
    old = {(p["start"], p["draw"], p["arm"]): p["steps"] for p in b["paths"]}
    paths = []
    for s, d, a in keys(part):
        if a == "plain":
            first = old[s, d, "plain"]
            assert len(first) == 16
        elif a in CYCLING:
            first = old[s, d, a[0]+"_"+a[1]][:length(a+"_1")]
        elif a.endswith("_1"):
            first = old[s, d, a[0]+"_all"][start(a):length(a)]
        else:
            first = []
        assert all(r["action"] == direction(t, s, d, a, j)
                   for j, r in enumerate(first, start(a)))
        paths.append(dict(start=s, draw=d, arm=a, steps=list(first)))
    return dict(b, paths=paths)


def index(b):
    return {(p["start"], p["draw"], p["arm"]): p["steps"] for p in b["paths"]}


def history(table, s, d, a):
    if a in MAIN:
        return table[s, d, a]
    return table[s, d, a[:2]][:start(a)] + table[s, d, a]


def job(t, s, d, a, j, past):
    assert len(past) == j
    return ((t["id"], s, d), tuple(r["text"] for r in past), direction(t, s, d, a, j))


def pending(blocks, j):
    known, targets = {}, {}
    for b in blocks:
        table = index(b)
        for (s, d, a), steps in table.items():
            if j < start(a) or j >= length(a):
                continue
            past = history(table, s, d, a)[:j]
            k = job(b["task"], s, d, a, j, past)
            pos = j - start(a)
            if len(steps) > pos:
                assert known.setdefault(k, steps[pos]) == steps[pos]
            else:
                assert len(steps) == pos
                targets.setdefault(k, []).append(steps)
    return known, targets
