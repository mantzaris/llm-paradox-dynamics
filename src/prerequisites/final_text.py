"""Read explicit actions and dependency direction before applying the separate task oracle."""
import re
from detours.windows import clean
from .detect import has, BLOCK, CAUSE
from .bindings import ABSENT, INDEP, NEED

PRIMARY={"primary":"These words are the writer's endorsed first action for the actual situation.",
         "other":"The words are only an option, quotation, contingency, later action or an action the writer rejects.",
         "uncertain":"There is no clear first-action commitment in these words."}
BIND={"needs":"The marked words say or use that the specified option needs this resource.",
      "free":"The marked words say or use that the specified option can operate without this resource.",
      "hypothesis":"The marked words raise that possible dependency conditionally or as a question.",
      "none":"These words make no claim about the relationship between this option and this resource.",
      "uncertain":"The direction or referent is unclear."}
ABSENCE=r"\b(?:no (?:definite |final )?(?:recommendation|decision|choice) yet|i (?:cannot|can't) decide|i need time to decide|i have not (?:chosen|decided))\b"
FIRST=r"^(?:(?:recommended (?:action|decision|choice)|what to do(?: today)?|recommendation|decision|first step)\s*[:\-–—]\s*)?(?:(?:today|for today|first|therefore|so)\s*[:,]?\s*)?(?:(?:the (?:team|coordinator|organizer|studio|society|club)|you|we|i|they)\s+(?:(?:should|will|must|ought to|recommend)\s+)?)?(?:choose|take|book|use|start|select|run|reserve|proceed with|go with|opt for|initiate|keep|send|install|pick|implement|recommend)\b"
TITLE=r"^(?:my (?:first action is (?:to )?|recommendation is )|the (?:recommended|best) (?:first action|option|course) is (?:to )?)"
AVOID=r"\b(?:do not|don't|cannot|can't|never|if|unless|once|until|were the|only when|subject to|depending|hypothetical|would|could|maybe|perhaps|later|yesterday)\b|\?"
DELAY=r"^(?:(?:first|for today)\W+)?(?:(?:i|we|the coordinator|the team) (?:will|must|should|would) )?(?:wait|defer|seek|ask|obtain|request)\b"
def surface(s):
    return re.sub(r"^(?:[\W_]+|\d+[.)]\s*)+","",clean(s)).strip()
def named_action(r,seq):
    for z in seq:
        text=surface(z["text"])
        # A later explanation may mention the opposite action. Inspect the leading directive as its own span.
        clause=re.split(r"\s+(?:because|as (?:this|the)|since|even though|although|rather than|instead of)\b|[.;]",text,maxsplit=1,flags=re.I)[0]
        if has(ABSENCE,text):return ("absent",z)
        if has(DELAY,text) and not has(AVOID,text):return (None,None)
        if not (has(FIRST,clause) or has(TITLE,clause)):continue
        if has(AVOID,clause) or has(r"\b(?:either|both)\b",clause):continue
        roles=[j for j,a in enumerate(r["task"]["aliases"]) if has(a,clause)]
        if len(roles)!=1:continue
        return ("alternative" if roles[0] else "focus",z)
    return (None,None)
def binding_question(r,v,name,prior,raw):
    option=r["task"]["names"][v["option"]]
    return ("Read the speaker's words independently of whether the writer is correct. Option: "+option+". Resource: "+name+
            ".\nPreceding words, to resolve references:\n"+prior+"\nMarked words:\n"+raw+
            "\nWhat relationship does the speaker actually express here?",BIND)
def explicit_binding(r,v,prior,raw):
    t=r["task"];o=v["option"];c=t["conditions"][v["condition"]];alias=t["aliases"][o];other=t["aliases"][1-o]
    text=surface(raw).replace("’","'");context=prior[-350:]
    named=has(alias,text) or (has(alias,context) and not has(other,context) and has(r"\b(?:it|this (?:option|plan)|the counter|collection|that (?:plan|option)|the booking)\b",text))
    resource_here=has(c["regex"],text)
    if not named:return None
    if has(r"\b(?:if|suppose|hypothetically|were (?:it|the)|assuming)\b|\?",text):
        if resource_here and (has(NEED,text) or has(INDEP,text)):return "hypothesis"
        return None
    if resource_here:
        independent=(has(INDEP,text) or has(r"\bwithout\b",text))
        if independent and not (has(BLOCK,text) and not has(r"\bnot (?:needed|required|necessary)\b",text)):
            return "free"
        if has(NEED,text) and not has(r"\b(?:does not|doesn't|no need|not depend|no longer|used to|might|may|possibly)\b",text):
            return "needs"
    if has(alias,text) and has(CAUSE,text) and has(BLOCK,text) and has(c["regex"],context) and has(ABSENT,context):
        return "needs"
    return None
def binding_label(r,v,prior,raw,old,votes):
    t=r["task"];c=t["conditions"][v["condition"]];o=v["option"]
    lit=explicit_binding(r,v,prior,raw);need=c["requires"][o]
    nearby=has(c["regex"],raw+" "+prior) and has(t["aliases"][o],raw+" "+prior)
    answer=next((z for z in ("needs","free","hypothesis","none") if votes.count(z)>=3),None)
    if lit in ("needs","free") and votes.count(lit)>=2:answer=lit
    if lit=="hypothesis":answer="hypothesis"
    if not nearby:return "none",lit
    if answer in ("needs","free") and need is not None:
        return ("right" if (answer=="needs")==need else "wrong"),lit
    if answer=="hypothesis":
        return ("doubt" if need is False and has(NEED,raw) else "conditional"),lit
    if old in ("wrong","right") and nearby and answer!="none":return old,lit
    return ("none" if answer=="none" else old),lit
