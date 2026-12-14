"""Audit literal prompt edits independently of generated trajectories and reviewer votes."""
import gzip
import re
from .common import DIR, SPEC, as_json, atomic, canonical, digest, restore, sum_gpu, write
from .design import STRUCTURES, scenario

def inspect_wording():
    checks = []
    prompts = []
    for round_number, structures in enumerate(SPEC["rounds"], 1):
        split = f"round{round_number}"
        for key, design in sorted(as_json(DIR/(split+"-prompts.json")).items()):
            edit = design["edit"]
            inherited = design.get("inherited")
            added = edit[len(inherited):].strip() if inherited and edit.startswith(inherited+" ") else edit
            sentences = re.findall(r"[^.!?\n]+[.!?]", added)
            copies = []
            for sid in structures:
                for side in SPEC["sides"]:
                    base = scenario(STRUCTURES[sid], design["family"], side, "")["prompt"]
                    actual = scenario(STRUCTURES[sid], design["family"], side, edit)
                    final = actual["prompt"]
                    draws = []
                    for model in SPEC["models"]:
                        for rep in range(SPEC["discover_seeds"]):
                            uid = "-".join((split, design["family"], design["feature"], sid, model, str(rep), side))
                            r = restore("responses", uid)
                            if not r or r["prompt"] != final or r["prompt_sha256"] != digest(final.encode()):
                                raise ValueError("Discovery prompt differs from the actual acquired response")
                            draws.append(dict(id=uid, model=model, seed=r["seed"]))
                    prompts.append(dict(split=split, candidate=key, structure=sid, side=side, prompt=final,
                                        sha256=digest(final.encode()), changed=actual["changed"], draws=draws))
                    for sentence in sentences:
                        phrase = sentence.strip()
                        if phrase in base:
                            a, b = final.index(phrase), final.rindex(phrase)
                            if a == b:
                                raise ValueError("Expected both original and appended occurrences")
                            copies.append(dict(structure=sid, side=side, text=phrase,
                                               spans=[[a, a+len(phrase)], [b, b+len(phrase)]]))
            checks.append(dict(split=split, candidate=key, added=added, paired_structures=structures,
                               repeated_scenarios=sum_gpu(1 for _ in copies), copies=copies))
    atomic(DIR/"discovery-prompts.json.gz", gzip.compress(canonical(prompts), compresslevel=9, mtime=0))
    write("wording-fidelity.json", dict(checks=checks,
          prompts_sha256=digest((DIR/"discovery-prompts.json.gz").read_bytes()),
          interpretation="An exact copy of an existing scaffold sentence tests repeated wording. Interpret the sentence that was actually presented. All candidates retain their original identifiers for ranking and replay."))
