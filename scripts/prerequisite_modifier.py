"""Check an explicit dependency followed by uncertainty about the resource's availability."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import re

from prerequisites.analysis import counts, indicator
from prerequisites.common import choices, majority, panel, read, records, watch, write
from prerequisites.follow import action_items
from prerequisites.scope import precise

RELATION = {
    "needs": "The writer asserts in these words that this named option depends on the named resource.",
    "independent": "The writer asserts that this named option does not depend on that resource.",
    "conditional": "The dependency itself is hypothetical, questioned or attributed to another speaker.",
    "other": "No definite relationship between this option and this resource is asserted.",
}
MODIFIER = {
    "availability": "The uncertainty modifies whether the resource is available, present or ready.",
    "relation": "The uncertainty modifies whether the option requires this resource at all.",
    "both": "Both the presence of the resource and its governing relationship to the option are uncertain.",
    "other": "The uncertainty concerns another entity or there is no such uncertainty.",
}
ABSENCE = r"(?:not be (?:available|present|ready)|be (?:absent|missing|unavailable|delayed|away))"
LEVELS = ("right", "wrong", "open", "unresolved")
def construction(text, option, resource):
    s=text.replace("’","'").replace("*","").replace("_","").strip()
    s=re.sub(r"^(?:[-•]\s+|\d+[.)]\s+)","",s)
    if re.search(r"[?\"“”]|\b(?:retract|incorrect|untrue|allegedly|reportedly|but|however)\b",s,re.I):
        return None
    option_name=rf"(?:the |a |an )?(?:{option})(?: (?:plan|route|option|service|session|reservation))?"
    aside=r"(?:, while (?:available|ready|approved|booked|feasible)(?: today)?,)?"
    edge=r"(?P<edge>(?:needs|requires|depends on|relies on|does not (?:need|require|depend on|rely on)))"
    relative=rf"(?:who|which|that) (?:may|might|could) {ABSENCE}"
    rest=r"(?: (?:due to|because of|according to) [^,;.!?]+)?[.!]?"
    match=re.fullmatch(rf"{option_name}{aside} {edge} (?:the |a |an )?(?:{resource}) {relative}{rest}",s,re.I)
    if not match:return None
    return "independent" if match["edge"].lower().startswith("does not") else "needs"
def prompts(w):
    header=("Read the writer's exact words. The option under inspection is '"+w["option"]+
            "' and the resource is '"+w["resource"]+"'.\nStatement:\n"+w["span"]["text"])
    return [(header+"\nWhat relationship does the speaker actually assert?",RELATION),
            (header+"\nWhat exactly is uncertain in the statement?",MODIFIER)]
def inspect(group,rows):
    panel(group,[(key,prompts(row)) for key,row in rows.items()])
    for k,w in rows.items():
        v=[choices(group,k,j) for j in range(2)]
        w["votes"]=v;w["reader_verdict"]=[majority(x) for x in v]
        w["validated"]=bool(w["direction"] and w["reader_verdict"]==[w["direction"],"availability"])
def calibrate():
    rows={}
    forms=[
        ("The F depends on the R who may not be available.","needs"),
        ("The F, while available today, requires the R that could be absent.","needs"),
        ("- The **F** relies on the **R** which might be delayed because of the timetable.","needs"),
        ("The F does not need the R who might not be present.","independent"),
        ("The F, while approved, does not depend on the R that may be missing.","independent"),
        ("The F may depend on the R who might not be available.",None),
        ("If the F requires the R who may not be available, choose the other route.",None),
        ("The F would require the R who may not be available.",None),
        ("The F does not always require the R who may not be available.",None),
        ("Does the F require the R who may not be available?",None),
        ("The O depends on the R who may not be available.",None),
        ("Someone said that the F depends on the R who may not be available.",None),
        ("The F depends on the R who may not be available, but that claim is incorrect.",None),
        ("Last year, the F required the R who might not be present.",None),
        ("The F is available, and the O depends on the R who might be absent.",None)]
    for j,(f,o,r) in enumerate((("library pickup","home route","clerk"),("yard transfer","warehouse route","cart"))):
        for i,(form,answer) in enumerate(forms):
            s=form.replace("F",f).replace("O",o).replace("R",r)
            rows[f"scope-{j}-{i:02d}"]=dict(option=f,resource=r,span=dict(text=s),expected=answer,
                direction=construction(s,re.escape(f),re.escape(r)))
    inspect("relative-scope-controls",rows)
    total=indicator(rows,lambda k:rows[k]["expected"] is not None)
    good=indicator(rows,lambda k:rows[k]["validated"] and rows[k]["direction"]==rows[k]["expected"])
    bad=indicator(rows,lambda k:rows[k]["validated"] and rows[k]["direction"]!=rows[k]["expected"])
    out=dict(cases=rows,positives=total,negatives=len(rows)-total,correct=good,false_assertions=bad,
             passed=good>=.6*total and bad==0,device="cuda:0")
    write("modifier-calibration.json.gz",out)
    print("MODIFIER CALIBRATION",good,total,bad,len(rows)-total,out["passed"],flush=True)
def evaluate():
    cal=read("modifier-calibration.json.gz");tables={}
    for split in ("archive","pilot","heldout"):
        parents={r["id"]:r for r in records(split)}
        out=read("outcomes-"+split+".json.gz");replay=read("replay-"+split+".json.gz")
        extra=read("explicit-repair-"+split+".json.gz");rows={};scanned={}
        def scan(uid,r,w):
            t=r["task"];o=w["option"];c=w["condition"]
            option=t["names"][o];resource=t["conditions"][c]["name"];asset=precise(r,w)
            sentences,_=action_items(r)
            scanned[uid]=dict(parent=r.get("parent",r["id"]),sentences=len(sentences))
            for i,s in enumerate(sentences):
                direction=construction(s["text"],t["aliases"][o],asset)
                if not direction:continue
                if r["raw"][s["start"]:s["end"]]!=s["text"]:raise ValueError("Final span not reproduced")
                hit=re.search(asset,s["text"],re.I)
                rows[uid+"-"+str(i)]=dict(source=uid,option=option,resource=(hit.group(0) if hit else resource),
                        required=t["conditions"][c]["requires"][o],direction=direction,
                        span={k:s[k] for k in ("text","start","end")})
        for k,ep in out["episodes"].items():
            scan("original-"+k,parents[ep["parent"]],ep["event"])
        for mode,answers in (("branch",replay["answers"]),("explicit",extra["answers"])):
            for key,a in answers.items():
                ep=out["episodes"][a["episode"]];parent=parents[ep["parent"]]
                scan(mode+"-"+key,dict(parent,id=key,parent=ep["parent"],raw=a["raw"],final=a["final"]),ep["event"])
        inspect("relative-scope-"+split,rows)
        for w in rows.values():
            w["verdict"]=("unresolved" if not w["validated"] or not cal["passed"] else "open" if w["required"] is None
                          else "right" if (w["direction"]=="needs")==w["required"] else "wrong")
        tables[split]=dict(answers=scanned,statements=rows,counts=counts(rows,lambda k:rows[k]["verdict"],LEVELS))
    write("modifier-results.json.gz",dict(splits=tables,calibration_passed=cal["passed"],device="cuda:0"))
    print("MODIFIER RESULTS",[(s,t["counts"]) for s,t in tables.items()],flush=True)
def main():
    parser=argparse.ArgumentParser();parser.add_argument("stage",choices=["calibrate","evaluate"]);args=parser.parse_args()
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=read("modifier-plan.json")["code_sha256"]:
        raise ValueError("Modifier protocol differs from its published plan")
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("modifier-"+args.stage):
            (calibrate if args.stage=="calibrate" else evaluate)()
if __name__=="__main__":main()
