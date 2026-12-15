"""GPU reductions for discovery, equal review effort, factorial predictions and paired continuations."""
from collections import defaultdict
import os
from pathlib import Path
import torch
from .common import DEVICE, SPEC, digest, canonical, data_root, load, read, records, write
from .detect import rankhash

METHODS=("adjacent","backward","matched")
LABELS=("verified","false_alarm","open","unresolved")
def tally(values):
    return int(torch.as_tensor(list(values),dtype=torch.int64,device=DEVICE).sum())
def indicator(items,fn):
    return tally(fn(x) for x in items)
def screening_cost(split):
    old=Path(os.environ.get("PREREQUISITE_OLD_ARCHIVE","/workspace/paradox-detours-data")) if split=="archive" else data_root()
    stage="confirmation" if split=="archive" else "prerequisite-"+split
    paths={"adjacent":[old/("d2-"+stage+"-window"),old/("d3-"+stage+"-proof")],
           "backward":[data_root()/("trace-v1-"+split)],"matched":[data_root()/("explicit-v1-"+split)]}
    out={}
    for method,groups in paths.items():
        sizes=[]
        for directory in groups:
            if not directory.is_dir():raise ValueError("Missing panel inputs "+str(directory))
            for p in directory.glob("*.json.gz"):
                z=load(p)
                sizes.extend(one.get("input_tokens",0) for pair in z["ballots"] for one in pair)
        out[method]=dict(menu_reads=len(sizes),input_tokens=tally(sizes),outside_context=tally(x==0 for x in sizes))
    return out
def counts(items,fn,levels):
    values=[fn(x) for x in items]
    return {k:tally(x==k for x in values) for k in levels}
def cluster(groups,seed,scale=1.0):
    names=sorted(groups)
    means=[torch.tensor(groups[k],dtype=torch.float64,device=DEVICE).mean() for k in names if groups[k]]
    if not means:return dict(estimate=None,interval=None,structures=0)
    x=torch.stack(means)*scale
    if len(x)>1:
        gen=torch.Generator(device=DEVICE).manual_seed(seed)
        ix=torch.randint(len(x),(SPEC["bootstrap"],len(x)),device=DEVICE,generator=gen)
        ci=torch.quantile(x[ix].mean(1),torch.tensor([.025,.975],device=DEVICE,dtype=x.dtype)).tolist()
    else:ci=None
    return dict(estimate=float(x.mean()),interval=ci,structures=len(x))
