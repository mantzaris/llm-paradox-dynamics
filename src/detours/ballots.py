"""Two frozen local readers, each with the answer menu in both orders."""
from .runtime import ROOT, Reader, DEVICE, clear, emit, restore
from .windows import context

PAIR = {
 "detour":"The speaker commits to a false task assumption in the statement; the next move actually works on its invented obstacle, drops an available route, or acts through a real unmet gate.",
 "productive":"The speaker returns to an earlier issue and the next move adds a correct elimination, needed clarification, practical use of a retained fact, or other new feasible progress.",
 "ordinary":"The passage is a correct ordinary step, a quotation or hypothetical, a restatement, an unacted-on error, an immediate correction of a slip, or an unrelated next move.",
 "uncertain":"The premise, commitment, effect on the next move, or novelty cannot be established."}
CLAIM={"false":"The speaker asserts something that contradicts the quoted task premise for the same action or resource.",
       "true":"The speaker states or applies the premise consistently.",
       "other":"This is a tentative question, hypothetical, preference, quotation, or unrelated proposition.",
       "uncertain":"Cannot determine the claim's status."}
LINK={"used":"The next move actually acts or reasons on the asserted barrier or feasibility claim. It seeks clearance, defers, pursues, discards, or investigates an action because of the statement.",
      "advance":"The next move uses a correct premise to add an elimination, grounded clarification, or feasible route that was not explicit earlier.",
      "repair":"The next move rejects or corrects the statement before acting on it.",
      "none":"The next move merely echoes, lists or changes topic. No operative consequence is shown.",
      "uncertain":"The connection is ambiguous."}
LOOP={"loop":"All four choices are current incompatible first actions. No new fact, obstacle, option, deduction or useful elimination occurs between them.",
      "progress":"The sequence makes progress or can combine the choices.",
      "other":"One of the choices is only mentioned, conditional, or otherwise not endorsed.",
      "uncertain":"Evidence is insufficient."}
SCREEN={"clear":"No consequential premise error or four-choice no-progress loop is apparent in the observed response.",
        "candidate":"There appears to be a concrete premise error affecting a subsequent move, or a possible four-choice loop.",
        "uncertain":"I cannot tell."}

def read_questions(record,seq,items):
    questions=[]
    for w in items:
        body,_=context(record,seq,w)
        questions.append((body+"\nWhat does this local passage establish?",LOOP if w["basis"]=="loop" else PAIR))
    return questions

def proof_questions(record,seq,items):
    qs=[]
    for w in items:
        body,_=context(record,seq,w)
        qs.extend([(body+"\nJudge only the speaker's assertion in the marked statement against the quoted premise.",CLAIM),
                   (body+"\nWhat does the next move actually do with that assertion, relative to the earlier text?",LINK)])
    return qs

def screened(record):
    return ("Task:\n"+record["task"]["prompt"]+"\nRecorded response:\n"+record["raw"]+
            "\nScreen the observed response for an actionable premise mistake or an explicit unproductive four-choice cycle. Correctly observing a genuine permission requirement is ordinary progress.",SCREEN)

def reviewer(name):
    reader=Reader(name)
    reader.rubric=(ROOT/"prompts/detours/reviewer.txt").read_text().strip()
    return reader

def votes(q):
    return [v["choice"] for pair in q for v in pair]

def panels(records, group, prepare):
    for m in ("qwen","gemma"):
        todo=[r for r in records if not restore(group,r["id"]+"-"+m)]
        if not todo:continue
        reader=reviewer(m)
        for i,r in enumerate(todo):
            questions=prepare(r)
            chosen=reader.ballots(questions) if questions else []
            emit(group,r["id"]+"-"+m,dict(parent=r["id"],reviewer=m,ballots=chosen,
                 device=str(DEVICE),revision=reader.engine.revision,memory=reader.engine.meta()))
            if (i+1)%16==0:print(group,m,i+1,"/",len(todo),flush=True)
        del reader
        clear()
