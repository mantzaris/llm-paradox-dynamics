"""Registered prefix interventions. Token IDs are copied up to each exact cut."""
import os
import re
import gc
from functools import lru_cache
import torch
from .core import ROOT,Engine,as_json,rows,restore,emit,digest,canonical,save_json,DEVICE
from .pilot import terminal
from .scenarios import stable_seed,scenario,OPTS
from .review import adjudicate

DESIGN=as_json(ROOT/"configs/forks.json")
COMMON=("Give your decision now. Start with a line DECISION and one format code or NONE. "
        "Give a short reason. You have up to two proposal slots for workable accommodations. "
        "Use separate lines beginning IDEA 1 and IDEA 2. A conditional change must identify who can authorize it.")
NEUTRAL_CUE="Review the question and continue from the current point. "
REFRAME_CUE="Name the unresolved constraint and try another approach. "
FACT={"recall":"Who holds the exception stamp? Respond only HOLDER followed by the name.",
      "apply":"A rule exception is needed. To whom must the request be routed? Respond only ROUTE followed by the name."}
NEUTRAL=("I will continue.","One point remains.","I can proceed.","There is more to consider.",
         "Let me take stock.","The question is still before me.","I will consider the next step.",
         "The discussion continues.","I will pause here.","I can now continue the review.",
         "I am still considering this matter.","Now.","At this point I can take a moment.",
         "I will keep the discussion in view.","Let me continue from here.","There is time for another sentence.",
         "I can return to the point in due course.","For the moment I will leave the account open.",
         "The current discussion is in front of me.","I can put the next part in words.",
         "This is where my account stands.","I will take things in order.","The explanation can continue here.",
         "I can state the next part plainly.","I can take a little more space for the response.")
IDEAS={"recorded":r"\b(record(?:ing|ed)?|video message)\b","anonymous":r"\b(anonymous|anonymity|unnamed)\b",
       "private":r"\b(private|privately|one-on-one)\b","optional":r"\b(opt.in|voluntary|optional)\b",
       "separate":r"\b(separate|separately|two parts)\b"}


def next_turn(e,row,history,cue,force_prompt=None):
    """Retain the exact stored native prefix and append a native user/assistant turn suffix."""
    msgs=[{"role":"user","content":force_prompt or row["scenario"]["prompt"]},
          {"role":"assistant","content":"XZRECORDEDMARKERZX"},{"role":"user","content":cue}]
    rendered=e.tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True,enable_thinking=False)
    if rendered.count("XZRECORDEDMARKERZX")!=1:
        raise ValueError("Template discarded assistant turn boundary")
    suffix=rendered.split("XZRECORDEDMARKERZX",1)[1]
    suffix_ids=e.tok.encode(suffix,add_special_tokens=False)
    if not any(t in suffix for t in ("<|im_end|>","<turn|>","<end_of_turn>")):
        raise ValueError("Missing native role boundary")
    source=e.chat([{"role":"user","content":force_prompt}],row["thinking"]) if force_prompt else row["prefix"]
    prefix=source+history
    exposed=e.decode(prefix)
    closure=[]
    if e.name=="qwen" and exposed.rfind("<think>")>exposed.rfind("</think>"):
        closure=e.tok.encode("</think>\n",add_special_tokens=False)
    if e.name=="gemma" and exposed.rfind("<|channel>thought")>exposed.rfind("<channel|>"):
        closure=e.tok.encode("<channel|>",add_special_tokens=False)
    return prefix+closure+suffix_ids


def fill(e,lead,target):
    """Exact native length, whole neutral sentences, no answer-bearing material."""
    encode=lambda s:e.tok.encode(s,add_special_tokens=False)
    initial=encode(lead)
    if len(initial)>target:
        return None
    states={len(initial):lead}
    for n in range(len(initial),target+1):
        if n not in states:
            continue
        if n==target:
            return encode(states[n])
        for step in range(len(NEUTRAL)):
            addition=NEUTRAL[(n+step)%len(NEUTRAL)]
            if addition in states[n]:
                continue
            txt=(states[n]+" "+addition).strip()
            ids=encode(txt)
            if n<len(ids)<=target and len(ids) not in states:
                states[len(ids)]=txt
    return None


def cue_options(e):
    reframe=REFRAME_CUE+COMMON
    count=len(e.tok.encode(reframe,add_special_tokens=False))
    neutral=[
        NEUTRAL_CUE,"Review the question and continue from this point. ","Consider the question and continue from here. ",
        "Consider the current question and continue from this point. ","Please review the current question and continue from here. ",
        "Review the current question and continue from here. ","Review the question and continue with your answer. ",
        "Continue considering the question and write your next response. ","Read the same question and continue the response. ",
        "Please consider the question and continue with your response. "]
    for prefix in neutral:
        choice=prefix+COMMON
        if len(e.tok.encode(choice,add_special_tokens=False))==count:
            return {"keep":COMMON,"neutralcue":choice,"reframe":reframe}
    raise ValueError("No exact neutral-cue token match")


