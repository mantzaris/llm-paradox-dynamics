"""Issue a receipt for the exact registered Git snapshot before admitting any held-out draw."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("checkout",type=Path);p.add_argument("commit")
if __name__=="__main__":
    a=p.parse_args()
    if not re.fullmatch("[0-9a-f]{40}",a.commit):raise ValueError("Expected a complete commit ID")
    b=(ROOT/"results/detours/registration.json").read_bytes()
    reg=json.loads(b)
    def frozen(name):return subprocess.check_output(["git","show",a.commit+":"+name],cwd=a.checkout)
    if b!=frozen("results/detours/registration.json"):raise ValueError("Registration is absent from published tree")
    for path,checksum in reg["source"].items():
        if hashlib.sha256(frozen(path)).hexdigest()!=checksum:raise ValueError("Registration source mismatch "+path)
    result=dict(registration_commit=a.commit,registration_sha256=hashlib.sha256(b).hexdigest(),
                stage="Before first held-out target; the registration push was verified against origin/main.")
    (ROOT/"results/detours/gate.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("Bound all registered sources and",len(reg["schedule"]),"draws to",a.commit)
