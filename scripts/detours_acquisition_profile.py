"""Summarize native effort and stopping at each model's acquisition milestone on the study GPU."""
import argparse
import fcntl
import os
from pathlib import Path
from detours.analysis import quantile,total
from detours.design import SPEC,schedule
from detours.registration import check_gate
from detours.runtime import CONFIG,DEVICE,gpu,restore,write
from detours.watch import watch

def describe(observations):
    lengths=[x["n_output"] for x in observations]
    return dict(n=len(lengths),eos=total(x["stop"]=="eos" for x in observations),
                cap=total(x["stop"]=="cap" for x in observations),tokens=total(lengths),
                p25=quantile(lengths,.25),median=quantile(lengths),p75=quantile(lengths,.75),
                maximum=int(quantile(lengths,1)),minimum=int(quantile(lengths,0)))

def main():
    p=argparse.ArgumentParser();p.add_argument("model",choices=SPEC["models"]);m=p.parse_args().model
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        gpu(CONFIG);check_gate()
        with watch("native-effort-"+m):
            vals=[restore("targets",r["id"]) for r in schedule("confirmation") if r["model"]==m]
            if len(vals)!=144 or any(z is None for z in vals):raise ValueError("Acquisition is incomplete")
            cuts={s:describe([r for r in vals if r["task"]["structure"]==s]) for s in SPEC["heldout"]}
            write("native-effort-"+m+".json",dict(model=m,device=str(DEVICE),structures=cuts,all=describe(vals)))
            print("NATIVE EFFORT",m,len(vals),flush=True)

if __name__=="__main__":main()
