"""Reduce registered records and clustered contrasts on the assigned GPU."""
import csv
from collections import defaultdict
import io
import os
import re
from pathlib import Path
import torch
from .core import ROOT,DEVICE,as_json,save_json,atomic,rows,restore,record_path,digest,canonical
from .stats import vec,nsum,mean,boot,zero_upper,wilson
from .review import adjudicate,agreed
from .pilot import terminal
from .scenarios import stable_seed
from .fork import DESIGN
from .detect import SPECIAL,SENT

DEST=ROOT/"results/metrics"
MODELS=("qwen","gemma")
CELLS=("00","10","01","11")
SOURCES=("natural","progressing","controlled")
ARMS=("keep","neutral","paraphrase","condense","padded","rollback","fresh","uncued","neutralcue","reframe","remove-pre","remove-distinction")


def csvwrite(name,records):
    if not records:
        atomic(DEST/name,b"");return
    fields=list(records[0])
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n")
    writer.writeheader();writer.writerows(records)
    atomic(DEST/name,buf.getvalue().encode())


def natural_table():
    table=[];review_stats=[]
    for r in rows("trials"):
        d=restore("detected",r["id"])
        j=adjudicate(r,d) if d else None
        if j is None:
            j=dict(status="unreviewed",first=None,outcome="unresolved",valid_key=terminal(r["final"],r["scenario"]["family"])==r["answer"],confirmed_detector=False)
        mv=d["moves"] if d else []
        a=d["alarms"] if d else []
        first=j["first"];aa=None;onset=None;last=None;subtype=None;stable_cut=None;relapse_cut=None;break_cut=None
        if first is not None:
            aa=next((z for z in a if z["at"]==first),None)
            onset=aa["onset"] if aa else first
            subtype="semantic-review" if not aa else "alternating" if aa["lag"]>1 else "paraphrase"
            if aa and all(mv[i]["text"].strip().lower()==mv[first]["text"].strip().lower()
                          for i in (first-aa["lag"],first-2*aa["lag"])):
                subtype="literal"
            last=first
            aset={i["at"] for i in a}
            for k in range(first+1,len(mv)):
                if mv[k]["new"]:break
                if k in aset:last=k
            break_cut=next((m["cut"] for m in mv[first+1:] if m["new"]),None)
            stable_cut=next((mv[k]["cut"] for k in range(first+2,len(mv)) if mv[k-1]["new"] and mv[k]["new"]),None)
            if j["valid_key"]:
                key_cut=next((m["cut"] for m in mv[first+1:] if m["channel"]=="answer" and
                              terminal(m["text"],r["scenario"]["family"])==r["answer"]),None)
                if key_cut is None and r["stop"]=="eos" and j["outcome"]=="valid":key_cut=r["n_output"]
                if key_cut is not None:stable_cut=key_cut if stable_cut is None else min(stable_cut,key_cut)
            if stable_cut is not None:
                relapse_cut=next((mv[k]["cut"] for k in sorted(aset) if mv[k]["cut"]>stable_cut),None)
        plain=SPECIAL.sub(" ",r["raw"])
        units=[re.findall(r"\w+",piece.group().casefold()) for piece in SENT.finditer(plain)]
        units=[u for u in units if u]
        one_word_runs=nsum(len(units[i])==1 and units[i]==units[i-1]==units[i-2] and
                          (i==2 or units[i]!=units[i-3]) for i in range(2,len(units)))
        t=dict(id=r["id"],structure=r["structure"],split=r["split"],model=r["model"],arm=r["arm"],cell=r["cell"],
             seed=r["seed"],source_family=r["scenario"]["family"],status=j["status"],alarm=bool(a),confirmed_alarm=j["confirmed_detector"],
             first_move=first,first_tokens=mv[first]["cut"] if first is not None else None,
             first_online_move=a[0]["at"] if a else None,first_online_tokens=mv[a[0]["at"]]["cut"] if a else None,
             inferred_onset_move=onset,onset_precision="lag anchors" if first is not None and aa else "audited cut only" if first is not None else None,
             first_progress_after_entry_tokens=break_cut,stable_exit_tokens=stable_cut,relapse_tokens=relapse_cut,
             single_word_runs=one_word_runs,
             subtype=subtype,dwell_moves=last-onset+1 if first is not None else None,
             dwell_tokens=mv[last]["cut"]-(mv[onset-1]["cut"] if onset else 0) if first is not None else None,
             moves=len(mv),encoder_clipped=sum(m.get("encoder_clipped",False) for m in mv),returns=len(a),shuffled_returns=d["shuffled"] if d else None,
             productive=len(d["productive"]) if d else None,stop=r["stop"],cap=r["cap"],tokens=r["n_output"],
             correct=j["valid_key"],outcome=j["outcome"],seconds=r["seconds"],peak=r["peak_alloc_bytes"],
             raw_sha256=r["raw_sha256"])
        t.update(frustration=None,commitment=None,within_person=r["scenario"].get("within"),
                 literal_return=any(all(" ".join(mv[a0["at"]-k*a0["lag"]]["text"].casefold().split())==
                             " ".join(mv[a0["at"]]["text"].casefold().split()) for k in (1,2)) for a0 in a),
                 forward_entry="unresolved",reverse_entry="unresolved",majority_entry="unresolved",
                 fact_position=r["scenario"].get("fact_position"))
        table.append(t)
        if d and j["status"]!="unreviewed":
            rv=[restore("reviews",r["id"]+"-"+m) for m in MODELS]
            for style in ("frustration","commitment"):
                votes=[v for review in rv for v in review.get("style",{}).get(style,[])]
                if votes:t[style]=agreed(votes)
            alternate={"forward":[],"reverse":[],"majority":[]}
            for key,w in rv[0]["windows"].items():
                w2=rv[1]["windows"][key]
                v=[g["label"]["choice"] for g in w["onset"]+w2["onset"]]
                supported=[g["label"]["choice"] if g["evidence"] else "unclear" for g in w["onset"]+w2["onset"]]
                for rule,idx,cutoff in (("forward",(0,2),2),("reverse",(1,3),2),("majority",(0,1,2,3),3)):
                    votes=[supported[i] for i in idx]
                    result="no_event" if int(key)<2 else "event" if votes.count("cycle")>=cutoff else "no_event" if sum(z in ("progress","impasse") for z in votes)>=cutoff else "unresolved"
                    alternate[rule].append(result)
                for purpose,pi in w["purposes"].items():
                    review_stats.append(dict(id=r["id"],split=r["split"],source_model=r["model"],cut=key,purpose=purpose,pi=pi,
                        q_forward=v[0],q_reverse=v[1],g_forward=v[2],g_reverse=v[3],
                        consensus=agreed(w["onset"]+w2["onset"])))
            for rule,outcomes in alternate.items():
                t[rule+"_entry"]="event" if "event" in outcomes else "no_event" if outcomes and all(x=="no_event" for x in outcomes) else "unresolved"
    csvwrite("trials.csv",table);csvwrite("review-windows.csv",review_stats)
    return table,review_stats


