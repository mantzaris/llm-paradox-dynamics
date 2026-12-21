"""Verify pinned model files using the pilot receipt. Fetch missing snapshots only on request."""
import argparse
import hashlib
import json
from pathlib import Path

from design import HERE, REV


def digest(path, git_blob=False):
    if git_blob:
        h = hashlib.sha1(f"blob {path.stat().st_size}\0".encode())
    else:
        h = hashlib.sha256()
    with path.open("rb") as src:
        while chunk := src.read(4 << 20):
            h.update(chunk)
    return h.hexdigest()


def snapshot(directory, name, rev, names, download):
    if directory:
        return directory
    from huggingface_hub import snapshot_download
    return Path(snapshot_download(repo_id=name, revision=rev, allow_patterns=names,
                                  local_files_only=not download))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--download", action="store_true", help="Allow network downloads to HF_HOME")
    p.add_argument("--model-dir", type=Path)
    p.add_argument("--encoder-dir", type=Path)
    args = p.parse_args()
    meta = json.loads((HERE / "pilot/provenance.json").read_text())
    q, m = meta["qwen"], meta["encoder"]
    assert q["sha"] == REV
    names = [f["rfilename"] for f in q["files"]]
    model = snapshot(args.model_dir, q["id"], q["sha"], names, args.download)
    for f in q["files"]:
        path = model / f["rfilename"]
        want = f["lfs"]["sha256"] if "lfs" in f else f["blobId"]
        if path.stat().st_size != f["size"] or digest(path, "lfs" not in f) != want:
            raise ValueError(f"Checkpoint mismatch: {path}")
    print(q["id"], len(names), "files verified")
    encoder = snapshot(args.encoder_dir, m["id"], m["revision"], list(m["sha256"]), args.download)
    for name, expected in m["sha256"].items():
        if digest(encoder / name) != expected:
            raise ValueError(f"Encoder mismatch: {name}")
    print(m["id"], len(m["sha256"]), "files verified")
