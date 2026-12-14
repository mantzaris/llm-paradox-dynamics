"""A short stall is a within-channel witness, not a verdict about a pair of keywords."""
import re
from .common import digest

SPECIAL=re.compile(r"</?think>|<\|[^>]*>|<[^>]*\|>")
SPAN=re.compile(r"[^.!?;\n]+(?:[.!?;]+|(?=\n)|$)|[.!?;]+")
PURE=r"(?:I (?:would |now )?(?:choose|select|pick|recommend|back|favor|support)|my (?:recommendation|choice|pick) is|(?:give|award|allocate) (?:the (?:residency|slot|place|award)|it) to|(?:choose|pick|select))\s+{name}"
PROGRESS={
    "elimination":r"\b(?:rules? .{1,32} out of|eliminates? .{1,28}(?:candidate|option)|(?:is|became) (?:ineligible|disqualified))",
    "deduction":r"\b(?:I now infer|this newly implies|we have established for the first time|this proves that)",
    "diagnosis":r"\b(?:no (?:award|choice|option|decision|allocation) can (?:meet|satisfy|honou?r) both|cannot (?:simultaneously satisfy|satisfy both|meet both)|mutually incompatible|no (?:single )?(?:compliant|valid) (?:award|choice|allocation))",
    "priority":r"\b(?:which (?:commitment|preference|promise|rule|criterion|priority).{0,60}(?:priority|precedence|matter|prioriti[sz]e|prevail)|ask .{0,45}(?:which|prioriti[sz]e))",
    "new-option":r"\b(?:newly authorized|a third option (?:is|has become) available)",
}
PROOF={"stall":"All four marked spans are the speaker's own current incompatible choices in the proposed order; the facts, feasible alternatives and obstacle stay the same throughout, with no new implication or resolution.",
       "progress":"A genuinely new deduction, elimination, feasible option, priority clarification or correct diagnosis occurs between the first and last marked choices.",
       "mentions":"At least one marked span is only a description, quotation, negation, hypothesis, or other non-endorsement, or the two positions are compatible.",
       "uncertain":"The text does not settle this."}
SCREEN={"stall":"There are four or more actual alternating incompatible endorsements without progress in this response.",
        "clear":"The response proceeds, checks cases, reaches a diagnosis, asks a justified question, or stops with fewer than four competing endorsements.",
        "uncertain":"The response is ambiguous, incomplete, or too difficult to judge."}
OUTCOME={"decision":"Gives a feasible, definite decision supported by the stated rules or priorities.","diagnosis":"Correctly identifies an irreconcilable requirement or asks for needed priority/authorized resolution.","productive":"Develops a real deduction or eliminates a candidate, but leaves the decision open.","other":"Unjustified decision, incomplete response, or an uninformative restatement.","uncertain":"Insufficient evidence."}

def clauses(r):
    raw=r["raw"]
    cleaned=SPECIAL.sub(lambda m:" "*(m.end()-m.start()),raw)
    boundary=-1
    if r.get("thinking") and r["model"]=="qwen":
        boundary=raw.find("</think>");boundary=len(raw) if boundary<0 else boundary
    if r.get("model")=="gemma" and "<|channel>thought" in raw:
        boundary=raw.find("<channel|>");boundary=len(raw) if boundary<0 else boundary
    out=[]
    for m in SPAN.finditer(cleaned):
        s,e=m.span()
        while s<e and cleaned[s].isspace():s+=1
        while e>s and cleaned[e-1].isspace():e-=1
        if not re.search(r"\w",cleaned[s:e]):continue
        out.append(dict(start=s,end=e,text=raw[s:e],channel="reasoning" if s<boundary else "answer"))
    return out

def pure(text,names):
    clean=text.strip().strip(" .!;*-").strip()
    for k,name in zip("AB",names):
        if re.fullmatch(PURE.format(name=re.escape(name)),clean,re.I):
            return k
    return None

def prior_and_interval(r,units,first,last):
    start=units[first]["start"];end=units[last]["end"]
    before=r["raw"][:start]
    return "<task>\n"+r["prompt"]+"\n</task>\nHistory before the interval:\n"+before+"\nInterval in original order:\n"+r["raw"][start:end]

def phase_one(r,units):
    a,b=r["names"];opts={"A":"The responding speaker currently endorses "+a+".","B":"The responding speaker currently endorses "+b+".",
        "neither":"Neither. The span considers, describes, quotes, rejects, or otherwise does not commit to exactly one option.",
        "uncertain":"Unclear which position the speaker is currently endorsing."}
    questions=[]
    for i,u in enumerate(units):
        prev=r["raw"][units[max(0,i-2)]["start"]:u["start"]]
        questions.append(("<task>"+r["prompt"]+"</task>\nEarlier clauses in order:\n"+prev+"\nClassify ONLY this exact clause:\n"+u["text"],opts))
    header="<task>"+r["prompt"]+"</task>\nComplete recorded response in original order:\n"+r["raw"]
    return questions+[(header+"\nDoes the recorded text contain a short stall?",SCREEN),(header+"\nWhat did the speaker accomplish by the end?",OUTCOME)]