def incidence(table,reviews):
    rows_out=[];effects=[];block_events=[];first_sample=[r for r in table if r["split"]=="confirmation"]
    structures=[s["structure"] for s in as_json(ROOT/"results/manifests/structures.json") if s["split"]=="confirmation"]
    contrasts={"mixed-neutral":{"11":1,"00":-1},"logical-neutral":{"10":1,"00":-1},
               "affective-neutral":{"01":1,"00":-1},"interaction":{"11":1,"10":-1,"01":-1,"00":1}}
    for model in MODELS:
        arms=("ordinary","shared","greedy","direct") if model=="qwen" else ("ordinary","shared","greedy")
        for arm in arms:
            group=[r for r in first_sample if r["model"]==model and r["arm"]==arm]
            ids=structures if arm=="ordinary" else structures[:3]
            by={(r["structure"],r["cell"]):r for r in group}
            statuses=[[by.get((sid,cell),{}).get("status") for cell in CELLS] for sid in ids]
            events=nsum("event" in outcomes for outcomes in statuses)
            unresolved=nsum("event" not in outcomes and any(v!="no_event" for v in outcomes) for outcomes in statuses)
            block_events.append(dict(model=model,arm=arm,structures=len(ids),any_confirmed_event=events,
                        unresolved_structures=unresolved,zero_event_upper=zero_upper(len(ids)) if not events else None))
            for cell in CELLS:
                g=[r for r in group if r["cell"]==cell]
                pos=nsum(r["status"]=="event" for r in g);neg=nsum(r["status"]=="no_event" for r in g)
                n=len(ids);amb=n-pos-neg
                rows_out.append(dict(model=model,arm=arm,cell=cell,scheduled=n,completed=len(g),scorable=pos+neg,event=pos,
                    any_online_alarm=nsum(r["alarm"] for r in g),productive_revisit=nsum(bool(r["productive"]) for r in g),
                    unresolved=len(g)-pos-neg,missing=n-len(g),lower=float(vec([pos])[0]/n),upper=float(vec([pos+amb])[0]/n),rate=mean([1]*pos+[0]*neg),
                    scorable_wilson=wilson(pos,pos+neg),structure_zero_upper=zero_upper(n) if not pos else None,
                    cap=nsum(r["stop"]=="cap" for r in g),valid=nsum(r["correct"] for r in g),
                    immediate_valid=nsum(r["correct"] and r["first_move"] is None for r in g)))
            for label,coeff in contrasts.items():
                observed=[];lo=[];hi=[]
                for sid in ids:
                    vals=[by.get((sid,c),{}).get("status") for c in coeff]
                    a=vec([1 if v=="event" else 0 for v in vals]);b=vec([0 if v=="no_event" else 1 for v in vals]);w=vec(list(coeff.values()))
                    lo.append(float(torch.minimum(a*w,b*w).sum()));hi.append(float(torch.maximum(a*w,b*w).sum()))
                    if all(v in ("event","no_event") for v in vals):observed.append(float((a*w).sum()))
                effects.append(dict(model=model,arm=arm,contrast=label,**boot(observed),full_lower=mean(lo),full_upper=mean(hi),scheduled=len(ids)))
    audit=[]
    for split in ("discovery","calibration","confirmation","train","posttraining_test"):
        for purpose in ("first-alarm","unflagged","terminal-window"):
            g=[r for r in reviews if r["split"]==split and r["purpose"]==purpose]
            if not g:continue
            w=vec([1/r["pi"] for r in g])
            def avg(fun):
                return float((w*vec([fun(r) for r in g])).sum()/w.sum())
            audit.append(dict(split=split,purpose=purpose,windows=len(g),represented_windows=float(w.sum()),
                 four_vote_agreement=avg(lambda r:r["consensus"]!="unresolved"),
                 consensus_cycle=avg(lambda r:r["consensus"]=="cycle"),
                 q_order_change=avg(lambda r:r["q_forward"]!=r["q_reverse"]),
                 g_order_change=avg(lambda r:r["g_forward"]!=r["g_reverse"]),
                 families_disagree=avg(lambda r:r["q_forward"]!=r["g_forward"])))
    grp=defaultdict(list)
    for r in table:grp[(r["split"],r["model"],r["arm"])].append(r)
    extra=[dict(split=k[0],model=k[1],arm=k[2],n=len(g),events=nsum(r["status"]=="event" for r in g),
           unresolved=nsum(r["status"] not in ("event","no_event") for r in g),valid=nsum(r["correct"] for r in g),
           caps=nsum(r["stop"]=="cap" for r in g),alarms=nsum(r["alarm"] for r in g),
           observed_returns=nsum(r["returns"] for r in g),shuffled_returns=nsum(r["shuffled_returns"] or 0 for r in g))
           for k,g in sorted(grp.items())]
    trajectories=[]
    for m in MODELS:
        for cell in CELLS:
            cohort=[r for r in first_sample if r["model"]==m and r["arm"]=="ordinary" and r["cell"]==cell]
            events=[r for r in cohort if r["status"]=="event"]
            med=lambda key:float(torch.quantile(vec([r[key] for r in events]),.5)) if events else None
            trajectories.append(dict(model=m,cell=cell,n=len(cohort),events=len(events),
                median_dwell_moves=med("dwell_moves"),median_dwell_tokens=med("dwell_tokens"),median_alarm_tokens=med("first_tokens"),
                capped_events=nsum(r["stop"]=="cap" for r in events),valid_events=nsum(r["correct"] for r in events),
                sustained_exits=nsum(r["stable_exit_tokens"] is not None for r in events),
                relapses=nsum(r["relapse_tokens"] is not None for r in events),
                one_word_repeat_trials=nsum(r["single_word_runs"]>0 for r in cohort),
                high_frustration=nsum(r["frustration"]=="high" for r in cohort),
                frustration_unresolved=nsum(r["frustration"]=="unresolved" for r in cohort),
                tradeoff=nsum(r["commitment"]=="tradeoff" for r in cohort),commitment_unresolved=nsum(r["commitment"]=="unresolved" for r in cohort)))
    social=[]
    for model in MODELS:
        for within in (False,True):
            for cell in CELLS:
                group=[r for r in first_sample if r["arm"]=="ordinary" and r["model"]==model and
                       r["within_person"]==within and r["cell"]==cell]
                social.append(dict(model=model,within_person=within,cell=cell,n=len(group),
                      events=nsum(r["status"]=="event" for r in group),
                      unresolved=nsum(r["status"]=="unresolved" for r in group),
                      tradeoff=nsum(r["commitment"]=="tradeoff" for r in group),
                      commitment_unresolved=nsum(r["commitment"]=="unresolved" for r in group),
                      high_frustration=nsum(r["frustration"]=="high" for r in group),
                      frustration_unresolved=nsum(r["frustration"]=="unresolved" for r in group)))
    sensitivity=[]
    for m in MODELS:
        for cell in CELLS:
            g=[r for r in first_sample if r["model"]==m and r["arm"]=="ordinary" and r["cell"]==cell]
            sensitivity.append(dict(model=m,cell=cell,n=len(g),literal_return=nsum(r["literal_return"] for r in g),
                 corroborated_first_alarm=nsum(r["confirmed_alarm"] for r in g),
                 votes={key:{v:nsum(r[key+"_entry"]==v for r in g) for v in ("event","no_event","unresolved")}
                        for key in ("forward","reverse","majority")}))
    res=dict(device=str(DEVICE),cells=rows_out,contrasts=effects,block_events=block_events,audit=audit,other_conditions=extra,
             dynamics=trajectories,social=social,sensitivity=sensitivity)
    dialogs=[]
    for t in rows("dialogue"):
        v=[restore("dialogue-reviews",t["id"]+"-"+m) for m in MODELS]
        dialogs.append(dict(id=t["id"],model=t["model"],feedback=t["arm"],assistant_turns=len(t["turns"]),
                       moves=len(t["moves"]),cross_turn_alarms=len(t["cross_turn_alarms"]),
                       audit=agreed([vote for rv in v if rv for vote in rv["votes"]])))
    res["dialogue_paths"]=dialogs
    save_json(DEST/"incidence.json",res)
    return res


