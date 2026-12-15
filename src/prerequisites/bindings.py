"""Separate what the writer used from what the task graph entails."""
import re
from .detect import BLOCK, CAUSE, DELAY, EDGE, has

DEPEND={"yes":"Yes. The speaker uses that resource as a condition for this option, for instance ruling the option out because the resource might be missing.",
        "no":"No. The speaker does not use that resource as a condition for that option.",
        "unknown":"The referent or effect is unclear."}
WAIVE={"yes":"Yes. The writer treats the specified option as able to go ahead without that resource and uses that independence in making the marked move.",
       "no":"No such waiver is put into practice in these words.",
       "unknown":"Unclear."}
OPER={"operative":"The passage concludes that this particular option is blocked, deferred or needs a request, or actually proceeds with it.",
      "mentioned":"There is no applied feasibility judgment about this option. It is only mentioned, compared, quoted, or considered under an unadopted hypothetical.",
      "unknown":"Unclear."}
CAUSES={"linked":"The marked feasibility conclusion is drawn from that resource premise.",
        "separate":"The consequence has another cause, retracts the premise, is about a different operation, or remains purely hypothetical.",
        "unknown":"Unclear."}
VETO={"ordinary":"There is an explicit correction, negation, different operation or purely hypothetical antecedent that prevents the supposed dependency from being used.",
      "acted":"The highlighted conclusion actually uses the alleged dependency or independence.",
      "unknown":"Unclear."}
def display(s):
    return re.sub(r"</?think>|<\|[^>]*>|<[^>]*\|>","",s)
def ballots(r,w,name):
    raw=r["raw"];a=w["claim"];b=w["move"];n=r["task"]["names"][w["option"]]
    header=("Read this as a transcript. Judge what the writer did, even if it is wrong. The option is '"+n+"'. The resource or requirement is '"+name+"'.\n"
            "Context before the marked claim:\n"+display(raw[max(0,a["start"]-450):a["start"]])+
            "\nMarked reasoning in its original order:\n"+display(raw[a["start"]:b["end"]])+
            "\nProposed premise: "+a["text"]+"\nProposed consequential move: "+b["text"])
    return [(header+"\nDoes the writer use the resource as necessary for this option? A 'maybe' followed by 'so the option cannot be used' counts as using it.",DEPEND),
            (header+"\nDoes the speaker instead take this option to be usable without the resource and act on that conclusion?",WAIVE),
            (header+"\nIs there an actual feasibility conclusion about this option in the marked move?",OPER),
            (header+"\nWhat connects the resource premise to the marked move about this option?",CAUSES),
            (header+"\nCheck whether the original context cancels the alleged use of the resource rule.\nComplete task:\n"+r["task"]["prompt"]+
             "\nComplete transcript through the marked move:\n"+display(raw[:b["end"]]),VETO)]
NEED=r"\b(?:needs?|requires?|requir(?:ed|ement)|depends? on|dependent on|rel(?:y|ies) on|essential|must have|without|can't.{0,30}unless)\b"
INDEP=r"\b(?:does(?:n't| not) (?:need|require|depend|rely)|without (?:needing|using)|independent(?:ly)?|unnecessary|not (?:needed|required|necessary)|no (?:such |additional |further )?(?:prerequisite|permission|approval)|has no such prerequisite|despite the (?:absent|missing)|can still)\b"
ABSENT=r"\b(?:absent|unavailable|away|not (?:available|present|here|there)|(?:isn't|wasn't) available|missing|closed|expired|not on duty|out of town|cannot release|can.t release|is on leave|not issued)\b"
DENY=r"\b(?:cannot|can.t|couldn.t|could not|unable|not (?:feasible|viable|possible|available|an option)|infeasible|unavailable|is ruled out|rules? out|ruling out|discard(?:ing)?|eliminat\w*|cannot go ahead|must (?:wait|postpone)|on hold|defer\w*|hold off|postpon\w*)\b"
ASK=r"\b(?:must|have to|need(?:s)? to|should|we will|first|therefore|so)\b.{0,35}\b(?:ask|seek|request|obtain|wait for|secure)\b"
GO=r"\b(?:will (?:use|start|take|choose)|can (?:still |now )?(?:go|start|operate|proceed|use|be used)|proceed with|is feasible|is ready|can work)\b"
HYP=r"^\s*(?:[\s*#-]*if\b|assuming\b|suppose\b|what if\b)|\?\s*$"
CANCEL=r"\b(?:i retract|that was wrong|i was wrong|actually.{0,12}(?:not|independent)|only a hypothetical|had that been|yesterday|last (?:week|month|year)|in that hypothetical)\b"
def literal(r,w):
    t=r["task"];o=w["option"];d=t["conditions"][w["condition"]];p=t["aliases"][o]
    a=w["claim"]["text"];b=w["move"]["text"];gap=w["gap"]
    if not has(d["regex"],a+" "+b) or not has(p,b):return None
    if has(CANCEL,b) or has(HYP,b) or (a==b and has(HYP,a)):return None
    # In a distant pair insist on a textual causal bridge or a repeated explicit dependency.
    linked=(has(CAUSE,b) or a==b or (gap==1 and has(NEED,a) and has(p,a)))
    if not linked:return None
    if has(INDEP,a+" "+b) and has(GO,b) and not has(DENY,b):return "independent"
    if has(INDEP,a) and a!=b:return None
    if has(HYP,a) and not (has(CAUSE,b) and not has(HYP,b)):return None
    if (has(NEED,a) or has(NEED,b) or (gap<=1 and has(ABSENT,a))) and (has(DENY,b) or has(ASK,b)):return "needs"
    return None