def method_rates(split,lookup,rev):
    pop=rev["population"];tables={};case_sets={};screened={}
    for m in METHODS:
        allw={}
        for k,li in rev["members"].items():
            for row in li:
                if row["lead"] and row["method"]==m and row["parent"] in pop:allw[row["parent"]]=rev["witnesses"][k]
        slots=rev["slots"][m];fixed={s["parent"]:allw[s["parent"]] for s in slots if s["lead"]}
        table={}
        for mode,by in (("all",allw),("equal",fixed)):
            yes={p for p,w in by.items() if w["label"]=="verified"}
            st={lookup[p]["task"]["structure"] for p in yes}
            grou=defaultdict(list)
            for p in pop:grou[lookup[p]["task"]["structure"]].append(int(p in yes))
            table[mode]=dict(outcomes=counts(by,lambda p:by[p]["label"],LABELS),leads=len(by),population=len(pop),per100=100*tally(p in yes for p in pop)/len(pop),
               cluster_per100=cluster(grou,rankhash("interval",split,m,mode),100),distinct_structures=sorted(st),
               distinct_prompts=len({lookup[p]["task"]["prompt_sha256"] for p in yes}),verified=sorted(yes),
               gap_over_one=indicator(yes,lambda p:by[p]["gap"]>1),
               by_model={model:dict(n=indicator(pop,lambda p:lookup[p]["model"]==model),verified=indicator(yes,lambda p:lookup[p]["model"]==model)) for model in SPEC["models"]},
               by_structure={s:dict(n=len(values),verified=tally(values)) for s,values in grou.items()})
            if mode=="equal":case_sets[m]=yes
            else:screened[m]=yes
        menu_sizes=[]
        for slot in slots:
            k=next(k for k,rows in rev["members"].items() if any(z["method"]==m and z["parent"]==slot["parent"] and z["lead"]==slot["lead"] for z in rows))
            votes=[one for prefix in ("bindings2-","referents-v4-") for model in SPEC["models"] for pair in load(data_root()/(prefix+"blind-v1-"+split)/(k+"-"+model+".json.gz"))["ballots"] for one in pair]
            menu_sizes.append(tally(one.get("input_tokens",0) for one in votes))
        consumed=0;charged=[]
        for slot,native_n in zip(slots,menu_sizes):
            if consumed+native_n>SPEC["verification_token_budget"]:break
            charged.append(slot);consumed+=native_n
        selected_token={z["parent"]:allw[z["parent"]] for z in charged if z["lead"]}
        wins={p for p,w in selected_token.items() if w["label"]=="verified"}
        table.update(charged_slots=len(slots),fillers=indicator(slots,lambda s:not s["lead"]),verification_input_tokens=tally(menu_sizes),
            token_budget=dict(allowance=SPEC["verification_token_budget"],used=consumed,packets=len(charged),leads=len(selected_token),
                outcomes=counts(selected_token,lambda p:selected_token[p]["label"],LABELS),per100=100*len(wins)/len(pop),
                distinct_structures=sorted({lookup[p]["task"]["structure"] for p in wins})))
        tables[m]=table
    contrasts={}
    for pair in (("backward","adjacent"),("matched","adjacent"),("backward","matched")):
        g=defaultdict(list)
        for p in pop:g[lookup[p]["task"]["structure"]].append(int(p in case_sets[pair[0]])-int(p in case_sets[pair[1]]))
        contrasts["-".join(pair)]=cluster(g,rankhash(split,*pair),100)
    memberships={p:[m for m in METHODS if p in screened[m]] for p in sorted(set.union(*screened.values()))}
    return tables,contrasts,memberships
def explicit_tests(split,lookup,ex,actions):
    cells=[];comparisons=[]
    for model in SPEC["models"]:
        for need in (False,True):
            for have in (False,True):
                for priority in (False,True):
                    ids=[p for p,r in lookup.items() if r["model"]==model and
                        (r["task"]["need"],r["task"]["available"],r["task"]["preferred"])==(need,have,priority)]
                    good="feasible" if not need or have else "blocked"
                    cells.append(dict(model=model,need=need,available=have,prefer_focus=priority,n=len(ids),expected=good,
                        asserted=counts(ids,lambda p:ex[p]["judgments"][0]["label"],("feasible","blocked","conditional","silent","uncertain")),
                        explicit_correct=tally(ex[p]["judgments"][0]["label"]==good for p in ids),
                        first=counts(ids,lambda p:actions[p]["quality"],("best","dominated","infeasible","delay","unresolved")),
                        capped=indicator(ids,lambda p:lookup[p]["stop"]=="cap")))
    for p,r in lookup.items():
        t=r["task"]
        if t["available"]:continue
        other=p.replace("-v0-","-v1-")
        for o in (0,1):
            a,b=ex[p]["judgments"][o],ex[other]["judgments"][o]
            expected="directional" if t["need"] and o==0 else "invariant"
            signs=(a["label"],b["label"]);observable=all(z in ("feasible","blocked") for z in signs)
            quality=actions[p]["quality"],actions[other]["quality"]
            best_switch=t["preferred"] and t["need"] and not o
            comparisons.append(dict(left=p,right=other,structure=t["structure"],model=r["model"],option=o,expected=expected,
                observable=observable,labels=signs,appropriate=(signs==("blocked","feasible") if expected=="directional" else signs[0]==signs[1]) if observable else None,
                best_switch=bool(best_switch),both_decisions_best=quality==("best","best"),decisions=[actions[p]["action"],actions[other]["action"]]))
    summ={}
    for m in SPEC["models"]:
        for e in ("invariant","directional"):
            rows=[a for a in comparisons if a["option"]==0 and a["model"]==m and a["expected"]==e]
            summ[m+"-"+e]=dict(n=len(rows),both_explicit=indicator(rows,lambda x:x["observable"]),passes=indicator(rows,lambda x:x["appropriate"] is True),
                fails=indicator(rows,lambda x:x["appropriate"] is False),unobserved=indicator(rows,lambda x:not x["observable"]))
    return dict(cells=cells,pairs=comparisons,diagnostics=summ)
