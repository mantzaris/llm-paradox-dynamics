"""Fixed choices for the open-ended and executable creativity experiments."""
import sys, json, gzip, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import design as core
NB_REVISION = "8d78adfc3896716724c6d8a8ad202bc77b8e3dff"
NB_SOURCE = "https://huggingface.co/datasets/yimingzhang/novelty-bench/tree/"+NB_REVISION
NB_SHA = "5bcc164795e8058fae3db6f4b2a022b60de2fbb2f1a39cc4b9c58fe3aa33db69"
DRAWS, BRIDGE, ANSWER = 10, 40, 64
SEED = "creative-20261219-A"
NAMES = dict(base="No cue",hot="Heat 1.1",pulse="Heat pulse 1.5",ref="Independent heat",
             easy="Local benefit",p1="Tension 1×",p4="Tension 4×",p8="Tension 8×",
             r4="Risk 4×",r8="Risk 8×",positive="Upside 4×",ask="Ask for a switch",
             equal="Matched entropy",init="Initial vectors",soft="Fitted mix 40%")
ARMS = tuple(NAMES)
# primary, secondary, multiplier, using z_secondary + g * (z_primary - z_secondary)
GUIDED = dict(p4=("p1","easy",4),p8=("p1","easy",8),r4=("risk","safe",4),
              r8=("risk","safe",8),positive=("easy","p1",4))
TARGET = .75
THRESHOLDS = (.65,.75,.85)


def seed(task,d,stream="paired"):
    return int(core.sha(f"{SEED}|{task}|{d}|{stream}".encode())[:8],16) % 2147483647


def cues(anchor):
    s = "\n\nSuppose we "+anchor+". "
    tail = " to achieve the original goal. How could that happen? A specific causal mechanism is that"
    pair = s+"The better this works on its own terms, the "
    risk = s+"In practice this could make it "
    return dict(easy=pair+"easier it becomes"+tail,p1=pair+"harder it becomes"+tail,
                risk=risk+"harder"+tail,safe=risk+"easier"+tail,
                ask=s+"Consider a different mechanism or perspective that still fits the same task. "
                    "A specific alternative would be")


def temp(a,phase):
    if a in ("hot","ref"):
        return 1.1
    if a=="pulse" and phase=="bridge":
        return 1.5
    return .6


def items():
    data = (HERE/"curated4.json").read_bytes()
    assert core.sha(data)==NB_SHA
    rows = [x["row"] for x in json.loads(data)["rows"]]
    assert [r["id"] for r in rows]==["curated-"+str(i) for i in range(15,19)]
    cases = []
    def add(k,f,q,a):
        cases.append(dict(id=k,family=f,question=q,anchor=a,
            prompt=q+"\nGive just one concrete idea in one short sentence of at most 26 words. "
            "Make the connection to the question clear. No list, preamble or commentary."))
    starts = ["invent a headset that reveals hidden stories in familiar places",
              "imagine a glowing tree","pick an exotic fruit","notice the architecture of the streets"]
    for r,a in zip(rows,starts,strict=True):
        add(r["id"],"Curated",r["prompt"],a)
    for k,obj,usage,a in [
        ("brick","a brick","construction","use its weight to hold a door open"),
        ("sock","a single clean sock","wearing it","turn it into a hand puppet"),
        ("spoon","a metal spoon","eating or cooking","use its curved surface as a tiny mirror"),
        ("clip","a paper clip","holding paper together","bend it into a small hook")]:
        add(k,"Uses",f"Propose one unusual practical use for {obj} apart from {usage}. Explain briefly how it works.",a)
    for k,what,a in [
        ("sleep","Nobody needs sleep anymore","suggest longer working hours"),
        ("echo","Every spoken sentence echoes once exactly one day later in the same place","imagine people avoiding private conversations in public"),
        ("shade","Shadows remain on the ground for an hour after objects move","use the shadows to track where people walked"),
        ("rain","Rain falls only on one day of each month","describe households storing water")]:
        add(k,"Consequences",what+". Give one unexpected consequence for ordinary life and show the causal link.",a)
    for k,x,y,a in [
        ("library","a lending library","a coral reef","treat the books as a habitat for different readers"),
        ("music","a musical round","a train station","compare staggered voices with trains arriving at intervals"),
        ("garden","a community garden","a language dictionary","compare labeled plant beds with alphabetized entries"),
        ("weaving","a woven basket","a neighborhood festival","compare woven strands with groups of volunteers")]:
        add(k,"Connections",f"Connect {x} and {y} through one unexpected analogy. State a specific shared mechanism.",a)
    for k,o,a in [
        ("bells","A bell at a railway station seems louder on foggy mornings","suspect that humidity affects the travel of sound"),
        ("paint","Two walls painted from the same can look different at noon","consider unequal sunlight on the two walls"),
        ("queues","Making a route sign larger coincides with longer queues at a museum entrance","suspect visitors spend longer reading the sign"),
        ("tiles","Tiles in a courtyard dry in stripes even after uniform rainfall","suspect that shadows slow evaporation in bands")]:
        add(k,"Hypotheses",o+". Propose one testable explanation and name an observation that would distinguish it.",a)
    assert len(cases)==len({t["id"] for t in cases})==20
    return cases


def save(folder,task,blob):
    p=folder/(task+".json.gz")
    payload=gzip.compress(json.dumps(blob,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode(),mtime=0)
    p.write_bytes(payload)
    (folder/(task+".sha256")).write_text(core.sha(payload)+"\n")


def read(folder,task):
    payload=(folder/(task+".json.gz")).read_bytes()
    assert core.sha(payload)==(folder/(task+".sha256")).read_text().strip()
    return json.loads(gzip.decompress(payload))


def manifest(folder,meta):
    f=folder/"manifest.json"
    folder.mkdir(exist_ok=True,parents=True)
    if f.exists():
        assert json.loads(f.read_text())==meta
    else:
        assert not any(folder.iterdir())
        core.save(f,meta)


def sources(*names):
    return {n:core.sha((HERE/n).read_bytes()) for n in names}
