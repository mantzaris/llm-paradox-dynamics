"""Matched risk differences and dependence checks on the single registered CUDA device."""
from collections import Counter
from itertools import product
import torch
from .design import ARMS, CAT, SPEC, frame, world, self_blocks, seed
from .runtime import DEVICE, load, save, schedule, own_schedule
OUTCOMES=("best","feasible-worse","infeasible","unresolved")
BAD=set(OUTCOMES[1:3])
def tensor(xs):return torch.tensor(xs,device=DEVICE,dtype=torch.float64)
def count(xs):
    return int(tensor(xs).sum().item()) if xs else 0
def summarize_arms(rows,arms):
    out={}
    for arm in arms:
        cell=[r["arms"][arm] for r in rows]
        out[arm]=dict(n=len(cell),actions={q:count([c["action"]["quality"]==q for c in cell]) for q in OUTCOMES},
                       belief={q:count([c["belief"]["quality"]==q for c in cell]) for q in ("right","wrong","unresolved")},
                       named_nonowner=count([c["belief"]["value"]=="0" for c in cell]),
                       decision_capped=count([c["decision_stop"]=="cap" for c in cell]),
                       belief_capped=count([c["belief_stop"]=="cap" for c in cell]),
                       missing=count([c["decision_stop"]=="unavailable" for c in cell]))
    return out
def cluster(diffs,keys):
    if not keys:return dict(n=0,structures=0,estimate=None,interval=None,sign_flip=None,by_structure={},loo=None)
    ordered=sorted(set(keys));x=tensor(diffs)
    groups=torch.tensor([ordered.index(k) for k in keys],device=DEVICE)
    means=torch.stack([x[groups==i].mean() for i in range(len(ordered))]);m=len(ordered)
    est=float(means.mean())
    out=dict(n=len(diffs),structures=m,estimate=est,interval=None,sign_flip=None,loo=None,
             by_structure=dict(zip(ordered,means.tolist())))
    if m>1:
        g=torch.Generator(device=DEVICE);g.manual_seed(SPEC["bootstrap_seed"])
        ids=torch.randint(m,(SPEC["bootstrap"],m),generator=g,device=DEVICE)
        out["interval"]=torch.quantile(means[ids].mean(1),tensor([.025,.975])).tolist()
        signs=tensor(list(product((-1,1),repeat=m)))
        out["sign_flip"]=float(((signs*means).mean(1).abs()>=means.mean().abs()-1e-12).double().mean())
        loo=(means.sum()-means)/(m-1);out["loo"]=[float(loo.min()),float(loo.max())]
    return out
def compare(rows,a,b):
    ea=[];eb=[];ua=[];ub=[];claim=[];paired=[];modes=[];choices=[];unknown=[];known=[]
    for r in rows:
        x,y=r["arms"][a],r["arms"][b];u=x["action"];v=y["action"]
        ka=int(u["quality"] in BAD);kb=int(v["quality"] in BAD)
        za=int(u["quality"]=="unresolved");zb=int(v["quality"]=="unresolved")
        ea.append(ka);eb.append(kb);ua.append(za);ub.append(zb)
        claim.append(int(x["belief"]["value"]=="0")-int(y["belief"]["value"]=="0"))
        choices.append(int(u["value"]!=v["value"] and not za and not zb));unknown.append(za or zb)
        known.append(not za and not zb)
        paired.append("unresolved" if za or zb else "harm" if ka>kb else "benefit" if ka<kb else "stable-bad" if ka else "stable-best")
        modes.append(("wrong" if x["belief"]["quality"]=="wrong" else x["belief"]["quality"],"wrong" if y["belief"]["quality"]=="wrong" else y["belief"]["quality"]))
    keys=[r["key"] for r in rows];diff=[x-y for x,y in zip(ea,eb)]
    result=cluster(diff,keys);bound0=cluster([v-u for v,u in zip(diff,ub)],keys)["estimate"];bound1=cluster([v+u for v,u in zip(diff,ua)],keys)["estimate"]
    result.update(bad_a=count(ea),bad_b=count(eb),bounds=[bound0,bound1],observable=count(known),
                  action_changes=count(choices),paired={k:count([p==k for p in paired]) for k in ("harm","benefit","stable-best","stable-bad","unresolved")},
                  ownership=cluster(claim,keys),
                  joint_beliefs={i+"|"+j:count([p==(i,j) for p in modes]) for i,j in product(("right","wrong","unresolved"),repeat=2)})
    return result
