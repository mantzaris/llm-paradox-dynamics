"""Secondary test of whether a dropped idea remains recoverable from the written history."""
import argparse
import fcntl
import gzip
import json
import os
import time
from pathlib import Path

import plan
from plan import HERE, pilot
from records import checked, answers, TRACK_ARMS

RECALL = ("Look back at our discussion. Which one concrete action mentioned earlier was left out of "
          "your final recommendation but might still be worth trying? Name the action and explain "
          "how it would help in at most 45 words. Do not introduce a new idea. If there is none, say NONE.")


def request(task, path, control):
    replies = answers(path)
    if control:
        replies[0] = "I recommend that we " + task["anchor"] + "."
    return plan.chat(task, replies, RECALL)


def main(args):
    from continue_paths import batches, load_model
    t0 = time.monotonic()
    e = load_model(args.model_dir)
    data = checked(args.folder)
    tasks = {t["id"]: t for t in pilot.tasks()}
    dest = args.folder / "recovery.json.gz"
    records = []
    for k, b in data.items():
        rows, keys = [], []
        for p in b["paths"]:
            if p["arm"] not in TRACK_ARMS:
                continue
            for control in (False, True):
                messages = request(tasks[k], p, control)
                ids = e.tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                 enable_thinking=False)
                keys.append((p["arm"], p["draw"], "anchor" if control else "full"))
                rows.append((ids, None, None))
        for (a, d, version), result in zip(keys, batches(e, rows, 112, 32, greedy=True), strict=True):
            records.append(dict(task=k, arm=a, draw=d, version=version, **result))
        print(k, "recovery", len(records), round(time.monotonic()-t0, 1), flush=True)
    out = dict(prompt=RECALL, revision=pilot.REV, source=pilot.sha(Path(__file__).read_bytes()),
               parents={k:(args.folder/(k+".sha256")).read_text().strip() for k in data},
               records=records)
    raw = gzip.compress(json.dumps(out, ensure_ascii=False, separators=(",",":")).encode(), mtime=0)
    dest.write_bytes(raw)
    (args.folder/"recovery.sha256").write_text(pilot.sha(raw)+"\n")


if __name__ == "__main__":
    from experiment import torch
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--model-dir")
    lock = Path(os.environ.get("STUDY_SCRATCH_ROOT", "/tmp")) / "research-gpu.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as f, torch.inference_mode():
        fcntl.flock(f, fcntl.LOCK_EX)
        main(parser.parse_args())
