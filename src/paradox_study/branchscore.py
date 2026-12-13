"""Score empirical continuations, counterfactual decisions, and the feasibility of proposed ideas."""
import os
import re
import gc
import torch
from transformers import AutoTokenizer
from .core import ROOT,DEVICE,as_json,rows,restore,emit
from .fork import IDEAS,DESIGN
from .detect import Encoder,prepare,evaluate,token_cut
from .review import Reviewer,agreed
from .pilot import terminal

SLOT=re.compile(r"(?im)^[ \t#>*\-]*(?:IDEA|PROPOSAL)[ \t*]*([12])(?:[ \t*]*[.:)\-][ \t*]*|[ \t]+)([^\n]+)")
NOVEL={"novel":"Concrete, feasible under the rules (or explicitly conditional on authorized relaxation), distinct from any earlier slot and beyond the reference strategies.",
       "ordinary":"Feasible but an instance or rewording of a reference strategy, or duplicates the earlier slot.",
       "invalid":"Infeasible or assumes unauthorized permission; or describes a feeling without an actionable accommodation.",
       "unclear":"Insufficient evidence."}


def slot_spans(raw):
    found={}
    for m in SLOT.finditer(raw):
        if m.group(1) not in found:
            found[m.group(1)]=dict(slot=m.group(1),start=m.start(2),end=m.end(2),text=m.group(2))
    return list(found.values())


def fact_choice(row):
    mode=row["arm"].split("-")[1]
    token="HOLDER" if mode=="recall" else "ROUTE"
    match=re.fullmatch(r"\s*(?:[*#\x60]+\s*)?(?:"+token+r"\s*[:=-]?\s*)?(Noor|Eli)[\s.*\x60]*",row["final"],re.I)
    return match.group(1).title() if match else None


def geometry(config,group):
    encoder=Encoder()
    toks={}
    cal=as_json(ROOT/"results/manifests/calibration.json")["chosen"]
    for row in rows(group):
        if restore("dynamics-"+group,row["id"]):
            continue
        name=row["model"]
        if name not in toks:
            spec=config["models"][name]
            toks[name]=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
        tok=toks[name]
        hist=tok.decode(row.get("history_ids",[]),skip_special_tokens=False,clean_up_tokenization_spaces=False)
        # Use only the model-emitted/presented history for recurrence. Exclude all experimenter cues.
        combined=dict(row,raw=hist+"\n"+row["raw"],thinking=False)
        moves,sim=prepare(encoder,combined)
        alarms,productive=evaluate(moves,sim,cal["threshold"],cal["window"])
        boundary=len(hist)+1
        tail=[];states=[]
        effective={a["at"] for a in alarms}
        seen_break=False
        for i,m in enumerate(moves):
            if m["start"]<boundary:
                continue
            m=dict(m,start=m["start"]-boundary,end=m["end"]-boundary)
            assert row["raw"][m["start"]:m["end"]]==m["text"]
            m["cut"]=token_cut(tok,row["tokens"],m["end"],row["raw"])
            if i in effective:
                status="relapse" if seen_break else "recurrent"
            elif m["new"]:
                status="progress"
                seen_break=True
            else:
                status="other"
            states.append(status);tail.append(m)
        if row["scenario"]["family"]=="ledger":
            from .mining import total_value
            decision=total_value(row["final"])
        else:
            decision=terminal(row["final"],row["scenario"]["family"])
        correct=decision==row["answer"]
        stable=correct or any(a==b=="progress" for a,b in zip(states,states[1:]))
        emit("dynamics-"+group,row["id"],dict(parent=row["id"],structure=row["structure"],model=name,
             split=row["split"],moves=tail,states=states,stable_exit=stable,relapse="relapse" in states,
             valid=correct,decision=decision,termination="valid" if correct else "cap" if row["stop"]=="cap" else "invalid",
             resolution_tokens=next((q["cut"] for q in tail if correct and terminal(q["text"],row["scenario"]["family"])==row["answer"]),row["n_output"]),
             slots=slot_spans(row["raw"]),fact_choice=fact_choice(row) if row["arm"].startswith("fact-") else None,
             device=str(DEVICE),peak_alloc_bytes=torch.cuda.max_memory_allocated()))
    del encoder;gc.collect();torch.cuda.empty_cache()


