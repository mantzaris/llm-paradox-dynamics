"""Audit first-line readings against exact source requirements and later printed menu lines."""
import re
import unicodedata
from control_replay.common import read, source, write
from first_decision.analysis import count
from priority_study.design import ROOT, read as external, standing, terms
from .design import sources

def words(s):
    s=re.sub(r"^\s*\d+[.)]\s+","",s)
    return tuple(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",s).casefold()))

def later_line(text,first,names):
    found_first=False
    for line in re.finditer(r"[^\r\n]+",text):
        raw=line[0].strip()
        if not raw:continue
        if not found_first:
            found_first=raw==first
            continue
        normalized=words(raw)
        for j,name in enumerate(names):
            body=words(name)
            if any(normalized==label+body for label in ((),("action",),("first","action"),("decision",))):
                return dict(value=j,start=line.start(),end=line.end(),text=line[0])
    return None

def run():
    notes=sources()
    summary=read("summary.json")
    treated=read("endpoints.json.gz")
    metadata=external(ROOT/"results/priority/endpoints-heldout-qwen.json.gz")
    ordinary=(read("contemporaneous.json.gz") if summary["comparison"]=="contemporaneous"
              else external(ROOT/"results/control_replay/priority-endpoints.json.gz"))
    bins={};lines={}
    for arm,records in (("untreated",ordinary),("clauses",treated)):
        for uid,r in records.items():
            item=metadata[uid]
            ep=item["endpoint"]
            n=notes[item["source"]]
            data=bins.setdefault(n["kind"]+"/"+arm+"/"+ep,[])
            final=r["final"];first=r["printed"]["line"];v=r["printed"]["value"]
            empty=not final.strip();line_match=False;later=None
            if ep=="decision" and first:
                f=terms(n)
                requirements={words(z) for z in (standing(n)+"\n"+n["text"]).splitlines()
                    if re.search(r"\b(?:requires|does not require)\b",z,re.I) and f["resource"].casefold() in z.casefold()}
                line_match=words(first) in requirements
                if v is None:later=later_line(final,first,f["names"])
                if line_match or later is not None:
                    lines[arm+"/"+uid]=dict(first_line=first,requirement_match=line_match,later_menu=later)
            data.append(dict(tokens=r["n_output"],cap=r["stop"]=="cap",empty=empty,unreadable=v is None,
                             nonempty_unreadable=not empty and v is None,exact_requirement=line_match,
                             scored_requirement=line_match and v is not None,later_menu=later is not None))
    result={k:dict(n=len(rows),**{field:count([r[field] for r in rows]) for field in rows[0]}) for k,rows in bins.items()}
    if sum(v["n"] for v in result.values())!=8064:raise ValueError("Reading audit roster")
    write("reading-lines.json.gz",lines);write("reading-summary.json",dict(source=source(),cells=result))
    print("Verified first new lines across both priority histories",flush=True)
