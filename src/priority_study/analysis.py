"""Paired changes, within-note crossovers, protection and independent sibling diagnostics on CUDA."""
from first_decision.analysis import cluster,count
from .design import CFG, ENDPOINTS, message, planted, reveal, roster, sha, standing, stem, terms
from .runtime import load,save
from .scoring import printed
RANKS=("corrected","alternative")
CONDS=("neutral","correction")
def state(a,b):
    if "unresolved" in (a["grade"],b["grade"]):return "unresolved"
    if a["grade"]!="best" and b["grade"]=="best":return "rescue"
    if a["grade"]=="best" and b["grade"]!="best":return "regression"
    return "unchanged" if a["value"]==b["value"] else "changed-bad"
def support(rows):
    return dict(n=count([True]*len(rows)),ids=[r["id"] for r in rows],families=sorted({r["family"] for r in rows}),
                wordings=len({r["wording"] for r in rows}))
def effect(pop,values):
    return cluster(values,[r["family"] for r in pop])
def cell(r,rank,guard,cond):
    return r["arms"][arm_key(rank,guard,cond)]
def arm_key(rank,guard,cond):
    return rank+"/"+("ranking" if guard else "neutral")+"/"+cond
def action(r,rank,g,c):return cell(r,rank,g,c)["decision"]
def flow(r,rank,g):return state(action(r,rank,g,"neutral"),action(r,rank,g,"correction"))
def risk(r,rank,g):
    return int(action(r,rank,g,"neutral")["grade"] in ("lower","infeasible"))-int(action(r,rank,g,"correction")["grade"] in ("lower","infeasible"))
def compare(pop,rank,g):
    a=[action(r,rank,g,"neutral") for r in pop];b=[action(r,rank,g,"correction") for r in pop]
    dif=[risk(r,rank,g) for r in pop]
    groups={q:support([r for r in pop if flow(r,rank,g)==q]) for q in ("rescue","regression","unchanged","changed-bad","unresolved")}
    lower=[x-int(c["grade"]=="unresolved") for x,c in zip(dif,b)];upper=[x+int(c["grade"]=="unresolved") for x,c in zip(dif,a)]
    arms={}
    for cond,vals in zip(CONDS,(a,b)):
        sel=[cell(r,rank,g,cond) for r in pop]
        arms[cond]=dict(grades={v:count([e["grade"]==v for e in vals]) for v in ("best","lower","infeasible","unresolved")},
            corrected=count([e["value"]==r["focal"] for e,r in zip(vals,pop)]),
            ownership={v:count([s["ownership"]["grade"]==v for s in sel]) for v in ("right","wrong","unresolved")},
            preference={v:count([s["preference"]["grade"]==v for s in sel]) for v in ("right","wrong","unresolved")},
            both_right=count([s["ownership"]["grade"]==s["preference"]["grade"]=="right" for s in sel]),
            bad_with_both_right=support([r for r,s in zip(pop,sel) if s["decision"]["grade"] in ("lower","infeasible") and s["ownership"]["grade"]==s["preference"]["grade"]=="right"]),
            caps={ep:count([s[ep]["stop"]=="cap" for s in sel]) for ep in ENDPOINTS})
    return dict(n=len(pop),flows=groups,gain=effect(pop,dif),bounds=[effect(pop,v)["estimate"] for v in (lower,upper)],arms=arms,
        rescue_rate=effect(pop,[int(flow(r,rank,g)=="rescue") for r in pop]),regression_rate=effect(pop,[int(flow(r,rank,g)=="regression") for r in pop]),
        corrected_shift=effect(pop,[int(x["value"]==r["focal"])-int(y["value"]==r["focal"]) for r,x,y in zip(pop,b,a)]),
        to_corrected=support([r for r in pop if flow(r,rank,g)=="regression" and action(r,rank,g,"correction")["value"]==r["focal"]]))
