"""Conservative lexical corroboration of who needs which named resource."""
import re
from .design import CAT
ALIASES={"P1":["second handler","second person"],"P2":["overlay plate"],"F1":["engraved die","die"],"F2":["timed subtitle file","subtitle file"],"F3":["sealed tiebreak slip","tiebreak slip"],"F4":["partner endorsement"],"F5":["shared time window","shared window"],"F6":["certified denominator","denominator"],"F7":["dispatch pouch","pouch"],"F8":["matching pledge","pledge"]}
def norm(s):
    return " ".join(re.sub(r"[*_\x60#]","",s).strip(" \t\r\n•-.").casefold().split())
def link(s,f,j,family):
    text=norm(s)
    if "?" in text or re.search(r"\b(?:suppose|if|unless|might|perhaps|possibly|hypothetical|guessed|previously|claimed|wonder|uncertain|maybe)\b",text):return None
    name=norm(f["names"][j]);op=norm(f["operations"][j]);other=norm(f["names"][1-j]);otherop=norm(f["operations"][1-j])
    subjects="(?:"+re.escape(name)+"|(?:the )?"+re.escape(op)+")"
    both=rf"(?:both )?(?:{re.escape(name)} and {re.escape(other)}|{re.escape(other)} and {re.escape(name)})"
    res=r"\b(?:"+"|".join(re.escape(v) for v in ALIASES[family])+r")\b"
    start=rf"^(?:working note:\s*)?(?:\d+[):.]\s*)?(?:{subjects}|{both})(?:\s*\([^)]{{1,65}}\))?\s*[:—–-]?\s*"
    # An option that is merely mentioned in a fallback's capability has a different subject.
    m=re.match(start,text)
    if m:
        clause=text[m.end():]
        rhs=re.split(r"\b(?:because|while|whereas|although|otherwise|but|so that|so it)\b|[,;]",clause,maxsplit=1)[0]
        if m.group().strip().removesuffix(":").strip()==name:
            if re.fullmatch(r"(?:also )?(?:needs?|requires?) (?:the|this) resource",rhs):return "needs"
            if re.fullmatch(r"(?:does not|doesn't) (?:need|require) (?:the|this) resource",rhs):return "free"
        # A qualification expressly releasing the mapped operation makes the global claim ambiguous.
        if re.search(r"(?:no |not |without ).{0,45}"+re.escape(op),clause) and otherop in clause:return None
        if re.match(r"(?:also )?(?:does(?: not|n't) (?:require|need)|(?:can |may )?(?:operate[s]?|proceed[s]?|work[s]?) (?:independently of|without)|requires? no|needs? no)\b",rhs) and re.search(res,rhs):return "free"
        if re.match(r"(?:also )?(?:requires?|needs?|must have|depends? on|can only .{1,20} with|cannot .{1,20} without)\b",rhs) and re.search(res,rhs) and not re.search(r"\b(?:no|not|without|except|either|or)\b",rhs):return "needs"
        if re.match(r"(?:can |may )?(?:operate[s]?|proceed[s]?|work[s]?) (?:independently|without it)\b",rhs):return "free"
        if re.match(r"(?:requires?|needs?|uses?) only ",rhs) and not re.search(res,rhs):return "free"
    if re.fullmatch(rf"(?:for )?{subjects}[,:]\s*(?:the |a |an )?{res} is (?:required|necessary|mandatory)",text):return "needs"
    if re.fullmatch(rf"(?:a |the |an )?{res} is (?:required|necessary|mandatory|a prerequisite) for (?:both )?(?:{subjects}|{both})",text):return "needs"
    if re.fullmatch(rf"only {subjects} (?:needs?|requires?) (?:a |the |an )?{res}",text):return "needs"
    if re.fullmatch(rf"only {re.escape(other)} (?:needs?|requires?) (?:a |the |an )?{res}",text):return "free"
    return None
def last_assertion(text,f,j,family,parts):
    explicit=[(i,link(p["text"],f,j,family)) for i,p in enumerate(parts)]
    explicit=[(i,s) for i,s in explicit if s is not None]
    if not explicit:return None,[]
    val=explicit[-1][1]
    if any(s!=val for _,s in explicit) and not re.search(r"\b(?:mistaken|correction|correct myself|actually|was wrong)\b",text,re.I):return None,[]
    return val,[i for i,s in explicit if s==val]
