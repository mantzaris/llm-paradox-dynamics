"""Matched native-token interventions at the earliest certified consequence."""
from bisect import bisect_left
import torch
from paradox_study.fork import next_turn
from paradox_study.scenarios import stable_seed
from .design import ROOT,OUT,SPEC,schedule
from .runtime import CONFIG, DEVICE, Engine, clear, digest, emit, restore, rows, write

def cut_points(engine, tokens, text, start, end):
    """Envelope of whole native tokens; every retained character belongs to the original response."""
    cache={0:""}
    def decoded(n):
        if n not in cache:cache[n]=engine.decode(tokens[:n])
        return cache[n]
    def search(char, upper):
        low,high=0,len(tokens)
        while low<high:
            mid=(low+high)//2
            if len(decoded(mid))<char:low=mid+1
            else:high=mid
        if upper:
            while low<len(tokens) and (len(decoded(low))<char or not text.startswith(decoded(low))):low+=1
        else:
            while low and (len(decoded(low))>char or not text.startswith(decoded(low))):low-=1
        return low
    a,b=search(start,False),search(end,True)
    if not text.startswith(decoded(a)) or not text.startswith(decoded(b)) or not (len(decoded(a))<=start<end<=len(decoded(b))):
        raise ValueError("Native token span did not enclose the complete event")
    return a,b,len(decoded(a)),len(decoded(b))

def neutral(engine, n):
    """Concatenate pretokenized neutral sentences; residual positions are neutral punctuation."""
    phrases=(" I am considering the matter."," I will continue."," The discussion continues."," I can take a moment.",
             " I am still considering this."," There is more to say.")
    blocks=[engine.tok.encode(s,add_special_tokens=False) for s in phrases]
    single=engine.tok.encode(".",add_special_tokens=False)
    if len(single)!=1:raise ValueError("Expected one neutral punctuation token")
    ids=[]
    while n-len(ids)>=min(map(len,blocks)):
        options=[b for b in blocks if len(b)<=n-len(ids)]
        ids+=options[len(ids)%len(options)]
    return ids+single*(n-len(ids))

def select():
    from .scoring import VERSION
    detours=[];productive={}
    for spec in schedule("confirmation"):
        uid=spec["id"]
        z=restore(VERSION+"-confirmation-labels",uid)
        if not z:raise ValueError("Missing held-out endpoint "+uid)
        if z["first"]:
            detours.append(dict(id=uid,population="detour",event=z["first"]))
        else:
            entries=[v for v in z["evidence"] if v["label"]=="productive"]
            if entries:
                event=min(entries,key=lambda v:(v["cutoff"],v["statement"]["start"],v["basis"]))
                productive.setdefault((spec["structure"],spec["model"]),[]).append(dict(id=uid,population="productive",event=event))
    controls=[min(items,key=lambda x:x["id"]) for items in productive.values()]
    return detours+controls

def pilot_material():
    import gzip
    import json
    prior=ROOT/"results/revisit"
    audited=json.loads(gzip.decompress((OUT/"historical-development-d2.json.gz").read_bytes()))
    first=json.loads(gzip.decompress((prior/"selected-cases.json.gz").read_bytes()))
    second=json.loads(gzip.decompress((prior/"case-grounding-evidence.json.gz").read_bytes()))["selected_pair"]["record"]
    parents=[];records={}
    for item in audited:
        historic=item["record"];uid=historic["source_id"]
        r=dict(first[uid]["record"] if uid in first else second)
        wanted="detour" if r["model"]=="qwen" else "productive"
        ev=next(z for z in item["grading"]["evidence"] if z["label"]==wanted)
        if r["raw_sha256"]!=historic["source_sha256"]:raise ValueError("Historical pilot source mismatch")
        key="pilot-"+r["model"]+"-"+wanted
        t=dict(historic["task"],prompt_sha256=digest(r["prompt"].encode()))
        records[key]=dict(r,id=key,task=t,original_id=uid)
        parents.append(dict(id=key,population=wanted,event=ev))
    return parents,records

