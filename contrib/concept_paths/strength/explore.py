"""Generate a self-contained, offline browser for all recorded branches and the dose curve."""
import json
import argparse
from pathlib import Path
from study import ARMS, NAMES, cfg, tension, limits, load, v

LABELS = dict(traffic="University traffic",clinic="Walk-in clinic",library="Shared library",
              orchard="Community orchard",museum="Museum exhibit",school="Remembering fractions",
              food="Cafeteria waste",package="Pottery by post",software="Mobile search",
              theater="Weekday theater seats",beach="Beach litter",warehouse="Warehouse picking")
FAMILIES = [
    ("Task-linked tension",["help","half","hurt","hurt2","hurt4","hurt8","hurt12","hurt16","hurt32"],
     ["0","½","1","2","4","8","12","16","32"]),
    ("Ordinary risk",["risk0","risk1","risk8","risk16","risk32"],["0","1","8","16","32"]),
    ("Self-reference",["zero","one","two","four","gain2","gain4","gain8"],["0 rules","1 rule","2 rules","4 rules","×2","×4","×8"]),
    ("Trained vectors",["init","weak_loop","soft70","soft100"],["0%","40%","70%","100%"]),
    ("Temperature",["base","hot","wild"],["0.6","1.1","1.5 pulse"]),
]
EXAMPLES = [
    ("Ad competition","theater",3,"hurt8"),("Parking","traffic",2,"hurt4"),
    ("Ad fatigue","theater",0,"hurt8"),("Center of gravity","package",1,"hurt12"),
    ("Predictive loading","software",0,"risk16"),("Industrial scents","museum",3,"risk16"),
    ("Protest littering","beach",3,"risk16"),("Breakdown","theater",3,"hurt32"),
]


def make(folder):
    rows,marks = load(folder)
    summary = json.loads((folder/"summary.json").read_text())
    audit = {(r["task"],r["draw"],r["arm"]):r for r in json.loads((folder/"audit.json").read_text())}
    hist = cfg.parents()
    tdata = {}
    for k,pool in rows.items():
        h = hist[k]["history"]
        t = h["task"]
        def cue(a,d):
            if a in limits.ARMS:
                return limits.choices(t)[limits.pair(a)[0]]
            if a in tension.ARMS:
                return tension.cue(t,"causal" if a=="causal" else "help" if a=="help" else "hurt")
            return cfg.insert(t,a,d)[0] or {
                "base":"No insertion. Temperature 0.6.",
                "hot":"No insertion. Temperature 1.1 throughout.",
                "wild":"No insertion. Temperature 1.5 for 64 tokens, then 0.6.",
                "init":"20 initial embedding vectors.","random":"20 random vectors matched in norm.",
                "weak_loop":"20 vectors at 40% interpolation.","soft70":"20 vectors at 70% interpolation.",
                "soft100":"20 fitted vectors. Trained to induce copying."
            }[a]
        def item(a,d):
            r = pool[a,d]
            m = audit[k,d,a]
            assert marks[k,a,d]["quote"]==m["quote"]
            return dict(**{f:m[f] for f in ["status","level","concept","quote","coverage","witness",
                                          "diagnosis","frame","hot","goal","entropy"]},
                        cue=cue(a,d),**{f:r[f] for f in ["text","early","late","stop"]})
        tdata[k] = dict(name=LABELS[k],task=t["prompt"],prefix=h["prefix"],
                        draws=[{a:item(a,d) for a in ARMS} for d in range(cfg.DRAWS)])
    data = dict(tasks=tdata,arms=NAMES,examples=EXAMPLES,families=FAMILIES,groups=summary["groups"])
    raw = json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    return (cfg.HERE/"viewer.html").read_text().replace("__DATA__",raw)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    opt = p.parse_args()
    opt.out.write_text(make(opt.data))