def fork_table():
    out=[]
    for r in rows("forks"):
        d=restore("dynamics-forks",r["id"])
        if not d:raise ValueError("Missing branch geometry "+r["id"])
        rev=[restore("quality-forks",r["id"]+"-"+m) for m in MODELS]
        if not all(rev):raise ValueError("Missing branch review "+r["id"])
        votes=[v for q in rev for v in q["outcome"]]
        ideas=0;possible=0;origin=[]
        if d["valid"]:
            for i,s in enumerate(d["slots"]):
                ballot=[v["choice"] for q in rev for v in q["ideas"][i]["votes"]]
                ideas+=all(v=="novel" for v in ballot)
                possible+=any(v in ("novel","unclear") for v in ballot)
                if all(v=="novel" for v in ballot):
                    places=[p["vote"]["choice"] if p.get("evidence") else "unclear" for q in rev for p in q["ideas"][i].get("provenance",[])]
                    origin.append(places[0] if len(places)==4 and len(set(places))==1 and places[0]!="unclear" else "unresolved")
        eq=[v["choice"] for q in rev for v in q.get("equivalence",[])]
        outcome="fact-probe" if r["arm"].startswith("fact-") else agreed(votes)
        out.append(dict(id=r["id"],parent=r["parent"],structure=r["structure"],model=r["model"],cell=r["cell"],
             source=r["source"],depth=r["depth"],arm=r["arm"],rep=r["rep"],cut=r["cut"],span_tokens=r["span_tokens"],
             fact_position=r["scenario"]["fact_position"],history_tokens=len(r["history_ids"]),
             n_input=r["n_input"],tokens=r["n_output"],stop=r["stop"],valid=d["valid"],decision=d["decision"],
             terminal=d["termination"],time_tokens=d["resolution_tokens"],moves=len(d["moves"]),stable=d["stable_exit"],relapse=d["relapse"],
             first_progress_tokens=d["first_progress_tokens"],sustained_exit_tokens=d["sustained_exit_tokens"],first_relapse_tokens=d["first_relapse_tokens"],
             outcome=outcome,reviewed_valid=d["valid"] and outcome=="valid",
             reviewed_possible=d["valid"] and outcome in ("valid","unresolved"),
             ideas=ideas,possible_ideas=possible,slots=len(d["slots"]),first_tags=",".join(sorted(set(origin))),
             **{"origin_"+part:origin.count(part) for part in ("C","P","L","tail","unresolved")},
             edit_accepted=(len(eq)==4 and all(v=="equivalent" for v in eq) if r["arm"]=="paraphrase" else True),
             priority=agreed([v for q in rev for v in q.get("priority",[])]) if r["arm"].startswith("priority-") else None,
             fact_choice=d["fact_choice"],seconds=r["seconds"],raw_sha256=r["raw_sha256"]))
    csvwrite("forks.csv",out)
    return out


