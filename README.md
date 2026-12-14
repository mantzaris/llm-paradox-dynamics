# What survives a reasoning loop?

A single-GPU, fully automated study of hard constraint conflict, affective conflict, and recovery from observed model prefixes. The repository contains the registered design, the empirical casebook, figure inputs, and the paper. The phase ledger records measurement coverage and empty cells.

## Build the paper from the released evidence

Use Python 3.10 or later, TeX Live with latexmk and BibTeX, and the pinned build packages. From the repository root run the following commands.

```bash
python3 -m venv ../paradox-build-env
../paradox-build-env/bin/python -m pip install -r requirements-build.txt
make paper verify PYTHON=../paradox-build-env/bin/python
```

The root manuscript also compiles directly with `latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex`. All appendix text is in that file. `make figures` renders the complete figure set from local data. Scientific reductions were performed on the assigned CUDA device.

## Reproduce the GPU phases

Use the CUDA-enabled PyTorch build recorded in `requirements-gpu.txt`. Install the other pinned GPU packages in the same environment. Set `STUDY_DATA_ROOT` to a fresh durable archive directory and `STUDY_SCRATCH_ROOT` to disposable storage, both outside the checkout. For an independent acquisition, export the design sources to a new directory. This gives the new calibration its own result files, cost forecast and freeze timestamp.

```bash
export CUDA_VISIBLE_DEVICES=0
export STUDY_SOURCE_COMMIT="$(git rev-parse HEAD)"
mkdir ../paradox-replication
git archive HEAD src prompts scripts tests Makefile requirements-gpu.txt \
  configs/study.json configs/structures.json configs/detector.json \
  configs/forks.json configs/training.json | tar -x -C ../paradox-replication
cd ../paradox-replication
python scripts/run_stage.py download
python scripts/run_stage.py smoke
python scripts/run_stage.py discovery
python scripts/run_stage.py device-profile
python scripts/run_stage.py calibration
```

Before opening confirmation, publish and verify the independent run's `configs/frozen.json` and `results/manifests/confirmation-schedule.json` together. Set `STUDY_SOURCE_COMMIT` to that verified freeze commit. Then continue on the same device and data root.

```bash
python scripts/run_stage.py entry
python scripts/run_stage.py forks
python scripts/run_stage.py mine
python scripts/run_stage.py recover
python scripts/run_stage.py test
python scripts/run_stage.py regularization
python scripts/run_stage.py analysis
```

The execution host supplies the two storage roots. The runner checks device placement and memory, loads one checkpoint at a time, and validates completion markers before reusing a trial. Each archive record includes the configuration or a content-addressed source reference. A fresh experiment uses its own data root. The published run opened confirmation only after the design freeze was pushed. Exact checkpoint revisions and native chat-template fingerprints accompany the evidence.

## Inspect a result

- `results/metrics/` holds trial-level sufficient data, paired contrasts, review votes, uncertainty, costs, and coverage.
- `results/figure_data/` holds the data used to draw each figure.
- `results/cases/credited-proposals.json` is a supplementary census of every slot that met the frozen novelty threshold. Each entry links to the source votes, exact text, conditional arithmetic witnesses where extractable, and paired intact, neutral and fresh-work responses. We added the census after examining the aggregate branch table.
- `results/cases/index.jsonl` gives selection denominators, offsets, excerpts, and sibling IDs. `records.json.gz` stores complete selected records with deduplicated token sequences and scenario objects. Replace each `prefix_ref` or `history_ids_ref` with its array from `token_sequences`, and each `scenario_ref` with its entry from `scenarios`.
- `results/manifests/archive-index.csv.gz` indexes the external immutable archive using relative paths and SHA-256. `python scripts/verify.py --archive "$STUDY_DATA_ROOT"` additionally checks the full archive.
- Each registered source ID is independently recoverable from the tracked code and deduplicated historical text. Run `python scripts/restore_source.py SOURCE_ID NEW_DIRECTORY` to reconstruct the source files for a particular record.
- `results/adapters/` holds the preselected release adapter when that fit has eligible training pairs. All attempted fits, including empty cells, appear in the fit manifest.

Both research plans are under `plan/`. The related-work illustration in that directory uses published examples. The empirical casebook uses this project's own registered generations.