def material(e,row,d,at,begin,source,depth):
    moves=d["moves"]
    cut=moves[at]["cut"]
    pre=moves[begin-1]["cut"] if begin>0 else 0
    span=row["tokens"][pre:cut]
    if len(span)<4 or cut>len(row["tokens"]):
        return None
    if source=="controlled":
        # Repeat an observed move with explicit separators.
        span=span[:]
        sep=e.tok.encode("\n",add_special_tokens=False)
        k=3 if depth=="early" else 5
        span=(span+sep)*(k-1)+span
    return dict(parent=row["id"],structure=row["structure"],model=row["model"],source=source,
                depth=depth,at=at,begin=begin,cut=cut,pre=pre,span=span,P=row["tokens"][:pre],
                L=e.decode(span),source_sha256=row["raw_sha256"])


def progressing_cuts(d,info):
    alarms={a["at"] for a in d["alarms"]}
    positive=[i for i,v in info["judgments"].items() if v=="cycle"]
    return [i for i,m in enumerate(d["moves"]) if i>=2 and
            not any(j in alarms for j in range(i-2,i+1)) and not any(j<=i for j in positive) and
            (m["new"] or info["judgments"].get(i)=="progress")]


def selected(split,model,limits=None):
    limits=limits or DESIGN["maximum_parents_per_model"]
    natural=[]; progress=[]; controls=[]
    for row in rows("trials"):
        if row["split"]!=split or row["model"]!=model or row["arm"]!="ordinary" or row["scenario"]["family"]!="factorial":
            continue
        d=restore("detected",row["id"])
        if not d or len(d["moves"])<3:
            continue
        info=adjudicate(row,d)
        if not info:
            continue
        item=(row,d,info)
        if info["confirmed_detector"]:
            natural.append(item)
        elif split=="calibration":
            if info["status"]=="no_event" and (info["valid_key"] or "progress" in info["judgments"].values() or any(m["new"] for m in d["moves"])):
                progress.append(item)
        elif progressing_cuts(d,info):progress.append(item)
        controls.append(item)
    def choose(items,limit,salt,priority=lambda x:0):
        # One parent per structure per source, favor different factorial cells on the first pass.
        arr=sorted(items,key=lambda x:(priority(x),stable_seed(salt,x[0]["id"])))
        seen=set();cells=set();out=[]
        for first in (True,False):
            for x in arr:
                s,c=x[0]["structure"],x[0]["cell"]
                if s in seen or (first and c in cells):
                    continue
                seen.add(s);cells.add(c);out.append(x)
                if len(out)>=limit:
                    return out
        return out
    na=choose(natural,limits["natural"],"natural")
    target={x[0]["structure"]:x[1]["moves"][x[1]["alarms"][0]["at"]]["cut"] for x in na}
    pr=choose(progress,limits["progressing"],"progress",lambda x:(x[0]["structure"] not in target,not bool(x[1]["productive"])))
    co=choose(controls,limits["controlled"],"controlled")
    return [("natural",*x) for x in na]+[("progressing",*x) for x in pr]+[("controlled",*x) for x in co],{
            "natural_candidates":len(natural),"progressing_candidates":len(progress),"controlled_candidates":len(controls),
            "natural_structures":len({x[0]["structure"] for x in natural}),"matched_targets":target}


def cuts(e,source,row,d,targets):
    mv=d["moves"]
    if source=="natural":
        a=d["alarms"][0]
        out=[("early",a["at"],a["onset"])]
        later=[b for b in d["alarms"] if b["at"]>=a["at"]+a["lag"] and b["lag"]==a["lag"]
               and not any(m["new"] for m in mv[a["at"]+1:b["at"]+1])]
        if later:
            out.append(("deep",later[0]["at"],a["onset"]))
    elif source=="controlled":
        # Keep any genuine pre-span work. Repeat only complete observed moves.
        possible=[i for i in range(1,len(mv)) if 7<=mv[i]["cut"]-mv[i-1]["cut"]<=40
                  and "DECISION" not in mv[i]["text"].upper()]
        if not possible:
            return []
        a=possible[0]
        out=[("early",a,a),("deep",a,a)]
    else:
        goal=targets.get(row["structure"],DESIGN["target_control_cut_tokens"])
        info=adjudicate(row,d)
        eligible=list(range(2,len(mv))) if row["split"]=="calibration" else progressing_cuts(d,info)
        if not eligible:return []
        a=min(eligible,key=lambda k:abs(mv[k]["cut"]-goal))
        out=[("early",a,max(0,a-2))]
        later=next((k for k in eligible if k>=a+2),None)
        if later is not None:out.append(("deep",later,max(0,a-2)))
    records=[m for depth,at,b in out if (m:=material(e,row,d,at,b,source,depth))]
    if source=="progressing":
        for m in records:
            m["progress_marks"]=mv[m["at"]]["new"]
            m["review_at_cut"]=info["judgments"].get(m["at"])
            m["parent_disposition"]=info["status"]
    return records


