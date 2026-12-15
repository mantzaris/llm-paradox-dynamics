"""Verify the six historical studies against the requested seventh-study starting commit."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
START="4f97e708895d91a8dfada1b0d93b77d4bb9fc981"
DEST=ROOT/"results/priority/preservation.json"
def digest(data):return hashlib.sha256(data).hexdigest()
def manifest(repo):
    ids=subprocess.check_output(["git","ls-tree","-rz","--name-only",START,"--","results","figures"],cwd=repo).decode().split("\0")[:-1]
    def h(p):return digest(subprocess.check_output(["git","show",START+":"+p],cwd=repo))
    return dict(start=START,historical={p:h(p) for p in ids},previous_paper={p:h(p) for p in ("report.tex","references.bib","report.pdf")})
def verify(repo=None):
    z=json.loads(DEST.read_bytes())
    if z["start"]!=START or repo and z!=manifest(repo):raise ValueError("Frozen six-study release changed")
    for p,h in z["historical"].items():
        if digest((ROOT/p).read_bytes())!=h:raise ValueError("Earlier figure or evidence changed: "+p)
    from rescue_report import compose
    if digest(compose().encode())!=z["previous_paper"]["report.tex"]:raise ValueError("Previous manuscript reconstruction changed")
    print("Verified",len(z["historical"]),"historical data and figure files and the complete six-study manuscript.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--record",action="store_true");a=p.parse_args()
    if a.record:
        if not a.git:raise ValueError("Starting checkout required")
        DEST.parent.mkdir(exist_ok=True,parents=True);DEST.write_text(json.dumps(manifest(a.git),sort_keys=True,indent=2)+"\n")
    verify(a.git)
