"""Verify the committed pilot in a clean, network-isolated Git archive."""
import argparse
from hashlib import sha256
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

PILOT = Path("pilots/decision_recovery")
INPUTS = (PILOT, Path("results/control_replay/priority-endpoints.json.gz"),
          Path("results/priority_clause/endpoints.json.gz"))
OUTPUTS = ("paired-outcomes.pdf", "report.tex", "report.pdf")

def rebuild(repo):
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    archive = subprocess.check_output(["git", "archive", sha, "--", *map(str, INPUTS)], cwd=repo)
    with tempfile.TemporaryDirectory(prefix="qwen-recovery-") as tmp:
        root = Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
            stream.extractall(root, filter="data")
        study = root / PILOT
        expected = {name: (study / name).read_bytes() for name in OUTPUTS}
        for name in OUTPUTS:
            (study / name).unlink()
        env = dict(os.environ, MPLCONFIGDIR=str(root / "mpl"), XDG_CACHE_HOME=str(root / "cache"),
                   PYTHONPYCACHEPREFIX=str(root / "pycache"), PYTHONNOUSERSITE="1", TZ="UTC")
        for script in ("verify.py", "report.py"):
            subprocess.run(["unshare", "-Urn", sys.executable, script], cwd=study, env=env, check=True)
        for name, original in expected.items():
            result = (study / name).read_bytes()
            if result != original:
                raise ValueError("Offline rebuild differs in " + name)
            print(sha256(result).hexdigest(), name)
    print("Rebuilt from committed evidence with networking disabled at", sha)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    rebuild(parser.parse_args().repo.resolve())