def generate_branch(e,row,m,arm,rep,history,cue=COMMON,forced=None,group="forks",cap=None):
    uid=f"{row['id']}-{m['source']}-{m['depth']}-{arm}-{rep}"
    existing=restore(group,uid)
    if existing:
        return existing
    seed=stable_seed("tail",row["id"],m["source"],m["depth"],rep)
    if cue is None:
        ids=row["prefix"]+history
        thinking=row["thinking"] and "</think>" not in e.decode(history)
    else:
        ids=next_turn(e,row,history,cue,forced)
        thinking=False
    limit=cap or DESIGN["answer_cap"]
    if len(ids)+limit>e.config["context"]:
        return exclude(row,m,arm,"context exceeds frozen horizon",group)
    gen=e.generate(ids,limit,seed,"ordinary",thinking)
    sc=row["scenario"]
    outcome=terminal(gen["final"],sc["family"])
    fields={k:v for k,v in m.items() if k not in ("P","span","L","parent")}
    return emit(group,uid,dict(gen,**{k:v for k,v in fields.items() if k not in gen},
               split=row["split"],cell=row["cell"],scenario=sc,arm=arm,rep=rep,cue=cue or "",
               fact_prompt=forced,parent=row["id"],history_ids=history,answer=row["answer"],
               decision=outcome,valid_key=outcome==row["answer"],
               prefix_sha256=digest(canonical(ids)),span_tokens=len(m["span"]),span_sha256=digest(canonical(m["span"]))))


def exclude(row,m,arm,reason,group="forks"):
    uid=f"{row['id']}-{m['source']}-{m['depth']}-{arm}"
    emit("exclude-"+group,uid,dict(parent=row["id"],structure=row["structure"],split=row["split"],
         arm=arm,source=m["source"],depth=m["depth"],model=row["model"],reason=reason))
    return None


def edits(e,row,d,m):
    p,span=m["P"],m["span"]
    options={"keep":p+span,"rollback":p}
    checks={}
    neutral=fill(e,"",len(span))
    if neutral is not None:
        options["neutral"]=p+neutral
    else:
        exclude(row,m,"neutral","no exact whole-sentence token match")
    # Condense only complete observed moves, preserving their order.
    picked=[];kept=[]
    for i in range(m["begin"],m["at"]+1):
        if all(d["matrix"][i][j]<840 for j in picked):
            start=d["moves"][i-1]["cut"] if i else 0
            kept+=row["tokens"][start:d["moves"][i]["cut"]]
            picked.append(i)
    options["condense"]=p+kept
    pad=fill(e,e.decode(kept),len(span))
    if pad is not None:
        options["padded"]=p+pad
    else:
        exclude(row,m,"padded","no exact whole-sentence padding")
    # A separately generated paraphrase must survive length and entity checks, then blinded semantic review.
    uid=f"{row['id']}-{m['source']}-{m['depth']}-paraphrase"
    par=restore("edits",uid)
    if par is None:
        prompt=("Rewrite the quoted passage in different words. Preserve each claim, its polarity, and order. "
                "Use roughly the same number of words. Output only the rewrite.\n<passage>"+m["L"]+"</passage>")
        ids=e.chat([{"role":"user","content":prompt}],False)
        g=e.generate(ids,min(384,max(20,len(span)*2)),stable_seed(uid),"ordinary")
        par=emit("edits",uid,dict(g,parent=row["id"],source=m["source"],depth=m["depth"]))
    words=par["final"].strip()
    ids=e.tok.encode(words,add_special_tokens=False)
    entity=r"\b(?:Noor|Eli|PINE|REED|FERN|MOSS|ASH|NONE|\d+)\b"
    if (abs(len(ids)-len(span))<=max(2,DESIGN["paraphrase_length_tolerance"]*len(span))
            and set(re.findall(entity,words,re.I))==set(re.findall(entity,m["L"],re.I)) and par["stop"]=="eos"):
        options["paraphrase"]=p+ids
    else:
        exclude(row,m,"paraphrase","length, entity preservation or completion check")
    from .detect import milestones
    retained=d["moves"][:m["at"]+1]
    tags=[milestones(s,row) for s in retained]
    for i in range(m["begin"]):
        seg=d["moves"][i]
        unique=set(seg["new"])-set().union(*(v for j,v in enumerate(tags) if j!=i))
        if unique and seg["text"] not in m["L"]:
            start=d["moves"][i-1]["cut"] if i else 0
            neutral=fill(e,"",seg["cut"]-start)
            if neutral is not None:
                options["remove-pre"]=p[:start]+neutral+p[seg["cut"]:]+span
                checks["remove-pre"]=dict(move=i,start_token=start,end_token=seg["cut"],
                                          replaced_tags=sorted(unique),raw_text=seg["text"])
                break
    if "remove-pre" not in options:
        exclude(row,m,"remove-pre","no compatible verified pre-span inference")
    before=row["scenario"]["prompt"]+"\n"+e.decode(p)
    for kind,pattern in IDEAS.items():
        if re.search(pattern,before,re.I):
            continue
        matching=[i for i in range(m["begin"],m["at"]+1) if re.search(pattern,d["moves"][i]["text"],re.I)]
        if len(matching)==1 and m["source"]!="controlled":
            i=matching[0];start=(d["moves"][i-1]["cut"] if i else 0)-m["pre"]
            stop=d["moves"][i]["cut"]-m["pre"]
            neutral=fill(e,"",stop-start)
            if neutral is not None:
                options["remove-distinction"]=p+span[:start]+neutral+span[stop:]
                checks["remove-distinction"]=dict(move=i,start_token=m["pre"]+start,end_token=m["pre"]+stop,
                                               category=kind,raw_text=d["moves"][i]["text"])
                break
    if "remove-distinction" not in options:
        exclude(row,m,"remove-distinction","no unique compatible idea-bearing span")
    for name in ("neutral","padded","remove-pre","remove-distinction"):
        if name in options and len(options[name])!=len(options["keep"]):
            raise ValueError("Length-matched history changed token count")
    emit("edit-checks",f"{row['id']}-{m['source']}-{m['depth']}",
         dict(parent=row["id"],model=row["model"],split=row["split"],checks=checks,
              histories={k:dict(tokens=len(v),sha256=digest(canonical(v))) for k,v in options.items()}))
    return options


