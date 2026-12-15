"""Create a GPU-reduced interim search table from completed blinded ledgers."""
import argparse
import fcntl
import os
from pathlib import Path
from prerequisites.analysis import branch_metrics, method_rates
from prerequisites.common import DEVICE, read, records, watch, write
def main():
    p=argparse.ArgumentParser();p.add_argument("split",choices=["archive","pilot","heldout"]);p.add_argument("--forward",action="store_true");a=p.parse_args()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch(("checkpoint-forward-" if a.forward else "checkpoint-")+a.split):
            z=read("review-"+a.split+".json.gz");rr={r["id"]:r for r in records(a.split)}
            if a.forward:
                ep=read("outcomes-"+a.split+".json.gz")["episodes"];rep=read("replay-"+a.split+".json.gz")
                b=branch_metrics(rep,ep,rr);write("checkpoints/forward-"+a.split+".json",dict(device=str(DEVICE),branching=b))
                print("Verified forward comparison",a.split,b["eligible"],len(b["pairs"]),"matched draws",flush=True);return
            tabs,diff,union=method_rates(a.split,rr,z)
            write("checkpoints/search-"+a.split+".json",dict(device=str(DEVICE),population=len(z["population"]),methods=tabs,differences=diff,union=union))
            print(a.split,len(z["population"]),{m:(v["all"]["leads"],v["all"]["outcomes"],v["equal"]["outcomes"]["verified"]) for m,v in tabs.items()},flush=True)
if __name__=="__main__":main()
