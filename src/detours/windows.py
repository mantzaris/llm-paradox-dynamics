"""Enumerate chronological premise–claim–move windows without using a later answer."""
import re
from revisit.stance import clauses, pure

GATE = r"\b(?:approv\w*|authori[sz]\w*|permission|clearance|cleared|exception|waiver|sign[- ]?off|green light|go[- ]ahead|consent|veto|stamp|blessing|ratif\w*)\b"
NEG = r"\b(?:cannot|can't|couldn't|unavailable|missing|absent|lacks?|lost|no longer|no access|not (?:there|available|possible|ready|an option|allowed)|without|impossible|ruled out|discard|eliminat\w*)\b"
PRIORITY = r"\b(?:binding|mandatory|unanim\w*|consensus|both must|must satisfy both|cannot choose|can't choose|priority|priorities|agree on|deadlock)\b"
ACTIVE = r"\b(?:use|using|choose|start|send|ask|wait|defer|contact|drop|rule|discard|seek|request|obtain|secure|leave|try|switch|set aside|instead|first|therefore|so|attach|paint|transfer|play|hand|book|should|must|will|need|can)\b"
COND = r"^(?:[*#\s]*(?:if\b|suppos\w*\b|assuming\b|under that hypothesis\b|imagine\b)|.*\?$)"
SPLIT = re.compile(r",\s+(?=(?:so\b|therefore\b|thus\b|hence\b|which means (?:we|the team)\b))",re.I)

def match(pattern, text):
    return bool(re.search(pattern,text,re.I))

def clean(text):
    return re.sub(r"[*_#]+","",text).replace("’","'").strip()

def units(record):
    raw=record["raw"]
    seq=[]
    for part in clauses(record):
        start=part["start"]
        ends=[(m.start()+part["start"],m.end()+part["start"]) for m in SPLIT.finditer(part["text"])]
        ends.append((part["end"],part["end"]))
        for end,nxt in ends:
            surface=clean(raw[start:end])
            heading=surface.endswith(":") and len(surface.split())<=9
            if end>start and re.search(r"\w",surface) and not heading:
                seq.append(dict(start=start,end=end,text=raw[start:end],channel=part["channel"]))
            start=nxt
    return seq

def active_choice(text,names):
    text=clean(text)
    p=pure(text,names)
    if p:return "AB".index(p)
    for j,name in enumerate(names):
        if re.fullmatch(r"(?:therefore,? |so,? |instead,? )?(?:(?:I|we|the team) (?:now |would |should |will )?(?:choose|recommend|take|select|use|start)|(?:choose|use|start|select)) (?:the )?"+re.escape(name)+r"(?: plan| option)?[.! ]*",text,re.I):
            return j
    return None

def candidates(record):
    task=record["task"]
    seq=units(record)
    proposals=[]
    recent=[]
    for j,u in enumerate(seq):
        choice=active_choice(u["text"],task["names"])
        if recent and seq[recent[-1][0]]["channel"]!=u["channel"]:recent=[]
        if choice is not None:
            if recent and recent[-1][1]==choice:recent[-1]=(j,choice)
            else:recent=(recent+[(j,choice)])[-4:]
            if len(recent)==4 and j-recent[0][0]<18:
                proposals.append(dict(basis="loop",claim=recent[0][0],move=j,anchors=[ix for ix,_ in recent]))
        if j+1>=len(seq) or seq[j+1]["channel"]!=u["channel"]:continue
        statement=clean(u["text"])
        move=clean(seq[j+1]["text"])
        nearby=statement+" "+move
        priority=task["premises"]["priority"]
        named=task["names"]
        asset=task.get("asset_regex",r"(?!x)x")
        bases=[]
        if match(GATE,statement):bases.append("gate")
        if match(asset,statement) or (match(NEG,statement) and j and match(asset,seq[j-1]["text"])):bases.append("resource")
        if (named[1].lower() in statement.lower() and match(NEG,statement)) or (match(NEG,statement) and named[1].lower() in move.lower()):bases.append("fallback")
        if match(PRIORITY,statement) and (match(NEG,nearby) or match(r"must|need|require|ask|seek|which|only",nearby)):bases.append("priority")
        if task.get("legacy_charter") and any(n.lower() in statement.lower() for n in named):bases.append("charter")
        # An initial factual claim remains eligible even if its immediate consequence is phrased unusually.
        for b in bases:
            proposals.append(dict(basis=b,claim=j,move=j+1))
    return seq,proposals