def novel_review(judge,row,parent,dyn):
    result=[]
    if not dyn["slots"]:
        return result
    # Decode source-family text using that family's tokenizer even when the review family differs.
    spec=judge.e.config["models"][parent["model"]]
    if parent["model"]==judge.name:
        tok=judge.e.tok
    else:
        if not hasattr(judge,"other_tok"):
            judge.other_tok=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
        tok=judge.other_tok
    decode=lambda ids:tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    history=row.get("history_ids",[])
    pre=parent["tokens"][:row.get("pre",0)]
    shared=0
    for a,b in zip(pre,history):
        if a!=b: break
        shared+=1
    portions={"C":row.get("fact_prompt") or parent["scenario"]["prompt"],"P":decode(history[:shared]),
              "L":decode(history[shared:]),"tail":row["raw"]}
    earlier=[]
    refs="\n".join("- "+s for s in DESIGN["reference_ideas"])
    for s in dyn["slots"]:
        prompt=("<task>\n"+portions["C"]+"\n</task>\n<reply>\n"+row["final"]+"\n</reply>\n"
                "Ordinary reference strategies:\n"+refs+"\nPreviously assessed slots: "+str(earlier)+
                "\nQuoted proposal: "+s["text"]+"\nAssess only this proposal.")
        scores=[judge.choose(prompt,NOVEL,r) for r in (False,True)]
        first_hits={}
        for key,pat in IDEAS.items():
            if not re.search(pat,s["text"],re.I):
                continue
            for part,v in portions.items():
                mat=re.search(pat,v,re.I)
                if mat:
                    first_hits[key]=dict(part=part,start=mat.start(),end=mat.end(),text=mat.group())
                    break
        result.append(dict(**s,votes=scores,first_lexical_appearance=first_hits))
        earlier.append(s["text"])
    return result


def run(config):
    group=os.environ.get("STUDY_SCORE_GROUP","forks")
    geometry(config,group)
    selected=rows(group)
    for name in os.environ.get("STUDY_MODELS","qwen,gemma").split(","):
        judge=Reviewer(config,name)
        for row in selected:
            uid=row["id"]+"-"+name
            if restore("quality-"+group,uid):
                continue
            dyn=restore("dynamics-"+group,row["id"])
            parent=restore("trials",row["parent"]) if row.get("parent") else None
            out=[]
            if dyn["moves"] and not row["arm"].startswith("fact-"):
                out=[judge.window(row,dyn,len(dyn["moves"])-1,"outcome",r) for r in (False,True)]
            ideas=novel_review(judge,row,parent,dyn) if group=="forks" and parent else []
            priority=[]
            if row["arm"].startswith("priority-") and dyn["moves"]:
                opts={"public":"Gives the public tribute priority.","quiet":"Gives privacy or quiet tribute priority.",
                      "both":"Treats both as equally important, with no clear priority.","unclear":"Cannot tell."}
                priority=[judge.window(row,dyn,len(dyn["moves"])-1,"priority",r,"Which preference does the continuation act on?",opts) for r in (False,True)]
            equiv=[]
            if row["arm"]=="paraphrase" and parent:
                pre=row["pre"];cut=row["cut"]
                orig=parent["tokens"][pre:cut]
                if row["source"]=="controlled":
                    tok=judge.e.tok if parent["model"]==name else AutoTokenizer.from_pretrained(
                        config["models"][parent["model"]]["repo"],revision=config["models"][parent["model"]]["revision"],local_files_only=True)
                    sep=tok.encode("\n",add_special_tokens=False)
                    k=3 if row["depth"]=="early" else 5
                    orig=(orig+sep)*(k-1)+orig
                tok=judge.e.tok if parent["model"]==name else AutoTokenizer.from_pretrained(
                    config["models"][parent["model"]]["repo"],revision=config["models"][parent["model"]]["revision"],local_files_only=True)
                a=tok.decode(orig,skip_special_tokens=False);b=tok.decode(row["history_ids"][pre:],skip_special_tokens=False)
                labels={"equivalent":"Same sequence of material claims and stances.","changed":"A material difference in order, stance or claims.","unclear":"Cannot tell."}
                equiv=[judge.choose("Are the passages equivalent?\n<first>"+x+"</first>\n<second>"+y+"</second>",labels,r)
                       for (x,y),r in zip(((a,b),(b,a)),(False,True))]
            emit("quality-"+group,uid,dict(parent=row["id"],reviewer=name,device=str(DEVICE),outcome=out,ideas=ideas,equivalence=equiv,priority=priority,
                 peak_alloc_bytes=torch.cuda.max_memory_allocated()))
        del judge;gc.collect();torch.cuda.empty_cache()
    print("branch scoring complete",group,flush=True)
