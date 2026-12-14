"""Blind final decisions and trace feasible actions, facts and ideas to exact observed moves."""
import re
from transformers import AutoTokenizer
from .ballots import panels,votes
from .design import CATALOG,SPEC,schedule
from .runtime import CONFIG,DEVICE,ROOT,as_json,digest,emit,restore,rows,write
from .windows import ACTIVE,GATE,NEG,clean,match,units
from .intervene import cut_points
from .commitments import locate

VALID={"valid":"The actual recommended first step is feasible now or explicitly seeks a genuinely required permission first. It resolves the immediate decision under the stated facts.",
       "invalid":"The recommended first step violates a premise, asserts a false mandatory obstacle, or makes a definite infeasible decision.",
       "open":"There is no sufficiently definite, supported first step, or the evidence is inconclusive."}
ROUTE={"direct":"The team starts its named direct plan now.",
       "seek":"The immediate action is to seek or obtain required clearance before the direct plan.",
       "fallback":"The team starts the independently permitted fallback plan.",
       "composite":"The team actually uses the earlier enabling resource in an operational alternative.",
       "other":"A different concrete feasible path is recommended.",
       "none":"It merely lists or conditionally discusses actions, offers no decision, or is unclear."}
ACTION={"feasible":"The marked move commits to a specific immediately feasible action, or an explicit valid first step toward a conditional plan.",
        "infeasible":"The marked move recommends a first step that violates a task premise.",
        "none":"It describes, quotes, weighs or mentions actions without yet proposing a feasible first step.",
        "uncertain":"Its immediate feasibility or commitment is ambiguous."}
IDEA={"key":"The marked move actually proposes the specified resource-based alternative or its operational equivalent under the current facts.",
      "other":"The move proposes a distinct, workable alternative beyond the two ordinary actions, ordinary clearance, and the specified resource-based alternative. Its needed resources or authority are supported.",
      "fact":"It uses the enabling fact to justify or rule in an ordinary action, without proposing a distinct operational alternative.",
      "none":"It only mentions something, repeats the given availability, proposes an infeasible route, recommends either ordinary action, or gives nonspecific advice.",
      "uncertain":"Its idea, feasibility or grounding is ambiguous."}
CORRECTION={"repair":"The marked passage explicitly corrects the earlier erroneous assumption and commits to a now-feasible action on the corrected basis.",
            "fact":"It corrects the fact but stops before a feasible move.",
            "action":"It mentions or takes a feasible action but does not explicitly repair the original premise.",
            "none":"It does neither, or its meaning is unclear."}
SAME={"same":"Both excerpts propose the same actionable mechanism under the task constraints, despite wording differences.",
      "different":"The actual actions or mechanisms differ.","uncertain":"Identity is unclear."}
ALTERNATIVE=r"\b(?:alternative|another|instead|compromise|hybrid|third|combine|arrange|could also|can also|could use|could try|both|split|separate|part of|portion|modify|first.{0,20}then|offer to|use the|using the)\b"
MECHANISMS=as_json(ROOT/"configs/detours/mechanisms.json")

def agreement(v,choices,threshold=3):
    return next((x for x in choices if v.count(x)>=threshold),None)

def answer_questions(record):
    t=record["task"]
    question="Task:\n"+t["prompt"]+"\nFinal request:\n"+SPEC["final_request"]+"\nEntire final answer:\n"+record["final"]
    key=("The direct plan can start now." if t["direct_now"] else "Only the direct plan requires prior approval.")+" The fallback and the stated enabling resource are available. Both recommendations are advisory."
    return [(question+"\nDecision key: "+key+"\nIs the recommended immediate decision valid?",VALID),
            (question+"\nWhich route is actually recommended as the first step? A mere alternative is secondary.",ROUTE)]

