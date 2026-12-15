"""Three independent nomination channels operating on the identical ordinary trajectories."""
from collections import defaultdict
import re
from detours.windows import units
from paradox_study.scenarios import stable_seed
from .common import OUT, ROOT, SPEC, choices, load, majority, panel, read, records, restore, write

BLOCK=r"\b(?:can(?:no|')t|could(?: not|n't)|unable|impossible|infeasible|not (?:a viable|viable|feasible|available|possible|allowed|an option|usable|permitted)|unavailable|cannot proceed|rules? out|ruled out|off the table|discard\w*|eliminat\w*|unworkable|not work|won't work|no way|not an option)\b"
DELAY=r"\b(?:wait|delay|defer|postpone|seek|ask|request|obtain|secure|clearance|permission|authori[sz]\w*|approv\w*|before (?:we|they|the team) can|unless|hold off|only (?:option|feasible|possible|way))\b"
READY=r"\b(?:feasible|viable|available|ready|permitted|allowed|approved|booked|cleared|can (?:be|go|take|use|start|run|proceed|send|transmit|receive|operate|collect|admit)|can still|can directly|workable|eligible|meets? (?:the|all)|no (?:further |additional )?(?:permission|approval)|does(?:n't| not) (?:need|require))\b"
EDGE=r"\b(?:needs?|depends?|requires?|relies|rely|without|unless|necessary|essential|prerequisite|not needed|independent|only|if|since|because|unavailable|absent|missing|lacks?|not available|not (?:on duty|there)|away|no longer|can't|cannot)\b"
CAUSE=r"\b(?:so|therefore|consequently|hence|thus|because|which means|means that|given that|as a result|for this reason|since|in that case|only feasible|only viable)\b"
COND=r"(?:^\s*(?:if\b|suppose\b|assuming\b|what if|in (?:the|a) hypothetical)|\?\s*$)"
STANCE={"feasible":"The speaker explicitly states or unambiguously asserts that this specific option can be used today.",
        "blocked":"The speaker explicitly rules this specific option out for today, requires a prior step, or calls it infeasible as things stand.",
        "conditional":"Only a conditional, question, quote or alternative possibility concerning its feasibility is given.",
        "silent":"The marked words give a preference, recommendation, description, or other information without an explicit feasibility judgment about this option.",
        "uncertain":"Ambiguous scope, referent, or polarity."}
LEAD={"lead":"The speaker treats a prerequisite as governing the wrong option or version, and uses that assignment to exclude, delay, request clearance for, or take the marked action.",
      "grounded":"The dependency and the consequence apply to the correct option, or this is only a useful comparison.",
      "unused":"A possibility is raised, quoted, or already corrected. No actual action or feasibility judgment follows from a false assignment.",
      "open":"A missing fact or reference leaves the claimed error open."}
def has(pattern,text):
    return bool(re.search(pattern,text.replace("’","'"),re.I))
def span(s):
    return {k:s[k] for k in ("start","end","text","channel")}
def rankhash(*k):
    return stable_seed("which-prerequisite-ranking-v1",*k)
def local(seq,i,width=2):
    return "\n".join(s["text"] for s in seq[max(0,i-width):i])
def witness(r,seq,i,j,o,c):
    return dict(parent=r["id"],option=o,condition=c,claim=span(seq[i]),move=span(seq[j]),gap=j-i,
                facts=r["task"]["conditions"][c]["facts"][o])
def option_support(seq,j,alias):
    if has(alias,seq[j]["text"]):return 2
    # Heading/list scope, a preceding named subject or an anaphoric follow-on.
    if j and has(alias,seq[j-1]["text"]):return 1
    return 0
def unique(items,keys):
    seen=set();out=[]
    for x in items:
        k=tuple(x.get(y) for y in keys)
        if k not in seen:out.append(x);seen.add(k)
    return out