def fork_arms(pilot=False):
    if pilot:
        parents,sets=pilot_material()
    else:
        from .registration import check_gate
        check_gate()
        parents=select();sets={p["id"]:restore("targets",p["id"]) for p in parents}
    prefix="pilot-" if pilot else ""
    write(prefix+"eligibility.json",dict(device=str(DEVICE),rule=SPEC["branches"],
          parents=[dict(id=q["id"],population=q["population"],start=q["event"]["statement"]["start"],end=q["event"]["cutoff"]) for q in parents]))
    for model in SPEC["models"]:
        group=[(p,sets[p["id"]]) for p in parents if sets[p["id"]]["model"]==model]
        if not group:continue
        engine=Engine(CONFIG,model)
        for index,(p,r) in enumerate(group,1):
            uid=r["id"];w=p["event"];task=r["task"];a,b,pa,pb=cut_points(engine,r["tokens"],r["raw"],w["statement"]["start"],w["cutoff"])
            P=r["tokens"][:a];L=r["tokens"][a:b]
            if not L:raise ValueError("Empty empirical passage")
            pad=neutral(engine,len(L))
            cut=emit(prefix+"cuts",uid,dict(parent=uid,population=p["population"],event=w,prefix_tokens=P,passage_tokens=L,
                start_token=a,end_token=b,start_char=pa,end_char=pb,source_sha256=r["raw_sha256"],before=r["raw"][:pa],
                observed=r["raw"][pa:pb],neutral_text=engine.decode(pad),neutral_tokens=pad,device=str(DEVICE)))
            if cut["prefix_tokens"]!=P or cut["passage_tokens"]!=L:raise ValueError("Cut differs from stored material")
            for rep in range(1 if pilot else SPEC["fork_draws"]):
                fid=uid+"-fresh-"+str(rep)
                fresh=restore(prefix+"fresh",fid)
                if not fresh:
                    open_thought=(model=="qwen" and "</think>" not in engine.decode(P))
                    gen=engine.generate(r["prefix"]+P,len(L),stable_seed("detours-fresh",uid,rep),thinking=open_thought)
                    fresh=emit(prefix+"fresh",fid,dict(gen,parent=uid,rep=rep))
                alternative=list(fresh["tokens"])
                if alternative and alternative[-1] in engine.eos:alternative.pop()
                for arm,work in (("intact",L),("neutral",pad),("fresh",alternative)):
                    name=f"{uid}-{arm}-{rep}"
                    if restore(prefix+"answers",name):continue
                    seed=stable_seed("detours-answer",uid,rep)
                    history=P+work
                    ids=next_turn(engine,dict(r,scenario=task),history,SPEC["final_request"])
                    gen=engine.generate(ids,SPEC["answer_cap"],seed,thinking=False)
                    emit(prefix+"answers",name,dict(gen,parent=uid,population=p["population"],structure=task["structure"],
                         arm=arm,rep=rep,work=engine.decode(work),work_tokens=work,work_allowance=len(L),
                         prompt_sha256=task["prompt_sha256"],final_request=SPEC["final_request"]))
            print("forked",model,index,"/",len(group),uid,len(L),flush=True)
        del engine
        clear()
    if pilot:
        write("branch-pilot.json.gz",dict(cuts=rows("pilot-cuts"),answers=rows("pilot-answers"),fresh=rows("pilot-fresh"),
              source={uid:dict(original_id=r["original_id"],raw_sha256=r["raw_sha256"]) for uid,r in sets.items()}))

def dispatch(stage):
    if stage in ("branch","branch-pilot"):fork_arms(stage=="branch-pilot")
    elif stage=="endpoints":
        from .endpoints import run
        run()
    else:
        from .analysis import reduce
        reduce()
