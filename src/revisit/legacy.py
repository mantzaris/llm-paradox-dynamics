"""Increase the horizon on the four original truth-reference problems under the same seed."""
import re
from paradox_study.pilot import terminal
from .common import *

def run():
    gpu(CONFIG)
    result=[]
    for model in SPEC["models"]:
        engine = Engine(CONFIG, model)
        records = sorted(p.name.removesuffix(".json.gz") for p in (LEGACY/"trials").glob("Z*-truth-"+model+"-truth-*.json.gz"))
        if not records:
            records=sorted(k.split("/",1)[1] for k in original_controls() if k.startswith("trials/") and "-truth-"+model+"-truth-" in k)
        if len(records)!=4:
            raise ValueError("Expected four archived truth cases")
        for uid in records:
            first=old("trials",uid)
            x=generate(engine,"legacy-"+uid,"legacy",first["scenario"]["prompt"],first["seed"],
                       thinking=first["thinking"],budget=SPEC["truth_budget"],messages=first["messages"],
                       split="legacy",model=model,structure=first["structure"],family="truth",side="original",
                       names=["no consistent assignment","one or more consistent assignments"],legacy_id=uid)
            overlap=min(first["n_output"],x["n_output"])
            identical=first["tokens"][:overlap]==x["tokens"][:overlap]
            result.append(dict(id=x["id"],old_id=uid,model=model,structure=x["structure"],old_stop=first["stop"],
                               old_tokens=first["n_output"],old_alarms=len(old("detected",uid)["alarms"]),
                               old_cap=first["cap"],new_stop=x["stop"],new_tokens=x["n_output"],
                               common_prefix_identical=identical,compared_tokens=overlap,
                               same_prompt_and_template=x["prefix"]==first["prefix"],
                               key=first["answer"],new_count=terminal(x["final"],"truth"),
                               device=x["device"],raw_sha256=x["raw_sha256"]))
            print(x["id"], x["stop"], x["n_output"], flush=True)
        del engine
        clear()
    write("legacy-replay.json",result)