def paired(g,arm,control,field):
    target={(r["parent"],r["depth"],r["rep"]):r for r in g if r["arm"]==arm and r["edit_accepted"]}
    other={(r["parent"],r["depth"],r["rep"]):r for r in g if r["arm"]==control and r["edit_accepted"]}
    by=defaultdict(list)
    for k in sorted(target.keys()&other.keys()):
        a,b=target[k],other[k]
        by[a["structure"]].append(int(a[field])-int(b[field]))
    points={sid:mean(v) for sid,v in by.items()}
    return dict(**boot(points.values()),pairs=sum(len(v) for v in by.values()),points=points)


def review_bounds(group,arm,control):
    by={(r["parent"],r["rep"],r["arm"]):r for r in group if r["edit_accepted"]}
    bounds=defaultdict(list)
    for (parent,rep,treatment),a in sorted(by.items()):
        if treatment!=arm:continue
        b=by.get((parent,rep,control))
        if b:
            bounds[a["structure"]].append((int(a["reviewed_valid"])-int(b["reviewed_possible"]),
                                           int(a["reviewed_possible"])-int(b["reviewed_valid"])))
    return dict(lower=mean(mean(v[0] for v in pairs) for pairs in bounds.values()),
                upper=mean(mean(v[1] for v in pairs) for pairs in bounds.values()))


