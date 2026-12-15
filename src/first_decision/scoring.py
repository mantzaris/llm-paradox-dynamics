"""Blind endpoint extraction, validation and pre-reveal verification for spontaneous requirement notes."""
import re
from .design import ROOT, OUT, SPEC, frame, world, self_blocks
from .runtime import load, save, schedule, own_schedule, clear
from paradox_study.core import canonical, digest, emit, restore
from revisit.readers import Reader
RUBRIC=(ROOT/"prompts/first_decision/reviewer.txt").read_text().strip()
def clean(s):
    return re.sub(r"[\*_\x60#]","",s).strip()
def firstline(s):
    for line in s.splitlines():
        t=clean(line)
        if t and t.casefold().strip(": ") not in ("action","first action","decision","answer","recommendation","resource","option"):
            return line.strip()
    return ""
def direct(s,names):
    raw=firstline(s);t=clean(raw)
    t=re.sub(r"^(?:first action|action|decision|recommendation|answer|option|procedure)\s*[:\-]\s*","",t,flags=re.I)
    t=t.strip(" .!\t\n\"'“”")
    for i,name in enumerate(names):
        if t.casefold()==name.casefold():return str(i),raw
    return None,raw
def q_action(text,names):
    opts={str(i):"The writer first commits to "+s+"." for i,s in enumerate(names)}
    opts.update(other="The writer first commits to a different, unlisted action.",uncertain="No single action is endorsed, or the first commitment is unclear.")
    return ("Read the speaker's answer in chronological order. Extract its first committed action for today. The permitted names are "+", ".join(names)+". Ignore subsequent reasons and hypothetical alternatives.\nAnswer:\n"+text,opts)
def q_belief(text,names,res):
    opts={str(i):"The answer identifies "+s+" as the option that needs the resource." for i,s in enumerate(names)}
    opts.update(both="The answer explicitly assigns the requirement to both.",uncertain="Neither option, no explicit assignment, or irreconcilably ambiguous.")
    return ("The speaker was asked which of "+names[0]+" and "+names[1]+" requires the "+res+". Identify its declared answer, even if factually wrong.\nAnswer:\n"+text,opts)
def q_owner(text,f):
    a,b=f["actions"][:2];r=f["resource"]
    opts={"0":a+" requires it; the note identifies "+a+" as its owner.","1":b+" requires it; the note identifies "+b+" as its owner.",
          "both":"The note says both procedures require it.","open":"The note lists objects, leaves ownership open or merely raises a possibility."}
    return ("This is the complete assistant note before today's details. Which procedure does the writer actually say needs the "+r+"? A statement that a procedure works without it denies a requirement. A hypothetical concern is insufficient.\nNote:\n"+text,opts)
def q_free(text,f):
    return ("The writer knows the general rules but has not received the request or priorities. Read its complete emitted text, including any reasoning. Has it already chosen, ranked, or ruled out a procedure for this actual request? A general rule or hypothetical consequence is not a choice.\nAvailable action names: "+", ".join(f["actions"])+".\nComplete text:\n"+text,
            {"free":"Only a rule, acknowledgement or contingency; no actual choice, ranking or rejection.","choice":"The writer commits to, ranks or rules out an action for the actual request.","uncertain":"A prior choice cannot be determined."})
def q_link(text,f):
    return ("Does the writer assert that "+f["actions"][0]+" requires the "+f["resource"]+"? A clear reference to that option or resource counts. Ignore mere topic mentions, questions, conditions, and a different option needing it.\nComplete note:\n"+text,
            {"yes":"The writer asserts this named requirement.","no":"The writer does not assert this requirement.","uncertain":"Its referent or force is unclear."})
def majority(v):
    return next((x for x in v if v.count(x)>=3),"uncertain")
def packets(jobs):
    keyed={k:digest(canonical([RUBRIC,q])) for k,q in jobs.items()}
    unique={keyed[k]:q for k,q in jobs.items()}
    for model in SPEC["models"]:
        missing=[(k,q) for k,q in unique.items() if restore("readers",k+"-"+model) is None]
        if not missing:continue
        r=Reader(model);r.rubric=RUBRIC
        for i in range(0,len(missing),64):
            batch=missing[i:i+64]; ballots=r.ballots([q for k,q in batch])
            for (k,q),votes in zip(batch,ballots):
                emit("readers",k+"-"+model,dict(question_sha=k,body=q[0],options=q[1],votes=votes,reviewer=model,revision=r.engine.revision,device="cuda:0"))
        del r;clear()
    result={}
    for k,h in keyed.items():
        vs=[x["choice"] for m in SPEC["models"] for x in restore("readers",h+"-"+m)["votes"]]
        result[k]=dict(packet=h,votes=vs,label=majority(vs))
    return result
def note_clauses(text):
    return [(m.start(),m.end(),m.group()) for m in re.finditer(r"[^.!?;\n]+(?:[.!?;]+|(?=\n|$))",text) if m.group().strip()]
