"""Verify a complete held-out reader pass against its immutable raw ballots."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results/detours"
GROUPS={"windows":"d2-confirmation-window","proof":"d3-confirmation-proof"}

def sha(data):return hashlib.sha256(data).hexdigest()
def verify(model,phase,archive,first=None):
    m=json.loads((OUT/"registration.json").read_bytes())
    entries=[];pairs=0;outside=0
    for row in m["schedule"][:first]:
        uid=row["id"]+"-"+model
        f=archive/GROUPS[phase]/(uid+".json.gz")
        marker=f.with_suffix(".sha256")
        if not marker.is_file():raise ValueError("Incomplete reader pass "+uid)
        data=f.read_bytes();checksum=sha(data)
        if checksum!=marker.read_text().strip():raise ValueError("Corrupt ballot "+uid)
        v=json.loads(gzip.decompress(data))
        if v["parent"]!=row["id"] or v["id"]!=uid or v["reviewer"]!=model or v["revision"]!=m["models"][model]["revision"]:
            raise ValueError("Reader identity "+uid)
        if v["device"]!="cuda:0" or v["memory"]["peak_reserved_bytes"]>30_000_000_000 or v["memory"]["device_used_bytes"]>32_000_000_000:
            raise ValueError("Reader device receipt "+uid)
        for pair in v["ballots"]:
            if len(pair)!=2:raise ValueError("Missing counterbalanced reading")
            a,b=pair
            if "order" in a and "order" in b:
                if a["order"]!=b["order"][::-1] or a["choice"] not in a["order"] or b["choice"] not in b["order"]:
                    raise ValueError("Unmatched option order "+uid)
            elif not all(x.get("reason")=="outside context" for x in pair if "order" not in x):
                raise ValueError("Missing ballot without a context receipt")
            if any("order" not in x for x in pair):outside+=1
            pairs+=1
        entries.append([uid,checksum])
    return dict(model=model,phase=phase,group=GROUPS[phase],parents=len(entries),paired_questions=pairs,
                pairs_with_context_limit=outside,ordered_raw_sha256=sha(json.dumps(entries,separators=(",",":")).encode()))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("phase",choices=GROUPS);p.add_argument("model",choices=["qwen","gemma"])
    p.add_argument("--first",type=int,choices=[144],help="Verify the first half of the registered schedule during a long pass")
    p.add_argument("--archive",type=Path,default=os.environ.get("STUDY_DATA_ROOT"));p.add_argument("--check",action="store_true")
    a=p.parse_args();mark=verify(a.model,a.phase,a.archive,a.first)
    suffix="-"+str(a.first) if a.first else ""
    dest=OUT/"review-checkpoints"/(a.phase+"-"+a.model+suffix+".json")
    if a.check:
        if json.loads(dest.read_bytes())!=mark:raise ValueError("Published reader pass mismatch")
    else:
        dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_suffix(".partial")
        tmp.write_text(json.dumps(mark,sort_keys=True,indent=2)+"\n");tmp.replace(dest)
    print("Verified",mark["parents"],a.model,a.phase,"reader records",mark["ordered_raw_sha256"])