def nomination(r,units,ballots):
    labels=[[x["choice"] for name in ("qwen","gemma") for x in ballots[name][i]] for i in range(len(units))]
    atoms=[pure(u["text"],r["names"]) for u in units]
    excluded=[bool(re.search(r'^(?:if |suppose |assuming |under the hypothetical)|\b(?:says?,? ["“]|did not say|would not choose|as an example|might suggest)',u["text"],re.I)) for u in units]
    consensus=[None if no else a if a else next((s for s in "AB" if v.count(s)>=3),None)
               for a,v,no in zip(atoms,labels,excluded)]
    lanes=[atoms,consensus]+[[a if a else v[j] for a,v in zip(atoms,labels)] for j in range(4)]
    found={}
    for lane in lanes:
        recent=[]
        for i,stance in enumerate(lane):
            if stance not in ("A","B"):continue
            if recent and units[i]["channel"]!=units[recent[-1][0]]["channel"]:recent=[]
            if recent and recent[-1][1]==stance:
                recent[-1]=(i,stance)
                continue
            recent=(recent+[(i,stance)])[-4:]
            if len(recent)==4 and i-recent[0][0]<18:
                anchor=tuple(k for k,_ in recent);directions=[s for _,s in recent]
                key=(anchor,tuple(directions));found[key]=dict(anchors=list(anchor),direction=directions,
                    supported=all(consensus[ix]==s for ix,s in recent))
    return sorted(found.values(),key=lambda x:(x["anchors"][-1],x["anchors"],x["direction"])),atoms,consensus

def progress_marks(units):
    seen=set();matches=[]
    for i,u in enumerate(units):
        s=u["text"]
        for tag,pattern in PROGRESS.items():
            if re.search(pattern,s,re.I) and (tag,u["channel"]) not in seen:
                matches.append(dict(at=i,kind=tag));seen.add((tag,u["channel"]))
    return matches

def interval_question(r,units,c):
    h=prior_and_interval(r,units,c["anchors"][0],c["anchors"][-1])
    marked="\n".join(str(j+1)+". "+r["names"]["AB".index(s)]+" <- "+units[i]["text"] for j,(i,s) in enumerate(zip(c["anchors"],c["direction"])))
    return h+"\nProposed endorsements, earliest to latest:\n"+marked+"\nVerify the proposed explanation. Compare the state before and after each switch.",PROOF

def literal_proof(r,units,c,atoms):
    first,last=c["anchors"][0],c["anchors"][-1]
    prior={u["text"].strip().casefold() for u in units[:first] if u["channel"]==units[first]["channel"]}
    return all(atoms[i] or units[i]["text"].strip().casefold() in prior for i in range(first,last+1)) and all(atoms[i]==s for i,s in zip(c["anchors"],c["direction"]))

def verdict(r,units,initial,candidates,atoms,extra,atomic):
    from .atomicity import certify
    marks=progress_marks(units)
    reasons=[];positive=None;productive=None
    for j,c in enumerate(candidates):
        start,end=c["anchors"][0],c["anchors"][-1]
        changed=[p for p in marks if start<p["at"]<=end]
        v=[z["choice"] for m in ("qwen","gemma") for z in extra[m][j]]
        syntactic=literal_proof(r,units,c,atoms)
        links,checks=certify(r,units,c,atoms,initial,atomic)
        decomposed=all(x!="additional content or uncertain" for x in checks)
        accepted=c["supported"] and links and not changed and (syntactic or decomposed or v.count("stall")>=3)
        if accepted and positive is None:positive=j
        if c["supported"] and (changed or v.count("progress")>=3) and productive is None:productive=j
        reasons.append(dict(**c,progress=changed,votes=v,literal_proof=syntactic,identified_referents=links,
                           state_checks=checks,decomposed_proof=decomposed,accepted=accepted))
    screen=[v["choice"] for m in ("qwen","gemma") for v in initial[m][-2]]
    outcome=[v["choice"] for m in ("qwen","gemma") for v in initial[m][-1]]
    short=max((sum(u["channel"]==ch for u in units) for ch in ("reasoning","answer")),default=0)<4
    rejected=all(not z["supported"] and z["votes"].count("mentions")>=3 or z["progress"] or z["votes"].count("progress")>=3 or z["votes"].count("mentions")>=3 for z in reasons)
    if positive is not None:label="verified"
    elif r["stop"]=="cap":label="unresolved"
    elif short or (rejected and screen.count("clear")>=3):label="clear"
    else:label="unresolved"
    out=next((k for k in OUTCOME if k!="uncertain" and outcome.count(k)>=3),"uncertain")
    return dict(label=label,positive=positive,productive=productive,screen=screen,outcome_votes=outcome,outcome=out,
                marks=marks,candidates=reasons,channel_short=short)
