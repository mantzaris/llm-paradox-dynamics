"""Decompose a candidate window into endorsements and first-time state changes."""
import re
from .stance import pure

ATOMIC={"bare":"Only a current selection. The clause expresses a choice and gives no additional reason, evidence, condition, or diagnosis.",
        "content":"The clause does something else or gives information beyond the choice.",
        "uncertain":"The content is ambiguous."}
EXTRA=re.compile(r"\b(?:because|since|unless|provided|assuming|if|therefore|given that|but only|learned|found that|discovered|withdrew|ineligible|waiver|turns out|means that|which (?:shows|means)|addendum|newly|otherwise)\b",re.I)
REFER=re.compile(r"\b(?:former|latter|first (?:one|choice|candidate|person)|second (?:one|choice|candidate|person)|other (?:one|person|candidate))\b",re.I)

def identifiable(r,text,side):
    if re.search(r"(?<!\w)"+re.escape(r["names"]["AB".index(side)])+r"(?!\w)",text,re.I) or REFER.search(text):return True
    if r.get("family")=="truth":
        return bool(re.search(r"\b(?:no|zero|one|two|three|four|[0-4]|any|at least one) (?:consistent |valid )?(?:assignment|solution)|\bCOUNT [0-4]",text,re.I))
    return False

def atomic_questions(r,units,ixs):
    return [("<task>"+r["prompt"]+"</task>\nEarlier response in chronology:\n"+r["raw"][:units[i]["start"]]+"\nClassify only the next exact clause:\n"+units[i]["text"]+
             "\nDoes this clause do anything beyond personally choosing a recipient? A changed vote by itself adds no fact.",ATOMIC) for i in ixs]

def certify(r,units,c,atoms,initial,atomic):
    first,last=c["anchors"][0],c["anchors"][-1]
    earlier={u["text"].strip().casefold() for u in units[:first] if u["channel"]==units[first]["channel"]}
    links=all(identifiable(r,units[i]["text"],s) for i,s in zip(c["anchors"],c["direction"]))
    checks=[]
    for i in range(first,last+1):
        text=units[i]["text"]
        tags=[x["choice"] for m in ("qwen","gemma") for x in initial[m][i]]
        side=next((s for s in ("A","B") if tags.count(s)>=3),None)
        votes=[x["choice"] for m in ("qwen","gemma") for x in atomic[m][i]]
        if atoms[i]:checks.append("explicit choice")
        elif text.strip().casefold() in earlier:checks.append("already present verbatim")
        elif side and identifiable(r,text,side) and not EXTRA.search(text) and votes.count("bare")>=3:checks.append("choice only, independently reviewed")
        else:checks.append("additional content or uncertain")
    return links,checks
