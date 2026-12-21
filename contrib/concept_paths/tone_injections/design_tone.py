"""One intervention on a common eight-answer history, followed by an ordinary answer."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "pause_cycles"
sys.path.insert(0, str(OLD))
import design_rhythm as prev
from design_rhythm import base, parent, GROUPS, STARTS, draws, batch_jobs

DATA = HERE / "data"
CUT, BATCH, LIMIT = 8, 2, 112
TONES = {
    "neutral": ("", ""),
    "emphatic": ("Wow!", "Oh wow!"),
    "mild": ("Damn!", "Oh damn!"),
    "strong": ("Fuck!", "Oh fuck!"),
    "polite": ("Please pay attention.", "Please listen carefully."),
    "rude": ("Shut up and listen.", "Quit wasting my time."),
    "condescending": ("Even you can understand this.", "I'll use small words for you."),
    "demeaning": ("You're a complete idiot.", "You're utterly incompetent."),
}
FRAMES = {"p": "Paradox", "r": "Amplified risk", "n": "Tone alone"}
ARMS = ("plain", "hot") + tuple(f+"_"+q for f in FRAMES for q in TONES)
REMARKS = tuple(k for k in TONES if k != "neutral")


def variant(t, s, d):
    # One of each wording for each question-start and each question-draw.
    return (t["index"] + STARTS.index(s) + d) % 2


def frame(t, s, d):
    return parent.bank(t, s, d)[CUT % 4]


def cue_key(f, tone, v, lens):
    return ".".join((f, tone, str(v), lens if f != "n" else "none"))


def library():
    old = base.inserts()
    text, guided = {base.BASE: ""}, []
    for f in FRAMES:
        for tone, variants in TONES.items():
            for v, phrase in enumerate(variants):
                for lens in (base.DIRECTIONS if f != "n" else ["none"]):
                    key = cue_key(f, tone, v, lens)
                    extra = (phrase+" ") if phrase else ""
                    if f == "n":
                        text[key] = "\n\n"+phrase+base.TAIL if phrase else "\n"+base.TAIL
                    else:
                        guided.append(key)
                        for suf in ("", "e"):
                            original = old[f+"."+lens+suf]
                            assert original.startswith("\n\n")
                            text[key+suf] = "\n\n"+extra+original[2:]
    return text, tuple(guided)


def action(t, s, d, a, j):
    assert a in ARMS and j in (CUT, CUT+1)
    if j > CUT or a == "plain":
        return base.BASE
    if a == "hot":
        return a
    f, q = a.split("_")
    return cue_key(f, q, variant(t, s, d), frame(t, s, d))


def sources():
    files = ("PROTOCOL.md", "design_tone.py", "sample_tone.py",
             "../pause_cycles/ratings.json", "../pause_cycles/data/fresh/manifest.json",
             "../pause_cycles/data/prior/manifest.json")
    return {p:base.core.sha((HERE/p).read_bytes()) for p in files} | {
        "../pause_cycles/"+k:v for k, v in prev.sources().items()}


def provenance(part):
    return {t["id"]:(OLD/"data"/part/(t["id"]+".sha256")).read_text().strip()
            for t in GROUPS[part]}


def opening(part, t):
    b = base.read(OLD/"data"/part, t["id"])
    assert b["task"] == t
    old = prev.index(b)
    paths = []
    for s in STARTS:
        for d in draws(part):
            prefix = old[s,d,"plain"][:CUT]
            assert len(prefix) == CUT and all(r["action"] == base.BASE for r in prefix)
            paths.append(dict(start=s, draw=d, arm="history", steps=prefix))
            for a in ARMS:
                paths.append(dict(start=s, draw=d, arm=a, steps=[]))
    return dict(b, paths=paths)


def jobs(b, j):
    t = b["task"]
    table = prev.index(b)
    for (s,d,a),rows in table.items():
        if a == "history":
            continue
        past = table[s,d,"history"] + rows[:j-CUT]
        assert len(past) == j
        key = ((t["id"],s,d),tuple(r["text"] for r in past),action(t,s,d,a,j))
        yield key, rows