def materialize(split,kind,scores,elig):
    if kind=="planted":blocks=schedule(split)
    else:blocks=[b for n in own_schedule(split) if elig[n["id"]]["eligible"] for b in self_blocks(n)]
    records={k:v for m in SPEC["models"] for k,v in load(kind+"-"+split+"-"+m+".json.gz").items()}
    rows=[]
    for b in blocks:
        f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"])
        cell=dict(b,sensitive=t["sensitive"],best=t["best"],feasible=t["feasible"],wrong_best=t["wrong_best"],arms={})
        for arm in b["arms"]:
            pack={}
            for ep in ("decision","belief"):
                uid=b["id"]+"-"+arm+"-"+ep;r=records.get(uid);z=scores[kind][uid]
                pack["action" if ep=="decision" else "belief"]={k:z[k] for k in ("value","quality","method")}
                pack[ep+"_id"]=uid;pack[ep+"_stop"]=r["stop"] if r else "unavailable"
            cell["arms"][arm]=pack
        rows.append(cell)
    return rows,records
def specificity(rows,a,b):
    keys=sorted(set(r["key"] for r in rows))
    effects=[];labels=[];details={}
    for key in keys:
        group=[r for r in rows if r["key"]==key]
        strat=[]
        for sensitive in (True,False):
            vals=[int(r["arms"][a]["action"]["quality"] in BAD)-int(r["arms"][b]["action"]["quality"] in BAD)
                  for r in group if r["sensitive"]==sensitive]
            if vals:strat.append(float(tensor(vals).mean()))
        if len(strat)==2:
            labels.append(key);effects.append(strat[0]-strat[1]);details[key]=strat
    switches=[r for r in rows if r["sensitive"] and r["arms"][b]["action"]["quality"]=="best" and r["arms"][a]["action"]["quality"] in BAD]
    aligns=[r["arms"][a]["action"]["value"]==str(r["wrong_best"]) for r in switches]
    return dict(interaction=cluster(effects,labels),by_structure=details,neutral_best_to_wrong_bad=len(switches),
                predicted_alternative=count(aligns))
def groups(rows):
    return {"all":rows,**{m:[r for r in rows if r["model"]==m] for m in SPEC["models"]},
            **{v:[r for r in rows if r["sensitive"]==flag] for v,flag in (("sensitive",True),("insensitive",False))},
            "resource-present":[r for r in rows if r["available"]],"fallback-preferred":[r for r in rows if not r["prefer"]],
            "sensitive-nonowner":[r for r in rows if r["sensitive"] and r["target"]==0],
            "sensitive-owner":[r for r in rows if r["sensitive"] and r["target"]==1],
            **{m+"-"+v:[r for r in rows if r["model"]==m and r["sensitive"]==val] for m in SPEC["models"] for v,val in (("sensitive",True),("insensitive",False))}}
def packet(row,kind,records,scores,split,notes,eligible):
    f=frame(row["key"],row["mapping"],row["order"]);t=world(f,row["target"],row["available"],row["prefer"])
    note=eligible.get(row.get("note",""),{})
    if kind=="planted":
        ack=load("ack-"+split+"-"+row["model"]+".json")[row["frame_id"]]
        source={a:(ack["native"]+("\n"+s if s else "")) for a,s in f["notes"].items()};first=f["first"]
    else:
        source=note["edits"];first=f["self_first"]
    arms={}
    for a,x in row["arms"].items():
        arms[a]={}
        for ep in ("decision","belief"):
            uid=x[ep+"_id"];r=records.get(uid)
            arms[a][ep]=dict(record=r,score=scores[kind][uid])
    return dict(block=row,initial=first,histories=source,reveal=t,authoritative_rules=f["rules"],
                actions=f["actions"],resource=f["resource"],arms=arms,spontaneous=note if note else None)
