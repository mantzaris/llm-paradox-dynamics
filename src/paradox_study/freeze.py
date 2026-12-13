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
    confirmation=float((torch.tensor([84,72],device=DEVICE)*inv*cap).sum()/3600)
    forks=float((torch.tensor([320.,320.],device=DEVICE)*inv*DESIGN["answer_cap"]).sum()/3600)
    heldout=float(inv[0]*750*144/3600)
    forecast={"confirmation_hours_at_cap":confirmation,"fork_hours_for_640_tails":forks,
              "heldout_hours_for_750_tails":heldout,"fits_hours_for_21x10x2_examples":profile["qwen"]["training_seconds"]*420*3/3600,
              "review_and_rerun_reserve_hours":0.8}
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
    frozen=dict(version=1,context=config["context"],natural_cap=cap,discovery_cap=384,train_cap=384,
                confirmation_structures=12,confirmation_ordinary_draws=1,shared_structures=3,greedy_structures=3,
                comparison_mode="Qwen native thinking; Gemma native direct text; Qwen paired direct subset",
                confirmation_primary="Qwen ordinary mixed minus neutral. Equal weight per structure.",
                primary_fork="valid DECISION by the common horizon, intact minus exact-length neutral at the first independently confirmed alarm",
                clean_tolerance=0.05,productive_tolerance=0.10,equivalence_margin=0.10,target_half_width=0.10,
                bootstrap=4096,bootstrap_seed=4017,case_seed=604,fork=DESIGN,review=cal["chosen"],
                discovery=pilots,forecast=forecast,simple_cue={m:q["best"] for m,q in cue.items()},
                prefreeze_source_hash=source_id(),missing="Explicit full scheduled worst/best bounds and paired complete-case estimate.",
                freeze_time_unix=time.time())
    save_json(existing,frozen)
    save_json(ROOT/"results/manifests/frozen-design.json",frozen)
    print("FROZEN",digest(canonical(frozen)),cap,flush=True)
