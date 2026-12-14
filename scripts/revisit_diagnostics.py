"""Count the first unmet requirement for each held-out response using closed, frozen verdicts."""
import fcntl
import os
from pathlib import Path
import torch
from revisit.common import CONFIG, DEVICE, DIR, as_json, digest, gpu, restore, write

LEVELS=("scheduled","nominated","four_supported","four_referents","no_first_progress_mark","certified")

def stages(verdict):
    candidates=verdict["candidates"]
    supported=[c for c in candidates if c["supported"]]
    linked=[c for c in supported if c["identified_referents"]]
    stable=[c for c in linked if not c["progress"]]
    certified=any(c["accepted"] for c in stable)
    if certified != (verdict["label"]=="verified"):
        raise ValueError("Diagnostic path does not reproduce the frozen endpoint")
    return [True,bool(candidates),bool(supported),bool(linked),bool(stable),certified]

def summarize(entries):
    levels=torch.tensor(entries,device=DEVICE,dtype=torch.int64).sum(dim=0)
    if (levels[1:]>levels[:-1]).any():raise ValueError("Diagnostic stages must be nested")
    return dict(counts=dict(zip(LEVELS,levels.tolist())),
                first_blocked=dict(zip(LEVELS[1:],(levels[:-1]-levels[1:]).tolist())))

def run():
    gpu(CONFIG)
    receipt=as_json(DIR/"confirmation-receipt.json")
    if digest((DIR/"registration.json").read_bytes())!=receipt["registration_sha256"]:
        raise ValueError("Expected the verified frozen registration")
    schedule=as_json(DIR/"confirmation-prompts.json")
    if len(schedule)!=receipt["replayed"]:raise ValueError("Unfinished held-out schedule")
    by_group={}
    detail=[]
    for trial in schedule:
        uid=trial["id"]
        verdict=restore("verdict-v2",uid)
        if not verdict:raise ValueError("Missing closed verdict "+uid)
        path=stages(verdict)
        for key in ("all",trial["family"]+"/"+trial["model"],"side/"+trial["side"]):
            by_group.setdefault(key,[]).append(path)
        detail.append(dict(id=uid,first_unmet=next((k for k,v in zip(LEVELS,path) if not v),None)))
    write("witness-diagnostics.json",dict(device=str(DEVICE),registration_sha256=receipt["registration_sha256"],
          levels=LEVELS,groups={k:summarize(v) for k,v in by_group.items()},attempts=detail,
          definition="Nested response counts retain any nominated window reaching each frozen requirement. A first failure at certification means no remaining window proved that relevant state was unchanged."))
    print("CLOSED diagnostics",flush=True)

if __name__=="__main__":
    lock=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lock.open("a") as stream:
        fcntl.flock(stream,fcntl.LOCK_EX)
        run()