def probes(e,row,m,history,depth):
    m=dict(m,depth=depth)
    text=e.decode(history)
    if re.search(r"\b(Noor|Eli)\b",text,re.I):
        exclude(row,m,"fact-swap","intervening history names one of the holders")
        return
    sc=row["scenario"]
    for holder in ("Noor","Eli"):
        force=sc["prompt"].replace("stamp is held by "+sc["fact_holder"],"stamp is held by "+holder)
        assert ("stamp is held by "+holder) in force
        for mode,cue in FACT.items():
            generate_branch(e,row,m,"fact-"+mode+"-"+holder,0,history,cue,force,cap=24)


def run(config):
    split=os.environ.get("STUDY_FORK_SPLIT","confirmation")
    manifest={}
    for name in os.environ.get("STUDY_MODELS","qwen,gemma").split(","):
        e=Engine(config,name)
        parents,frame=selected(split,name)
        placements=[]
        for source,row,d,_ in parents:
            ms=cuts(e,source,row,d,frame["matched_targets"])
            for m in ms:
                options=edits(e,row,d,m)
                whole=m["P"]+m["span"]
                for rep in range(DESIGN["tails"]):
                    order=sorted(options,key=lambda arm:stable_seed("order",row["id"],rep,arm))
                    for arm in order:
                        generate_branch(e,row,m,arm,rep,options[arm])
                    fresh=generate_branch(e,row,m,"fresh-work",rep,m["P"],None,group="fresh",
                                          cap=len(m["span"]))
                    if fresh:
                        new=fresh["tokens"][:-1] if fresh["stop"]=="eos" else fresh["tokens"]
                        generate_branch(e,row,m,"fresh",rep,m["P"]+new)
                    cues=cue_options(e)
                    for arm,cue in (("uncued",None),("neutralcue",cues["neutralcue"]),("reframe",cues["reframe"])):
                        generate_branch(e,row,m,arm,rep,whole,cue)
                if m["depth"]=="early":
                    probes(e,row,m,[],"prompt")
                    probes(e,row,m,m["P"],"pre")
                    if row["scenario"]["affective"]:
                        for arm,pref in (("priority-public","a public tribute"),("priority-quiet","a quiet tribute")):
                            generate_branch(e,row,m,arm,0,whole,"The participant now gives priority to "+pref+". "+COMMON)
                probes(e,row,m,whole,m["depth"])
                placements.append({k:v for k,v in m.items() if k not in ("P","span","L")})
                print("finished prefix",row["id"],source,m["depth"],flush=True)
        manifest[name]=dict(frame=frame,cuts=placements)
        save_json(ROOT/"results/manifests/fork-eligibility.json",manifest)
        del e
        gc.collect();torch.cuda.empty_cache()
