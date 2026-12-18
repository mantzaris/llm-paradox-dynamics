"""Check every prior results/figures byte and the seven-study paper against a Git reference."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
ROOT=Path(__file__).resolve().parents[1]
BASE="21985784252fa47d7d1754a5a735de1c0e0f5780"
DEST=ROOT/"results/control_replay/preservation.json"
def digest(b):return hashlib.sha256(b).hexdigest()
def fingerprint(pairs):
    stream=json.dumps(sorted(pairs),ensure_ascii=False,separators=(",",":")).encode()
    return digest(stream)
def from_git(repo, reference=BASE):
    data=subprocess.check_output(["git","archive",reference,"--","results","figures","report.tex","report.pdf","references.bib"],cwd=repo)
    pairs=[];paper={}
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for m in tar:
            if not m.isfile():continue
            h=digest(tar.extractfile(m).read())
            if "/" in m.name:pairs.append((m.name,h))
            else:paper[m.name]=h
    return dict(baseline=reference,previous_paper=paper,files=len(pairs),tree_sha256=fingerprint(pairs),
                directories={d:sum(k.startswith(d+"/") for k,h in pairs) for d in ("figures","results")})
def check(repo=None):
    receipt=json.loads(DEST.read_bytes())
    if repo and receipt!=from_git(repo):raise ValueError("Historical record differs from Git")
    pairs=[]
    for d in ("results","figures"):
        for p in sorted((ROOT/d).rglob("*")):
            rel=p.relative_to(ROOT)
            if p.is_file() and rel.parts[1] not in ("control_replay","priority_clause","recovery_confirmation","prose_priority","prose_continuation"):
                pairs.append((str(rel),digest(p.read_bytes())))
    if (len(pairs),fingerprint(pairs))!=(receipt["files"],receipt["tree_sha256"]):
        raise ValueError("Historical evidence or figures changed")
    from priority_report import compose
    if digest(compose().encode())!=receipt["previous_paper"]["report.tex"]:
        raise ValueError("Previous seven-study manuscript reconstruction")
    print("Verified",len(pairs),"historical evidence and figure files and seven-study manuscript")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--record",action="store_true");a=p.parse_args()
    if a.record:
        value=from_git(a.git)
        DEST.parent.mkdir(parents=True,exist_ok=True)
        DEST.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")
    check(a.git)
