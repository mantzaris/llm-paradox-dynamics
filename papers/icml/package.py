"""Pack only analysis scripts and scored observations for a double-blind supplement."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
FILES = ("README.md", "requirements.txt", "reproduce.py", "results.json",
         "tables.py", "figures.py", "test_analysis.py",
         "data/ideas.json.gz", "data/timing.json.gz", "data/cycles.json.gz", "data/tone.json.gz")


def package():
    destination = ROOT/"supplement.zip"
    with ZipFile(destination,"w") as out:
        for name in FILES:
            info = ZipInfo("analysis/"+name, (2026,12,20,0,0,0))
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            out.writestr(info,(ROOT/"analysis"/name).read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(destination) as check:
        assert check.testzip() is None
        assert len(check.namelist()) == len(FILES)
    print("Wrote",destination.name)


if __name__=="__main__":
    package()
