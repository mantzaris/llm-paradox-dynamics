# Reproducing the confirmation

The published report can be built offline using the pinned packages in `requirements-build.txt`, pdfLaTeX, BibTeX and latexmk. Run these commands at the repository root.

```sh
make paper verify
PYTHONPATH=src python -m recovery_confirmation.verify --git .
python scripts/clean_build.py
```

The last command uses a fresh archive of the current Git commit and Linux user and network namespaces. It regenerates the local figures and compares every rendered page and the full manuscript text. The original pilot also has a separate byte-for-byte reconstruction in `pilots/decision_recovery/rebuild.py`.

## GPU run

Generation used `141e17e9f89f80b2be941d06fe3bfd6f25a00783`, the registered assignment frame from `4bc439d10025c0375034d0a06912d59fb1f5c0e9`, and the saved pilot cue at `bc3e57f2d63f387d91495f1c69c5d2e492dc19ba`. The native development receipt was published at `9572a783774c6e63e13a27ce791b3858cb3330c2`. The release analysis uses `ce67c60395c88cefe9236f9a8901b694cb423817`. Use full immutable repository exports named for their source commits, the cached checkpoint revision from `configs/study.json`, and the packages in `requirements-gpu.txt`. No model fitting is part of this confirmation.

Set `CUDA_VISIBLE_DEVICES=0`, `PYTHONPATH=src`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and `TOKENIZERS_PARALLELISM=false`. Set `HF_HOME` to the checkpoint cache, `STUDY_SCRATCH_ROOT` to a writable external directory shared by the GPU lock, and `STUDY_DATA_ROOT` to a distinct external directory named `paradox-control-recovery-confirmation-141e17e9f89f`. Both `STUDY_SOURCE_COMMIT` and `STUDY_GENERATION_COMMIT` initially identify the generation commit. Run the following stages from its export.

```sh
python -m recovery_confirmation.run development
python -m recovery_confirmation.run evaluate
python -m recovery_confirmation.run analyze
```

For the exact released evaluation, place the published `development.json.gz` and `native-registry.json.gz` in the run directory's `products/` and set `CONFIRM_GATE_SHA` to the SHA-256 of that development file before starting `evaluate`. The released development tensor receipts and per-row native sampling checks are inside the compressed gate. Shards are keyed by vignette, seed index and note form with a SHA-256 sidecar. A resumed run validates the source, assignment keys, seed and gate on disk before reusing a shard.

For the final tables, use the release analysis export as `STUDY_SOURCE_COMMIT` with the same generation commit and run directory. Run `python -m recovery_confirmation.close_tables`. It archives the first analysis outside the checkout and derives the released tables from the sealed decision files. The GPU telemetry records the actual software versions, memory use and source for each stage.

## Evidence keys

Every replay ID is `vignette/note/message/ranking/availability/seed-index/cue`. The manifest records the numerical seed behind every ID. Each of the 96 decision files contains six batches of 32 responses. The batch header binds those responses to their seed, generation source and precollection gate. Individual records carry the effective cue hash, prefill digest, generated token IDs, stop reason, exact answer and raw text digest. The native registry maps each conversation to its shared pre-cue and post-cue tokens. The observed-token dictionary in `token-audit.json.gz` lets the verifier recover the original text offline.

The internal ranking identifiers refer to the first or second action in the stored pair. The displayed menu order is counterbalanced separately.

The `scores` file gives the blinded span, parsed action and subsequent rule-based grade. The `contrasts`, `family-effects`, `factual` and `availability-pairs` files hold the paired comparisons, their contributing families, and the supporting changes in decisions. The `examples` file includes all 16 four-cue, two-message and two-availability siblings for each registered example. The `selected-transcripts` file lays out their complete native histories, original answers, token IDs and cue hashes together. All of these files are under `results/recovery_confirmation/`.
