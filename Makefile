PYTHON ?= python3
CONFIG ?= configs/study.json
export PYTHONPATH := src
export SOURCE_DATE_EPOCH := 1797120000

.PHONY: smoke-gpu figures paper verify
smoke-gpu:
	$(PYTHON) -m paradox_study --phase smoke --config $(CONFIG) --device cuda:0 --resume

figures:
	$(if $(wildcard results/first_decision/telemetry/completion-reduce.json),$(PYTHON) scripts/first_decision_ledger.py)
	$(if $(wildcard results/detours/supplement-summary.json),$(PYTHON) scripts/detours_ledger.py)
	$(if $(wildcard results/detours/text-audit-summary.json),$(PYTHON) scripts/detours_paper_evidence.py)
	$(PYTHON) scripts/figures.py
	$(if $(wildcard results/revisit/summary.json),$(PYTHON) scripts/revisit_figures.py,$(if $(wildcard results/revisit/validation-initial.json),$(PYTHON) scripts/revisit_figures.py --validation))
	$(if $(wildcard results/detours/summary.json),$(PYTHON) scripts/detours_figures.py,$(if $(wildcard results/detours/registration.json),$(PYTHON) scripts/detours_figures.py --calibration))
	$(if $(wildcard results/prerequisites/summary.json),$(PYTHON) scripts/prerequisite_figures.py,$(if $(wildcard results/prerequisites/gate.json),$(PYTHON) scripts/prerequisite_figures.py --design))
	$(if $(wildcard results/first_decision/gate.json),$(PYTHON) scripts/first_decision_figures.py)

	$(if $(wildcard results/rescue/gate.json),$(PYTHON) scripts/rescue_figures.py)
	$(if $(wildcard results/priority/gate.json),$(PYTHON) scripts/priority_figures.py)
	$(if $(wildcard results/control_replay/summary.json),$(PYTHON) scripts/control_replay_figures.py)
	$(if $(wildcard results/priority_clause/summary.json),$(PYTHON) scripts/priority_clause_figures.py)
	$(if $(wildcard results/recovery_confirmation/summary.json),$(PYTHON) -m recovery_confirmation.figures)
	$(if $(wildcard results/recovery_confirmation/token-audit.json.gz),$(PYTHON) -m recovery_confirmation.casebook)
	$(if $(wildcard results/prose_priority/headline.json),$(PYTHON) -m prose_priority.figures)
	$(if $(wildcard results/prose_continuation/summary.json),$(PYTHON) -m prose_continuation.figures)

paper: figures
	$(if $(wildcard results/priority/gate.json),$(PYTHON) scripts/priority_report.py,$(if $(wildcard results/rescue/gate.json),$(PYTHON) scripts/rescue_report.py,$(if $(wildcard results/first_decision/gate.json),$(PYTHON) scripts/first_decision_report.py,$(if $(wildcard results/prerequisites/gate.json),$(PYTHON) scripts/prerequisite_report.py,$(if $(wildcard results/detours/registration.json),$(PYTHON) scripts/detours_report.py,$(PYTHON) scripts/manuscript.py)))))
	$(if $(wildcard results/control_replay/summary.json),$(PYTHON) scripts/control_replay_report.py)
	$(if $(wildcard results/priority_clause/summary.json),$(PYTHON) scripts/priority_clause_reading_case.py)
	$(if $(wildcard results/priority_clause/summary.json),$(PYTHON) scripts/priority_clause_report.py)
	$(if $(wildcard results/recovery_confirmation/summary.json),$(PYTHON) -m recovery_confirmation.paper)
	$(if $(wildcard results/prose_priority/headline.json),$(PYTHON) -m prose_priority.paper)
	$(if $(wildcard results/prose_continuation/summary.json),$(PYTHON) -m prose_continuation.paper)
	latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
	$(if $(wildcard results/prose_priority/headline.json),$(PYTHON) -m prose_priority.index)

verify:
	$(PYTHON) scripts/verify.py
	$(if $(wildcard results/revisit/summary.json),$(PYTHON) scripts/revisit_verify.py)
	$(if $(wildcard results/detours/registration.json),$(PYTHON) scripts/detours_verify.py)
	$(if $(wildcard results/prerequisites/gate.json),$(PYTHON) scripts/prerequisite_verify.py)
	$(if $(wildcard results/first_decision/gate.json),$(PYTHON) scripts/first_decision_verify.py)
	$(if $(wildcard results/rescue/gate.json),$(PYTHON) scripts/rescue_verify.py)
	$(if $(wildcard results/priority/gate.json),$(PYTHON) scripts/priority_verify.py)
	$(if $(wildcard results/control_replay/summary.json),$(PYTHON) scripts/control_replay_verify.py)
	$(if $(wildcard results/priority_clause/summary.json),$(PYTHON) scripts/priority_clause_verify.py)
	$(if $(wildcard results/recovery_confirmation/summary.json),$(PYTHON) -m recovery_confirmation.verify)
	$(if $(wildcard results/prose_priority/headline.json),$(PYTHON) -m prose_priority.verify)
	$(if $(wildcard results/prose_continuation/summary.json),$(PYTHON) -m prose_continuation.verify)
	$(if $(wildcard results/prose_priority/headline.json),$(PYTHON) -m prose_priority.index --check)
