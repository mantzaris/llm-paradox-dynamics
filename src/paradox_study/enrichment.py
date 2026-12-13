"""Re-sample whole discovery blocks chosen by their measured recurrence, using untouched prompts."""
import gc
import time
import torch
from transformers import AutoTokenizer
from .core import ROOT,DEVICE,Engine,rows,restore,as_json,save_json
from .detect import Encoder,process
from .pilot import trial
from .scenarios import build,scenario,stable_seed
from .review import Reviewer,adjudicate
from .stats import nsum

OUT=ROOT/"results/metrics/enriched-discovery.json"


def run(config):
    if OUT.exists():
        return
    started=time.monotonic()
    blocks={s["structure"]:s for s in build() if s["split"]=="discovery"}
    discovery=[r for r in rows("trials") if r["split"]=="discovery" and r["arm"]=="ordinary"]
    ranking={}
    for model in ("qwen","gemma"):
        frame=[]
        for sid in sorted(blocks):
            group=[r for r in discovery if r["model"]==model and r["structure"]==sid]
            if len(group)!=8:raise ValueError("Incomplete discovery block for enrichment")
            detectors=[restore("detected",r["id"]) for r in group]
            verdicts=[adjudicate(r,d) for r,d in zip(group,detectors)]
            if any(v is None for v in verdicts):raise ValueError("Enrichment precedes completed discovery review")
            frame.append(dict(structure=sid,confirmed=nsum(v["status"]=="event" for v in verdicts),
                        flagged=nsum(bool(d["alarms"]) for d in detectors),returns=nsum(len(d["alarms"]) for d in detectors),
                        tie=stable_seed("discovery-block",model,sid)))
        ordered=sorted(frame,key=lambda r:(-r["confirmed"],-r["flagged"],-r["returns"],r["tie"]))
        ranking[model]=ordered
        e=Engine(config,model)
        for rank in ordered[:2]:
            sid=rank["structure"]
            for logical in (0,1):
                for affect in (0,1):
                    s=scenario(blocks[sid],logical,affect)
                    trial(e,s,"selected-repeat",stable_seed("enrichment",sid),384,model=="qwen","ordinary",
                          group="enriched",extra={"selection":"two measured discovery blocks per checkpoint"})
        del e;gc.collect();torch.cuda.empty_cache()
    encoder=Encoder()
    calibration=as_json(ROOT/"results/manifests/calibration.json")
    for model in ("qwen","gemma"):
        spec=config["models"][model]
        tok=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
        for r in rows("enriched"):
            if r["model"]==model:process(encoder,tok,r,calibration,"detected-enriched")
    del encoder;gc.collect();torch.cuda.empty_cache()
    for name in ("qwen","gemma"):
        judge=Reviewer(config,name)
        for r in rows("enriched"):
            judge.score_trial(r,restore("detected-enriched",r["id"]),group="enriched-reviews")
        del judge;gc.collect();torch.cuda.empty_cache()
    records=[];totals={}
    for r in rows("enriched"):
        d=restore("detected-enriched",r["id"])
        v=adjudicate(r,d,group="enriched-reviews")
        records.append(dict(id=r["id"],model=r["model"],structure=r["structure"],cell=r["cell"],stop=r["stop"],
                       status=v["status"],correct=v["valid_key"],online_alarm=bool(d["alarms"]),raw_sha256=r["raw_sha256"]))
    for model in ("qwen","gemma"):
        g=[r for r in records if r["model"]==model]
        totals[model]=dict(n=len(g),structures=len({r["structure"] for r in g}),events=nsum(r["status"]=="event" for r in g),
                     unresolved=nsum(r["status"]=="unresolved" for r in g),alarms=nsum(r["online_alarm"] for r in g),
                     valid=nsum(r["correct"] for r in g),cap=nsum(r["stop"]=="cap" for r in g))
    save_json(OUT,dict(device=str(DEVICE),ranking=ranking,records=records,totals=totals,seconds=time.monotonic()-started,
              rule="Resample all four cells with a new ordinary seed in the first two discovery blocks ordered by confirmed entries, flagged trajectories, and alarm count. Hash breaks ties."))
    print("enriched discovery verified",totals,flush=True)