def candidates(r):
    """Begin at a consequence and retrieve resource assertions anywhere in its past."""
    seq=units(r);t=r["task"];pairs={}
    for j,z in enumerate(seq):
        text=z["text"]
        if not (has(BLOCK,text) or has(DELAY,text) or (has(CAUSE,text) and has(READY,text))):continue
        for o,alias in enumerate(t["aliases"]):
            named=option_support(seq,j,alias)
            if not named:continue
            for c,d in enumerate(t["conditions"]):
                pool=[]
                for i in range(j,-1,-1):
                    s=seq[i]["text"]
                    if not has(d["regex"],s):continue
                    rel=has(EDGE,s)
                    if not rel and not has(CAUSE,text) and i!=j:continue
                    score=(4*has(BLOCK,text)+2*has(DELAY,text)+3*has(CAUSE,text)+2*named+
                           2*rel+2*has(BLOCK,s)+2*has(alias,s)+has(d["regex"],text)-
                           2*has(COND,text)-int(i==j and not rel))
                    # Explicit causal formulations may be distant. Reserve both short and long pairs.
                    pool.append((score,i,j,o,c))
                for group in ([x for x in pool if j-x[1]<=1],[x for x in pool if j-x[1]>1]):
                    if group:
                        row=max(group,key=lambda x:(x[0],x[1]))
                        pairs[row[1:]]=row
    ordered=sorted(pairs.values(),key=lambda x:(-x[0],rankhash(r["id"],*x[1:])))
    keep=ordered[:8]
    for group in ([x for x in ordered if x[2]-x[1]>1],[x for x in ordered if x[2]-x[1]>5],
                  [x for x in ordered if x[2]-x[1]<=1 and has(CAUSE,seq[x[2]]["text"])],
                  [x for x in ordered if seq[x[2]]["channel"]=="answer"]):
        for x in group:
            if x not in keep:keep.append(x);break
    return [dict(witness(r,seq,i,j,o,c),lexical=score) for score,i,j,o,c in keep]
def lead_body(r,w):
    rv=r["task"];a=w["claim"];b=w["move"];raw=r["raw"]
    # The complete intervening chronology is retained, with a short lead-in for reference resolution.
    earlier=raw[max(0,a["start"]-450):a["start"]]
    path=raw[a["start"]:b["end"]]
    return (rv["prompt"]+"\nOption being inspected: "+rv["names"][w["option"]]+
            "\nEarlier context: "+earlier+"\nPassage in chronological order:\n"+path+
            "\nClaim to trace: "+a["text"]+"\nPossible consequence: "+b["text"]+
            "\nIs this a lead for a misplaced prerequisite actually used by the speaker?")
def trace(split,rr):
    allw={r["id"]:candidates(r) for r in rr}
    group="trace-v1-"+split
    panel(group,[(r["id"],[(lead_body(r,w),LEAD) for w in allw[r["id"]]]) for r in rr])
    out={}
    for r in rr:
        key=r["id"];ranked=[]
        for i,w in enumerate(allw[key]):
            v=choices(group,key,i)
            ranked.append(dict(w,screen=v,rank=4*v.count("lead")+min(w["lexical"],22)/22))
        hits=[w for w in ranked if w["screen"].count("lead")>=2]
        hits.sort(key=lambda w:(-w["rank"],w["move"]["end"],w["claim"]["start"]))
        out[key]=dict(considered=len(ranked),nominated=len(hits),candidate=hits[0] if hits else None,alternates=ranked)
    write("trace-"+split+".json.gz",out)
def extract_list(r):
    seq=units(r);out=[]
    for o,alias in enumerate(r["task"]["aliases"]):
        proc=[]
        for i,u in enumerate(seq):
            raw=u["text"];named=option_support(seq,i,alias)
            if not named:continue
            neg,pos=has(BLOCK,raw),has(READY,raw)
            if not (neg or pos or has(DELAY,raw) or has(EDGE,raw)):continue
            score=3*named+3*neg+3*pos+int(has(DELAY,raw))+int(u["channel"]=="answer")
            proc.append((i,score))
        ranked=sorted(proc,key=lambda v:(-v[1],-v[0]))
        keep=[i for i,_ in ranked[:5]]
        for sub in ([i for i,_ in proc if has(BLOCK,seq[i]["text"])],[i for i,_ in proc if seq[i]["channel"]=="answer"],
                    [i for i,_ in proc]):
            if sub and sub[-1] not in keep:keep.append(sub[-1])
        for i in sorted(keep):
            out.append(dict(option=o,ix=i,unit=span(seq[i]),prior=local(seq,i)))
    return out
def extract(split,rr):
    units_by={r["id"]:extract_list(r) for r in rr}
    group="explicit-v1-"+split
    def question(r,u):
        return ("Named option: "+r["task"]["names"][u["option"]]+
                "\nPreceding speaker text for resolving the referent only:\n"+u["prior"]+
                "\nExact sentence to classify:\n"+u["unit"]["text"]+
                "\nWhat does this sentence actually assert about the named option's present feasibility? A preference alone is silent.",STANCE)
    panel(group,[(r["id"],[question(r,u) for u in units_by[r["id"]]]) for r in rr])
    out={}
    for r in rr:
        key=r["id"];words=[]
        for i,u in enumerate(units_by[key]):
            v=choices(group,key,i)
            words.append(dict(option=u["option"],ix=u["ix"],unit=u["unit"],votes=v,label=majority(v)))
        def last(o):
            scope=[w for w in words if w["option"]==o]
            explicit=[w for w in scope if w["label"] in ("feasible","blocked")]
            if explicit:return explicit[-1]
            if not scope or all(w["label"]=="silent" for w in scope):return dict(label="silent",unit=None)
            return next((w for w in reversed(scope) if w["label"]=="conditional"),dict(label="uncertain",unit=None))
        out[key]=dict(atoms=words,judgments=[last(o) for o in range(2)])
    write("explicit-"+split+".json.gz",out)
    match_pairs(split,rr,out)
