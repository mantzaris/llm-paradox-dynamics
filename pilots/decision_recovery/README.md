# Qwen decision recovery pilot

This pilot compares an empty working-note ending, a plain instruction, a fitted cue and norm-matched random vectors. The target is the first printed action that fulfills the user's highest feasible preference. The report includes all 768 assigned decisions, the prespecified scale-up check, one paired-outcome figure and two sets of verbatim replays.

- [Short report](report.pdf) and [paired outcomes by family and note form](paired-outcomes.pdf)
- [Frozen protocol](protocol.md), [family and action bank](families.json) and [first-choice scorer](scoring.py)
- [All native conversation components and exact prompts](evidence/registry.json.gz), [new answer text and token IDs](evidence/decisions.json.gz), and [choice spans and grades by replay ID](evidence/scores.json.gz)
- [Outcome counts and scale-up decision](evidence/summary.json), [paired estimates and their contributing scenarios](evidence/statistics.json.gz), [paired event IDs](evidence/pair-events.json.gz), and [report and figure inputs](evidence/report-tables.json.gz)
- [Two complete sets of matched transcripts](evidence/cases.json.gz), [cue tensors](evidence/decision-cues.safetensors), [initial and fitted tensor hashes](evidence/gate.json), and [training log](evidence/training.json.gz)

The held-out assignment ID is `scenario/note/message/ranking/cue`. In the evidence, option index 0 names the action discussed in the update. Index 1 is its paired alternative and index 2 is the remaining menu action. The ordinary user-facing prompts use descriptive names.

## Verify and rebuild

Use the repository's pinned build dependencies in `requirements-build.txt`, pdfLaTeX and the TeX packages used by `report.tex`. From the repository root, these commands check all 768 stored responses and their prior frozen inputs, then reproduce the figure and report. The final command additionally requires Linux with user and network namespaces enabled. It builds in a fresh archive of the checked-out commit, with networking disabled, and checks all three output files byte for byte.

```sh
python pilots/decision_recovery/verify.py --git .
python pilots/decision_recovery/report.py
python pilots/decision_recovery/rebuild.py
```

## GPU run provenance

The untouched reference is `93f9f1510c30e7f89560e9b394157e18449d12f3`. The protocol was first published in `bf96ac03e8a9aca7586c3b8b371fd07188d9f4ba`. Generation, fitting and the main analysis used `c9dd08d2e85acd190154a22fbe09539a79a36f4d`. The fitted cue and its development verification were published in `0ca79f96235799ebc2e98e9486cadd901a2f5502` before evaluation. The supplemental tables used `cdc048232d1a5bd50281d2c7c307ace71042f307`.

The GPU runner binds each source directory to its Git revision. Give each immutable export a directory name equal to its full 40-character commit hash. The external run directory for these inputs must have the basename `paradox-control-recovery-pilot-c9dd08d2e85a`. Its parent can be any writable directory outside the checkout.

For an independent reproduction, use the generation source on the single GPU, the pinned packages in `requirements-gpu.txt`, and the locally cached Qwen revision in `design.py`. Set `CUDA_VISIBLE_DEVICES=0`, `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Set `STUDY_SCRATCH_ROOT` to an existing external scratch directory shared by the GPU lock, `STUDY_DATA_ROOT` to a separate external run directory, and `HF_HOME` to the model cache. Set `STUDY_SOURCE_COMMIT` and `STUDY_GENERATION_COMMIT` to the generation commit. Run `python pilots/decision_recovery/run.py fit`. For an exact replay from the published tensors, copy the gate, tensor, registry and development evidence into the run directory's `products/` subdirectory. Set `PILOT_GATE_COMMIT` to the published development commit and `PILOT_GATE_SHA` to the exact gate JSON digest `eddfeff4b7998b4f1bf37e45e1841d872f2a502c1cd641a9941145e7c0556615`. Run the same entry point with `evaluate`, then `analyze`. For the supplemental tables, use the tables source commit as `STUDY_SOURCE_COMMIT` and the same run directory and generation commit, then run `python pilots/decision_recovery/tables.py`. The telemetry in `evidence/telemetry/` records the GPU and software versions.

The descriptive [breakdown by real and mistaken requirements](evidence/requirements.json.gz) also records whether Qwen selected the first-ranked name when it was infeasible. Its GPU aggregation used `requirements.py` at `1502807b8a744987cc6cb074384068bee6f05b81` after the main analysis. It reuses all original grades. The earlier studies and the status of PR #1 are preserved at the reference commit.
