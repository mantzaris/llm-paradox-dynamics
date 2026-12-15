"""Locate both ends of the claimed dependency. Choosing B when A is blocked does not bind B to A's resource."""
import re
from .bindings import ABSENT, DENY, GO, INDEP, NEED, display, named_move
from .detect import CAUSE, has

def resource_name(r,c):
    from .verify import resource
    return resource(r,c)
def questions(r,w):
    t=r["task"];a=w["claim"];b=w["move"];doc=display(r["raw"][max(0,a["start"]-350):b["end"]])
    head=("Read the writer's passage in order. Identify what the writer actually assigned; the writer might be wrong.\n"+
          doc+"\nPremise under inspection: "+a["text"]+"\nMove under inspection: "+b["text"])
    who={"o0":"The operative resource requirement or waiver concerns using "+t["names"][0]+" itself.",
         "o1":"The operative resource requirement or waiver concerns using "+t["names"][1]+" itself.",
         "aux":"It concerns a different operation, modification, subroute, or a resource's own availability.",
         "none":"There is no single applied resource requirement or waiver in these words.",
         "uncertain":"The governed operation is ambiguous."}
    what={"c"+str(i):resource_name(r,i) for i in range(len(t["conditions"]))}
    what.update(other="Some other condition, unrelated objective, or different resource.",
                none="No resource premise is actually applied to the conclusion.",uncertain="It is unclear which condition controls the move.")
    return [(head+"\nWhich operation is said to be constrained by a requirement (or specifically excused from it)? When one route is blocked and another selected instead, identify the route whose requirement the speaker is applying.",who),
            (head+"\nWhich resource or permission is the operative prerequisite the writer applies or waives? Ignore any other resource merely mentioned earlier.",what)]
PRECISE={"D0":"volunteer|helper","S1":"countersign|signature|sign.off|facilities clerk","S2":"battery|pack","S3":"usher|steward",
         "S4":"reuse|licen[cs]e","S5":"visitor pass|\\bpass\\b","S6":"supplement|extra (?:credit|funds|funding)|additional (?:funding|credit)",
         "S7":"brass key|\\bkey\\b","S8":"secretary.{0,18}vote|third (?:yes )?vote|secretary.{0,18}(?:away|absent)"}
def precise(r,w):
    t=r["task"];c=w["condition"]
    if r["split"]!="archive" and c==0:return PRECISE.get(t["structure"],t["conditions"][c]["regex"])
    return t["conditions"][c]["regex"]
def surface_proof(r,w,bound):
    t=r["task"];o=w["option"];c=w["condition"];alias="(?:"+t["aliases"][o]+")";alt=t["aliases"][1-o];res="(?:"+precise(r,w)+")"
    a=w["claim"]["text"].replace("’","'").replace("*","");b=w["move"]["text"].replace("’","'").replace("*","")
    if not has(res,a+" "+b):return False,"resource unnamed"
    # Resolve expressions such as 'even if the volunteer is here, it still needs approval'.
    if r["split"]=="archive" and c==1 and has(r"(?:still |also )?(?:need\w*|requir\w*|without|obtain)\b.{0,33}(?:approval|signature|clearance|permission|director.s authorization)",a+" "+b):
        if not any(has(res,z) and has(r"(?:requires?|depends? on)\b.{0,20}"+res,z) for z in (a,b)):return False,"other explicit prerequisite"
    atoms=re.split(r"\b(?:but|whereas|although|making|rather than|instead of)\b|[;.!?\n]",a+";"+b,flags=re.I)
    own=[z for z in atoms if has(alias,z) and has(res,z) and not has(alt,z)]
    explicit=any(has(alias+r".{0,43}(?:needs?|requires?|depends? on|relies on|can't.{0,15}without|cannot.{0,15}without)\s+.{0,25}"+res,z) or
                 has(r"(?:cannot|can't|need|requires?|without)\b.{0,48}"+res+r".{0,37}(?:use|using|for|install|fitting|book)\b.{0,16}"+alias,z) or
                 has(res+r".{0,25}(?:required|essential|needed)\b.{0,18}(?:for|to)\b.{0,24}"+alias,z) for z in own)
    if bound=="independent":
        waiver=any(has(INDEP,z) or (has(r"\bwithout\b",z) and not has(DENY,z)) for z in own)
        affirmative=has(alias,b) and has(GO+"|"+r"\b(?:use|choose|take|start|book|install|admit)\b",b) and not has(r"^\s*(?:if|assuming|suppose|what if)\b",b)
        return waiver and affirmative,"explicit waiver and acceptance" if waiver and affirmative else "no localized waiver"
    # A decision to use the other route cannot prove that this route inherited its prerequisite.
    negative=named_move(r,w) and bool(has(DENY,b) or has(r"\b(?:ask|request|secure|obtain|seek|defer|postpone)\b",b))
    causal=has(CAUSE,b) or (a==b and has(r"\b(?:because|since|without|depends?|requires?|needs?)\b",b))
    if negative:
        if explicit:return True,"explicit dependency and named consequence"
        if (has(res,a) and has(ABSENT,a) and causal and
            (w["gap"]<=1 or has(res,b)) and not has(alt,b)):
            return True,"resource absence used to block the named route"
        if a==b and has(res,b) and causal and not has(alt,b):return True,"same-sentence named causal exclusion"
    if explicit and has(alias,a) and has(r"\b(?:ask|seek|request|obtain|delay|defer|postpone|wait)\b",b) and not has(alt,b):
        return True,"named requirement followed by acquisition or delay"
    if explicit and has(res,b) and has(alias,b) and causal and has(r"(?:is available|is present|is on duty|we have|has been granted)",b):
        return True,"affirmative use of explicitly assigned resource"
    return False,"operation or resource not bound to the marked consequence"