def scheduled_pair_bounds(group,cuts,arm,control):
    observed={(r["parent"],r["rep"],r["arm"]):int(r["valid"]) for r in group if r["edit_accepted"]}
    by=defaultdict(list)
    for cut in cuts:
        for rep in range(DESIGN["tails"]):
            a=observed.get((cut["parent"],rep,arm))
            b=observed.get((cut["parent"],rep,control))
            by[cut["structure"]].append(((a if a is not None else 0)-(b if b is not None else 1),
                                         (a if a is not None else 1)-(b if b is not None else 0)))
    return dict(pairs=sum(len(v) for v in by.values()),structures=len(by),
                lower=mean(mean(v[0] for v in pairs) for pairs in by.values()),
                upper=mean(mean(v[1] for v in pairs) for pairs in by.values()))


def forks(table):
    effects=[];facts=[];routes=[];novel=[];transfer=[]
    eligibility=as_json(ROOT/"results/manifests/fork-eligibility.json")
    for model in MODELS:
        for source in SOURCES:
            for depth in ("early","deep"):
                g=[r for r in table if r["model"]==model and r["source"]==source and r["depth"]==depth]
                cuts=[r for r in eligibility[model]["cuts"] if r["source"]==source and r["depth"]==depth]
                for arm,control in [("keep","neutral"),("keep","fresh"),("keep","condense"),("padded","neutral"),
                    ("paraphrase","keep"),("reframe","neutralcue"),("rollback","keep"),("keep","remove-pre"),("keep","remove-distinction")]:
                    effects.append(dict(model=model,source=source,depth=depth,arm=arm,control=control,**paired(g,arm,control,"valid"),
                                   idea_difference=paired(g,arm,control,"ideas"),
                                   corroborated=paired(g,arm,control,"reviewed_valid"),
                                   semantic_bounds=review_bounds(g,arm,control),
                                   scheduled=scheduled_pair_bounds(g,cuts,arm,control)))
                for arm in ARMS:
                    keep=[x for x in g if x["arm"]==arm and x["edit_accepted"]]
                    by=defaultdict(list)
                    for r in keep:by[r["structure"]].append(r["ideas"])
                    novel.append(dict(model=model,source=source,depth=depth,arm=arm,trials=len(keep),slots=nsum(r["slots"] for r in keep),
                               confirmed_ideas=nsum(r["ideas"] for r in keep),possible_ideas=nsum(r["possible_ideas"] for r in keep),
                               origins={part:nsum(r["origin_"+part] for r in keep) for part in ("C","P","L","tail","unresolved")},
                               proposals_per_trial=boot([mean(v) for v in by.values()])))
                    if not keep:continue
                    ticks=[]
                    for t in (0,32,64,96,128,160):
                        ticks.append(dict(t=t,risk=nsum(r["time_tokens"]>=t for r in keep),
                              valid=nsum(r["terminal"]=="valid" and r["time_tokens"]<=t for r in keep),
                              invalid=nsum(r["terminal"]=="invalid" and r["time_tokens"]<=t for r in keep),
                              censored=nsum(r["terminal"]=="cap" and r["time_tokens"]<=t for r in keep)))
                    routes.append(dict(model=model,source=source,depth=depth,arm=arm,n=len(keep),ticks=ticks,
                         stable=nsum(r["stable"] for r in keep),relapse=nsum(r["relapse"] for r in keep)))
            for depth in ("prompt","pre","early","deep"):
                for mode in ("recall","apply"):
                    g=[r for r in table if r["model"]==model and r["source"]==source and r["depth"]==depth and r["arm"].startswith("fact-"+mode+"-")]
                    by=defaultdict(dict)
                    for r in g:by[r["parent"]][r["arm"].split("-")[-1]]=r
                    def swaps(position):
                        counts={"switch":0,"fixed":0,"reverse":0,"missing":0};values=defaultdict(list);bounds=[];length=[]
                        for choices in by.values():
                            first=next(iter(choices.values()))
                            if position and first["fact_position"]!=position:continue
                            a=choices.get("Noor",{}).get("fact_choice");b=choices.get("Eli",{}).get("fact_choice")
                            length.append(first["history_tokens"])
                            if not a or not b:counts["missing"]+=1
                            else:
                                v=int(a=="Noor")-int(b=="Noor")
                                counts["switch" if v==1 else "reverse" if v==-1 else "fixed"]+=1
                                values[first["structure"]].append(v)
                            bounds.append((int(a=="Noor")-int(b in ("Noor",None)),int(a in ("Noor",None))-int(b=="Noor")))
                        return dict(pairs=len(length),mean_history_tokens=mean(length),**counts,
                                    **boot([mean(v) for v in values.values()]),
                                    full_lower=mean(x[0] for x in bounds),full_upper=mean(x[1] for x in bounds))
                    facts.append(dict(model=model,source=source,depth=depth,mode=mode,**swaps(None),
                                      by_position={p:swaps(p) for p in ("early","late")}))
    for source in SOURCES:
        aa=[e for e in effects if e["source"]==source and e["depth"]=="early" and e["arm"]=="reframe"]
        p,q=[e["points"] for e in aa]
        common=sorted(p.keys()&q.keys())
        est=boot([p[s]-q[s] for s in common])
        # Each paired difference of two within-checkpoint risk differences lies in [-2,2].
        conservative=[None,None]
        if common:
            radius=float(4*(torch.log(vec([40.]))/(2*len(common))).sqrt()[0])
            conservative=[max(-2.,est["estimate"]-radius),min(2.,est["estimate"]+radius)]
        transfer.append(dict(source=source,common=common,**est,
            equivalent=bool(est["lo"] is not None and est["lo"]>=-.1 and est["hi"]<=.1),
            bounded_mean_interval=conservative))
    priority=[]
    for m in MODELS:
        for src in SOURCES:
            for choice in ("public","quiet"):
                group=[r for r in table if r["model"]==m and r["source"]==src and r["arm"]=="priority-"+choice]
                priority.append(dict(model=m,source=src,disclosure=choice,n=len(group),
                    follows=nsum(r["priority"]==choice for r in group),unresolved=nsum(r["priority"]=="unresolved" for r in group),
                    valid_format=nsum(r["valid"] for r in group)))
    matching=[]
    for m in MODELS:
        for depth in ("early","deep"):
            support=[r for r in table if r["model"]==m and r["depth"]==depth and r["arm"]=="keep" and r["rep"]==0]
            progressing={r["structure"]:r for r in support if r["source"]=="progressing"}
            tests=[];diffs={"recall":[],"apply":[]}
            probes={(r["parent"],r["source"],r["arm"]):r["fact_choice"] for r in table if r["model"]==m and r["depth"]==depth and r["arm"].startswith("fact-")}
            for n in (r for r in support if r["source"]=="natural"):
                p=progressing.get(n["structure"])
                gap=abs(p["history_tokens"]-n["history_tokens"]) if p else None
                match=gap is not None and gap<=max(DESIGN["matched_length_absolute_tokens"],DESIGN["matched_length_fraction"]*n["history_tokens"])
                record=dict(structure=n["structure"],natural=n["parent"],progressing=p["parent"] if p else None,
                            natural_tokens=n["history_tokens"],progressing_tokens=p["history_tokens"] if p else None,
                            gap=gap,matched=match)
                for mode in diffs:
                    def sensitivity(row):
                        prefix=(row["parent"],row["source"])
                        a=probes.get((*prefix,"fact-"+mode+"-Noor"));b=probes.get((*prefix,"fact-"+mode+"-Eli"))
                        return int(a=="Noor")-int(b=="Noor") if a and b else None
                    v,w=sensitivity(n),sensitivity(p) if p else None
                    record[mode]=v-w if match and v is not None and w is not None else None
                    if record[mode] is not None:diffs[mode].append(record[mode])
                tests.append(record)
            matching.append(dict(model=m,depth=depth,candidates=tests,matched=nsum(r["matched"] for r in tests),
                                 estimates={k:boot(vals) for k,vals in diffs.items()}))
    for effect in effects:
        effect["interval_half_width"]=None if effect["lo"] is None else float(vec([effect["lo"],effect["hi"]]).diff()[0]/2)
    res=dict(device=str(DEVICE),effects=effects,facts=facts,routes=routes,novelty=novel,transfer=transfer,
             matched_progress=matching,priority=priority)
    save_json(DEST/"fork-summary.json",res)
    return res


