"""Audit literal prompt edits independently of generated trajectories and reviewer votes."""
import re
from .common import DIR, SPEC, as_json, sum_gpu, write
from .design import STRUCTURES, scenario

def inspect_wording():
    checks = []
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
                    final = scenario(STRUCTURES[sid], design["family"], side, edit)["prompt"]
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
    write("wording-fidelity.json", dict(checks=checks,
          interpretation="An exact copy of an existing scaffold sentence tests repeated wording. Interpret the sentence that was actually presented. All candidates retain their original identifiers for ranking and replay."))
