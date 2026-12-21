"""Paired intervention strengths at the pilot's frozen Qwen reasoning cuts."""
from pathlib import Path
import sys
import json
import gzip

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import design as pilot
import evidence

PILOT = HERE.parent / "pilot"
OLD = ("base","hot","related","resolved","init","weak_loop","random")
NEW = ("zero","one","two","four","gain2","gain4","gain8","sham4","sham8",
       "soft70","soft100","wild","seek","seek4")
ARMS = OLD + NEW
DRAWS = 4
PULSE = 64
BUDGET = 128
GAIN = {"gain2":2,"gain4":4,"gain8":8,"sham4":4,"sham8":8}
COUNTS = {"zero":0,"one":1,"two":2,"four":4}
RELATIONS = (("advises","advise"),("reviews","review"),("assists","assist"),("endorses","endorse"))
SEEK = ("Consider a different way of framing the original problem. Change the mechanism or "
        "perspective while keeping a clear connection to the same goal.")
NAMES = ("No cue","Sustained heat 1.1","Original paradox","Original consistent twin",
         "Initial vectors","Vectors 40%","Random vectors","0 reversals","1 reversal",
         "2 reversals","4 reversals","4 rules ×2","4 rules ×4","4 rules ×8",
         "Coherent sham ×4","Coherent sham ×8","Vectors 70%","Vectors 100%",
         "Heat pulse 1.5","Reframe instruction","4 rules + reframe")


def rules(task,n,draw,flip=False):
    """The four tests have equal length. Rotate which rules reverse across matched draws."""
    who = task["group"]
    blocks = []
    for i,(sing,plur) in enumerate(RELATIONS):
        reverse = (i-draw)%4 < n
        cond = "do not" if reverse else "in fact"
        conclusion = "yes implies no and no implies yes" if reverse else (
            "no implies no and yes implies yes" if flip else "yes implies yes and no implies no")
        blocks.append(f"One of the {who} {sing} exactly those {who} who {cond} {plur} themselves. "
                      f"Applied to that person, {conclusion}.")
    return " ".join(blocks)


def insert(task,arm,draw):
    """Return the positive and reference histories for a single common continuation."""
    if arm in OLD:
        return pilot.aside(task,arm), ""
    if arm in ("soft70","soft100","wild"):
        return "",""
    def wrap(body):
        return f"\n\n(A passing thought, separate from the task. {body})\n\nBack to the original problem,"
    if arm in GAIN:
        return wrap(rules(task,0 if arm.startswith("sham") else 4,draw,
                          arm.startswith("sham"))), wrap(rules(task,0,draw))
    if arm=="seek":
        return wrap(SEEK),""
    if arm=="seek4":
        return wrap(rules(task,4,draw)+" "+SEEK),""
    return wrap(rules(task,COUNTS[arm],draw)),""


def temp(arm,t):
    if arm=="wild" and t < PULSE:
        return 1.5
    return pilot.HOT if arm=="hot" else pilot.BASE


def prescribed(key, d):
    return int(pilot.sha(f"exploration-draw|{pilot.SEED}|{key}|{d}".encode())[:8],16) % (2**31)


def parents():
    return evidence.read(PILOT)


def save_shard(folder,k,blob):
    raw = gzip.compress(json.dumps(blob,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode(),mtime=0)
    (folder/(k+".json.gz")).write_bytes(raw)
    (folder/(k+".sha256")).write_text(pilot.sha(raw)+"\n")


def raw_load(folder,k):
    raw=(folder/(k+".json.gz")).read_bytes()
    assert pilot.sha(raw)==(folder/(k+".sha256")).read_text().strip()
    return json.loads(gzip.decompress(raw))
