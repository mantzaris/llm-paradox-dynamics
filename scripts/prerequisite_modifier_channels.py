"""Apply the unchanged relative-clause audit using each answer's saved generation mode."""
import fcntl
import hashlib
import os
from pathlib import Path
import re

from prerequisite_modifier import construction, inspect, LEVELS
from prerequisites.analysis import counts, indicator
from prerequisites.common import read, records, restore, watch, write
from prerequisites.follow import action_items
from prerequisites.scope import precise

def run():
    legacy=read("modifier-results.json.gz");cal=read("modifier-calibration.json.gz")
    tables={}
    for split in ("archive","pilot","heldout"):
        rr={r["id"]:r for r in records(split)};events=read("outcomes-"+split+".json.gz")["episodes"]
        populations=[("branch","answers",read("replay-"+split+".json.gz")["answers"]),
                     ("explicit","repair-answers",read("explicit-repair-"+split+".json.gz")["answers"])]
        jobs=[("original-"+ep,rr[ev["parent"]],ev["event"],"original") for ep,ev in events.items()]
        for label,group,answers in populations:
            for key,a in answers.items():
                raw=restore(group,key);parent=rr[a["parent"]]
                if raw["raw"]!=a["raw"] or raw["final"]!=a["final"] or raw["thinking"] is not False:
                    raise ValueError("Missing original answer-only native generation mode")
                actual=dict(parent,id=key,parent=a["parent"],raw=a["raw"],final=a["final"],thinking=raw["thinking"],model=raw["model"])
                jobs.append((label+"-"+key,actual,events[a["episode"]]["event"],group))
        rows={};scanned={}
        for uid,r,w,group in jobs:
            seq,_=action_items(r);previous=legacy["splits"][split]["answers"][uid]["sentences"]
            if r["final"].strip() and not seq:raise ValueError("Nonempty final channel yielded no inspectable units")
            if group=="original" and len(seq)!=previous:raise ValueError("Original scientific interval changed")
            scanned[uid]=dict(sentences=len(seq),previous_sentences=previous,thinking=r["thinking"],group=group,parent=r.get("parent",r["id"]))
            t=r["task"];o=w["option"];c=w["condition"];asset=precise(r,w)
            for j,s in enumerate(seq):
                direction=construction(s["text"],t["aliases"][o],asset)
                if direction is None:continue
                if r["raw"][s["start"]:s["end"]]!=s["text"]:raise ValueError("Incorrect source span")
                hit=re.search(asset,s["text"],re.I)
                rows[uid+"-"+str(j)]=dict(source=uid,option=t["names"][o],resource=hit.group(0) if hit else t["conditions"][c]["name"],
                    required=t["conditions"][c]["requires"][o],direction=direction,span={k:s[k] for k in ("text","start","end")})
        inspect("relative-native-"+split,rows)
        for w in rows.values():
            w["verdict"]=("unresolved" if not cal["passed"] or not w["validated"] else "open" if w["required"] is None
                          else "right" if (w["direction"]=="needs")==w["required"] else "wrong")
        tables[split]=dict(answers=scanned,statements=rows,restored=indicator(scanned,lambda k:scanned[k]["sentences"]!=scanned[k]["previous_sentences"]),
                           counts=counts(rows,lambda k:rows[k]["verdict"],LEVELS))
    write("modifier-native-results.json.gz",dict(splits=tables,calibration_passed=cal["passed"],device="cuda:0"))
    print("NATIVE CHANNEL AUDIT",[(s,t["restored"],t["counts"]) for s,t in tables.items()],flush=True)
if __name__=="__main__":
    note=read("modifier-channel-repair.json")
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=note["code_sha256"]:raise ValueError("Unrecorded input-mode fix")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("modifier-native-channels"):run()
