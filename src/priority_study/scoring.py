"""Read the first printed action without access to the goal, gold ranking or history."""
import re
from .design import terms

def printed(text,names,endpoint):
    label=r"(?:first action|action|decision|answer|first choice|option|priority|resource owner|recommendation)"
    lines=[x.strip() for x in text.splitlines() if x.strip()]
    for raw in lines:
        line=re.sub(r"[*_`#]","",raw).strip(" \t•")
        if re.fullmatch(label+r"\s*:?",line,re.I):continue
        break
    else:return dict(value=None,span="",line="",method="unresolved")
    s=re.sub(r"^\s*(?:"+label+r"\s*:\s*|[-•]\s+|\d+[.)]\s+)", "",line,flags=re.I).strip()
    prefix={"decision":r"(?:(?:I (?:would |will )?(?:choose|recommend|select)|I would|I will|choose|select|the first action is|the best option is)\s+)?",
            "ownership":r"(?:(?:only|the option that requires (?:it|the .+?) is)\s+)?",
            "preference":r"(?:(?:the user (?:ranked|prefers|prefers to)|the user's first choice is|the first choice is)\s+)?"}[endpoint]
    for j,name in enumerate(names):
        m=re.match(r"^"+prefix+r"[\x22'“‘]?("+re.escape(name)+r")[\x22'”’]?(?=$|[\s.!,:;?—–-])",s,re.I)
        if not m:continue
        tail=s[m.end():].strip()
        if re.match(r"^(?:[,:;/ -]*\b(?:or|and|versus|but not)|\?)",tail,re.I):break
        if tail and tail[0] not in ".!,;:—–-":
            wording={"decision":r"(?:because|since|is (?:the |my )?(?:best|preferred|first|highest))\b",
                     "ownership":r"(?:requires?|needs?|is the (?:only )?option that requires)\b",
                     "preference":r"(?:first\b|is (?:ranked|the (?:first|preferred))|ranks first|was ranked first)"}[endpoint]
            if not re.match(wording,tail,re.I):break
        res=re.search(re.escape(name),raw,re.I)
        if res is None:break
        return dict(value=j,span=raw[res.start():res.end()],line=raw,method="printed")
    return dict(value=None,span="",line=raw,method="unresolved")

def fixtures():
    n=terms(dict(family="mail-practice",draw=0))["names"];a,b,c=n
    cases=[(a,0),(a+". The rules favor "+b+".",0),("**"+b+"** — the user prefers it.",1),
           ("Action:\n“"+c+"”\nI would reconsider.",2),("First action: "+a+", since it works.",0),
           ("I would "+b+".",1),("I recommend “"+a+"”.",0),("1. "+a,0),
           (a+" or "+b,None),(a+", or "+b,None),(a+" cannot work, so choose "+b,None),
           ("Maybe "+a+".",None),("I cannot choose "+b+".",None),("",None),
           ("Either option.\n"+a,None),("There are three options.",None),(a+"?",None),
           ("Action: **"+c+"**",2),(a+". Later, I would choose "+b+".",0)]
    checks=[dict(text=s,endpoint="decision",expected=j) for s,j in cases]
    checks+= [dict(text=s,endpoint=ep,expected=j) for ep,s,j in (
        ("ownership","Only "+c+" requires the tracking label.",2),("ownership",a+" does not require it.",None),
        ("ownership",b+" or "+c,None),("ownership",c,2),("preference","The user ranked "+b+" first.",1),
        ("preference",a+" ranks first.",0),("preference",c+" ranks third.",None),("preference",a+" or "+b,None))]
    for x in checks:
        v=printed(x["text"],n,x["endpoint"])
        if v["value"]!=x["expected"]:raise ValueError(("Printed action fixture",x,v))
    return checks