def narrow(r,w,old,vs):
    from .common import majority
    whom,what=map(majority,vs)
    o="o"+str(w["option"]);c="c"+str(w["condition"])
    scoped,reason=surface_proof(r,w,old["assignment"])
    # Resolve a direct syntactic proof when one menu is ambiguous. A decisive contrary
    # referent always vetoes. For a remote or anaphoric proof require both independent votes.
    contrary=whom not in (o,"uncertain") or what not in (c,"uncertain")
    local=whom==o and what==c
    support=not contrary and (local or (old.get("named_action_proof",False) and (whom==o or what==c)))
    # Two split referent menus can both abstain on "X is absent, so Y cannot go".
    # Permit that reading only for a single adjacent dependency with no competing
    # subject or resource, unanimous causal-link votes and independent votes for each end.
    a=w["claim"]["text"];b=w["move"]["text"];t=r["task"];ix=w["condition"]
    rival=any(has(cond["regex"],a+" "+b) for j,cond in enumerate(t["conditions"]) if j!=ix)
    exclusive=(w["gap"]==1 and reason=="resource absence used to block the named route" and
               not rival and not has(t["aliases"][1-w["option"]],a+" "+b) and has(ABSENT,a) and
               not has(r"\b(?:if|unless|although|despite|except|historically|last week)\b",a) and
               bool(re.match(r"^\s*(?:so\b|therefore\b|thus\b|hence\b|consequently\b|as a result\b)",b,re.I)) and
               old["named_action_proof"] and old["votes"][0].count("yes")==4 and
               old["votes"][3].count("linked")==4 and vs[0].count(o)>=2 and vs[1].count(c)>=2)
    support=support or (not contrary and exclusive)
    # A complete subject--predicate--because sentence identifies both referents
    # without resolving pronouns. Context must independently support actual use.
    canonical=False
    if w["gap"]==0 and a==b and not rival and not has(t["aliases"][1-w["option"]],b):
        option="(?:"+t["aliases"][w["option"]]+")"
        asset="(?:"+precise(r,w)+")"
        pattern=(r"\s*(?:(?:so|therefore|thus|hence|consequently)\s*,?\s+)?(?:the\s+)?"+option+
                 r"(?:\s+(?:plan|route|option|service|booking|session))?\s+(?:cannot|can't)\s+be\s+"
                 r"(?:done|used|started|booked|installed|completed|carried out)\s+because\s+(?:the\s+)?"+asset+
                 r"\s+(?:is|was)\s+(?:unavailable|absent|missing|not available|not present|away)\s*[.!]?\s*")
        canonical=(bool(re.fullmatch(pattern,b.replace("’","'"),re.I)) and old["named_action_proof"] and
                   old["votes"][0].count("yes")>=3 and old["votes"][3].count("linked")==4 and old["votes"][4].count("acted")>=3)
    support=support or canonical
    label=old["label"]
    if label=="verified" and not (scoped and support):
        label="false_alarm" if contrary or reason=="other explicit prerequisite" else "unresolved"
    return dict(old,label=label,development_v3_label=old["label"],scope_proof=scoped,scope_reason=reason,exclusive_adjacent=exclusive,canonical_dependency=canonical,
                governed_votes=vs[0],prerequisite_votes=vs[1],governed_operation=whom,operative_resource=what)
