"""Rebuild a committed release in a fresh archive and isolated network namespace."""
import argparse
import csv
import gzip
import hashlib
import json
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import fitz

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser();p.add_argument("--keep",type=Path)
    args=p.parse_args()
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    tracked=set(subprocess.check_output(["git","ls-tree","-r","--name-only",commit],cwd=ROOT,text=True).splitlines())
    required={"report.tex","references.bib","report.pdf","Makefile","results/cases/records.json.gz","results/cases/index.jsonl",
              "results/manifests/phase-ledger.json","results/manifests/archive-index.csv.gz","configs/frozen.json",
              "results/manifests/runtime-sources.json.gz","results/manifests/confirmation-schedule.json",
              "results/metrics/trials.csv","results/metrics/forks.csv","results/metrics/evaluations.csv",
              "scripts/restore_source.py","scripts/run_stage.py","requirements-build.txt","requirements-gpu.txt",
              "results/cases/credited-proposals.json","results/manifests/workload-times.json",
              "results/metrics/incidence.json","results/metrics/fork-summary.json","results/metrics/training.json",
              "results/metrics/representation.json","results/metrics/cost-and-coverage.json"}
    required.update("figures/"+n+".pdf" for n in ("incidence-atlas","trace-anatomy","exit-routes","passage-value","fact-swap","idea-origins","training-transfer","review-calibration","pilot-monitor"))
    priority="results/priority/analysis-heldout.json.gz" in tracked
    prose="results/prose_priority/headline.json" in tracked
    continuation="results/prose_continuation/summary.json" in tracked
    if continuation:
        folder="results/prose_continuation/"
        required.update(folder+name for name in ("registration.json","eligible.json.gz","development.json","collection.json",
            "endpoints.json.gz","rescored.json.gz","paired-estimates.json.gz","examples.json.gz","summary.json",
            "primary-gap.json","blocked-last.json","tables.md","cases.md","figure-lineage.json"))
        required.update(folder+"suffixes/"+family+".json.gz" for family in json.loads((ROOT/folder/"collection.json").read_bytes())["families"])
        required.update(folder+"telemetry/prose-continuation-"+stage+".json" for stage in ("development","evaluate","analyze"))
        required.update(("configs/prose_continuation/protocol.md","figures/prose_continuation/learned-and-plain-at-both-limits.pdf",
                         "figures/prose_continuation/outcomes-of-731-continuations.pdf"))
    if prose:
        folder="results/prose_priority/"
        required.update(folder+n for n in ("registration.json","stimuli.json.gz","assignments.json.gz","native-registry.json.gz",
            "development.json.gz","headline.json","scores.json.gz","examples.json.gz","bootstrap.json.gz",
            "availability.json.gz","comparisons.json.gz","token-audit.json.gz","tables.md","figure-lineage.json"))
        required.update(folder+"decisions/"+sid+".json.gz" for sid in json.loads((ROOT/folder/"headline.json").read_bytes())["shards"])
        required.update(("README.md","configs/prose_priority/protocol.md","configs/prose_priority/phrasing.json",
                         "figures/prose_priority/first-decisions.pdf","figures/prose_priority/cue-effects-by-family.pdf"))
    if "results/recovery_confirmation/summary.json" in tracked:
        root="results/recovery_confirmation/"
        required.update(root+n for n in ("assignments.json.gz","rule-checks.json.gz","native-registry.json.gz",
            "development.json.gz","scorer-fixtures.json.gz","overlap.json.gz","scores.json.gz","examples.json.gz",
            "factual.json.gz","contrasts.json.gz","family-effects.json.gz","paired-events.json.gz","preservation.json",
            "availability-pairs.json.gz","token-audit.json.gz","selected-transcripts.json.gz","figure-lineage.json"))
        required.update(root+"decisions/"+sid+".json.gz" for sid in json.loads((ROOT/root/"summary.json").read_bytes())["family_files"])
        required.update(("configs/recovery_confirmation/protocol.md","configs/recovery_confirmation/families.json",
                         "figures/recovery_confirmation/first-actions.pdf","figures/recovery_confirmation/family-gains-and-losses.pdf",
                         "pilots/decision_recovery/evidence/decision-cues.safetensors","pilots/decision_recovery/report.pdf"))
    control="results/control_replay/summary.json" in tracked
    clauses="results/priority_clause/summary.json" in tracked
    if clauses:
        required.update("results/priority_clause/"+n for n in ("summary.json","registration.json","preservation.json","spans.json.gz",
                "parity.json","endpoints.json.gz","native-additions.json.gz","assigned.json.gz","cases.json.gz","estimates.json.gz",
                "archive-index.json.gz","figure-lineage.json","checkpoint-1008.json","checkpoint-2016.json","checkpoint-3024.json"))
        required.update(json.loads((ROOT/"results/priority_clause/figure-lineage.json").read_bytes()))
        required.update(("configs/priority_clause/protocol.md","scripts/priority_clause_run.py","scripts/priority_clause_verify.py"))
        required.update(("configs/priority_clause/reading-audit.md","results/priority_clause/reading-summary.json",
                         "results/priority_clause/reading-lines.json.gz","results/priority_clause/reading-case.json.gz",
                         "scripts/priority_clause_reading_case.py"))
    if control:
        required.update("results/control_replay/"+n for n in ("summary.json","preservation.json","figure-lineage.json","full-histories.json.gz","full-scores.json.gz","quick-histories.json.gz","quick-scores.json.gz","historical-scores.json.gz","review-assignment.json","review-contexts.json.gz","review-qwen.json.gz","review-gemma.json.gz","adjudication.json.gz","recurrence-outcomes.json.gz","priority-assigned.json.gz","priority-cases.json.gz","priority-analysis.json.gz","priority-endpoints.json.gz","archive-index.json.gz"))
        required.update(json.loads((ROOT/"results/control_replay/figure-lineage.json").read_bytes()))
        required.add("configs/control_replay/protocol.md")
        required.add("results/control_replay/midrun-receipt.json")
        required.update(("configs/control_replay/reading-checks.md","results/control_replay/reading-checks.json"))
    if priority:
        required.update(("scripts/priority_probe_table.py","results/priority/probe-patterns-heldout.json.gz"))
        required.update("results/priority/"+n for n in ("registration.json","gate.json","source-roster.json.gz","task-bank.json.gz","preservation.json","qualification-heldout.json.gz","eligibility-roster.json","eligibility-gate.json","assigned-heldout.json.gz","scores-heldout.json.gz","analysis-heldout.json.gz","cases-heldout.json.gz","archive-index.json.gz","figure-lineage.json"))
        required.update(row["path"] for row in json.loads((ROOT/"results/priority/figure-lineage.json").read_bytes()))
        required.update("results/priority/"+k+"-heldout-"+m+".json.gz" for k in ("notes","endpoints","native") for m in ("gemma","qwen"))
    rescue="results/rescue/analysis-heldout.json.gz" in tracked
    if rescue:
        required.update("results/rescue/"+n for n in ("registration.json","gate.json","preservation.json","eligibility-gate.json","eligibility-roster.json","eligibility-heldout.json.gz","assigned-heldout.json.gz","analysis-heldout.json.gz","casebook-heldout.json.gz","native-heldout-gemma.json.gz","native-heldout-qwen.json.gz","archive-index.json.gz","figure-lineage.json"))
        required.update(r["path"] for r in json.loads((ROOT/"results/rescue/figure-lineage.json").read_bytes()))
        if "results/rescue/sensitivity-summary.json.gz" in tracked:
            required.update("results/rescue/"+n for n in ("sensitivity-plan.json","sensitivity-summary.json.gz","sensitivity-cases.json.gz","sensitivity-assignments.json.gz","extended-readings.json.gz","extended-ballots.json.gz","world-audit.json.gz"))
            required.update("results/rescue/"+p+"-"+m+".json.gz" for p in ("extended-reviews","extended-ends") for m in ("qwen","gemma"))
            required.update(("scripts/rescue_sensitivity.py","scripts/rescue_worlds.py"))
            if "results/rescue/control-extension-plan.json" in tracked:
                required.add("scripts/rescue_control_replay.py")
                required.update("results/rescue/"+n for n in ("extended-controls-gemma.json.gz","extended-controls-qwen.json.gz","extended-control-ballots.json.gz","extended-control-grades.json.gz","extended-control-summary.json.gz"))
    first_decisions="results/first_decision/analysis-heldout.json" in tracked
    if first_decisions:
        required.update("results/first_decision/"+n for n in ("registration.json","gate.json","preservation.json","validation.json","qualification-validation.json","assigned-heldout.json.gz","native-dictionary-heldout.json.gz","scores-heldout.json.gz","casebook-heldout.json.gz","figure-lineage.json"))
        required.update(row["figure"] for row in json.loads((ROOT/"results/first_decision/figure-lineage.json").read_bytes()))
        if "results/first_decision/numerical-verification.json" in tracked:
            required.update("results/first_decision/"+n for n in ("completion-plan.json","completion-gate.json","completion-review.json.gz","completion-summary.json","completion-assigned.json.gz","completion-casebook.json.gz","alias-plan.json","alias-gate.json","alias-summary.json","alias-audit.json.gz","alias-casebook.json.gz","native-alias-dictionary-heldout.json.gz","phase-summary.json","stability.json","archive-index.json.gz","glossary-summary.json"))
    if "results/first_decision/literal-summary.json" in tracked:
        required.update("results/first_decision/"+n for n in ("literal-plan.json","literal-gate.json","literal-summary.json","literal-audit.json.gz","literal-outcomes.json.gz","literal-replay.json.gz","literal-native.json.gz","literal-casebook.json.gz"))
        required.add("scripts/first_decision_literal.py")
    detours="results/detours/summary.json" in tracked
    if detours:
        required.update("results/detours/"+n for n in ("registration.json","gate.json","preservation.json","attempts.json.gz",
                       "transcripts.json.gz","entry-confirmation.json.gz","passages.json.gz","branch-transcripts.json.gz","branch-scores.json.gz",
                       "selected-cases.json.gz","corroboration.json.gz","figure-lineage.json","archive-index.json.gz",
                       "native-effort-qwen.json","native-effort-gemma.json","entry-snapshot.json","screen-miss-branches.json.gz",
                       "corroborated-case.json.gz","corroborated-detour-cases.json.gz","supplement-summary.json","supplement-index.json.gz","phase-ledger.json",
                       "text-audit-plan.json","text-audit-summary.json","text-audit.json.gz","text-example.json.gz","text-audit-index.json.gz","illustration-sources.json",
                       "named-action-plan.json","named-action-summary.json","named-action-evidence.json.gz","named-action-index.json.gz"))
        required.update(row["figure"] for row in json.loads((ROOT/"results/detours/figure-lineage.json").read_bytes()))
    prerequisites="results/prerequisites/summary.json" in tracked
    if prerequisites:
        required.update("results/prerequisites/"+n for n in ("preservation.json","registration.json","gate.json","summary.json","supplement.json","figure-lineage.json","archive-index.json.gz","selected-cases.json.gz","case-index.json","calibration-canonical.json.gz","replay-heldout.json.gz","outcomes-heldout.json.gz","audit-heldout.json.gz"))
        required.update(row["figure"] for row in json.loads((ROOT/"results/prerequisites/figure-lineage.json").read_bytes()))
        required.update("results/prerequisites/"+n for n in ("endpoint-audit-plan.json","endpoint-audit-calibration.json.gz","endpoint-audit.json.gz"))
        required.update("results/prerequisites/"+n for n in ("explicit-repair-plan.json","explicit-repair-archive.json.gz","explicit-repair-heldout.json.gz","explicit-repair-pilot.json.gz","supplement-archive-index.json.gz"))
        required.update("results/prerequisites/"+n for n in ("modifier-plan.json","modifier-gate.json","modifier-calibration.json.gz","modifier-results.json.gz"))
        required.update("results/prerequisites/"+n for n in ("modifier-channel-repair.json","modifier-native-results.json.gz"))
        required.update("results/prerequisites/"+n for n in ("purpose-plan.json","purpose-gate.json","purpose-calibration.json.gz","purpose-audit.json.gz","purpose-replay.json.gz","heldout-casebook.json.gz"))
        required.update("results/prerequisites/"+n for n in ("fidelity-plan.json","fidelity-gate.json","fidelity-replay.json.gz","fidelity-summary.json"))
    if required-tracked:raise ValueError(f"Missing required tracked artifacts {sorted(required-tracked)}")
    important=sorted(p for p in tracked if p in required or p.startswith(("src/","scripts/","tests/","configs/","prompts/","figures/","results/")))
    ignored=subprocess.run(["git","check-ignore","--no-index","-z","--stdin"],cwd=ROOT,
                          input=b"\0".join(p.encode() for p in important)+b"\0",capture_output=True)
    if ignored.returncode!=1:raise ValueError("Ignored required artifacts or Git failure: "+repr(ignored.stdout+ignored.stderr))
    gate=json.loads((ROOT/"results/manifests/confirmation-gate.json").read_bytes())
    for base in gate["source_bases"]:
        subprocess.run(["git","merge-base","--is-ancestor",base,commit],cwd=ROOT,check=True)
        for path,field in (("configs/frozen.json","frozen_sha256"),("results/manifests/confirmation-schedule.json","schedule_sha256")):
            registered=subprocess.check_output(["git","show",base+":"+path],cwd=ROOT)
            if hashlib.sha256(registered).hexdigest()!=gate[field]:raise ValueError("Confirmation gate hash "+path)
    with gzip.open(ROOT/"results/manifests/archive-index.csv.gz","rt") as stream:
        reviewer_sources={r["source_hash"] for r in csv.DictReader(stream) if
            (r["group"]=="reviews" and r["id"].startswith(("C","T","H"))) or
            r["group"] in ("quality-forks","quality-train-tails","quality-evaluation","trained-fresh-reviews")}
    runtime=json.loads(gzip.decompress((ROOT/"results/manifests/runtime-sources.json.gz").read_bytes()))
    frozen_review=("configs/study.json","configs/detector.json","prompts/reviewer-qwen.txt","prompts/reviewer-gemma.txt",
                   "src/paradox_study/review.py","src/paradox_study/branchscore.py","src/paradox_study/detect.py")
    if not reviewer_sources:raise ValueError("No post-freeze automated reviewer evidence")
    for path in frozen_review:
        original=subprocess.check_output(["git","show",gate["freeze_commit"]+":"+path],cwd=ROOT)
        expected=hashlib.sha256(original).hexdigest()
        for source in reviewer_sources:
            if runtime["snapshots"][source][path]!=expected:raise ValueError("Frozen review source differs: "+path)
    print("Verified frozen rubrics, model revisions, detector and review code across",len(reviewer_sources),"runtime snapshots")
    def first_result(path):
        value=subprocess.check_output(["git","log","-1","--diff-filter=A","--format=%H",commit,"--",path],cwd=ROOT,text=True).strip()
        if not value:raise ValueError("Missing first published result "+path)
        return subprocess.check_output(["git","show",value+":"+path],cwd=ROOT)
    # Later fitting and supplementary case inspection must preserve the first reported comparisons.
    for path in ("results/metrics/forks.csv","results/metrics/fork-summary.json","results/metrics/branch-coverage.json",
                 "results/manifests/evaluation-frame.json","results/manifests/training-pairs.json"):
        if first_result(path)!=(ROOT/path).read_bytes():raise ValueError("Changed published evidence "+path)
    path="results/metrics/incidence.json"
    first=json.loads(first_result(path));current=json.loads((ROOT/path).read_bytes())
    for field in ("cells","contrasts","block_events","dynamics","social","sensitivity","dialogue_paths"):
        if first[field]!=current[field]:raise ValueError("Changed published confirmation result "+field)
    path="results/cases/selection.json"
    if json.loads(first_result(path))["choices"]!=json.loads((ROOT/path).read_bytes())["choices"]:
        raise ValueError("Changed original case selection")
    print("Verified the published entry contrasts, fork outcomes, case selections, preference pairs and held-out frames")
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);project=base/"tree";project.mkdir()
        data=subprocess.check_output(["git","archive","--format=tar",commit],cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(project,filter="data")
        paths=["report.tex","report.pdf","results/manifests/figure-lineage.json"]+sorted(str(p.relative_to(project)) for p in (project/"figures").rglob("*.pdf"))
        if detours:paths.extend(["results/revisit/figure-lineage.json","results/detours/figure-lineage.json","results/detours/phase-ledger.json","results/detours/illustration-sources.json"])
        if prerequisites:paths.append("results/prerequisites/figure-lineage.json")
        if rescue:paths.append("results/rescue/figure-lineage.json")
        if priority:paths.append("results/priority/figure-lineage.json")
        if control:paths.append("results/control_replay/figure-lineage.json")
        if clauses:paths.extend(["results/priority_clause/figure-lineage.json","results/priority_clause/reading-case.json.gz"])
        if "results/recovery_confirmation/summary.json" in tracked:
            paths.extend(["results/recovery_confirmation/figure-lineage.json","results/recovery_confirmation/selected-transcripts.json.gz"])
        if prose:paths.extend(["README.md","results/prose_priority/tables.md","results/prose_priority/figure-lineage.json"])
        if continuation:
            paths.extend("results/prose_continuation/"+n for n in ("primary-gap.json","blocked-last.json","cases.md","tables.md","figure-lineage.json"))
        if first_decisions:paths.append("results/first_decision/figure-lineage.json")
        if "results/first_decision/phase-summary.json" in tracked:paths.append("results/first_decision/phase-summary.json")
        shipped={k:(project/k).read_bytes() for k in paths}
        # Operate only on the extracted copy. Force regeneration from empty build caches.
        for k in paths:(project/k).unlink()
        cache=base/"cache";cache.mkdir()
        env=dict(os.environ,MPLCONFIGDIR=str(cache/"mpl"),XDG_CACHE_HOME=str(cache/"xdg"),TEXMFVAR=str(cache/"texvar"),
                 PYTHONPYCACHEPREFIX=str(cache/"pycache"),PYTHONNOUSERSITE="1",TZ="UTC",SOURCE_DATE_EPOCH="1797120000")
        subprocess.run(["unshare","-Urn","make","paper","verify","PYTHON="+sys.executable],cwd=project,env=env,check=True)
        for path in paths:
            built=(project/path).read_bytes()
            if (prose or path!="report.pdf") and shipped[path]!=built:raise ValueError("Clean rebuild differs for "+path)
        with fitz.open(stream=shipped["report.pdf"],filetype="pdf") as old,fitz.open(project/"report.pdf") as new:
            if len(old)!=len(new):raise ValueError("Changed PDF page count")
            for a,b in zip(old,new):
                if a.get_text()!=b.get_text() or a.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False).samples!=b.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False).samples:
                    raise ValueError(f"Rendered page {a.number+1} differs after clean build")
        if args.keep:
            args.keep.mkdir(parents=True,exist_ok=True)
            with fitz.open(project/"report.pdf") as d:
                for page in d:page.get_pixmap(matrix=fitz.Matrix(1.15,1.15),alpha=False).save(args.keep/f"page-{page.number+1:02}.png")
        print("PASS clean offline archive build",commit,"PDF sha256",hashlib.sha256((project/"report.pdf").read_bytes()).hexdigest())


if __name__=="__main__":main()
