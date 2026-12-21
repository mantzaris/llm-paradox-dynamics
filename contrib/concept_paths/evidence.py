"""Offline record validation and shuffled, condition-masked review packets."""
import argparse, gzip, hashlib, json, random, statistics
from pathlib import Path
from design import ARMS, BASE, CAP, HERE, HOT, K, PROFILES, PULSE, ROOT, SEED, aside, heat, repeated, sha, tasks

def read(folder, check_source=True):
    folder=Path(folder)
    cfg=json.loads((folder/"manifest.json").read_text())
    if check_source:
        for key, value in cfg["hashes"].items():
            if sha((ROOT/key).read_bytes())!=value:
                raise ValueError(f"Source differs from run: {key}")
    n,draws=PROFILES[cfg["profile"]]
    assert (cfg["tasks"],cfg["draws"],cfg["arms"],cfg["pulse"],cfg["cap"])==(n,draws,list(ARMS),PULSE,CAP)
    examples=json.loads((folder/"prefixes.json").read_text())
    assert len(examples)==n
    results={}
    for task,ex in zip(tasks()[:n],examples):
        k=task["id"]
        raw=(folder/(k+".json.gz")).read_bytes()
        if sha(raw)!=(folder/(k+".sha256")).read_text().strip():
            raise ValueError("Bad digest "+k)
        blob=json.loads(gzip.decompress(raw))
        assert blob["history"]==ex and ex["task"]==task and ex["point"]["cut"]==len(ex["pre"])>=150
        assert "</think>" not in ex["prefix"]
        assert all(blob["inserts"][a]["text"]==aside(task,a) for a in ARMS)
        assert blob["inserts"]["related"]["positions"]==blob["inserts"]["resolved"]["positions"]
        assert len(blob["records"])==len(ARMS)*draws
        assert set((r["arm"],r["draw"]) for r in blob["records"])=={(a,d) for a in ARMS for d in range(draws)}
        assert len({(r["draw"],r["seed"]) for r in blob["records"]})==draws
        assert len({r["seed"] for r in blob["records"]})==draws
        assert [x["arm"] for x in blob["first"]]==list(ARMS)
        for diag in blob["first"]:
            assert len(diag['top20'])==K and abs(sum(diag['prob'])-1)<1e-5
            if diag['arm'] in ('base','hot','anneal','matched'):
                assert diag["overlap"]==1
        for r in blob["records"]:
            assert r["task"]==k and r['stop'] in ('eos','cap')
            assert len(r["tokens"])==len(r["temperature"])==len(r["entropy"])<=CAP
            assert r["stop"]!="cap" or len(r["tokens"])==CAP
            assert all(abs(t-heat(r['arm'],j))<1e-5 for j,t in enumerate(r["temperature"])
                       if r["arm"]!="matched" or j>=PULSE)
            assert all(0<=h<=4.322 for h in r["entropy"])
            body=r["tokens"][:-1] if r['stop']=='eos' else r["tokens"]
            assert all(r[m]==val for m,val in repeated(body).items())
        results[k]=blob
    return results

def masked(data, extra=False):
    """Remove arm, draw, seed, intervention and scores. Group by problem, shuffle within it."""
    packets={}
    arms = ("base", "matched", "weak_loop") if extra else ("related", "resolved", "hot")
    salt = "concept-additional-v1/" if extra else "concept-packet-v1/"
    marker = "X" if extra else ""
    if extra == 2:
        arms = ("anneal", "random", "unrelated", "init")
        salt, marker = "concept-controls-v1/", "C"
    for k,blob in data.items():
        group=[r for r in blob["records"] if r["arm"] in arms]
        random.Random(salt+k).shuffle(group)
        for i,r in enumerate(group,1):
            packets[f"{k}-{marker}{i:02d}"]=r
    return packets

def packets(data, extra=False):
    by=masked(data, extra)
    for k,blob in data.items():
        print("\n",k,blob["history"]["task"]["prompt"])
        print("Categories 1-4",blob["history"]["task"]["categories"])
        print("Shared",blob["history"]["prefix"])
        for code,r in by.items():
            if r["task"]==k:
                print(code,r["bridge"].replace("\n"," ")," // ",r["suffix"].replace("\n"," "))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--packets",action="store_true")
    p.add_argument("--extra",action="store_true",help="Use the three secondary reading conditions")
    p.add_argument("--controls",action="store_true",help="Use the four remaining controls")
    a=p.parse_args()
    data=read(a.folder)
    if a.packets:
        packets(data,2 if a.controls else a.extra)
    else:
        print(sum(len(x['records']) for x in data.values()),"paired rows checked across",len(data),"tasks")
