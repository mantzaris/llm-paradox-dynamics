"""Render a portable, network-free HTML reader from the verified pilot."""
import argparse
import json
from pathlib import Path

from analyze import annotations, key
from design import HERE
from evidence import read

# Additional representative excerpts for the side that stayed with the original method.
# Each quote must occur verbatim after token 64.
EXCERPTS = {
    ("traffic", 1, "hot"): "Use adaptive control systems with sensors to dynamically adjust timings based on real-time traffic.",
    ("traffic", 1, "resolved"): 'By synchronizing signals to create a "green wave," vehicles entering the campus would encounter fewer stops, reducing congestion.',
    ("orchard", 2, "hot"): "Adjust schedules based on weather forecasts, watering during cooler periods.",
    ("museum", 4, "related"): "Use a thematic flow, like a timeline or journey through industrial eras.",
    ("museum", 4, "resolved"): "Use a thematic flow, like a timeline or journey through industrial eras.",
    ("beach", 3, "hot"): "Partner with local businesses to affix signs on their structures for visibility.",
    ("beach", 3, "related"): "If signs alone aren’t enough, consider community-led clean-ups or educational campaigns.",
    ("software", 1, "anneal"): "Maybe only keep the most recent searches or a limited number of results.",
}


def export(folder):
    data = read(folder)
    marks = annotations(data, folder)
    view, checked = {}, set()
    for task, b in data.items():
        h = b["history"]
        entry = dict(prompt=h["task"]["prompt"], prefix=h["prefix"], cut=len(h["pre"]),
                     inserts=b["inserts"], draws={})
        for r in b["records"]:
            d, a = r["draw"]+1, r["arm"]
            m = marks[key(r)]
            quote = EXCERPTS.get((task, d, a), m["suffix_evidence"])
            if (task, d, a) in EXCERPTS:
                checked.add((task, d, a))
            assert quote in r["suffix"], (task, d, a)
            entry["draws"].setdefault(d, {})[a] = dict(
                bridge=r["bridge"], suffix=r["suffix"], stop=r["stop"], tokens=len(r["tokens"]),
                evidence=quote, early=m["bridge_evidence"], method=m["method"],
                note=m["note"], packet=m["packet"], tension=m["tension"])
        view[task] = entry
    assert checked == set(EXCERPTS)
    summary = json.loads((folder / "summary.json").read_text())
    return dict(tasks=view, counts=summary["direct"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    payload = json.dumps(export(HERE / "pilot"), ensure_ascii=False, separators=(",", ":"))
    template = (HERE / "reader.html").read_text()
    assert template.count("%%PAYLOAD%%") == 1
    args.out.write_text(template.replace("%%PAYLOAD%%", payload.replace("<", r"\u003c")))
    print(args.out)
