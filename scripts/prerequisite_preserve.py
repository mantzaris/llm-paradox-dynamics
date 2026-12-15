"""Check every pre-study figure and result against its starting Git object."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
START="2ae4bce0111f6134d12f27b5f9b8eb342fc5b963"
MANIFEST=ROOT/"results/prerequisites/preservation.json"
def sha(b):return hashlib.sha256(b).hexdigest()
def stored(repo,ref):
    return subprocess.check_output(["git","show",ref],cwd=repo)
def proof(repo):
    files=subprocess.check_output(["git","ls-tree","-r","--name-only",START,"--","results","figures"],cwd=repo,text=True).splitlines()
    return dict(start=START,historical={p:sha(stored(repo,START+":"+p)) for p in files},
                previous_paper={p:sha(stored(repo,START+":"+p)) for p in ("report.tex","report.pdf","references.bib")})
def verify(repo=None):
    m=json.loads(MANIFEST.read_bytes())
    if m["start"]!=START or (repo and m!=proof(repo)):raise ValueError("Historical Git objects differ")
    for p,h in m["historical"].items():
        if sha((ROOT/p).read_bytes())!=h:raise ValueError("Changed historical artifact "+p)
    from detours_report import compose
    if sha(compose().encode())!=m["previous_paper"]["report.tex"]:raise ValueError("Prior three-study manuscript changed")
    print("Verified",len(m["historical"]),"historical files and the reconstructed complete prior manuscript")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--git",type=Path);a.add_argument("--record",action="store_true");v=a.parse_args()
    if v.record:
        if not v.git:raise ValueError("Specify the starting checkout")
        MANIFEST.parent.mkdir(parents=True,exist_ok=True);MANIFEST.write_text(json.dumps(proof(v.git),sort_keys=True,indent=2)+"\n")
    verify(v.git)
