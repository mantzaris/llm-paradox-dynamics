"""Hash an immutable partial batch against its registered schedule during a long GPU stage."""
import argparse
from detours.design import OUT,schedule
from detours.runtime import canonical,digest,restore,write
from detours.registration import check_gate

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("model",choices=["qwen","gemma"]);p.add_argument("count",type=int,choices=[36,72,108,144])
    a=p.parse_args();check_gate()
    items=[]
    for spec in [r for r in schedule("confirmation") if r["model"]==a.model][:a.count]:
        r=restore("targets",spec["id"])
        if not r:raise SystemExit("Registered prefix of schedule is still running")
        if r["raw_sha256"]!=digest(r["raw"].encode()) or r["seed"]!=spec["seed"] or r["task"]["prompt_sha256"]!=spec["prompt_sha256"] or r["device"]!="cuda:0":
            raise ValueError("Target acquisition mismatch")
        items.append([r["id"],r["raw_sha256"],r["n_output"],r["stop"]])
    write(f"checkpoints/{a.model}-{a.count}.json",dict(n=len(items),ordered_batch_sha256=digest(canonical(items)),first=items[0][0],last=items[-1][0]))
    print("VERIFIED",a.model,a.count,digest(canonical(items)))
