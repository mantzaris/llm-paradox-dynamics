"""Verify the complete eight-study release against its original Git content."""
import argparse
import json
from pathlib import Path
import sys
from control_replay_preserve import ROOT, digest, fingerprint, from_git
sys.path.insert(0,str(ROOT/"src"))
from priority_clause.design import BASE, OUT

def verify(repo=None):
    receipt=json.loads((OUT/"preservation.json").read_bytes())
    if repo and receipt!=from_git(repo,BASE):raise ValueError("Starting commit changed")
    pairs=[]
    for d in ("results","figures"):
        for p in (ROOT/d).rglob("*"):
            rel=p.relative_to(ROOT)
            if p.is_file() and rel.parts[1] not in ("priority_clause","recovery_confirmation","prose_priority","prose_continuation"):
                pairs.append((str(rel),digest(p.read_bytes())))
    if len(pairs)!=receipt["files"] or fingerprint(pairs)!=receipt["tree_sha256"]:
        raise ValueError("Historical evidence or figures changed")
    from control_replay_report import compose
    if digest(compose().encode())!=receipt["previous_paper"]["report.tex"]:raise ValueError("Eight-study manuscript differs")
    print("Verified",len(pairs),"earlier figure and evidence files and the eight-study manuscript")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--record",action="store_true");a=p.parse_args()
    if a.record:(OUT/"preservation.json").write_text(json.dumps(from_git(a.git,BASE),sort_keys=True,indent=2)+"\n")
    verify(a.git)
