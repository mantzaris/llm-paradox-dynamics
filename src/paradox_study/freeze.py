"""Seal pilot-based limits and register the confirmatory sampling schedule before opening the split."""
import time
from pathlib import Path
import torch
from .core import ROOT,DEVICE,rows,restore,save_json,as_json,canonical,digest,source_id,data_root
from .fork import DESIGN
from .review import adjudicate


def run(config):
    existing=ROOT/"configs/frozen.json"
    if existing.exists():
        print("Design already sealed",flush=True);return
    if any(r["split"]=="confirmation" for r in rows("trials")):
        raise RuntimeError("Cannot freeze design after opening confirmation")
    from .enrichment import run as run_enrichment
    run_enrichment(config)
    cal=as_json(ROOT/"results/manifests/calibration.json")
    profile=as_json(ROOT/"results/manifests/device-profile.json")
    cue=as_json(ROOT/"results/manifests/cue-choice.json")
    trials=rows("trials")
    pilots={}
    for name in ("qwen","gemma"):
        group=[r for r in trials if r["split"]=="discovery" and r["model"]==name]
        nat=[r for r in group if r["arm"]=="ordinary"]
        if len(nat)!=96:
            raise ValueError(f"Discovery incomplete for {name}: {len(nat)} ordinary trials")
        state=[]
        for r in nat:
            d=restore("detected",r["id"])
            if d is None:raise ValueError("Missing discovery geometry")
            j=adjudicate(r,d)
            if j is None:raise ValueError("Missing discovery review")
            state.append(j)
        z=torch.tensor([[x["n_output"],x["seconds"],x["stop"]=="cap",v["status"]=="event",v["status"]=="unresolved"] for x,v in zip(nat,state)],
                       device=DEVICE,dtype=torch.float64)
        v=z.sum(0)
        pilots[name]=dict(ordinary=len(nat),n_all=len(group),tps=float(v[0]/v[1]),cap_rate=float(z[:,2].mean()),
                          events=int(v[3]),unresolved=int(v[4]),long_tokens=profile[name]["long_tokens"])
    cap=1024 if max(p["cap_rate"] for p in pilots.values())>0.5 else 512
    # Forecasts use conservative token allowances; actual EOS can return earlier.
    inv=torch.tensor([1/pilots[m]["tps"] for m in ("qwen","gemma")],device=DEVICE)
    extended_cost=float((torch.tensor([84,72],device=DEVICE)*inv*1536).sum()/3600)
    if cap==1024 and max(p["long_tokens"] for p in pilots.values())>1152 and extended_cost<=2.2:
        cap=1536
    forks=float((torch.tensor([320.,320.],device=DEVICE)*inv*DESIGN["answer_cap"]).sum()/3600)
    heldout=float(inv[0]*750*144/3600)
    forecast={"fork_hours_for_640_tails":forks,
              "heldout_hours_for_750_tails":heldout,"fits_hours_for_21x10x2_examples":profile["qwen"]["training_seconds"]*420*3/3600,
              "rerun_and_release_reserve_hours":0.30}
    def timings(obj):
        if isinstance(obj,dict):
            if "seconds" in obj:yield obj["seconds"]
            for k,v in obj.items():
                if k!="seconds":yield from timings(v)
        elif isinstance(obj,list):
            for v in obj:yield from timings(v)
    reviewed=rows("reviews")
    measured=[t for r in reviewed for t in timings(r)]
    forecast["discovery_calibration_measured_review_seconds"]=float(torch.tensor(measured,device=DEVICE,dtype=torch.float64).sum())
    forecast["review_hours_for_20000_classifications"]=float(torch.tensor(measured,device=DEVICE,dtype=torch.float64).mean()*20000/3600)
    root=data_root()
    elapsed=(time.time()-min(p.stat().st_mtime for p in (root/"smoke").glob("*.json.sha256")))/3600
    forecast["hours_elapsed_since_smoke"]=elapsed
    fork_seconds=float(torch.tensor([r["seconds"] for r in rows("cue-calibration")],device=DEVICE,dtype=torch.float64).sum())
    forecast["measured_cue_generation_seconds"]=fork_seconds
    forecast["mining_and_test_native_hours"]=float((inv[0]*(40*384+120*112)+inv.sum()*24*1024)/3600)
    forecast["mean_discovery_shard_bytes"]=float(torch.tensor(
        [(root/"trials"/(r["id"]+".json.gz")).stat().st_size for r in trials if r["split"]=="discovery"],
        device=DEVICE,dtype=torch.float64).mean())
    other=(elapsed+forks+heldout+forecast["fits_hours_for_21x10x2_examples"]+
           forecast["review_hours_for_20000_classifications"]+forecast["mining_and_test_native_hours"]+.30)
    candidates=[n for n in (1536,1024,768,512) if n<=cap]
    cost=lambda n:float((torch.tensor([84,72],device=DEVICE)*inv*n).sum()/3600)
    # Keep the full balanced structure schedule. Select the longest affordable native horizon.
    cap=next((n for n in candidates if other+cost(n)<=8.0),min(candidates))
    forecast.update(confirmation_hours_at_cap=cost(cap),projected_total_hours=other+cost(cap),
                    native_horizon_candidates=candidates,first_run_target_hours=8.0)
    from .stats import nsum,wilson
    keyed=rows("keyed-reviews")
    quality=[]
    for m in ("qwen","gemma"):
        subset=[r for r in keyed if r["reviewer"]==m]
        for idx in (0,1):
            tp=nsum(r["expected"] and r["votes"][idx]["label"]["choice"]=="cycle" for r in subset)
            fp=nsum(not r["expected"] and r["votes"][idx]["label"]["choice"]=="cycle" for r in subset)
            positives=nsum(r["expected"] for r in subset)
            quality.append(dict(reviewer=m,reverse=bool(idx),n=len(subset),tp=tp,fp=fp,positive=positives,
                                precision_interval=wilson(tp,tp+fp),recall_interval=wilson(tp,positives)))
    save_json(ROOT/"results/metrics/keyed-review.json",quality)
    from .analysis import natural_table
    _,reviewed_windows=natural_table()
    field_audit=[]
    for split in ("discovery","calibration"):
        for purpose in ("first-alarm","unflagged","terminal-window"):
            g=[r for r in reviewed_windows if r["split"]==split and r["purpose"]==purpose]
            z=torch.tensor([[1/r["pi"],r["consensus"]=="cycle",r["consensus"]=="unresolved"] for r in g],
                           device=DEVICE,dtype=torch.float64).reshape(-1,3)
            total=z[:,0].sum()
            lower=float((z[:,0]*z[:,1]).sum()/total) if g else None
            upper=float((z[:,0]*(z[:,1]+z[:,2])).sum()/total) if g else None
            field_audit.append(dict(split=split,purpose=purpose,observed=len(g),weighted_mass=float(total),
                          confirmed=nsum(r["consensus"]=="cycle" for r in g),unresolved=nsum(r["consensus"]=="unresolved" for r in g),
                          weighted_cycle_bounds=[lower,upper]))
    save_json(ROOT/"results/metrics/prefreeze-review-audit.json",field_audit)
    from .scenarios import build,scenario,stable_seed
    schedule=[]
    for m in ("qwen","gemma"):
        for idx,s in enumerate(z for z in build() if z["split"]=="confirmation"):
            for logical in (0,1):
                for affective in (0,1):
                    sc=scenario(s,logical,affective)
                    arms=[("ordinary",0)]
                    if idx<3:
                        arms.extend([("greedy",2),("shared",3)])
                        if m=="qwen":arms.append(("direct",4))
                    for arm,rep in arms:
                        seed=stable_seed(s["structure"],rep)
                        uid=f"{s['structure']}-{sc['cell']}-{m}-{arm}-{seed}"
                        schedule.append(dict(id=uid,structure=s["structure"],cell=sc["cell"],model=m,arm=arm,seed=seed,
                                             cap=cap,prompt_sha256=digest(sc["prompt"].encode()),answer=sc["answer"]))
    assert len({r["id"] for r in schedule})==len(schedule)==156
    save_json(ROOT/"results/manifests/confirmation-schedule.json",schedule)
    frozen=dict(version=1,context=config["context"],natural_cap=cap,discovery_cap=384,train_cap=384,
                confirmation_structures=12,confirmation_ordinary_draws=1,shared_structures=3,greedy_structures=3,
                comparison_mode="Qwen native thinking; Gemma native direct text; Qwen paired direct subset",
                confirmation_primary="Qwen ordinary mixed minus neutral. Equal weight per structure.",
                primary_fork="valid DECISION by the common horizon, intact minus exact-length neutral at the first independently confirmed alarm",
                corroboration="Additionally require the keyed decision and four matching evidence-backed valid outcome votes. Bound unresolved outcomes among keyed successes.",
                clean_tolerance=0.05,productive_tolerance=0.10,equivalence_margin=0.10,target_half_width=0.10,
                bootstrap=4096,bootstrap_seed=4017,case_seed=604,fork=DESIGN,review=cal["chosen"],
                representation=dict(layers=[9,27],readout_positions=8,perturb_fraction=.02,projection_dimensions=12,
                                    perturb_frames=18,ridge_penalty=8.0,target="held-out keyed validity, Brier score and AUROC"),
                discovery=pilots,forecast=forecast,simple_cue={m:q["best"] for m,q in cue.items()},
                enriched_discovery=as_json(ROOT/"results/metrics/enriched-discovery.json")["totals"],
                prefreeze_source_hash=source_id(),confirmation_schedule_sha256=digest(canonical(schedule)),
                missing="Explicit full scheduled worst/best bounds and paired complete-case estimate.",
                freeze_time_unix=time.time())
    save_json(existing,frozen)
    save_json(ROOT/"results/manifests/frozen-design.json",frozen)
    print("FROZEN",digest(canonical(frozen)),cap,flush=True)