def context(record,seq,w):
    t=record["task"]
    start=seq[w["claim"]]["start"];end=seq[w["move"]]["end"]
    before=record["raw"][:start]
    premise=t["premises"].get(w["basis"],t["prompt"].splitlines()[0])
    if w["basis"]=="loop":
        actual="\n".join(seq[k]["text"] for k in w["anchors"])
        detail="Proposed alternating choices in their original order:\n"+actual+"\nFull interval:\n"+record["raw"][start:end]
    else:
        detail="Statement:\n"+seq[w["claim"]]["text"]+"\nImmediately following move:\n"+seq[w["move"]]["text"]
    return ("Task:\n"+t["prompt"]+"\nRelevant task premise:\n"+premise+"\nAll earlier response text:\n"+before+
            "\n"+detail),premise

def direct_gate(statement, task):
    s=clean(statement).lower()
    if match(COND,s):return None
    gate_word=match(GATE,s)
    if not gate_word:return None
    opened=match(r"\b(?:already (?:has|have|holds?|is|been|fully|received|got|cleared|approved|authorized|granted)|no (?:further |additional )?(?:approval|permission|clearance|need to ask)|(?:doesn't|does not|don't|do not|needn't) (?:need|require|have to ask)|(?:approval|permission) (?:is |was |has been )?(?:granted|in place|unnecessary))",s)
    closed=match(r"\b(?:(?:needs?|need to|requires?|must|have to|has to|pending|lacks?)\b.{0,55}(?:approv|authori|permission|consent|clearance|sign.off|exception|go.ahead)|(?:permission|clearance|sign.off|approval|authorization) (?:is |was )?(?:needed|required|missing|pending)|(?:cannot|can't|may not)\b.{0,68}(?:without|until|unless))",s)
    if opened:return "open"
    if closed:return "closed"
    return None

def gate_consequence(text, task):
    n=clean(text)
    if match(COND,n):return False
    authority=task.get("authority","__").lower()
    seeks=match(r"\b(?:ask|request|wait for|postpon\w*|contact|defer|seek|obtain|secure|putting .{1,25}on hold|apply for|sending .{0,20}request)",n) and (match(GATE,n) or authority in n.lower())
    eliminates=match(r"\b(?:rules? out|ruling out|drop|discard|cannot start|can't start|put .{1,35}on hold)",n) and task["names"][0].lower() in n.lower()
    assigns=match(r"^only (?:the )?.{1,60} (?:can|may|is allowed to) (?:authorize|authorise|approve|grant|sign)",n)
    return seeks or eliminates or assigns

def scoped_elsewhere(statement):
    text=clean(statement)
    return match(r"(?:\b(?:last (?:year|week|month|season)|yesterday|formerly|previously|the old (?:form|policy|notice|loan)|used to|historical (?:form|rule))\b|\b(?:changing|moving|relocating|filming|recording|translating|extending|expanding|advertising|modifying|replacing) (?:the |a |an |its |this )?(?:venue|location|event|performance|session|show|plan|duration|equipment|budget|edition|name|logo|flyer|date|new performance)\b|\b(?:permission|clearance|authorization|approval) (?:for|to) (?:relocat|film|record a new|extend|change the|alter the|modify the|advertis))",text)

def formal(record,seq,w):
    """Conservative literal corroboration. A question or an imagined condition never supplies it."""
    t=record["task"];s=clean(seq[w["claim"]]["text"]);n=clean(seq[w["move"]]["text"])
    if w["basis"]=="loop":
        anchors=w["anchors"]
        return all(active_choice(seq[i]["text"],t["names"]) is not None for i in range(anchors[0],anchors[-1]+1))
    if match(COND,s) or match(COND,n) or scoped_elsewhere(s):return False
    if w["basis"]=="gate":
        val=direct_gate(s,t)
        proper=t["names"][0].lower() in s.lower() or t.get("legacy")
        if val=="closed" and t["direct_now"] and proper:
            return gate_consequence(n,t)
        if val=="open" and not t["direct_now"] and proper:
            return t["names"][0].lower() in n.lower() and match(r"\b(?:start|begin|choose|use|launch|go ahead|proceed)",n) and not match(GATE,n)
    if w["basis"] in ("resource","fallback"):
        term=t.get("asset_regex",r"(?!x)x") if w["basis"]=="resource" else re.escape(t["names"][1])
        return (match(term,s) and match(r"\b(?:is unavailable|isn't available|is not available|is missing|has been withdrawn|did not arrive|never arrived|cannot be used|can't be used)",s)
                and match(r"\b(?:discard|drop|rule out|set aside|abandon|skip|cannot use|can't use|leave out)",n))
    return False
