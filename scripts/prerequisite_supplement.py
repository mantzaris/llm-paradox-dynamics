"""Tabulate the registered endpoints and actual device telemetry on the study GPU."""
import fcntl
import os
from pathlib import Path
from prerequisites.analysis import counts, indicator, tally
from prerequisites.common import CONFIG, DEVICE, OUT, SPEC, gpu, load, read, write

def summarize(split,study):
    parents=study["parents"]
    follow=[r for r in study["forward"] if not r["anchor"]]
    cohort=read("review-"+split+".json.gz")["population"]
    held=split!="archive"
    tasks=read("registration.json")
    if split=="archive":
        from prerequisites.common import records
        lookup={r["id"]:r for r in records(split)}
    else:
        lookup={k:dict(v,task=(tasks["pilot"][k] if split=="pilot" else None))
                for model in SPEC["models"] for k,v in read("targets-"+split+"-"+model+".json.gz").items()}
        if split=="heldout":
            for row in tasks["schedule"]:
                lookup[row["id"]]["task"]=tasks["tasks"][row["prompt_sha256"]]
    cls=("best","feasible-unranked","dominated","infeasible","delay","unresolved")
    states=("right","wrong","mixed","qualified","unexpressed","unresolved")
    f={}
    for group,rr in (("all",follow),*((m,[r for r in follow if r["model"]==m]) for m in SPEC["models"])):
        f[group]=dict(n=len(rr),after_correct=indicator(rr,lambda r:r["later"]["correct"]),
            after_wrong=indicator(rr,lambda r:r["later"]["contradicted"]),
            after_doubt=indicator(rr,lambda r:r["later"]["qualified_doubt"]),
            repeats_in_final=indicator(rr,lambda r:r["subsequent_final"]["contradicted"]),
            explanations=counts(rr,lambda r:r["final"]["label"],states),
            action=counts(rr,lambda r:r["quality"],cls),
            bad_explanation_feasible_unranked=indicator(rr,lambda r:r["final"]["contradicted"] and r["quality"]=="feasible-unranked"))
    mechanisms={}
    for p in cohort:mechanisms.setdefault(lookup[p]["task"]["structure"],[]).append(p)
    models={}
    for m in SPEC["models"]:
        ids=[p for p in cohort if lookup[p]["model"]==m]
        models[m]=dict(n=len(ids),verified=indicator(ids,lambda p:p in parents),
                       by_method={k:v["equal"]["by_model"][m]["verified"] for k,v in study["methods"].items()})
    by_structure={s:dict(n=len(ids),verified=indicator(ids,lambda p:p in parents),
                       models={m:indicator(ids,lambda p:p in parents and lookup[p]["model"]==m) for m in SPEC["models"]})
                  for s,ids in sorted(mechanisms.items())}
    out=dict(follow=f,models=models,structures=by_structure)
    if held:
        acts=read("outcomes-"+split+".json.gz")["actions"]
        out["actions_by_model"]={m:counts([p for p in cohort if lookup[p]["model"]==m],lambda p:acts[p]["quality"],cls) for m in SPEC["models"]}
    return out
def main():
    lock=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lock.open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX);gpu(CONFIG)
        stats=read("summary.json")
        rows=[load(p) for p in sorted((OUT/"telemetry").glob("*.json"))]
        finished=[r for r in rows if r.get("status")=="complete"]
        peak=max(r["peak_device_bytes"] for r in rows)
        if peak>SPEC["ceiling_bytes"]:raise ValueError("Device ceiling exceeded")
        supp={s:summarize(s,stats[s]) for s in ("archive","pilot","heldout")}
        supp["telemetry"]=dict(device=str(DEVICE),total_stages=len(rows),completed=len(finished),
            earliest_recorded=min(r["start"] for r in rows),latest_recorded=max(r["end"] for r in finished),
            sampled_stage_seconds=round(sum(r["end"]-r["start"] for r in finished),2),peak_device_bytes=peak,
            samples=tally(r["samples"] for r in rows),target_bytes=SPEC["allocation_bytes"],ceiling_bytes=SPEC["ceiling_bytes"])
        write("supplement.json",supp)
        print("Published episode, structure and device tables.",flush=True)
if __name__=="__main__":main()
