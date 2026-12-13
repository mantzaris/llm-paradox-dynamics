"""Stream completed evidence shards and their registered supporting files to a coordinator."""
import gzip
import argparse
import json
from pathlib import Path
import sys
import tarfile

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--existing",type=Path)
    args=parser.parse_args()
    root=args.root.resolve()
    known=set()
    if args.existing:
        known=set(json.loads(gzip.decompress(args.existing.read_bytes())))
    include=[]
    for marker in sorted(root.glob("*/*.json.sha256")):
        raw=marker.with_suffix(".gz")
        include.extend([raw,marker])
        if marker.parent.name=="fit":
            fit=json.loads(gzip.decompress(raw.read_bytes()))
            if fit["status"]=="fit":
                include.extend(root/fit["archive"]/fn for fn in sorted(fit["files"]))
    include.extend(sorted((root/"sources").glob("*.tar.gz")))
    include.extend(sorted((root/"workloads").glob("*.json")))
    include.extend(sorted((root/"workloads").glob("*.log.gz")))
    with tarfile.open(fileobj=sys.stdout.buffer,mode="w|gz",compresslevel=2) as output:
        for p in include:
            name=p.relative_to(root).as_posix()
            if name not in known:output.add(p,arcname=name,recursive=False)

if __name__=="__main__":main()