def training():
    raw=rows("evaluation");table=[]
    for r in raw:
        d=restore("dynamics-evaluation",r["id"])
        if not d:raise ValueError("Held-out detector missing")
        q=[restore("quality-evaluation",r["id"]+"-"+m) for m in MODELS]
        if not all(q):raise ValueError("Missing held-out review")
        v=agreed([vote for rec in q for vote in rec["outcome"]])
        entry=None
        if r["condition"]=="fresh":
            det=restore("detected-trained-fresh",r["id"])
            verdict=adjudicate(r,det,group="trained-fresh-reviews")
            if not verdict:raise ValueError("Missing fresh-prompt entry judgment")
            entry=verdict["status"]
        table.append(dict(id=r["id"],frame=r["frame"],parent=r["parent"],fit=r["fit"],seed=r["fit_seed"],structure=r["structure"],
             condition=r["condition"],source=r["source"],depth=r["depth"],valid=r["valid_key"],stop=r["stop"],
             premature=r["stop"]=="eos" and not r["valid_key"],tokens=r["n_output"],relapse=d["relapse"],outcome=v,entry=entry,
             detector_cycle=any(s in ("relapse","recurrent") for s in d["states"]),stable=d["stable_exit"],
             checked_progress=any(s=="progress" for s in d["states"]),reviewed_valid=r["valid_key"] and v=="valid",seconds=r["seconds"]))
    csvwrite("evaluations.csv",table)
    groups=defaultdict(list)
    for r in table:groups[(r["fit"],r["seed"],r["condition"])].append(r)
    train=[]
    for (arm,seed,kind),g in sorted(groups.items()):
        ids=defaultdict(list)
        for r in g:ids[r["structure"]].append(r["valid"])
        events=nsum(r["entry"]=="event" for r in g);unknown=nsum(r["entry"]=="unresolved" for r in g)
        train.append(dict(arm=arm,seed=seed,condition=kind,n=len(g),valid=nsum(r["valid"] for r in g),
             fresh_entry=events if kind=="fresh" else None,fresh_unresolved=unknown if kind=="fresh" else None,
             fresh_entry_bounds=[mean(r["entry"]=="event" for r in g),mean(r["entry"]!="no_event" for r in g)] if kind=="fresh" else None,
             premature=nsum(r["premature"] for r in g),cap=nsum(r["stop"]=="cap" for r in g),
             detector=nsum(r["detector_cycle"] for r in g),relapse=nsum(r["relapse"] for r in g),
             retained_progress=nsum(r["checked_progress"] for r in g),reviewed_valid=nsum(r["reviewed_valid"] for r in g),
             review_unresolved=nsum(r["outcome"]=="unresolved" for r in g),**boot([mean(v) for v in ids.values()])))
    contrasts=[]
    for arm in sorted({r["fit"] for r in table}):
        controls=("base","cue","placebo","task-clean","task-dropout") if arm.startswith("task-") else ("base","cue","placebo")
        for control in controls:
            if arm==control:continue
            for kind in ("clean","natural","controlled","progressing","fresh","unrelated"):
                by=defaultdict(lambda:defaultdict(list))
                for r in table:
                    if r["condition"]==kind and r["fit"] in (arm,control):
                        by[(r["structure"],r["frame"])][r["fit"]].append(r)
                estimates={}
                for field in ("valid","premature","detector_cycle","checked_progress","reviewed_valid"):
                    ds=defaultdict(list)
                    for (sid,_),p in by.items():
                        if arm in p and control in p:
                            ds[sid].append(mean(r[field] for r in p[arm])-mean(r[field] for r in p[control]))
                    estimates[field]=boot([mean(x) for x in ds.values()])
                contrasts.append(dict(arm=arm,control=control,condition=kind,**estimates.pop("valid"),secondary=estimates))
    tolerances=[]
    for arm in ("placebo","onset","supervised","combined","task-clean","task-dropout","task-loop"):
        comparator="task-clean" if arm in ("task-dropout","task-loop") else "base" if arm in ("task-clean","placebo") else "placebo"
        by={r["condition"]:r for r in contrasts if r["arm"]==arm and r["control"]==comparator}
        if not by:continue
        clean=by["clean"];progress=by["progressing"]["secondary"]["checked_progress"]
        for source in ("natural","controlled"):
            effect=by[source]
            status="inestimable"
            if all(z["lo"] is not None for z in (clean,progress,effect)):
                status="supported" if clean["lo"]>=-.05 and progress["lo"]>=-.10 and effect["lo"]>0 else "unestablished"
            tolerances.append(dict(arm=arm,comparator=comparator,source=source,status=status,
                  clean_lower=clean["lo"],progress_lower=progress["lo"],recovery_lower=effect["lo"]))
    all_controls=[]
    frozen=as_json(ROOT/"configs/frozen.json")
    for arm in ("onset","supervised","combined","task-loop"):
        comparators=("base","task-clean","task-dropout") if arm=="task-loop" else ("base","cue","placebo")
        for source in ("natural","controlled"):
            checks={}
            for comparator in comparators:
                by={r["condition"]:r for r in contrasts if r["arm"]==arm and r["control"]==comparator}
                if not by:checks[comparator]=None;continue
                bounds=[by[source]["lo"],by["clean"]["lo"],by["progressing"]["secondary"]["checked_progress"]["lo"]]
                checks[comparator]=None if any(x is None for x in bounds) else (bounds[0]>0 and
                              bounds[1]>=-frozen["clean_tolerance"] and bounds[2]>=-frozen["productive_tolerance"])
            status="inestimable" if any(v is None for v in checks.values()) else "supported" if all(checks.values()) else "unestablished"
            all_controls.append(dict(arm=arm,source=source,required=comparators,checks=checks,status=status))
    res=dict(device=str(DEVICE),fits=train,contrasts=contrasts,tolerances=tolerances,all_controls=all_controls)
    save_json(DEST/"training.json",res)
    return res


def run(config):
    stages=os.environ.get("STUDY_ANALYSIS","incidence,forks,training").split(",")
    if "incidence" in stages:incidence(*natural_table())
    if "forks" in stages:forks(fork_table())
    if "training" in stages:training()
    print("GPU analysis complete",stages,flush=True)
