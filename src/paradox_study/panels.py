"""Export compact, versioned figure inputs from verified GPU results."""
import json
from collections import Counter,defaultdict
import torch
from .core import ROOT,DEVICE,rows,restore,save_json,as_json
from .stats import mean,nsum,boot,vec,wilson

FIG=ROOT/"results/figure_data"
MET=ROOT/"results/metrics"


def run(config):
    calibration=ROOT/"results/manifests/calibration.json"
    if calibration.exists() and (ROOT/"results/manifests/frozen-design.json").exists():
        cal=as_json(calibration);ballots={r["example"]+"-"+r["reviewer"]:r for r in rows("keyed-reviews")}
        levels=("detector","qwen-forward","qwen-reverse","gemma-forward","gemma-reverse")
        controls=[]
        for r in cal["keyed_records"]:
            predictions={"detector":r["detected"]}
            for name in ("qwen","gemma"):
                for i,order in enumerate(("forward","reverse")):
                    v=ballots[r["id"]+"-"+name]["votes"][i]
                    predictions[name+"-"+order]=bool(v["evidence"]) and v["label"]["choice"]=="cycle"
            controls.append(dict(id=r["id"],kind=r["kind"],expected=r["expected"],predictions=predictions))
        strata=[]
        for kind in ("literal","alternating","paraphrase","productive","impasse","valid","wrong","polarity"):
            group=[r for r in controls if r["kind"]==kind]
            strata.append(dict(kind=kind,n=len(group),target=group[0]["expected"],
                               unanimous_review_cycles=nsum(all(r["predictions"][k] for k in levels if k!="detector") for r in group),
                               cycles={k:nsum(r["predictions"][k] for r in group) for k in levels}))
        accuracy=[]
        for k in levels:
            tp=nsum(r["expected"] and r["predictions"][k] for r in controls)
            positives=nsum(r["expected"] for r in controls);calls=nsum(r["predictions"][k] for r in controls)
            accuracy.append(dict(method=k,precision=mean(r["expected"] for r in controls if r["predictions"][k]),
                       recall=mean(r["predictions"][k] for r in controls if r["expected"]),
                       precision_ci=wilson(tp,calls),recall_ci=wilson(tp,positives),tp=tp,calls=calls,targets=positives))
        save_json(FIG/"calibration.json",dict(device=str(DEVICE),groups=strata,accuracy=accuracy,
                  cases=controls,threshold=cal["chosen"]["threshold"],window=cal["chosen"]["window"]))
    incpath=MET/"incidence.json"
    if incpath.exists():
        inc=as_json(incpath)
        sample=next(r for r in rows("trials") if r["split"]=="confirmation" and r["model"]=="qwen" and r["cell"]=="00")
        counter=next(r for r in rows("trials") if r["structure"]==sample["structure"] and r["cell"]=="11" and r["model"]=="qwen")
        save_json(FIG/"atlas.json",dict(device=str(DEVICE),example=sample["scenario"],counter=counter["scenario"],
               cells=inc["cells"],effects=inc["contrasts"],cases=[sample["id"],counter["id"]]))
    casefile=ROOT/"results/cases/index.jsonl"
    if casefile.exists():
        cards=[json.loads(l) for l in casefile.read_text().splitlines()]
        def first(rules):
            return next((c for rule in rules for c in cards if c["rule"]==rule),None)
        c1=first(["median-dwell-alternating","median-dwell-literal","median-dwell-paraphrase","median-dwell-semantic-review",
                  "detector-review-disagreement","seeded-unflagged","checked-progress"])
        c2=first(["same-scenario-productive","locally-supported-progress","productive-control","checked-progress","cross-model-comparison","seeded-unflagged"])
        if c2 and c1 and c2["parent"]==c1["parent"]:
            c2=next((c for c in cards if c["parent"]!=c1["parent"]),None)
        anatomy=[]
        for c in (c1,c2):
            if c is None:continue
            d=restore("detected",c["parent"]);a=d["alarms"][0]["at"] if d["alarms"] else 0
            lo=max(0,a-10);hi=min(len(d["moves"]),max(a+5,lo+16))
            anatomy.append(dict(case=c,matrix=[row[lo:hi] for row in d["matrix"][lo:hi]],first_move=lo+1,
                            alarm_move=a+1 if d["alarms"] else None,progress=[i+1 for i in range(lo,hi) if d["moves"][i]["new"]]))
        save_json(FIG/"anatomy.json",dict(cases=anatomy,selection=as_json(ROOT/"results/cases/selection.json")["choices"],
                   cutoff=as_json(ROOT/"results/manifests/calibration.json")["chosen"]["threshold"]))
        passage=first(["novel-at-natural-alarm","novel-on-control","paired-passage"])
        failed=first(["failed-natural-exit","failed-controlled-exit"])
        failed_example=None
        if failed:
            tail=next(r for r in failed["branches"] if r["id"]==failed["focus"])
            failed_example=dict(parent=failed["parent"],pool=failed["pool_size"],branch=tail)
        fork=as_json(MET/"fork-summary.json")
        save_json(FIG/"passage.json",dict(case=passage,effects=[e for e in fork["effects"] if e["depth"]=="early" and e["arm"]=="keep"],
                    novelty=[r for r in fork["novelty"] if r["depth"]=="early" and r["arm"]=="keep"]))
        save_json(FIG/"facts.json",dict(facts=fork["facts"],device=str(DEVICE)))
        # Choose the first nonempty preregistered population for the illustrated time course.
        preferred=next(((m,s) for s in ("natural","controlled","progressing") for m in ("qwen","gemma")
                        if any(x["model"]==m and x["source"]==s and x["arm"]=="keep" and x["depth"]=="early" for x in fork["routes"])),None)
        flow=[]
        if preferred:
            model,src=preferred
            frame=[r for r in rows("forks") if r["model"]==model and r["source"]==src and r["depth"]=="early" and r["arm"]=="keep"]
            for row in frame:
                d=restore("dynamics-forks",row["id"])
                states=[src]
                for tick in (32,96,160):
                    if d["resolution_tokens"]<=tick:
                        states.append(d["termination"])
                    else:
                        observed=[s for m,s in zip(d["moves"],d["states"]) if m["cut"]<=tick]
                        states.append(observed[-1] if observed else "other")
                flow.append(states)
        counts=Counter(tuple(v) for v in flow)
        save_json(FIG/"routes.json",dict(population=preferred,failed_example=failed_example,
                         paths=[{"states":list(k),"n":n} for k,n in sorted(counts.items())],
                         n=len(flow),curves=[r for r in fork["routes"] if preferred and (r["model"],r["source"])==preferred and r["depth"]=="early"],
                         device=str(DEVICE)))
    census_file=ROOT/"results/cases/credited-proposals.json"
    if census_file.exists():
        audit=as_json(census_file);examples=[]
        for pick in ("arithmetic","opt-out","source"):
            for item in audit["items"]:
                b=audit["branches"][item["id"]]
                s=next(v for v in b["slots"] if v["slot"]==item["slot"])
                fresh=next((audit["branches"][k] for k in item["comparisons"] if audit["branches"][k]["arm"]=="fresh"),None)
                same=next((z for z in (fresh["slots"] if fresh else []) if z["witness"] and s["witness"]
                           and all(z["witness"][key]==s["witness"][key] for key in ("code","after"))),None)
                if pick=="arithmetic" and not (item["arm"]=="keep" and same and s["witness"]["passes"]==[False,True]):continue
                if pick=="opt-out" and not item["literal_opt_out"]:continue
                if pick=="source" and (item["first_part"]=="unresolved" or not all(v["evidence"] for v in item["ballots"])):continue
                examples.append(dict(selection=pick,item=item,proposal=s,fresh_id=fresh["id"] if fresh else None,
                                     comparison=same["quote"] if same else (fresh["quote"] if fresh else None)))
                break
        save_json(FIG/"idea-origins.json",dict(credited=audit["credited_slots"],parents=audit["parents"],eligible=audit["eligible"],
                  literal_opt_outs=audit["literal_opt_outs"],origins=audit["origins"],examples=examples,device=str(DEVICE)))
    if (MET/"training.json").exists():
        tr=as_json(MET/"training.json")
        rep=as_json(MET/"representation.json") if (MET/"representation.json").exists() else {}
        perturb=[];by_depth=[]
        for layer in ("embedding","9","27"):
            for kind in ("direction","random"):
                arr=[r for r in rep.get("perturbations",[]) if r["kind"]==kind and r["layer"]==layer]
                for depth in (None,"prompt","early","deep"):
                    subset=arr if depth is None else [r for r in arr if r["depth"]==depth]
                    by=defaultdict(list)
                    for r in subset:by[r["structure"]].append(abs(r["delta"]))
                    estimate=dict(layer=layer,kind=kind,**boot([mean(v) for v in by.values()]),n=len(subset))
                    if depth is None:perturb.append(estimate)
                    else:by_depth.append(dict(estimate,depth=depth))
        save_json(FIG/"training.json",dict(fits=tr["fits"],contrasts=tr["contrasts"],predictions={k:{a:{j:x for j,x in v.items() if j!="predictions"} if isinstance(v,dict) else v for a,v in z.items()} for k,z in rep.get("predictions",{}).items()},
                  perturb=perturb,perturb_by_depth=by_depth,fit_manifest=as_json(ROOT/"results/manifests/fits.json"),device=str(DEVICE)))
    print("figure inputs exported",flush=True)
