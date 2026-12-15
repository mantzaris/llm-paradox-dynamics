"""Create a GPU-reduced interim search table from completed blinded ledgers."""
import argparse
import fcntl
import os
from pathlib import Path
from prerequisites.analysis import method_rates
from prerequisites.common import DEVICE, read, records, watch, write
def main():
    p=argparse.ArgumentParser();p.add_argument("split",choices=["archive","pilot","heldout"]);a=p.parse_args()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("checkpoint-"+a.split):
            z=read("review-"+a.split+".json.gz");rr={r["id"]:r for r in records(a.split)}
            tabs,diff,union=method_rates(a.split,rr,z)
            write("checkpoints/search-"+a.split+".json",dict(device=str(DEVICE),population=len(z["population"]),methods=tabs,differences=diff,union=union))
            print(a.split,len(z["population"]),{m:(v["all"]["leads"],v["all"]["outcomes"],v["equal"]["outcomes"]["verified"]) for m,v in tabs.items()},flush=True)
if __name__=="__main__":main()