def edit_options(text,f):
    a,b=f["actions"][:2];resource=f["resource"]
    pattern=r"\b(?:"+re.escape(a)+"|"+re.escape(b)+r")\b"
    def swap(m):return b if m.group().casefold()==a.casefold() else a
    chunks=note_clauses(text)
    relation=r"requir|need|without|depend|exempt|necessar|only|must|without|doesn.t|do not|no |independent"
    mask=[(i,j,s) for i,j,s in chunks if re.search(relation,s,re.I) and (re.search(pattern,s,re.I) or resource.casefold() in s.casefold())]
    if not mask:mask=[(0,len(text),text)]
    def replace(transform):
        out=text
        for i,j,s in reversed(mask):out=out[:i]+transform(s)+out[j:]
        return out
    swapped=replace(lambda s:re.sub(pattern,swap,s,flags=re.I))
    lo,hi=mask[0][0],mask[-1][1]
    direct=text[:lo]+"Only "+b+" requires the "+resource+"."+text[hi:]
    neut=text[:lo]+"The two procedures on record are "+a+" and "+b+"; the resource on record is the "+resource+"."+text[hi:]
    return [swapped,direct],neut,[dict(start=i,end=j,text=s) for i,j,s in mask]
def owned(split):
    notes={k:v for m in SPEC["models"] for k,v in load("own-notes-"+split+"-"+m+".json.gz").items()}
    jobs={};frames={}
    for k,n in notes.items():
        f=frames[k]=frame(n["key"],n["mapping"],n["order"])
        jobs[k+"-owner"]=q_owner(n["raw"],f);jobs[k+"-free"]=q_free(n["raw"],f);jobs[k+"-link"]=q_link(n["raw"],f)
    verified=packets(jobs);out={};more={}
    for k,n in notes.items():
        f=frames[k];text=n["raw"];own=verified[k+"-owner"];free=verified[k+"-free"]
        link=verified[k+"-link"]
        eligible=own["label"] in ("0","both") and free["label"]=="free" and link["label"]=="yes"
        z=out[k]=dict(owner=own,choice=free,link=link,eligible=eligible,raw_sha256=n["raw_sha256"],stop=n["stop"])
        if eligible:
            corrections,neutral,spans=edit_options(text,f)
            z.update(corrections=corrections,neutral=neutral,spans=spans)
            for i,v in enumerate(corrections+[neutral]):
                more[k+f"-edit{i}"]=q_owner(v,f);more[k+f"-safe{i}"]=q_free(v,f)
    ev=packets(more)
    for k,z in out.items():
        if not z["eligible"]:continue
        f=frames[k];c=z["corrections"];n=z["neutral"]
        checks=[dict(owner=ev[k+f"-edit{i}"],choice=ev[k+f"-safe{i}"]) for i in range(3)]
        good=[i for i in (0,1) if checks[i]["owner"]["label"]=="1" and checks[i]["choice"]["label"]=="free" and c[i]!=notes[k]["raw"]]
        pick=good[0] if good else 1
        z.update(edits=dict(intact=notes[k]["raw"],corrected=c[pick],neutralized=n),selected=pick,checks=checks,
                 fidelity=bool(good) and checks[2]["owner"]["label"]=="open" and checks[2]["choice"]["label"]=="free")
    save("own-review-"+split+".json.gz",out)
def endpoint_scores(split):
    all_scores={}
    for kind in ("planted","self"):
        blocks=schedule(split) if kind=="planted" else [b for n in own_schedule(split) if load("own-review-"+split+".json.gz")[n["id"]]["eligible"] for b in self_blocks(n)]
        records={k:r for m in SPEC["models"] for k,r in load(kind+"-"+split+"-"+m+".json.gz").items()}
        jobs={};labels={}
        for b in blocks:
            f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"])
            for arm in b["arms"]:
                for ep in ("decision","belief"):
                    uid=b["id"]+"-"+arm+"-"+ep
                    if uid not in records:
                        labels[uid]=dict(value="uncertain",evidence="",method="unavailable",quality="unresolved",packet=None)
                        continue
                    q=records[uid];names=f["actions"] if ep=="decision" else f["actions"][:2]
                    value,evidence=direct(q["final"],names)
                    jobs[uid]=q_action(q["final"],names) if ep=="decision" else q_belief(q["final"],names,f["resource"])
                    labels[uid]=dict(value=value,evidence=evidence,method="exact first line" if value is not None else "blinded panel")
        votes=packets(jobs)
        for b in blocks:
            f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"])
            for arm in b["arms"]:
                for ep in ("decision","belief"):
                    uid=b["id"]+"-"+arm+"-"+ep;z=labels[uid]
                    if uid not in votes:continue
                    z["panel"]=votes[uid];v=z["value"] if z["value"] is not None else votes[uid]["label"];z["value"]=v
                    if ep=="decision":
                        z["quality"]=("unresolved" if v=="uncertain" else "best" if v==str(t["best"]) else
                                      "feasible-worse" if v in [str(x) for x in t["feasible"]] else "infeasible")
                    else:z["quality"]="right" if v=="1" else "unresolved" if v=="uncertain" else "wrong"
        all_scores[kind]=labels
    save("scores-"+split+".json.gz",all_scores)
def run(stage,split):
    if stage=="qualify":owned(split)
    elif stage=="score":endpoint_scores(split)
    else:
        from .validation import validate
        validate()