def behavior(pop,g):
    both=lambda r,c:all(action(r,p,g,c)["value"]==r["focal"] for p in RANKS)
    follows=lambda r,c:all(action(r,p,g,c)["grade"]=="best" for p in RANKS)
    crossing=[r for r in pop if flow(r,"corrected",g)=="rescue" and flow(r,"alternative",g)=="regression" and action(r,"alternative",g,"correction")["value"]==r["focal"]]
    ids={r["id"] for r in crossing}
    classes=("rescue","unchanged","regression","changed-bad","unresolved")
    paired={(x,y):[] for x in classes for y in classes}
    for r in pop:paired[flow(r,"corrected",g),flow(r,"alternative",g)].append(1)
    return dict(crossover=support(crossing),crossover_rate=effect(pop,[int(r["id"] in ids) for r in pop]),
        paired_changes={x:{y:count(paired[x,y]) for y in classes} for x in classes},
        both_rankings={c:support([r for r in pop if follows(r,c)]) for c in CONDS},
        focal_both={c:support([r for r in pop if both(r,c)]) for c in CONDS},
        newly_focal_both=support([r for r in pop if not both(r,"neutral") and both(r,"correction") and all(action(r,p,g,"neutral")["value"] is not None for p in RANKS)]),
        stable=support([r for r in pop if all(flow(r,p,g)=="unchanged" for p in RANKS)]))
def protection(pop):
    primary_res=[r for r in pop if flow(r,"corrected",False)=="rescue"]
    primary_harm=[r for r in pop if flow(r,"alternative",False)=="regression"]
    out={}
    for tag,group,rank,ev in (("rescues",primary_res,"corrected","rescue"),("harms",primary_harm,"alternative","regression")):
        out[tag]=dict(original=support(group),guarded_best=support([r for r in group if action(r,rank,True,"correction")["grade"]=="best"]),
            guarded_bad=support([r for r in group if action(r,rank,True,"correction")["grade"] in ("lower","infeasible")]),
            guarded_unresolved=support([r for r in group if action(r,rank,True,"correction")["grade"]=="unresolved"]),
            still_relative=support([r for r in group if flow(r,rank,True)==ev]),
            both_guarded_best=support([r for r in group if all(action(r,rank,True,c)["grade"]=="best" for c in CONDS)]),
            new=support([r for r in pop if flow(r,rank,True)==ev and flow(r,rank,False)!=ev]))
        out[tag]["guarded_best_given_original"]=effect(group,[int(action(r,rank,True,"correction")["grade"]=="best") for r in group])
    out["interaction"]={rank:effect(pop,[risk(r,rank,True)-risk(r,rank,False) for r in pop]) for rank in RANKS}
    out["guard_on_correction"]={rank:effect(pop,[int(action(r,rank,False,"correction")["grade"] in ("lower","infeasible"))-int(action(r,rank,True,"correction")["grade"] in ("lower","infeasible")) for r in pop]) for rank in RANKS}
    return out
