PYTHON ?= python3
LATEXMK ?= latexmk
FLAGS = -pdf -interaction=nonstopmode -halt-on-error -outdir=build
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: all pdf review check displays supplement export
all: pdf
pdf:
	$(LATEXMK) $(FLAGS) main.tex
	cp build/main.pdf main.pdf

review:
	$(LATEXMK) $(FLAGS) review.tex

check:
	$(PYTHON) -B analysis/test_analysis.py
	$(PYTHON) -B analysis/reproduce.py --check
	$(PYTHON) -B analysis/tables.py build/checked-tables
	diff -ru tables build/checked-tables

displays:
	$(PYTHON) -B analysis/reproduce.py
	$(PYTHON) -B analysis/tables.py tables
	$(PYTHON) -B analysis/figures.py figures

supplement: check
	$(PYTHON) -B package.py

export:
	$(PYTHON) -B export.py
