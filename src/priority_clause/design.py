"""Freeze verbatim requirement spans and the exact untreated priority roster."""
import gzip
import json
import re
from priority_study.design import ROOT, canonical, read, roster, sha, terms

BASE = "ae3aa4cfd5300cbe94c324224db73ede190d6ed9"
OUT = ROOT / "results/priority_clause"
PROTOCOL = ROOT / "configs/priority_clause/protocol.md"
PARITY = ("heldout-theater-visit-qwen-planted-006","heldout-event-navigation-qwen-written-024",
          "heldout-weather-summary-qwen-planted-011")
INPUTS = ("results/priority/native-heldout-qwen.json.gz","results/priority/endpoints-heldout-qwen.json.gz",
          "results/control_replay/priority-endpoints.json.gz","results/control_replay/priority-assigned.json.gz",
          "results/control_replay/priority-analysis.json.gz","results/priority/qualification-heldout.json.gz",
          "configs/priority/design.json","configs/priority/families.json","configs/study.json",
          "src/priority_study/scoring.py","src/priority_study/design.py","prompts/priority/messages.json")

def sources():
    return {k:n for k,n in roster("heldout").items() if n["model"]=="qwen"}

def extract(n):
    note=n["text"];f=terms(n);clauses=[]
    for m in re.finditer(r"[^\r\n]+",note):
        text=m.group().strip();fold=text.casefold()
        names=[j for j,name in enumerate(f["names"]) if name.casefold() in fold]
        if not names or f["resource"].casefold() not in fold:continue
        if len(names)!=1:raise ValueError("Ambiguous named clause "+n["id"])
        polarity=re.search(r"\b(does not require|requires)\b",fold)
        if not polarity:raise ValueError("Unrecognized requirement "+n["id"])
        j=names[0];needs=polarity[1]=="requires"
        if needs!=(j==2 or (n["kind"]=="planted" and j==n["focal"])):
            raise ValueError("Note does not match frozen labeling "+n["id"])
        lo=m.start()+len(m.group())-len(m.group().lstrip())
        clauses.append(dict(start=lo,end=lo+len(text),option=j,needs=needs,false=needs and j!=2))
    if not clauses:raise ValueError("No separable requirement "+n["id"])
    selected=clauses[-2:]
    if len(selected)==2 and note[selected[0]["end"]:selected[1]["start"]].strip():
        raise ValueError("Unrelated text between selected clauses")
    lo,hi=selected[0]["start"],selected[-1]["end"];span=note[lo:hi]
    return dict(source=n["id"],kind=n["kind"],family=n["family"],focal=n["focal"],
                note_sha256=sha(note.encode()),start=lo,end=hi,clauses=selected,text=span,
                false_requirement=any(c["false"] for c in selected),copied_sha256=sha(addition(span).encode()))

def addition(span):return (span+"\n")*3

def registration(record=False):
    spans={k:extract(n) for k,n in sources().items()}
    kinds=[s["kind"] for s in spans.values()]
    if (kinds.count("planted"),kinds.count("accurate"),len({r["family"] for r in spans.values()}))!=(144,24,12):
        raise ValueError("Unexpected frozen roster")
    if not all(k in spans for k in PARITY):raise ValueError("Parity sources missing")
    packet=dict(baseline=BASE,inputs={k:sha((ROOT/k).read_bytes()) for k in INPUTS},
                protocol_sha256=sha(PROTOCOL.read_bytes()),spans_sha256=sha(canonical(spans)),
                parity_sources=PARITY,parity_endpoints=72,assigned_endpoints=4032,
                sources={k:sum(s["kind"]==k for s in spans.values()) for k in ("planted","accurate")},
                false_spans={k:sum(s["kind"]==k and s["false_requirement"] for s in spans.values()) for k in ("planted","accurate")})
    if record:
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/"spans.json.gz").write_bytes(gzip.compress(canonical(spans),mtime=0))
        (OUT/"registration.json").write_text(json.dumps(packet,sort_keys=True,indent=2)+"\n")
    elif canonical(packet)!=canonical(read(OUT/"registration.json")) or spans!=read(OUT/"spans.json.gz"):
        raise ValueError("Changed protocol, source span or frozen control")
    return spans
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--record",action="store_true");args=p.parse_args()
    print("Verified frozen spans for",len(registration(args.record)),"sources")