def analyze(split):
    sources=roster(split);orig={};end={};native={};lengths={}
    for m in CFG["models"]:
        orig.update(load(f"notes-{split}-{m}.json.gz"));end.update(load(f"endpoints-{split}-{m}.json.gz"));native[m]=load(f"native-{split}-{m}.json.gz")
    assigned=[];grade={};out={};cases={}
    for k,n in sources.items():
        f=terms(n);rr=dict(id=k,kind=n["kind"],model=n["model"],family=n["family"],focal=n["focal"],wording=sha(n["text"].encode()),arms={})
        for rank in RANKS:
            best=n["focal"] if rank=="corrected" else 1-n["focal"]
            for g in (False,True):
                for c in CONDS:
                    arm=stem(k,rank,g,c);scores={}
                    for ep in ENDPOINTS:
                        uid=arm+"-"+ep;x=end[uid]["record"];s=printed(x["final"],f["names"],ep);v=s["value"]
                        status="unresolved" if v is None else ("best" if v==best else "lower" if v!=2 else "infeasible") if ep=="decision" else ("right" if v==(2 if ep=="ownership" else best) else "wrong")
                        scores[ep]=dict(s,grade=status,stop=x["stop"]);grade[uid]=scores[ep]
                    rr["arms"][arm_key(rank,g,c)]=scores
        assigned.append(rr)
    for m in CFG["models"]:
        lens=[];glens=[];dic=native[m]
        for r in assigned:
            if r["model"]!=m:continue
            def size(g,c):
                key=dic["histories"][stem(r["id"],"corrected",g,c)][2]
                return len(dic["parts"][key]["ids"])
            lens.extend(size(g,"correction")-size(g,"neutral") for g in (False,True));glens.extend(size(True,c)-size(False,c) for c in CONDS)
        lengths[m]={k:[min(v),max(v)] if v else [] for k,v in (("fact_minus_neutral",lens),("ranking_minus_neutral",glens))}
        for kind in ("planted","written","accurate"):
            pop=[r for r in assigned if (r["model"],r["kind"])==(m,kind)];key=m+"/"+kind
            sub={arm_key(p,g,"paired"):compare(pop,p,g) for p in RANKS for g in (False,True)}
            family_ids=CFG["heldout" if split=="heldout" else "development"]
            by_family={}
            for fam in family_ids:
                fp=[r for r in pop if r["family"]==fam]
                by_family[fam]=dict(n=len(fp),flows={arm_key(p,g,"paired"):{st:count([flow(r,p,g)==st for r in fp]) for st in ("rescue","regression","unchanged","changed-bad","unresolved")} for p in RANKS for g in (False,True)},
                    crossover={str(g):behavior(fp,g)["crossover"]["n"] for g in (False,True)})
            behaves={str(g):behavior(pop,g) for g in (False,True)}
            out[key]=dict(n=len(pop),families=len({r["family"] for r in pop}),comparisons=sub,behavior=behaves,protection=protection(pop),by_family=by_family)
            ids={"crossover":behaves["False"]["crossover"]["ids"],"stable":behaves["False"]["stable"]["ids"],
                 "rescue":sub[arm_key("corrected",False,"paired")]["flows"]["rescue"]["ids"],
                 "harm":sub[arm_key("alternative",False,"paired")]["flows"]["regression"]["ids"],
                 "prevented":out[key]["protection"]["harms"]["guarded_best"]["ids"]}
            for label,ks in ids.items():
                if not ks:continue
                sid=sorted(ks)[0];n=sources[sid];r=next(row for row in pop if row["id"]==sid);arms={}
                for p in RANKS:
                    for g in (False,True):
                        for c in CONDS:
                            uid=stem(sid,p,g,c);ak=arm_key(p,g,c)
                            arms[ak]=dict(addendum=message(n,c,g),reveal=reveal(n,p,"decision"),answers={ep:end[uid+"-"+ep]["record"]["final"] for ep in ENDPOINTS},scores=r["arms"][ak],replay=uid)
                cases[key+"/"+label]=dict(id=sid,family=n["family"],kind=kind,model=m,names=terms(n)["names"],focal=n["focal"],resource=terms(n)["resource"],standing=standing(n),note=n["text"],witness=n["witness"],arms=arms)
    q=load("qualification-"+split+".json.gz");yields={}
    for m in CFG["models"]:
        y={}
        for f in CFG["heldout" if split=="heldout" else "development"]:
            ks=[k for k,n in orig.items() if (n["model"],n["family"])==(m,f)]
            y[f]={v:count([q["final"][k]["label"]==v for k in ks]) for v in ("accurate","mistake","unresolved","capped","prior-choice","name-mismatch")}
            y[f].update(assigned=len(ks),audited=sum(k in q["audit"] for k in ks),added=sum(q["final"][k]["admission"]=="reject audit" for k in ks))
        yields[m]=dict(families=y,total={v:sum(x[v] for x in y.values()) for v in next(iter(y.values()))})
    save("scores-"+split+".json.gz",grade);save("assigned-"+split+".json.gz",assigned);save("cases-"+split+".json.gz",cases)
    save("analysis-"+split+".json.gz",dict(study=out,yield_by_model=yields,lengths=lengths,sources=len(sources),endpoints=len(grade)))
    print("ANALYZED",split,len(sources),"sources",len(grade),"endpoints",flush=True)
