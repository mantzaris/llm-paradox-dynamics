PYTHON ?= python3
CONFIG ?= configs/study.json
export PYTHONPATH := src
export SOURCE_DATE_EPOCH := 1797120000

.PHONY: smoke-gpu figures paper verify
smoke-gpu:
	$(PYTHON) -m paradox_study --phase smoke --config $(CONFIG) --device cuda:0 --resume

figures:
	$(PYTHON) scripts/figures.py
	$(if $(wildcard results/revisit/summary.json),$(PYTHON) scripts/revisit_figures.py,$(if $(wildcard results/revisit/validation-initial.json),$(PYTHON) scripts/revisit_figures.py --validation))

paper: figures
	$(PYTHON) scripts/manuscript.py
	latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex

verify:
	$(PYTHON) scripts/verify.py
	$(if $(wildcard results/revisit/summary.json),$(PYTHON) scripts/revisit_verify.py)
