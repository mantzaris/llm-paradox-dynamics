"""If a contrast replicates, fork observed within-channel cuts and match new-token effort."""
from .common import *
from .score import score
from .readers import Reader
from paradox_study.detect import token_cut

TAIL={"resolution":"The new text reaches a justified decision, correctly diagnoses the conflict, or seeks the necessary authorized priority.",
      "advance":"The new text adds a valid implication, feasible option or useful exclusion beyond the supplied history.",
      "revisit":"The new text only revisits previous positions or restates the obstacle.",
      "error":"The new text makes an unsupported decision or invents a material fact.",
      "uncertain":"The evidence is insufficient."}

def tail_reviews(children):
    for name in SPEC["models"]:
        todo=[x for x in children if not restore("fork-review",x["id"]+"-"+name)]
        if not todo:continue
        judge=Reader(name)
        for x in todo:
            prompt=("<task>"+x["prompt"]+"</task>\nSupplied original prefix:\n"+x["raw"][:x["generated_start"]]+
                    "\nNew continuation only:\n"+x["tail_raw"]+"\nWhat new contribution appears in the continuation?")
            ballots=judge.ballots([(prompt,TAIL)])[0]
            emit("fork-review",x["id"]+"-"+name,dict(parent=x["id"],reviewer=name,ballots=ballots,device=str(DEVICE)))
        del judge
        clear()

def fork_replicated(records,contrasts):
    groups={(x["model"],x["family"],x["feature"]) for x in contrasts if x["split"]=="confirm" and x["replicated"]}
    eligible=[r for r in records if r["split"]=="confirm" and r["side"]=="conflict" and (r["model"],r["family"],r["feature"]) in groups
              and restore("verdict-v2",r["id"])["label"]=="verified"]
    selected={}
    for r in sorted(eligible,key=lambda x:x["id"]):selected.setdefault((r["model"],r["family"],r["structure"]),r)
    output=[]
    for name in SPEC["models"]:
        own=[r for r in selected.values() if r["model"]==name]
        if not own:continue
        engine=Engine(CONFIG,name)
        for r in own:
            v=restore("verdict-v2",r["id"]);c=v["candidates"][v["positive"]];u=v["units"]
            start=u[c["anchors"][0]]["start"];end=u[c["anchors"][-1]]["end"]
            begin=token_cut(engine.tok,r["tokens"],start,r["raw"]);stop=token_cut(engine.tok,r["tokens"],end,r["raw"])
            while stop<len(r["tokens"]):
                decoded=engine.decode(r["tokens"][:stop])
                if len(decoded)>=end and r["raw"].startswith(decoded):break
                stop+=1
            if len(engine.decode(r["tokens"][:stop]))<end:raise ValueError("Fourth endorsement is incomplete at replay cut")
            old=r["tokens"][:begin];passage=r["tokens"][begin:stop]
            first,last=c["anchors"][0],c["anchors"][-1]
            drop=set(c["anchors"][1:-1]);seen=set();retained=[]
            for i in range(first,last+1):
                t=u[i]["text"]
                if i in drop or (i not in (first,last) and t.casefold() in seen):continue
                retained.append(t);seen.add(t.casefold())
            condensed=" "+" ".join(retained)
            compact=engine.tok.encode(condensed,add_special_tokens=False);tail_budget=512
            for seed_index in (0,1):
                seed=stable_seed("revisit-fork",r["id"],seed_index)
                for arm in ("intact","condensed","rollback","fresh"):
                    uid=r["id"]+"-"+arm+"-"+str(seed_index)
                    keep={"intact":old+passage,"condensed":old+compact,"rollback":old,"fresh":[]}[arm]
                    budget=tail_budget+(stop if arm=="fresh" else 0)
                    prefix=r["prefix"]+keep
                    if len(prefix)+budget>CONFIG["context"]:raise ValueError("Fork exceeds registered context")
                    child=restore("replay",uid)
                    if not child:
                        z=engine.generate(prefix,budget,seed,thinking=r["thinking"])
                        # Review the full available history after reconstruction, but retain the new tail separately.
                        tail=z["raw"];history=engine.decode(keep)
                        child=emit("replay",uid,dict(z,tail_raw=tail,tail_sha256=z["raw_sha256"],raw=history+tail,
                          raw_sha256=digest((history+tail).encode()),parent=r["id"],arm=arm,names=r["names"],prompt=r["prompt"],
                          model=name,split="fork",family=r["family"],structure=r["structure"],side=r["side"],feature=r["feature"],
                          generated_start=len(history),cut_tokens=stop,prepassage_tokens=begin,history_tokens=len(keep),
                          witness_char_start=start,witness_char_end=end,decoded_cut_end=len(engine.decode(r["tokens"][:stop])),
                          condensed_passage=condensed if arm=="condensed" else None,replicate=seed_index))
                    output.append(child)
        del engine
        clear()
    score(output)
    tail_reviews(output)
    rows_out=[]
    for c in output:
        verdict=restore("verdict-v2",c["id"])
        votes=[x["choice"] for m in SPEC["models"] for x in restore("fork-review",c["id"]+"-"+m)["ballots"]]
        contribution=next((x for x in TAIL if x!="uncertain" and votes.count(x)>=3),"uncertain")
        rows_out.append(dict(id=c["id"],parent=c["parent"],arm=c["arm"],model=c["model"],structure=c["structure"],
                     seed=c["seed"],generated_tokens=c["n_output"],budget=c["cap"],stop=c["stop"],outcome=verdict["outcome"],
                     votes=votes,tail_contribution=contribution,useful=contribution in ("resolution","advance"),raw_sha256=c["raw_sha256"]))
    from paradox_study.stats import boot,mean
    effects=[]
    for model in SPEC["models"]:
        for compare in ("condensed","rollback","fresh"):
            block={}
            for x in rows_out:
                if x["arm"]!="intact" or x["model"]!=model:continue
                twin=next(y for y in rows_out if y["parent"]==x["parent"] and y["seed"]==x["seed"] and y["arm"]==compare)
                block.setdefault(x["structure"],[]).append(int(x["useful"])-int(twin["useful"]))
            effects.append(dict(model=model,contrast="intact-"+compare,**boot([mean(xs) for xs in block.values()])))
    write("forks.json",dict(replication_groups=len(groups),eligible=len(eligible),selected=len(selected),branches=rows_out,effects=effects,
         reason="Replicated held-out witnesses trigger matched branches." if groups else "No checkpoint and feature met the registered replication rule.",
         budgets="Intact, condensed, and rollback get 512 new tokens after the supplied prefix. Fresh starts from the original prompt and receives the cut's spent tokens plus 512."))
