"""Encode the actual responses and isolated priority probes. CPU is sufficient."""
import argparse
import json
import re
from pathlib import Path

import numpy as np

import plan
from plan import ARMS, DRAWS, HERE, PILOT, pilot
from records import checked, answers, paths, probes


def clean(s):
    s = re.sub(r"\(\s*\d+\s+words?\s*\)\s*$", "", s, flags=re.I)
    return " ".join(s.replace("**", "").split())


def dataset(data):
    # axes: reply / probe, problem, draw, condition, stage
    return np.array([[[[list(map(clean, get(paths(b)[a, d]))) for a in ARMS]
                       for d in range(DRAWS)] for b in data.values()] for get in (answers, probes)])


def fingerprints(folder, data):
    return {k: (folder / (k + ".sha256")).read_text().strip() for k in data}


def encode(texts, location, meta):
    import torch
    from transformers import AutoModel, AutoTokenizer
    for name, digest in meta["sha256"].items():
        assert pilot.sha((location/name).read_bytes()) == digest, name
    tok = AutoTokenizer.from_pretrained(location, local_files_only=True)
    mdl = AutoModel.from_pretrained(location, local_files_only=True).eval().cpu()
    unique, lookup = np.unique(texts.reshape(-1), return_inverse=True)
    order = np.argsort([len(x) for x in unique], kind="stable")
    mat = np.empty((len(unique), mdl.config.hidden_size), np.float32)
    longest, truncated = 0, 0
    with torch.inference_mode():
        for start in range(0, len(unique), 64):
            idx = order[start:start+64]
            inp = tok(unique[idx].tolist(), padding=True, return_tensors="pt", verbose=False)
            lengths = inp["attention_mask"].sum(1)
            longest = max(longest, int(lengths.max()))
            truncated += int((lengths > 256).sum())
            inp = {k:v[:, :256] for k,v in inp.items()}
            out = mdl(**inp).last_hidden_state
            mask = inp["attention_mask"].unsqueeze(-1)
            mat[idx] = torch.nn.functional.normalize((out*mask).sum(1)/mask.sum(1), dim=-1).numpy()
    return mat[lookup].reshape(texts.shape+(-1,)), dict(unique=len(unique), longest=longest, truncated=truncated)


def load(folder, data):
    info = json.loads((folder/"embedding.json").read_text())
    assert info["parents"] == fingerprints(folder, data)
    assert info["encoder"] == json.loads((PILOT/"provenance.json").read_text())["encoder"]
    assert info["tasks"] == list(data) and info["arms"] == list(ARMS)
    f = folder / "embedding.npy"
    assert info["sha256"] == pilot.sha(f.read_bytes())
    arr = np.load(f, allow_pickle=False)
    assert arr.shape == (2, len(data), DRAWS, len(ARMS), 6, 384)
    assert np.max(np.abs(np.linalg.norm(arr, axis=-1)-1)) < .00001
    return arr.astype(float)


def main(folder, enc):
    data = checked(folder)
    meta = json.loads((PILOT/"provenance.json").read_text())["encoder"]
    arr, stats = encode(dataset(data), enc, meta)
    f = folder / "embedding.npy"
    np.save(f, arr, allow_pickle=False)
    pilot.save(folder/"embedding.json", dict(encoder=meta, tasks=list(data), arms=list(ARMS),
               parents=fingerprints(folder, data), sha256=pilot.sha(f.read_bytes()), **stats))
    print(stats, load(folder, data).shape)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=HERE/"data")
    parser.add_argument("--encoder", type=Path, required=True)
    args = parser.parse_args()
    main(args.folder, args.encoder)
