"""Verify or reconstruct the exact study source used by a registered worker."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_sources(source=None, destination=None):
    bundle = json.loads(gzip.decompress((ROOT / "results/manifests/runtime-sources.json.gz").read_bytes()))
    snapshots = bundle["snapshots"]
    if destination is not None:
        if source is None or destination.exists():
            raise ValueError("Reconstruction needs one source ID and a new destination directory")
    for key, manifest in snapshots.items():
        if source is not None and key != source:
            continue
        canonical = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        if digest(canonical) != key:
            raise ValueError("Invalid source manifest " + key)
        content = {}
        for path, sha in manifest.items():
            name = Path(path)
            if name.is_absolute() or ".." in name.parts or name.parts[0] not in ("src", "configs", "prompts"):
                raise ValueError("Invalid source path")
            blob = bundle["historical_text"].get(sha)
            raw = blob.encode() if blob is not None else (ROOT / bundle["tracked"][sha]).read_bytes()
            if digest(raw) != sha:
                raise ValueError("Invalid source blob " + sha)
            content[name] = raw
        if destination is not None:
            destination.mkdir(parents=True)
            for name, raw in content.items():
                path = destination / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
    if source is not None and source not in snapshots:
        raise KeyError("Unknown source ID " + source)
    return len(snapshots)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", nargs="?")
    p.add_argument("destination", nargs="?", type=Path)
    a = p.parse_args()
    count = verify_sources(a.source, a.destination)
    print("Verified source reconstruction", a.source or f"for all {count} registered snapshots")