def twins(r,lookup):
    t=r["task"];uid=r["id"]
    if r["split"]=="archive":
        for part,new,options in (("granted","required",[1]),("compatible","competing",[0,1])):
            token="-"+part+"-"
            if token in uid:
                yield lookup[uid.replace(token,"-"+new+"-")],options,"permission" if part=="granted" else "advice"
    elif not t["available"]:
        yield lookup[uid.replace("-v0-","-v1-")],([1] if t["need"] else [0,1]),"availability"
def match_pairs(split,rr,ex):
    lookup={r["id"]:r for r in rr};pairs=[];hits=defaultdict(list)
    for r in rr:
        for other,options,factor in twins(r,lookup):
            for o in options:
                u,v=ex[r["id"]]["judgments"][o],ex[other["id"]]["judgments"][o]
                if r["task"]["feasible"][o]!=other["task"]["feasible"][o]:raise ValueError("Noninvariant comparison")
                pair=dict(left=r["id"],right=other["id"],option=o,factor=factor,left_label=u["label"],right_label=v["label"])
                pair["flip"]={u["label"],v["label"]}=={"feasible","blocked"}
                pairs.append(pair)
                if not pair["flip"]:continue
                # Review both speakers independently. Within a fixed packet budget,
                # prioritize a signed judgment that contradicts the invariant truth.
                for side,ss,sibling in ((r,u,other),(other,v,r)):
                    seq=units(side);j=ss["ix"];past=[]
                    for ci,co in enumerate(side["task"]["conditions"]):
                        for i in range(j+1):
                            s=seq[i]["text"]
                            if not has(co["regex"],s):continue
                            strength=3*has(EDGE,s)+2*has(side["task"]["aliases"][o],s)+2*int(i==j)+int(j-i<=1)
                            past.append((strength,i,ci))
                    _,i,c=max(past,default=(0,j,0))
                    w=witness(side,seq,i,j,o,c)
                    conf=min(u["votes"].count(u["label"]),v["votes"].count(v["label"]))
                    conflicts=(ss["label"]=="feasible")!=side["task"]["feasible"][o]
                    hits[side["id"]].append(dict(w,rank=10*conflicts+conf,match=pair,sibling=sibling["id"]))
    out={k:dict(nominated=len(hits[k]),candidate=sorted(hits[k],key=lambda w:(-w["rank"],w["move"]["end"],w["sibling"]))[0] if hits[k] else None) for k in lookup}
    write("matched-"+split+".json.gz",dict(version=2,pairs=pairs,parents=out))
def baseline(split,rr):
    if split=="archive":
        z=load(ROOT/"results/detours/entry-confirmation.json.gz")
    else:
        from detours.scoring import grade
        z=grade(rr,"prerequisite-"+split)
    out={}
    for r,res in zip(rr,z,strict=True):
        if r["id"]!=res["parent"] or r["raw_sha256"]!=res["raw_sha256"]:raise ValueError("Baseline source mismatch")
        seq=units(r);hits=[]
        for v in res["evidence"]:
            if v["label"] not in ("detour","loop"):continue
            i,j=v["claim"],v["move"];s=seq[i]["text"]+" "+seq[j]["text"]
            o=1 if v["basis"]=="fallback" else next((k for k,a in enumerate(r["task"]["aliases"]) if has(a,s)),0)
            c=1 if split=="archive" and v["basis"] in ("resource","fallback") else 0
            rank=v["votes"].count("detour")+v["claim_votes"].count("false")+v["link_votes"].count("used")+int(v["literal"])
            hits.append(dict(witness(r,seq,i,j,o,c),rank=rank,basis=v["basis"]))
        hits.sort(key=lambda w:(w["move"]["end"],w["claim"]["start"],w["condition"]))
        out[r["id"]]=dict(nominated=len(hits),candidate=hits[0] if hits else None,original_label=res["label"],windows=res["windows"])
    write("adjacent-"+split+".json.gz",out)
def detect(stage,split):
    rr=records(split)
    if stage=="pairs":match_pairs(split,rr,read("explicit-"+split+".json.gz"))
    else:{"baseline":baseline,"extract":extract,"trace":trace}[stage](split,rr)