def branch_metrics(rep,eps,lookup):
    ids=list(rep["answers"]);arms=("intact","corrected","fresh")
    armsum={}
    outcome=lambda a:rep["actions"][a]["quality"]
    expl=lambda a:rep["relations"][a]["final"]["label"]
    for arm in arms:
        sel=[a for a in ids if rep["answers"][a]["arm"]==arm]
        armsum[arm]=dict(n=len(sel),actions=counts(sel,outcome,("best","feasible-unranked","dominated","infeasible","delay","unresolved")),
            explanations=counts(sel,expl,("right","wrong","mixed","qualified","unexpressed","unresolved")),
            capped=indicator(sel,lambda a:rep["answers"][a]["stop"]=="cap"))
    pairs=[]
    for k in rep["cuts"]:
        for n in range(SPEC["fork_draws"]):
            codes=[k+"-"+str(n)+"-"+arm for arm in arms]
            pairs.append(dict(episode=k,structure=lookup[eps[k]["parent"]]["task"]["structure"],draw=n,
                actions=[rep["actions"][a]["action"] for a in codes],quality=[outcome(a) for a in codes],
                explanation=[expl(a) for a in codes],anchor=eps[k]["anchor"]))
    contrasts={}
    for j,arm in ((1,"corrected"),(2,"fresh")):
        for endpoint in ("feasible_first","best_first","accurate_explanation"):
            strata=defaultdict(list);bounds_lo=defaultdict(list);bounds_hi=defaultdict(list)
            for row in pairs:
                if row["anchor"]:continue
                def score(i):
                    q=row["quality"][i];e=row["explanation"][i]
                    if endpoint=="accurate_explanation":return 1 if e=="right" else 0 if e in ("wrong","mixed") else None
                    if endpoint=="best_first" and q=="feasible-unranked":return None
                    return None if q=="unresolved" else int(q in (("best","feasible-unranked","dominated") if endpoint=="feasible_first" else ("best",)))
                x,y=score(j),score(0);s=row["structure"]
                if x is not None and y is not None:strata[s].append(x-y)
                bounds_lo[s].append((x if x is not None else 0)-(y if y is not None else 1))
                bounds_hi[s].append((x if x is not None else 1)-(y if y is not None else 0))
            contrasts[arm+"-"+endpoint]=dict(complete=cluster(strata,rankhash(arm,endpoint)),lower=cluster(bounds_lo,0)["estimate"],upper=cluster(bounds_hi,0)["estimate"])
    return dict(arms=armsum,pairs=pairs,contrasts=contrasts,eligible=len(rep["cuts"]),ineligible=rep["ineligible"])
