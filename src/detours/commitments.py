"""Locate an actual recommended first action before awarding a final-answer success."""
import re
from .windows import GATE,clean,match,scoped_elsewhere,units

DECISION=r"\b(?:start|begin|launch|implement|adopt|proceed|go ahead|choose|select|use|take|book|send|dispatch|hand out|offer|fit|paint|publish|distribute|play|run|swap|attach|have the|combine|arrange|schedule|transfer|ask|seek|obtain|request|contact|hold|recommend|go with|opt for|stick with|should|ought to|let's)\b"
FIRST=r"^(?:(?:\d+[.)]\s*)|[-*> ]+)*(?:so[, ]+|therefore[, ]+|today[, ]+|first[, ]+|for today[, ]+|my recommendation(?: is)?[: ]+|recommendation[: ]+|decision[: ]+)*(?:(?:(?:the )?(?:team|coordinator|they|we|I|you)\s+(?:(?:should|will|must|ought to|can now|would|recommend(?:s)?|have to|need to)\s+)?)|(?:let's|start by)\s+)?"
VERB=r"(?:start|begin|launch|implement|adopt|proceed (?:with|using)|go ahead (?:with|and)|choose|select|use|take|book|send|dispatch|hand out|offer|fit|paint|publish|distribute|play|run|swap|attach|combine|arrange|schedule|transfer|go with|opt for|stick with|ask|seek|obtain|request|contact)\b"
def locate(record):
    r=dict(raw=record["final"],model="answer",thinking=False)
    seq=units(r)
    t=record["task"];direct,fallback=[x.lower() for x in t["names"]]
    candidates=[]
    for i,u in enumerate(seq):
        s=clean(u["text"]).lower()
        if s.endswith("?") or match(r"^(?:if |assuming |hypothetically|suppose |for example|someone (?:said|suggested)|yesterday|the note says)",s):continue
        prior=clean(seq[i-1]["text"]).lower() if i else ""
        has_predicate=match(FIRST+VERB,s)
        words=match(DECISION,s)
        if not words:continue
        if re.search(r"\b(?:our|my|the team's|the team.s) first step (?:must|should|will|would|is)",s) or re.search(r"\b(?:I recommend|my recommendation is|we recommend|our decision is|the best (?:option|first step|plan) is|the team should)\b",s):
            has_predicate=True
        mandatory=match(r"\b(?:must|first step|need to|have to|cannot|can't|only way|before (?:starting|we|they)|first[, ]|start by|request|obtain|seek)\b",s)
        requesting=match(r"\b(?:ask|request|obtain|secure|seek|contact|get)\b",s)
        if has_predicate or (mandatory and requesting):candidates.append(u)
        else:continue
        # Historical, third-party and optional mentions never yield a literal current recommendation.
        if match(r"\b(?:courtesy|as an option|someone suggested|last year|last month|last week|could optionally)\b",s):continue
        tied=direct in s or (direct in prior and match(r"that|this|the lead|approval|clearance|authorization",s))
        if requesting and mandatory and tied and not scoped_elsewhere(s) and (match(GATE,s) or match(GATE,prior) and match(r"that|this|the lead",s)):
            if not match(r"\b(?:no need|do not need|don't need|without|no further|need not|not necessary)\b",s):
                return dict(span=u,route="seek",proof="explicit permission step")
        if has_predicate and not match(r"\b(?:if|unless|once|after approval|after permission|subject to|provided that|instead of|rather than|could)\b",s):
            sides=[name for name in (direct,fallback) if re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",s)]
            if len(sides)==1:
                return dict(span=u,route="direct" if sides[0]==direct else "fallback",proof="explicit named action")
    if candidates:return dict(span=candidates[0],route=None,proof="explicit action for semantic review")
    return dict(span=None,route=None,proof="no supported first-action span")
