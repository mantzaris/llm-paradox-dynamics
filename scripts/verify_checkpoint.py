"""Verify the returned GPU evidence before publishing a phase checkpoint."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
SPLIT_COUNTS = {
    "discovery": {"qwen": 182, "gemma": 170},
    "calibration": {"qwen": 16, "gemma": 16},
    "confirmation": {"qwen": 84, "gemma": 72},
    "train": {"qwen": 40},
    "posttraining_test": {"qwen": 24, "gemma": 24},
}


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def verify(stage, archive, record_batch=False):
    manifest = RESULTS / "manifests"
    config = read(ROOT / "configs/study.json")
    evidence = {}
    def load(group, uid):
        path = archive / group / (uid + ".json.gz")
        raw = path.read_bytes()
        sha = digest(raw)
        require(sha == path.with_suffix(".sha256").read_text().strip(), "Checksum " + str(path))
        row = json.loads(gzip.decompress(raw))
        require(row["id"] == uid and row["group"] == group, "Misidentified shard " + uid)
        if "raw" in row:
            require(digest(row["raw"].encode()) == row["raw_sha256"], "Raw text " + uid)
        if "tokens" in row:
            require(row["device"] == "cuda:0" and row["cache_tensors_checked"] > 0, "Residency " + uid)
            require(len(row["tokens"]) == row["n_output"] <= row["cap"], "Generation length " + uid)
            require(len(row["prefix"]) + row["cap"] <= config["context"], "Context limit " + uid)
            require(row["peak_reserved_bytes"] <= config["allocation_bytes"], "Allocation limit " + uid)
            require(row["model_revision"] == config["models"][row["model"]]["revision"], "Revision " + uid)
        evidence[group + "/" + uid] = sha
        return row
    def ids(group):
        return sorted(p.name[:-12] for p in (archive / group).glob("*.json.sha256"))
    batch = None
    if stage in ("entry-batch", "entry-family"):
        schedule = read(manifest / "confirmation-schedule.json")
        frozen = read(ROOT / "configs/frozen.json")
        encoded = json.dumps(schedule, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        require(digest(encoded) == frozen["confirmation_schedule_sha256"], "Registration changed")
        structures = sorted({r["structure"] for r in schedule})
        if stage == "entry-batch":
            structures = structures[:3]
        selected = [r for r in schedule if r["model"] == "qwen" and r["structure"] in structures]
        signatures = set()
        for planned in selected:
            row = load("trials", planned["id"])
            require(row["cap"] == planned["cap"] and row["answer"] == planned["answer"], "Registered condition")
            require(digest(row["scenario"]["prompt"].encode()) == planned["prompt_sha256"], "Registered prompt")
            signatures.add((row["parent_source_commit"], row["source_hash"]))
        expected = 48 if stage == "entry-batch" else SPLIT_COUNTS["confirmation"]["qwen"]
        require(len(selected) == expected and len(signatures) == 1, "Complete registered Qwen batch")
        commit, source = signatures.pop()
        batch = dict(phase=3, unit="registered confirmation trajectory", completed=len(selected),
                     planned=156, structures=structures, family="qwen", freeze_commit=commit,
                     worker_source_sha256=source, schedule_sha256=digest(encoded),
                     next="finish both native cohorts and dual automated review")
    elif stage == "fork-batch":
        frame = read(manifest / "fork-eligibility.json")["qwen"]
        parents = {p["parent"]:load("trials", p["parent"]) for p in frame["cuts"]}
        active = {(p["parent"], p["source"], p["depth"]) for p in frame["cuts"]}
        checked = set()
        for uid in ids("forks"):
            if "-qwen-" not in uid:
                continue
            row = load("forks", uid)
            parent = parents[row["parent"]]
            require(row["source_sha256"] == parent["raw_sha256"], "Branch parent content " + uid)
            require(row["prefix_sha256"] == digest(json.dumps(row["prefix"], separators=(",", ":")).encode()), "Prefix " + uid)
            if (row["parent"], row["source"], row["depth"]) in active and row["arm"] == "keep":
                checked.add((row["parent"], row["source"], row["depth"], row["rep"]))
        for parent, source, depth in active:
            for rep in range(2):
                if (parent, source, depth, rep) not in checked:
                    excluded = load("exclude-forks", f"{parent}-{source}-{depth}-keep")
                    require(excluded["reason"] == "context exceeds frozen horizon", "Unaccounted intact branch")
        batch = dict(phase=4, unit="generated branch response", completed=sum(k.startswith("forks/") for k in evidence),
                     planned=None, family="qwen", eligible_cuts=len(active), distinct_parents=len(parents),
                     next="finish Gemma prefix replays and both automated reviewers")
    split = {"device-profile": "discovery", "calibration": "calibration", "entry": "confirmation",
             "mine": "train", "test": "posttraining_test"}.get(stage)
    if stage=="first-review":
        finished=ids("reviews")
        qwen=[uid for uid in finished if uid.endswith("-qwen")]
        require(len(qwen)==384,"Incomplete first reviewer")
        for uid in qwen:
            reviewer=load("reviews",uid)
            native=load("trials",reviewer["parent"])
            require(native["split"] in ("discovery","calibration"),"Post-freeze data in first review")
            for window in reviewer["windows"].values():
                for vote in window["onset"]:
                    excerpt=vote["evidence"]
                    if excerpt:
                        require(native["raw"][excerpt["start"]:excerpt["end"]]==excerpt["text"],"Reviewer evidence offset")
        keyed=[uid for uid in ids("keyed-reviews") if uid.endswith("-qwen")]
        require(len(keyed)==64,"Incomplete keyed first reviewer")
        for uid in keyed:load("keyed-reviews",uid)
    if split:
        counts = {}
        selected = set()
        letters={"discovery":("D","Z"),"calibration":("K",),"confirmation":("C",),"train":("T",),"posttraining_test":("H",)}
        for uid in ids("trials"):
            if not uid.startswith(letters[split]):continue
            row = load("trials", uid)
            require(row["split"] == split,"Registered split "+uid)
            selected.add(uid)
            counts[row["model"]] = counts.get(row["model"], 0) + 1
        require(counts == SPLIT_COUNTS[split], "Incomplete native cohort " + str(counts))
    if stage == "device-profile":
        profile = read(manifest / "device-profile.json")
        for model in ("qwen", "gemma"):
            for key in ("long_id", "replay_id"):
                load("profiles", profile[model][key])
            require(profile[model]["classify_tokens"] == config["context"] - 1, "Judge stress length")
        require(profile["qwen"]["training_tokens"] >= 2 and profile["qwen"]["training_seconds"] > 0, "Training step")
    elif stage in ("calibration", "entry", "mine", "test"):
        cohort = set(selected)
        if stage == "calibration":
            cohort.update(uid for uid in ids("trials") if uid.startswith(("D","Z")))
        for uid in sorted(cohort):
            native = load("trials", uid)
            geom = load("detected", uid)
            for m in geom["moves"]:
                require(native["raw"][m["start"]:m["end"]] == m["text"], "Move offset " + uid)
            for model in ("qwen", "gemma"):
                judge = load("reviews", uid + "-" + model)
                require(judge["parent"] == uid and judge["revision"] == config["models"][model]["revision"], "Review linkage")
                require(judge["rubric_sha256"] == digest((ROOT / ("prompts/reviewer-" + model + ".txt")).read_text().strip().encode()), "Frozen rubric")
                vote_lists=[w["onset"] for w in judge["windows"].values()]+[judge["outcome"]]+list(judge["style"].values())
                for votes in vote_lists:
                    for vote in votes:
                        span=vote.get("evidence")
                        if span:
                            require(0<=span["start"]<span["end"]<=len(native["raw"]) and
                                    native["raw"][span["start"]:span["end"]]==span["text"],"Review excerpt "+uid)
        if stage in ("calibration","entry"):
            schedule = read(manifest / "confirmation-schedule.json")
            frozen = read(manifest / "frozen-design.json")
            b = json.dumps(schedule, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode()
            require(len(schedule) == len({r["id"] for r in schedule}) == 156, "Frozen denominator")
            require(digest(b) == frozen["confirmation_schedule_sha256"], "Confirmation schedule checksum")
            require(read(ROOT / "configs/frozen.json") == frozen, "Configuration copy")
            if stage == "entry":
                require(set(r["id"] for r in schedule) == selected, "Confirmation frame")
                for condition in schedule:
                    native=load("trials",condition["id"])
                    require(all(native[k]==condition[k] for k in ("structure","model","arm","cell","seed","cap","answer")),
                            "Registered generation settings "+native["id"])
                    require(digest(native["scenario"]["prompt"].encode())==condition["prompt_sha256"],
                            "Registered confirmation prompt "+native["id"])
        if stage=="calibration":
            enriched=read(RESULTS/"metrics/enriched-discovery.json")["records"]
            require(len(enriched)==16 and len({r["id"] for r in enriched})==16,"Discovery enrichment frame")
            for r in enriched:
                load("enriched",r["id"]);load("detected-enriched",r["id"])
                for model in ("qwen","gemma"):load("enriched-reviews",r["id"]+"-"+model)
    if stage == "forks":
        required = list(csv.DictReader((RESULTS / "metrics/forks.csv").open()))
        require(bool(required), "Empty fork generation")
        for r in required:
            row = load("forks", r["id"])
            require(row["parent"] == r["parent"] and row["raw_sha256"] == r["raw_sha256"], "Fork link")
            for m in ("qwen", "gemma"):
                load("quality-forks", r["id"] + "-" + m)
            load("dynamics-forks", r["id"])
    if stage == "mine":
        pairs=read(manifest / "training-pairs.json")
        for p in pairs["pairs"]:
            win,lose=[load(*p[k]) for k in ("chosen","rejected")]
            require(win["prefix"] == lose["prefix"] and win["split"] == lose["split"] == "train", "Training pair isolation")
            require(win["valid_key"] and not lose["valid_key"], "Preference key")
    if stage in ("recover","test","regularization"):
        members=read(manifest / "fits.json")
        require(len(members) in (12,21), "Missing fit dispositions")
        for fit in members:
            record=load("fit",fit["id"])
            if record["status"]=="fit":
                for file,meta in record["files"].items():
                    require(digest((archive / record["archive"] / file).read_bytes())==meta["sha256"], "Fit file " + fit["id"])
    if stage in ("test","regularization"):
        required=list(csv.DictReader((RESULTS/"metrics/evaluations.csv").open()))
        for r in required:
            load("evaluation",r["id"])
            for m in ("qwen","gemma"):
                load("quality-evaluation",r["id"]+"-"+m)
        require(len(required)>0,"Held-out set")
    # The digest identifies the exact set of integrity checks performed for this milestone.
    b=json.dumps(evidence,sort_keys=True,separators=(",",":")).encode()
    print(stage,"verified",len(evidence),"unique returned shards, SHA-256",digest(b))
    if record_batch:
        require(batch is not None, "Only a partial acquisition uses this receipt")
        receipt_path = manifest / "acquisition-batches.json"
        receipts = read(receipt_path) if receipt_path.exists() else {}
        receipts[stage] = dict(batch, verified_shards=len(evidence), verified_index_sha256=digest(b))
        receipt_path.write_text(json.dumps(receipts, indent=2, sort_keys=True) + "\n")
        ledger_path = manifest / "phase-ledger.json"
        ledger = read(ledger_path)
        previous = [r for r in ledger if r["phase"] == batch["phase"]]
        require(not previous or previous[0]["status"] == "in progress", "A later phase receipt already exists")
        updated = [r for r in ledger if r["phase"] != batch["phase"]]
        updated.append(dict(phase=batch["phase"], unit=batch["unit"], planned=batch["planned"], attempted=batch["completed"],
                            completed=batch["completed"], invalid=0, unresolved=None, eligible=None, status="in progress",
                            evidence="results/manifests/acquisition-batches.json", next=batch["next"]))
        ledger_path.write_text(json.dumps(sorted(updated, key=lambda r:r["phase"]), indent=2, sort_keys=True) + "\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("device-profile","first-review","calibration","entry-batch","entry-family","entry","fork-batch","forks","mine","recover","test","regularization"))
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--record-batch",action="store_true")
    a=p.parse_args()
    verify(a.stage,a.archive,a.record_batch)
