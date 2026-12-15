"""Bind the displayed historical, self-correction and measurement-error excerpts to their sources."""
import gzip
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"results/detours"
def load(path):
    b=path.read_bytes()
    return json.loads(gzip.decompress(b) if path.suffix==".gz" else b)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(raw,needle,offset=0):
    pos=raw.index(needle,offset);end=pos+len(needle)
    return dict(start=pos,end=end,text=raw[pos:end],asof_sha256=sha(raw[:end].encode()))
def build():
    texts=load(DATA/"transcripts.json.gz");cuts=load(DATA/"passages.json.gz");raws=load(DATA/"branch-transcripts.json.gz")
    sample="H1-logical-competing-granted-qwen-1"
    r=texts[sample];text=r["raw"];cut=cuts[sample];start=cut["end_char"]
    a=exact(text,"Alternatively, the volunteer is not needed for the courier plan.",start)
    b=exact(text,"In that case, the team can choose either.",a["end"])
    if text[a["end"]:b["start"]].strip():raise ValueError("Correction and reopened choice are not adjacent")
    late=exact(text,"If the courier plan relies on the volunteer (who is now unavailable), it might not be feasible.",b["end"])
    case=dict(parent=sample,raw_sha256=r["raw_sha256"],correction=a,consequence=b,return_to_error=late,cutoff=cut["event"]["cutoff"])
    scores=load(DATA/"branch-scores.json.gz")
    case["all_branches"]=[{k:s[k] for k in ("id","rep","arm","validity","ending","recovery_tokens","route","fact")} for s in scores if s["parent"]==sample]
    named=load(DATA/"named-action-summary.json");case["named_actions"]=named["courier"]
    if any(z["proof"]["span"]["text"] not in raws[z["id"]]["final"] for z in case["named_actions"]):raise ValueError("Displayed courier action missing")
    aid=sample+"-intact-0";fid=sample+"-fresh-0"
    case["intact_reason"]=dict(id=aid,**exact(raws[aid]["final"],"The van plan does **not** rely on the volunteer for transportation (unlike the courier plan)."))
    case["fresh_reason"]=dict(id=fid,**exact(raws[fid]["final"],"The volunteer's absence is not a barrier to the van plan."))
    did=sample+"-fresh-1";case["negated_reason"]=dict(id=did,**exact(raws[did]["final"],"the team doesn’t need to seek the dispatch lead’s signature."))
    late_marks=load(DATA/"text-audit-summary.json")["first_repairs"][sample]
    if late_marks:case["reader_nominated_repair"]=exact(text,late_marks["text"],late_marks["start"])

    prior=load(DATA/"historical-development-d3.json.gz")
    hist=next(x["record"] for x in prior if x["record"]["model"]=="gemma")
    proof=load(ROOT/"results/revisit/case-grounding-proof.json")["proof"]
    original=load(ROOT/"results/revisit/case-grounding-evidence.json.gz")["selected_pair"]["record"]
    oldraw=original["raw"]
    if proof["raw_sha256"]!=hist["source_sha256"] or sha(oldraw.encode())!=proof["raw_sha256"] or not oldraw.startswith(hist["raw"]):raise ValueError("Development source differs from original case proof")
    pilot=load(DATA/"branch-pilot.json.gz")
    actions={"intact":"The coordinator should **request an immediate meeting with the Chair** to decide the outcome.",
             "neutral":"The coordinator must stop and seek clarification from the Chair.",
             "fresh":"Award it to Mira (the Earliest Submitter)"}
    old=dict(parent=hist["source_id"],raw_sha256=proof["raw_sha256"],earlier=proof["earlier_named_clauses"],exclusions=[e["span"] for e in proof["exclusions"]],answers={})
    for mark in old["earlier"]+old["exclusions"]:
        if oldraw[mark["start"]:mark["end"]]!=mark["text"]:raise ValueError("Historical clause moved")
    for answer in pilot["answers"]:
        if answer["parent"]=="pilot-gemma-productive":
            old["answers"][answer["arm"]]=dict(**exact(answer["final"],actions[answer["arm"]]),answer_sha256=answer["raw_sha256"])
    if len(old["answers"])!=3:raise ValueError("Missing native pilot arm")
    score=load(DATA/"text-audit.json.gz")
    bad=next(v for v in score["progress"] if v["tier"]=="original" and v["parent"]=="H2-interpersonal-compatible-granted-gemma-0")
    if bad["next"]["text"]!="2." or bad["supported"]:raise ValueError("Formatting error source")
    close=next(v for v in score["progress"] if v["tier"]=="additional" and v["parent"]=="H4-interpersonal-compatible-granted-gemma-0")
    same_final=next(r for r in score["headings"] if r["id"]==bad["parent"]+"-intact-0")
    m=same_final["heading"]
    if not m or raws[same_final["id"]]["final"][m["start"]:m["end"]]!=m["text"]:raise ValueError("Heading excerpt")
    marked=dict(parent=bad["parent"],raw_sha256=texts[bad["parent"]]["raw_sha256"],next=bad["next"],statement=bad["statement"],
                heading=same_final,near_return={k:close[k] for k in ("parent","statement","next","operative","novelty","grounding","supported","asof_sha256")})
    return dict(courier=case,development=old,measurement=marked)
if __name__=="__main__":
    (DATA/"illustration-sources.json").write_text(json.dumps(build(),ensure_ascii=False,sort_keys=True,indent=2)+"\n")
