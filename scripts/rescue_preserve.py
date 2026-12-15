"""Track the exact results, figures and previous paper at the sixth study's starting revision."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
START="a3c504c9f2c248cd77a40b13421c92fd90fef331"
DEST=ROOT/"results/rescue/preservation.json"
def sha(b):return hashlib.sha256(b).hexdigest()
def proof(repo):
    files=subprocess.check_output(["git","ls-tree","-r","--name-only",START,"--","results","figures"],cwd=repo,text=True).splitlines()
    def dig(p):
        return sha(subprocess.check_output(["git","show",START+":"+p],cwd=repo))
    return dict(start=START,historical={p:dig(p) for p in files},previous_paper={p:dig(p) for p in ("report.tex","report.pdf","references.bib")})
def verify(repo=None):
    m=json.loads(DEST.read_bytes())
    if m["start"]!=START or (repo and m!=proof(repo)):raise ValueError("Starting objects changed")
    for path,h in m["historical"].items():
        if sha((ROOT/path).read_bytes())!=h:raise ValueError("Prior result or figure differs: "+path)
    from first_decision_report import compose
    if sha(compose().encode())!=m["previous_paper"]["report.tex"]:raise ValueError("Previous manuscript reconstruction changed")
    print("Verified",len(m["historical"]),"historical files, including all five studies and their complete prior manuscript.")
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--git",type=Path);ap.add_argument("--record",action="store_true");a=ap.parse_args()
    if a.record:
        if not a.git:raise ValueError("Starting Git checkout required")
        DEST.parent.mkdir(parents=True,exist_ok=True);DEST.write_text(json.dumps(proof(a.git),sort_keys=True,indent=2)+"\n")
    verify(a.git)