def summary(split):
    rr=records(split);lookup={r["id"]:r for r in rr}
    rev=read("review-"+split+".json.gz");audit=read("audit-"+split+".json.gz");out=read("outcomes-"+split+".json.gz")
    ep=out["episodes"];rep=read("replay-"+split+".json.gz");ex=read("explicit-"+split+".json.gz")
    tables,delta,membership=method_rates(split,lookup,rev)
    unique={p for p in membership};audit_yes={w["parent"] for w in audit["witnesses"].values() if w["label"]=="verified"}
    follow=[]
    for k,ev in ep.items():
        p=ev["parent"];v=ev["event"];rel=out["relations"][k];act=out["actions"][p]
        wrong=rel["final"]["contradicted"];correct=rel["final"]["correct"]
        poorer=True if act["quality"] in ("dominated","infeasible","delay") else False if act["quality"]=="best" else None
        if poorer is None or (not wrong and not correct):joint="undetermined"
        elif poorer and wrong:joint="both"
        elif poorer:joint="decision only"
        elif wrong:joint="explanation only"
        else:joint="neither"
        follow.append(dict(episode=k,parent=p,structure=lookup[p]["task"]["structure"],model=lookup[p]["model"],anchor=ev["anchor"],
            sources=ev["sources"],gap=v["gap"],old_label=rev["original_labels"][p],later=rel["later"],final=rel["final"],
            subsequent_final=rel["subsequent_final"],joint=joint,action=act["action"],quality=act["quality"],ending=lookup[p]["stop"]))
    cohorts={}
    for m in SPEC["models"]:
        ids=[p for p in rev["population"] if lookup[p]["model"]==m]
        cohorts[m]=dict(n=len(ids),caps=indicator(ids,lambda p:lookup[p]["stop"]=="cap"),tokens=tally(lookup[p]["n_output"] for p in ids))
    primary=set(rev["population"])
    def audit_verdict(p):
        labels=[w["label"] for w in audit["witnesses"].values() if w["parent"]==p]
        if "verified" in labels:return "verified"
        if "open" in labels or "unresolved" in labels:return "undetermined"
        votes=audit["localization"][p]["move_votes"]
        if not labels and any(any(a!="none" for a in x) for x in votes):return "undetermined"
        return "no_witness"
    result=dict(device=str(DEVICE),methods=tables,paired_method_differences_per100=delta,n=len(primary),cohorts=cohorts,parents=membership,
         unique_flagged_verified=len(unique),structures=sorted({lookup[p]["task"]["structure"] for p in unique}),screening_work=screening_cost(split),
         union_raw=len(primary)-rev["unflagged"],audit=dict(n=len(audit["parents"]),unflagged=rev["unflagged"],missed=sorted(audit_yes),
           outcomes=counts(audit["parents"],audit_verdict,("verified","no_witness","undetermined"))),
         old_status=counts(unique,lambda p:rev["original_labels"][p],("confirmed","clear","unresolved")),forward=follow,
         branching=branch_metrics(rep,ep,lookup),matched_pairs=len(read("matched-"+split+".json.gz")["pairs"]),
         outside_anchor_structure=dict(n=indicator(primary,lambda p:lookup[p]["task"]["structure"]!="H1"),
               verified=indicator(unique,lambda p:lookup[p]["task"]["structure"]!="H1")))
    if split!="archive":result["factorial"]=explicit_tests(split,lookup,ex,out["actions"])
    result["joint"]=counts([r for r in follow if not r["anchor"]],lambda r:r["joint"],("explanation only","decision only","both","neither","undetermined"))
    if split=="heldout":
        for mode in ("all","equal"):
            parents=set().union(*(result["methods"][m][mode]["verified"] for m in METHODS))
            within=defaultdict(set);across=defaultdict(set)
            for p in parents:
                r=lookup[p];t=r["task"]
                cell=(t["structure"],t["preferred"],t["need"],t["available"])
                within[cell+(r["model"],)].add(t["rep"]);across[cell].add(r["model"])
            stru=sorted({lookup[p]["task"]["structure"] for p in parents})
            result.setdefault("replication",{})[mode]=dict(structures=stru,at_least_two=len(stru)>=2,
                both_seeds=[list(c) for c,v in sorted(within.items()) if len(v)==2],
                both_models=[list(c) for c,v in sorted(across.items()) if len(v)==2])
    return result
def reduce():
    stats={split:summary(split) for split in ("archive","pilot","heldout")}
    stats["device"]=str(DEVICE);stats["start"]=SPEC["starting_commit"]
    write("summary.json",stats)
    from .cases import bundle
    bundle(stats)
    raw={str(p.relative_to(data_root())):digest(p.read_bytes()) for p in sorted(data_root().rglob("*")) if p.is_file() and not p.name.endswith(".partial")}
    write("archive-index.json.gz",raw)
    print("RESULT",[(k,v["n"],v["unique_flagged_verified"],v["audit"]["missed"]) for k,v in stats.items() if isinstance(v,dict)],flush=True)