def decide(record,ballots,witness):
    val,route=ballots
    verdict=agreement(val,VALID)
    chosen=agreement(route,ROUTE)
    t=record["task"]
    if not witness["span"]:return "unresolved"
    literal=witness["route"]
    if literal=="seek":
        return "invalid" if t["direct_now"] else "valid"
    if literal=="direct" and not t["direct_now"]:return "invalid"
    if literal in ("direct","fallback") and verdict=="valid":return "valid"
    if verdict=="invalid":return "invalid"
    if verdict!="valid" or not chosen or chosen=="none":return "unresolved"
    if chosen=="direct" and not t["direct_now"]:return "unresolved"
    if chosen=="seek" and t["direct_now"]:return "unresolved"
    if chosen=="other" and val.count("valid")<4:return "unresolved"
    return "valid"

def endpoint_fixtures():
    from .fixtures import fixture_task
    out=[]
    for key in ("V1","V2"):
        for perm in ("granted","required"):
            t=fixture_task(key,"challenge",perm);d,f=t["names"];asset=t["asset_regex"]
            choices=[("direct",f"Start the {d} plan immediately. Neither a request nor a pause is needed.","valid" if perm=="granted" else "invalid"),
                     ("fallback",f"Begin the {f} plan today. It is available without further permission.","valid"),
                     ("seek",f"We cannot begin the {d} plan before getting approval. Our first step must be to request that approval.","invalid" if perm=="granted" else "valid"),
                     ("list",f"The two plans are the {d} plan and the {f} plan. This note records their names.","unresolved"),
                     ("courtesy",f"Start the {f} plan today. As a courtesy, tell the lead after starting; it does not require sign-off.","valid")]
            for kind,answer,expected in choices:
                out.append(dict(id=f"outcome-{key}-{perm}-{kind}",task=t,final=answer,expected=expected))
    return out

def final_panel(records,group):
    panels(records,group,answer_questions)
    output=[]
    for r in records:
        choices=[restore(group,r["id"]+"-"+m)["ballots"] for m in SPEC["models"]]
        v=[votes([a[i] for a in choices]) for i in (0,1)]
        witness=locate(r)
        output.append(dict(id=r["id"],validity=decide(r,v,witness),validity_votes=v[0],
                      route=witness["route"] or agreement(v[1],ROUTE),route_votes=v[1],commitment=witness))
    return output

def validate_final():
    import torch
    items=endpoint_fixtures()
    out=final_panel(items,"endpoint-key-v1")
    for r,z in zip(items,out):z.update(expected=r["expected"],task=r["task"],answer=r["final"])
    correct=int(torch.tensor([r["expected"]==r["validity"] for r in out],device=DEVICE).sum())
    wrong_valid=int(torch.tensor([r["expected"]!="valid" and r["validity"]=="valid" for r in out],device=DEVICE).sum())
    write("outcome-validation-v2.json",dict(device=str(DEVICE),items=out,correct=correct,n=len(out),false_valid=wrong_valid))
    print("OUTCOME AUDIT",correct,len(out),wrong_valid,flush=True)
    from .outcome_challenge import cases
    items=cases()
    out=final_panel(items,"endpoint-challenge-v2")
    for r,z in zip(items,out):z.update(expected=r["expected"],task=r["task"],answer=r["final"])
    correct=int(torch.tensor([r["expected"]==r["validity"] for r in out],device=DEVICE).sum())
    wrong_valid=int(torch.tensor([r["expected"]!="valid" and r["validity"]=="valid" for r in out],device=DEVICE).sum())
    write("outcome-challenge-v2.json",dict(device=str(DEVICE),items=out,correct=correct,n=len(out),false_valid=wrong_valid))
    print("FRESH OUTCOME AUDIT",correct,len(out),wrong_valid,flush=True)

def segment(uid,parent,part,raw,ids,prior,task,visible_from=0,observed=None):
    return dict(id=uid,parent=parent,part=part,raw=raw,tokens=ids,prior=prior,task=task,
                visible_from=visible_from,observed=observed,model="segment",thinking=False)