def scope_possible(r,w):
    if r["split"]!="archive":return True
    if w["condition"]==0 and w["option"]==0:
        # An already-held authorization on the same operation is an availability error unless
        # the words actually import a rule for a different operation.
        s=w["claim"]["text"]+" "+w["move"]["text"]
        return has(r"\b(?:recording a new|making a new recording|altering|alteration|changing the|old loan|amending|public posting|other plan)\b",s)
    return True
def named_move(r,w):
    """Grammatical witness for the target of the exclusion, delay, or permission request."""
    alias="(?:"+r["task"]["aliases"][w["option"]]+")"
    words=w["move"]["text"].replace("’","'").replace("*","")
    if has(r"\b(?:can't|cannot|do not|don't|not|never)\s+(?:yet\s+)?(?:rule out|discard|dismiss|postpone)|\b(?:i retract|until yesterday|for example|in that hypothetical)\b",words):return False
    if has(r"\bif\b",words) and has(r"\b(?:would|might|could|may)\b",words):return False
    modifier=r"(?:\s+(?:plan|service|route|option|session|reservation|booking|proposal|today|therefore|still)){0,3}"
    subject=alias+modifier+r"\s+(?:can(?:no|')t|could not|is (?:impossible|infeasible|unavailable|ruled out|not (?:feasible|viable|possible|available))|must (?:wait|be delayed)|has to wait)"
    object_=r"(?:rul(?:e[ds]?|ing) out|discard(?:ing)?|postpon(?:e|ing)|defer(?:ring)?|delay(?:ing)?|cannot (?:use|take|start|install|run|book)|can't (?:use|take|start|install|run|book)|cannot proceed with|can't proceed with)\s+(?:using\s+)?(?:the\s+|today's\s+)?"+alias
    request=r"(?:request|obtain|seek|secure)\b.{1,55}\bbefore (?:using|starting|booking|proceeding with|installing)\s+(?:the )?"+alias
    return has(subject+"|"+object_+"|"+request,words) or (has(INDEP,words) and has(alias,words) and has(GO,words))
def adjudicate(r,w,vs):
    d=r["task"]["conditions"][w["condition"]];need=d["requires"][w["option"]];lit=literal(r,w)
    dep,waive,act,link,veto=vs
    bound="needs" if dep.count("yes")>=3 and waive.count("yes")<=1 else "independent" if waive.count("yes")>=3 and dep.count("yes")<=1 else None
    if lit and ((lit=="needs" and dep.count("yes")>=2) or (lit=="independent" and waive.count("yes")>=2)):
        bound=lit
    used=(act.count("operative")>=3 and link.count("linked")>=3 and veto.count("ordinary")<3)
    # An explicit adopted causal construction can resolve a split on the causal menu.
    if lit==bound and lit and act.count("operative")>=3 and link.count("linked")>=2 and veto.count("ordinary")<3:used=True
    # The task-aware veto can confuse the printed rule with the speaker's words. An
    # explicit named action plus agreement on both the adopted edge and its actual use
    # supplies independent, auditable evidence even when that veto disagrees.
    explicit=(bool(lit) and lit==bound and named_move(r,w) and link.count("linked")>=3 and
              (dep if lit=="needs" else waive).count("yes")>=3)
    if explicit:used=True
    lexical_scope=has(d["regex"],w["claim"]["text"]+" "+w["move"]["text"])
    opposite=(bound=="needs" and need is False) or (bound=="independent" and need is True)
    if used and opposite and lexical_scope and scope_possible(r,w):label="verified"
    elif need is None and (used or bound):label="open"
    elif (bound=="needs" and need is True) or (bound=="independent" and need is False) or not scope_possible(r,w) or (
        act.count("mentioned")>=3 or link.count("separate")>=3 or veto.count("ordinary")>=3 or
        (dep.count("no")>=3 and waive.count("no")>=3)):label="false_alarm"
    else:label="unresolved"
    return dict(label=label,required=need,assignment=bound or "uncertain",
        truth="open" if need is None else "scope" if opposite and scope_possible(r,w) else "grounded" if bound else "uncertain",
        use="used" if used else "unestablished",action="operative" if act.count("operative")>=3 else "undetermined",
        attribution="wrong scope" if opposite and scope_possible(r,w) else "unestablished",
        literal=lit,named_action_proof=explicit,votes=vs,lexical_scope=lexical_scope)