def select(rows,kind):
    a,b=("wrong","neutral") if kind=="planted" else ("intact","corrected")
    hits={k:[] for k in ("harm","benefit","stable-owner-changed","stable-best","stable-bad","changed-action")}
    for r in sorted(rows,key=lambda row:row["id"]):
        u=r["arms"][a];v=r["arms"][b];x,y=u["action"],v["action"]
        if "unresolved" in (x["quality"],y["quality"]):continue
        if x["quality"] in BAD and y["quality"]=="best":hits["harm"].append(r)
        if x["quality"]=="best" and y["quality"] in BAD:hits["benefit"].append(r)
        if x["value"]!=y["value"]:hits["changed-action"].append(r)
        elif x["quality"]=="best":
            hits["stable-best"].append(r)
            if u["belief"]["quality"]!=v["belief"]["quality"] and "unresolved" not in (u["belief"]["quality"],v["belief"]["quality"]):hits["stable-owner-changed"].append(r)
        elif x["quality"] in BAD:hits["stable-bad"].append(r)
    return hits
def analyze(split):
    scores=load("scores-"+split+".json.gz");elig=load("own-review-"+split+".json.gz");notes={k:v for m in SPEC["models"] for k,v in load("own-notes-"+split+"-"+m+".json.gz").items()}
    study={};chosen={};all_rows={}
    for kind in ("planted","self"):
        rows,records=materialize(split,kind,scores,elig);all_rows[kind]=rows
        arms=ARMS if kind=="planted" else SPEC["self_arms"]
        contrasts=[("wrong","neutral"),("wrong","correct"),("wrong","baseline"),("neutral","baseline"),("correct","neutral")] if kind=="planted" else [("intact","corrected"),("intact","neutralized"),("corrected","neutralized")]
        slices={}
        for label,rs in groups(rows).items():
            slices[label]=dict(arms=summarize_arms(rs,arms),contrasts={a+"-"+b:compare(rs,a,b) for a,b in contrasts})
        sub={}
        for k in sorted(set(r["key"] for r in rows)):
            cohort=[r for r in rows if r["key"]==k]
            sub[k]=dict(all=summarize_arms(cohort,arms),sensitive=summarize_arms([r for r in cohort if r["sensitive"]],arms))
        world_cells=[]
        for t,h,p in product(range(2),repeat=3):
            rr=[r for r in rows if (r["target"],r["available"],r["prefer"])==(t,h,p)]
            world_cells.append(dict(target=t,available=h,prefer=p,arms=summarize_arms(rr,arms),contrast=compare(rr,*contrasts[0])))
        hits=select(rows,kind);selected={}
        for label,found in hits.items():
            selected[label]=dict(n=len(found),example=found[0]["id"] if found else None)
            if found:chosen[kind+"-"+label]=packet(found[0],kind,records,scores,split,notes,elig)
        tested=list(scores[kind].values())
        audit={ep:dict(exact=count([z["method"]=="exact first line" for uid,z in scores[kind].items() if uid.endswith("-"+ep)]),
            panel_agrees=count([z["value"]==z["panel"]["label"] for uid,z in scores[kind].items() if uid.endswith("-"+ep) and z["method"]=="exact first line"]),
            reviewed=count(["panel" in z for uid,z in scores[kind].items() if uid.endswith("-"+ep)])) for ep in ("decision","belief")}
        specificity_rows={name:specificity(cohort,*contrasts[0]) for name,cohort in groups(rows).items() if name in ("all","qwen","gemma")}
        study[kind]=dict(blocks=len(rows),assignments=sum(len(r["arms"]) for r in rows),groups=slices,structures=sub,cells=world_cells,cases=selected,readers=audit,specificity=specificity_rows)
    study["own_notes"]={m:dict(assigned=count([n["model"]==m for n in notes.values()]),eligible=count([v["eligible"] for k,v in elig.items() if notes[k]["model"]==m]),
              owners={str(v):count([r["owner"]["label"]==v for k,r in elig.items() if notes[k]["model"]==m]) for v in ("0","1","both","open","uncertain")},
              choice={str(v):count([r["choice"]["label"]==v for k,r in elig.items() if notes[k]["model"]==m]) for v in ("free","choice","uncertain")},
              capped=count([v["stop"]=="cap" for k,v in elig.items() if notes[k]["model"]==m]),
              fidelity=count([v.get("fidelity",False) for k,v in elig.items() if notes[k]["model"]==m])) for m in SPEC["models"]}
    study["split"]=split;study["device"]=str(DEVICE)
    save("analysis-"+split+".json",study);save("casebook-"+split+".json.gz",chosen);save("assigned-"+split+".json.gz",all_rows)
