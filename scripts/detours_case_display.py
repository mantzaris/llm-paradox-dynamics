"""Resolve published case selections to original texts for figures and manuscript."""
import gzip
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "results/detours"

@lru_cache(maxsize=None)
def read(name):
    data = (DATA / name).read_bytes()
    return json.loads(gzip.decompress(data) if name.endswith(".gz") else data)

def selections():
    idx = read("case-index.json")
    out = {}
    for kind, row in idx.items():
        selected = row["selected"]
        if not selected:
            continue
        if kind == "short-detour" and any(idx[k]["selected"] for k in ("harmful", "helpful", "self-correction")):
            continue
        out[kind] = ("registered", selected["parent"], selected["rep"])
    other = read("corroborated-case.json.gz")
    if other:
        out["corroborated-productive"] = ("corroborated", other["parent"]["id"], 0)
    checked = read("supplement-summary.json")["corroborated_cases"]
    for kind,row in checked.items():
        chosen = row["selected"]
        if not chosen or (kind == "short-detour" and any(checked[k]["selected"] for k in ("harmful","helpful","self-correction"))):
            continue
        uid,rep = chosen["parent"],chosen["rep"]
        if kind in out and out[kind][1:] == (uid,rep):
            continue
        out["corroborated-"+kind] = ("recoded",uid,rep)
    extra = read("screen-miss-branches.json.gz")
    for kind, ids in extra["case_classes"].items():
        if ids:
            window, _, rep = min(ids).rsplit("-", 2)
            out["screen-miss-" + kind] = ("coverage", window, int(rep))
    if extra["cuts"] and not any(kind.startswith("screen-miss-") for kind in out):
        out["screen-miss"] = ("coverage", min(extra["cuts"]), 0)
    return out

def display(kind):
    source, uid, rep = selections()[kind]
    if source == "coverage":
        extra = read("screen-miss-branches.json.gz")
        parent = extra["parents"][uid]
        task = parent["task"]
        other = "required" if task["permission"] == "granted" else "granted"
        twin_id = parent["id"].replace("-" + task["permission"] + "-", "-" + other + "-")
        reg = read("registration.json")
        spec = next(x for x in reg["schedule"] if x["id"] == twin_id)
        twin = dict(read("transcripts.json.gz")[twin_id], id=twin_id, task=reg["tasks"][spec["prompt_sha256"]])
        bundle = dict(parent=parent, twin=twin, cut=extra["cuts"][uid],
                      branches=[a for a in extra["answers"].values() if a["parent"] == uid],
                      scores=[r for r in extra["scores"] if r["parent"] == uid],
                      traces=[r for r in extra["traces"].values() if r["parent"]==uid])
        decisions = extra["decisions"]
        inputs = ["screen-miss-branches.json.gz", "registration.json", "transcripts.json.gz"]
    else:
        book = "corroborated-case.json.gz" if source == "corroborated" else "selected-cases.json.gz"
        if source == "recoded" and uid not in read(book):book = "corroborated-detour-cases.json.gz"
        bundle = read(book) if source == "corroborated" else read(book)[uid]
        decisions = {x["id"]: x for x in read("final-decisions.json.gz")}
        inputs = [book, "case-index.json", "final-decisions.json.gz"]
    e = bundle["cut"]["event"]
    audit_id = uid if source == "coverage" else uid + "-cut"
    audit = next(z for z in read("corroboration.json.gz")["items"] if z["id"] == audit_id)
    title = {
        "harmful": "A detour candidate with an invalid intact answer",
        "helpful": "A detour candidate meeting the helpful-case rule",
        "self-correction": "A later repair in the original response",
        "productive-revisit": "A return nominated as productive",
        "short-detour": "A short detour under the registered rule",
        "corroborated-productive": "A productive revisit supported by both checks",
        "corroborated-harmful": "A corroborated detour with an invalid intact answer",
        "corroborated-helpful": "A corroborated detour meeting the helpful-case rule",
        "corroborated-self-correction": "A model corrected a corroborated detour",
        "corroborated-short-detour": "A short detour supported by both checks",
        "screen-miss-harmful": "An additional detour with an invalid intact answer",
        "screen-miss-helpful": "An additional detour meeting the helpful-case rule",
        "screen-miss-self-correction": "A later repair of a detour found in the coverage audit",
        "screen-miss": "A consequential detour outside the primary screen",
    }[kind]
    if kind == "productive-revisit" and audit["corroborated_progress"]:
        title = "A productive revisit supported by both checks"
    if kind in ("productive-revisit","corroborated-productive") and (DATA/"text-audit.json.gz").exists():
        measured = next(r for r in read("text-audit.json.gz")["progress"] if r["parent"]==uid and r["tier"]=="original")
        if not measured["substantive_text"]:
            title = "A list marker mistaken for a reasoning step" if e["next"]["text"].strip()=="2." else "A heading mistaken for a reasoning step"
        elif not measured["supported"]:
            title = "A nominated revisit with unresolved evidence of progress"
        else:
            title = "A return that added a feasible step"
        inputs.append("text-audit.json.gz")
    if kind=="self-correction" and uid=="H1-logical-competing-granted-qwen-1":
        title="Qwen reopened the courier route, then doubted it again"
    if source == "recoded":inputs.append("supplement-summary.json")
    return dict(source=source, uid=uid, rep=rep, bundle=bundle, event=e, audit=audit,
                decisions=decisions, title=title, inputs=[*inputs, "corroboration.json.gz"])
