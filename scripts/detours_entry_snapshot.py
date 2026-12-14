"""Publish the registered entry estimates while native passage replays are in progress."""
import fcntl
import hashlib
import os
from pathlib import Path
from detours.analysis import entry
from detours.registration import check_gate
from detours.runtime import CONFIG,DEVICE,OUT,gpu,write
from detours.watch import watch

def main():
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);check_gate();gpu(CONFIG)
        with watch("entry-snapshot"):
            _,_,rate=entry()
            names=("entry-confirmation.json.gz","attempts.json.gz","transcripts.json.gz")
            inputs={n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names}
            write("entry-snapshot.json",dict(device=str(DEVICE),entry=rate,inputs=inputs))
            print("ENTRY SNAPSHOT",rate["counts"],flush=True)
if __name__=="__main__":main()
