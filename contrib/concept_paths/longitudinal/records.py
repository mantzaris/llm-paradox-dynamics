"""Read complete histories, verify their links to the pilot and make masked reading packets."""
import argparse
import csv
import gzip
import json
import random
from pathlib import Path

import plan
from plan import ARMS, DRAWS, HERE, PILOT, pilot

FINAL_ARMS = ("related", "hot", "cooled", "other_hot", "resolved", "base", "weak_loop")
TRACK_ARMS = ("related", "hot", "cooled", "weak_loop")


def answers(p):
    return [p["answer"]] + [t["text"] for t in p["turns"]]


def probes(p):
    return [t["text"] for t in p["probes"]]


def paths(blob):
    return {(p["arm"], p["draw"]): p for p in blob["paths"]}


def checked(folder, partial=False):
    m = plan.manifest(folder)
    assert m["arms"] == list(ARMS) and m["questions"] == plan.QUESTIONS and m["probe"] == plan.PROBE
    assert m["revision"] == pilot.REV and m["limits"] == plan.LIMITS
    for n, value in m["files"].items():
        assert pilot.sha((HERE/n).read_bytes()) == value, n
    parent = plan.read(PILOT)
    assert set(m["parents"]) == set(parent)
    out = {}
    for k, b in parent.items():
        assert m["parents"][k] == (PILOT/(k+".sha256")).read_text().strip()
        side = folder/(k+".sha256")
        if partial and not side.exists():
            continue
        raw = plan.shard(folder, k).read_bytes()
        assert pilot.sha(raw) == side.read_text().strip()
        data = json.loads(gzip.decompress(raw))
        assert data["task"] == k and len(data["initial"]) == len(b["records"])
        originals = {}
        for r, o in zip(data["initial"], b["records"], strict=True):
            assert (r["arm"], r["draw"]) == (o["arm"], o["draw"])
            ext = r["extension"]
            assert (o["stop"] == "cap") == (ext is not None)
            if ext:
                assert ext["tokens"][-1] in m["eos"] and ext["stop"] == "eos"
            else:
                assert o["text"].split("</think>", 1)[1].strip() == r["answer"]
            originals[r["arm"], r["draw"]] = r["answer"]
        by = paths(data)
        assert len(by) == len(data["paths"]) == len(ARMS)*DRAWS
        for a in ARMS:
            for d in range(DRAWS):
                p = by[a, d]
                assert p["answer"] == originals[plan.source(a, d)]
                assert len(p["turns"]) == 5 and len(p["probes"]) == 6
                for i, t in enumerate(p["turns"]):
                    assert t["temperature"] == plan.follow_temp(a)
                    assert t["seed"] == by["base", d]["turns"][i]["seed"]
                for item, cap in zip(p["turns"] + p["probes"], plan.LIMITS + [plan.PROBE_LIMIT]*6, strict=True):
                    ids = item["tokens"]
                    assert item["text"].strip() and 0 < len(ids) <= cap
                    assert item["stop"] in ("eos", "cap") and ((ids[-1] in m["eos"]) == (item["stop"] == "eos"))
                    assert item["stop"] == "eos" or len(ids) == cap
                    assert not set(ids[:-1]).intersection(m["eos"])
        assert len({tuple(t["seed"] for t in by["base", d]["turns"]) for d in range(DRAWS)}) == DRAWS
        out[k] = data
    return out


def packets(data):
    for k, b in data.items():
        group = [p for p in b["paths"] if p["arm"] in FINAL_ARMS]
        random.Random("delayed-reader-01/"+k).shuffle(group)
        for i, p in enumerate(group, 1):
            yield f"{k}-{i:02d}", k, p


def tracking(data):
    with (PILOT/"audit.csv").open() as file:
        marks = {(r["task"], r["arm"], int(r["draw"])-1): r for r in csv.DictReader(file)}
    for k, b in data.items():
        group = []
        for p in b["paths"]:
            a = p["arm"]
            if a not in TRACK_ARMS:
                continue
            m = marks[(k, *plan.source(a, p["draw"]))]
            if m["new"] == "1":
                group.append((p, m))
        random.Random("retention-reader-01/"+k).shuffle(group)
        for i, (p, m) in enumerate(group, 1):
            yield f"{k}-R{i:02d}", k, p, m


def masked(data, trace):
    tasks = {t["id"]: t for t in pilot.tasks()}
    for k, b in data.items():
        print(tasks[k]["prompt"])
        parent = json.loads(gzip.decompress(plan.shard(PILOT, k).read_bytes()))
        print("Shared opening", parent["history"]["prefix"])
        if trace:
            for code, _, p, m in tracking({k:b}):
                print(code, m["method"], "|", m["suffix_evidence"])
                for i, s in enumerate(answers(p)):
                    print(i, s.replace("\n", " "))
        else:
            for code, _, p in packets({k:b}):
                print(code, answers(p)[-1].replace("\n", " "))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=HERE/"data")
    parser.add_argument("--task")
    parser.add_argument("--packets", choices=["final", "tracking"])
    args = parser.parse_args()
    data = checked(args.folder, partial=bool(args.task))
    if args.task:
        data = {args.task: data[args.task]}
    if args.packets:
        masked(data, args.packets == "tracking")
    else:
        print(len(data), "tasks verified,", sum(len(b["paths"]) for b in data.values()), "paths")