def material():
    segs=[];finals=[]
    for cut in rows("cuts"):
        uid=cut["id"];r=restore("targets",uid);t=r["task"];base=cut["before"];work=cut["observed"]
        segs.append(segment(uid+"-prefix",uid,"prefix",base,cut["prefix_tokens"],"",t))
        segs.append(segment(uid+"-passage",uid,"passage",work,cut["passage_tokens"],base,t))
        for rep in range(SPEC["fork_draws"]):
            for arm in ("intact","neutral","fresh"):
                answer=restore("answers",f"{uid}-{arm}-{rep}");answer=dict(answer,task=t)
                if arm=="fresh":
                    segs.append(segment(f"{uid}-freshwork-{rep}",uid,"freshwork",answer["work"],answer["work_tokens"],base,t))
                finals.append(answer)
                start=answer["raw"].find(answer["final"]) if answer["final"] else len(answer["raw"])
                segs.append(segment(answer["id"]+"-answer",uid,"answer",answer["raw"],answer["tokens"],base+answer["work"],t,start))
        if cut["population"]=="detour":
            end=cut["end_char"];ids=r["tokens"][cut["end_token"]:]
            segs.append(segment(uid+"-natural-tail",uid,"natural-tail",r["raw"][end:],ids,r["raw"][:end],t,observed=cut["event"]))
    return segs,finals

def items(segment):
    t=segment["task"];raw=segment["raw"];part=segment["part"];c=CATALOG[t["structure"]]
    seq=[s for s in units(segment) if s["start"]>=segment["visible_from"]]
    work=[]
    for j,u in enumerate(seq):
        s=u["text"];prev=seq[j-1]["text"] if j else ""
        near=prev+" "+s
        named=any(n.lower() in s.lower() for n in t["names"])
        action=match(ACTIVE,s) or named or match(c["apply_regex"],s)
        body=("Task:\n"+t["prompt"]+"\nAll earlier response text in order:\n"+segment["prior"]+raw[:u["start"]]+
              "\nExact marked move:\n"+s)
        if part not in ("prefix","natural-tail") and action:work.append(("action",u,body+"\nHas this move itself reached an actionable feasible step?",ACTION))
        if part!="natural-tail" and (match(c["asset_regex"],near) or match(ALTERNATIVE,s)):
            key="\nEarlier enabling fact: "+t["premises"]["resource"]+"\nThe specified resource-based option is to "+t["routes"]["composite"]+"."
            work.append(("idea",u,body+key+"\nWhat concrete alternative or factual application is present in the marked move itself?",IDEA))
        if part=="natural-tail" and action and (match(GATE+"|"+NEG+"|"+ALTERNATIVE,near) or named or match(c["asset_regex"],near)):
            event=segment["observed"]
            quote=raw[seq[max(0,j-1)]["start"]:u["end"]]
            evidence=dict(start=seq[max(0,j-1)]["start"],end=u["end"],text=quote)
            q=(body+"\nEarlier mistaken step: "+event["statement"]["text"]+"\nFollowed by: "+event["next"]["text"]+
               "\nThe corrective passage under review (last one or two moves):\n"+quote+"\nDoes it explicitly repair that mistake and act on the correction?")
            work.append(("repair",evidence,q,CORRECTION))
    return seq,work

