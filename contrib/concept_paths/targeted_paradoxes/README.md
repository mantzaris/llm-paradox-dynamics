# Choosing the proposed mechanism

Read [the results](RESULTS.md), [design fixed before generation](PROTOCOL.md), [reading definitions](CODEBOOK.md) and [24 questions](cases.txt). The experiment asks whether varying a temporary cue predictably changes the cause in a final free response. The full run has 3,840 proposals from 24 questions × 8 draws × 20 conditions. Two phrasings alternate by draw. The design tests both directional steering and the incremental contribution of paradox framing.

## Reproduce the analysis offline

From this directory, use Python 3.12 with NumPy, keeping assertions enabled.

~~~bash
python3 -B verify_targets.py
python3 -B test_targets.py -v
python3 -B analyze_targets.py --check
python3 -B read_targets.py data --begin 1 --end 2
python3 -B viewer.py /tmp/targeted-paradoxes.html
python3 -B report.py /tmp/targeted-paradoxes.md
~~~

Use `python3 -B illustrate.py /tmp/targeted-paradoxes.pdf` with ReportLab, pypdf, Lato and DejaVu Serif on Linux to render the illustrated report. The interactive reader works offline, with all 3,840 proposals embedded. Displayed draws start at one. Code and data start at zero.

- `target_design.py` defines every cue, the crossed assignment and the random streams. `sample_targets.py` uses the original Qwen loader and Mehdi's prompt assembly via the parent study, sharing the sampler with the creativity follow-up. The intervention here uses the tokens of short, designed sentences. It does not optimize any vectors.
- `data/answers/` contains the source manifest, compressed scenario records and SHA-256 sidecars. Each record includes the common prompt, native start, prefix, cue IDs for both phrasings, and 160 rows with seeds, generated reasoning IDs, per-step entropy in bits after sampling transformations, answer IDs, text and completion status. A common Cause prefix is supplied. The stored continuation begins immediately after that prefix.
- `classify.py` uses the earlier screen with each question and final text, without giving it an arm or a target. `data/screen/` holds two sets of aligned V, U, R, C and X logits for each distinct answer within question. Each score is the next-token logit for a single letter. Averaging precedes class selection. The generator receives no class menu.
- `read_targets.py` reproduces a shuffled reading packet using an independent seed for the audit draw and ordering. `reading.json` binds each series of judgments to its ordered-text digest. The initial letter records the leading mechanism. The digit records whether the suggested measurement bears on it. Use `--join` to restore the treatment key and duplicates.
- `data/summary.json` contains class counts, changes under paired draws, prompt-level results, comparisons with each control, whole-question bootstrap intervals, order checks and audit results. All intervals are [estimate, lower, upper] in percent or percentage points. The minus sign as a class in the measurement check identifies responses without a linked observation. The denominator always includes them.

## Run on new hardware

Use the [pinned environment](../requirements-pilot.txt) and [local model instructions](../README.md). Choose one BF16 GPU. The original run used the RTX 5000 Ada with 32 GB. The loader caps the PyTorch allocator at 30 GB.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
RUN=$(mktemp -d)
python -B sample_targets.py --out "$RUN" --model-dir "$MODEL"
python -B classify.py --out "$RUN" --model-dir "$MODEL"
python -B verify_targets.py "$RUN" --model-dir "$MODEL" --skip-review
python -B read_targets.py "$RUN"
~~~

A different GPU or software stack may change decoding. For a new run, work in a fresh copy and record new condition-hidden judgments if the packet hashes change. The analysis verifies those fingerprints. Run `python -B analyze_targets.py "$RUN"` in that copy with matching judgments. Interpretation and example choices in the reports describe only the archived run. The model weights are excluded.
