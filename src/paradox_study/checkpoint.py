"""Write a compact cumulative phase ledger from verified, closed records."""
import csv
import os
from .core import ROOT,DEVICE,as_json,rows,save_json,data_root
from .stats import nsum


def run(config):
    m=ROOT/"results/manifests"
    st=os.environ.get("STUDY_CHECKPOINT","")
    out=[]
    def add(p,unit,planned,completed,evidence,unresolved=0,invalid=0,eligible=None,status="verified"):
        out.append(dict(phase=p,unit=unit,planned=planned,attempted=completed,completed=completed,invalid=invalid,
                        unresolved=unresolved,eligible=completed-invalid if eligible is None else eligible,status=status,
                        evidence=evidence,next="phase "+str(p+1)))
    if (m/"smoke.json").exists():add(0,"generation and automated review",2,2,"results/manifests/smoke.json")
    trials=rows("trials")
    disc=[r for r in trials if r["split"]=="discovery"]
    if disc:add(1,"discovery trajectory",352,len(disc),"results/metrics/generation-progress.json",status="verified" if len(disc)==352 and (m/"device-profile.json").exists() else "in progress")
    if (m/"frozen-design.json").exists():
        add(2,"registered confirmation condition",156,len(as_json(m/"confirmation-schedule.json")),"results/manifests/frozen-design.json")
    if (ROOT/"results/metrics/incidence.json").exists():
        inc=as_json(ROOT/"results/metrics/incidence.json")
        c=[r for r in trials if r["split"]=="confirmation"]
        if c:
            add(3,"confirmation trajectory",156,len(c),"results/metrics/incidence.json",
                nsum(r["unresolved"] for r in inc["cells"]),eligible=nsum(r["scorable"] for r in inc["cells"]))
            out[-1]["included_in_full_schedule_bounds"]=len(c)
    if (ROOT/"results/metrics/fork-summary.json").exists():
        from .coverage import branch_coverage
        coverage_file=ROOT/"results/metrics/branch-coverage.json"
        counts=branch_coverage() if st=="forks" or not coverage_file.exists() else as_json(coverage_file)["totals"]
        with (ROOT/"results/metrics/forks.csv").open() as stream:branches=list(csv.DictReader(stream))
        add(4,"branch assignment at a selected cut",counts["planned"],counts["generated"],
            "results/metrics/branch-coverage.json",nsum(r["outcome"]=="unresolved" for r in branches),eligible=counts["eligible"])
        out[-1].update(attempted=counts["planned"],excluded_before_generation=counts["planned"]-counts["generated"],
                       excluded_by_semantic_review=counts["generated"]-counts["eligible"],
                       unparsed_fact_responses=nsum(r["arm"].startswith("fact-") and not r["fact_choice"] for r in branches))
    fits=rows("fit")
    rec=[r for r in fits if not r["arm"].startswith("task-")]
    if not rec and (m/"training-pairs.json").exists():
        pairs=as_json(m/"training-pairs.json")
        add(5,"native training trajectory",40,sum(r["split"]=="train" for r in trials),
            "results/manifests/training-pairs.json",status="mining verified, recovery fits pending")
        out[-1].update(sampled_tails=pairs["attempted_tails"],eligible_preference_pairs=len(pairs["pairs"]))
    if rec:add(5,"recovery fit dispositions",12,len(rec),"results/manifests/fits.json",sum(r["status"]!="fit" for r in rec),
               eligible=sum(r["status"]=="fit" for r in rec),status="verified" if (ROOT/"results/metrics/training.json").exists() else "held-out evaluation pending")
    reg=[r for r in fits if r["arm"].startswith("task-")]
    if reg:add(6,"regularization fit dispositions",9,len(reg),"results/metrics/representation.json",sum(r["status"]!="fit" for r in reg))
    save_json(m/"phase-ledger.json",out)
    print("checkpoint",st,[r["phase"] for r in out],flush=True)