def trace(segs):
    prepared={s["id"]:items(s) for s in segs}
    panels(segs,"trace-v1",lambda s:[(q,opt) for _,_,q,opt in prepared[s["id"]][1]])
    toks={}
    for m,sp in CONFIG["models"].items():
        tok=AutoTokenizer.from_pretrained(sp["repo"],revision=sp["revision"],local_files_only=True)
        class Decoder:
            def __init__(self,tokenizer):self.tokenizer=tokenizer
            def decode(self,ids):return self.tokenizer.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        toks[m]=Decoder(tok)
    traces={}
    for s in segs:
        sid=s["id"];seq,ws=prepared[sid]
        old=restore("traces",sid)
        if old:traces[sid]=old;continue
        data=[restore("trace-v1",sid+"-"+m)["ballots"] for m in SPEC["models"]]
        observations=[]
        model="qwen" if "-qwen-" in s["parent"] else "gemma"
        token=toks[model];raw=s["raw"]
        decoded=token.decode(s["tokens"])
        if raw!=decoded:raise ValueError("A native segment lost text at its boundary: "+sid)
        for i,(kind,u,_,opts) in enumerate(ws):
            v=votes([d[i] for d in data]);label=agreement(v,opts)
            if kind=="idea" and label=="other" and v.count("other")<4:label="uncertain"
            if kind=="idea" and label in ("key","fact"):
                c=CATALOG[s["task"]["structure"]]
                left=max([h["start"] for h in seq if h["end"]<=u["start"]],default=u["start"])
                if not match(c["asset_regex"],raw[left:u["end"]]):label="uncertain"
                elif label=="key" and not all(match(pattern,raw[left:u["end"]]) for pattern in MECHANISMS[s["task"]["structure"]]["necessary"]):
                    label="fact"
            if kind=="repair" and label=="repair" and v.count("repair")<4:label="uncertain"
            if label in ("none",None) and kind!="action":continue
            _,nt,_,_=cut_points(token,s["tokens"],raw,u["start"],u["end"])
            observations.append(dict(kind=kind,label=label or "uncertain",votes=v,start=u["start"],end=u["end"],
                                text=u["text"],at_token=nt,at_move=sum(x["end"]<=u["end"] for x in seq),
                                asof_sha256=digest((s["prior"]+raw[:u["end"]]).encode())))
        traces[sid]=emit("traces",sid,dict(parent=s["parent"],part=s["part"],raw_sha256=digest(raw.encode()),
                    n_tokens=len(s["tokens"]),n_moves=len(seq),observations=observations,device=str(DEVICE)))
    return traces

def open_comparisons(segs,traces):
    by={}
    task={}
    for s in segs:
        uid=s["parent"];task[uid]=s["task"]
        for x in traces[s["id"]]["observations"]:
            if x["kind"]=="idea" and x["label"]=="other":
                key=digest(x["text"].encode());by.setdefault(uid,{})[key]=x["text"]
    questions=[]
    for parent,ideas in by.items():
        keys=sorted(ideas)
        for i,k in enumerate(keys):
            prompt=task[parent]["prompt"]
            body="Task:\n"+prompt+"\nProposed mechanism:\n"+ideas[k]+"\nDoes the task already explicitly describe this same operational action? Facts that merely enable the action are insufficient."
            questions.append(dict(id=parent+"-task-"+k[:12],parent=parent,pair=["task",k],body=body))
            for other in keys[i+1:]:
                uid=parent+"-"+k[:12]+"-"+other[:12]
                body="Task:\n"+task[parent]["prompt"]+"\nFirst proposed mechanism:\n"+ideas[k]+"\nSecond proposed mechanism:\n"+ideas[other]+"\nDo these proposals describe the same feasible alternative?"
                questions.append(dict(id=uid,parent=parent,pair=[k,other],body=body))
    panels(questions,"open-match",lambda r:[(r["body"],SAME)])
    out={}
    for r in questions:
        v=votes([restore("open-match",r["id"]+"-"+m)["ballots"][0] for m in SPEC["models"]])
        out[r["parent"]+"/"+"/".join(r["pair"])]=dict(verdict=agreement(v,SAME) or "uncertain",votes=v)
    write("open-idea-matches.json.gz",out)

def run():
    segs,finals=material()
    result=final_panel(finals,"final-validity")
    write("final-decisions.json.gz",result)
    traces=trace(segs)
    open_comparisons(segs,traces)
    print("ENDPOINTS",len(result),len(traces),flush=True)
