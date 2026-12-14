"""Print the small registration receipt after checking the pushed main commit and exact schedule."""
import hashlib
import json
from pathlib import Path
import subprocess

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    def git(*args):return subprocess.check_output(["git",*args],cwd=root)
    head=git("rev-parse","HEAD").decode().strip()
    upstream=git("ls-remote","origin","refs/heads/main").decode().split()[0]
    if git("branch","--show-current").decode().strip()!="main" or head!=upstream:
        raise ValueError("Expected a verified pushed main registration")
    base="results/revisit/"
    reg=git("show",head+":"+base+"registration.json")
    sched=git("show",head+":"+base+"confirmation-prompts.json")
    if hashlib.sha256(sched).hexdigest()!=json.loads(reg)["schedule_sha256"]:raise ValueError("Schedule digest mismatch")
    print(json.dumps(dict(commit=head,sha256=hashlib.sha256(reg).hexdigest()),sort_keys=True))
