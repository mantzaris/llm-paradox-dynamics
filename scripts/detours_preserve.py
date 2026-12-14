"""Verify all earlier data and figures byte for byte, with or without a Git checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
START = "991be677b68f96d577a5ae934a1cc1e3c7144c0a"
MANIFEST = ROOT / "results/detours/preservation.json"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def historical(repo):
    files = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", START, "results", "figures"], cwd=repo, text=True).splitlines()
    files.extend(["scripts/manuscript.py", "scripts/revisit_report.py"])
    objects = {}
    for name in files:
        data = subprocess.check_output(["git", "show", START + ":" + name], cwd=repo)
        objects[name] = sha(data)
    return objects

def verify(repo=None):
    manifest = json.loads(MANIFEST.read_bytes())
    assert manifest["commit"] == START
    if repo is not None and historical(repo) != manifest["sha256"]:
        raise ValueError("Starting Git objects differ from the preservation inventory")
    for name, checksum in manifest["sha256"].items():
        if sha((ROOT / name).read_bytes()) != checksum:
            raise ValueError("Changed historical file " + name)
    return len(manifest["sha256"])

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", type=Path)
    parser.add_argument("--git", type=Path)
    args = parser.parse_args()
    if args.record:
        items = historical(args.record)
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(dict(commit=START, sha256=items), indent=2, sort_keys=True) + "\n")
    print("Verified", verify(args.git), "historical files against", START)
