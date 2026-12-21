# Controlling the distance between ideas

Read [the separate results](RESULTS.md) and [the staged design](PROTOCOL.md). This directory extends the frozen Qwen3-4B pilot. The primary data are the model’s next 128 generated tokens, including reasoning text and any answer it began. Each arm has the same 12 task openings and four draws. Each of the three series was a separate GPU batch. The follow-ups used earlier observations, so these are exploratory comparisons on reused tasks.

## Inspect without a GPU

From this directory, use Python 3.12 and NumPy. Keep Python assertions enabled. The first command needs only the standard library.

~~~bash
python3 -B study.py
python3 -B metrics.py --check
python3 -B test_strength.py -v
python3 -B explore.py /tmp/paradox-strength.html
~~~

Open the HTML locally. No web service is needed. Select the two branches and a draw. The chart shows the corresponding family of strengths. A pair of identical settings compares successive draws. Displayed draws 1–4 map to stored indices 0–3. Whitespace is normalized, with closing thinking tags removed. Inspect the archived strings or IDs for exact whitespace, token boundaries and EOS.

- `data/`, `data/causal/` and `data/upper/` contain manifests, per-task compressed JSON, SHA-256 sidecars and review files. Seven reference conditions are frozen slices from the pilot. The upper series includes a separate rerun of gain 8 in a different batch.
- `study.py` checks parent evidence, sampler seeds, arm sets, paired cue differences, model provenance and quoted spans. Add `--model-dir /path/to/pinned/snapshot` for offline re-decoding with Transformers. Token-level checks were run on the archived data.
- `semantic.py` stores sentence vectors and fingerprints. It uses the pinned encoder function in the adjacent longitudinal study. The axes after loading are task, draw, arm, window and coordinate. The three windows are the first 64 tokens, the next 64 and the combined passage. Separate rows hold each task’s goal plus constraint and the opening.
- `data/audit.json` has one record per rendered branch. `data/summary.json` contains counts, conditional means, paired aggregates, per-task tables, replay consistency, task bootstrap intervals and leave-one-task-out estimates. See `metrics.py` for the rules. Rates use all four attempts on each problem.
- `frame_coverage.py` records the conservative follow-up coding and reference witnesses. A blank reference witness for a distinct idea means no counterpart was identified during screening. It cannot prove an idea is absent from the model’s distribution. The structure of the fixed references precludes a separate within-reference novelty rate.
- `evidence_dose.packets` pools identical text and shuffles passages within each task and series. Add the series directory to the packet ID to locate its review file. The status is linked, mixed, drift or repeat. A nonzero level requires a literal text span. The reviewer and review procedure are described in the report.

## Regenerate in a new directory

The original pilot sources, prompts, seed openings, encoder metadata, fitted checkpoint and test harness are dependencies. Use the pilot’s [environment pins](../requirements-pilot.txt) and [download instructions](../README.md). Select one local BF16 GPU. The model loader enforces the pilot revision and a 30 GB PyTorch allocation limit. These examples assume the two pinned model snapshots are present locally. The optional model directory must be named after the pinned revision or carry the verified download receipt.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
QWEN=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
ENC=/path/to/all-MiniLM-L6-v2/snapshots/1110a243fdf4706b3f48f1d95db1a4f5529b4d41
RUN=$(mktemp -d)
python -B run_strength.py --out "$RUN" --model-dir "$QWEN"
python -B tension.py --out "$RUN/causal" --model-dir "$QWEN"
python -B limits.py --out "$RUN/upper" --model-dir "$QWEN"
python -B study.py "$RUN" --unrated --model-dir "$QWEN"
python -B semantic.py "$RUN" --encoder "$ENC"
~~~

For a new run, present the task, opening and shuffled packet texts to reviewers, keeping the treatment key separate. Store ratings with the same schema as the three supplied review files. Rebuild the concept-to-reference mapping to reflect the new sample before running `metrics.py "$RUN"`. The archived ratings and frame labels belong to the stored text only. Even the same random seeds can yield different words in another batch shape.

## Generation details

The pilot’s `experiment.py` calls Mehdi’s cut placement, prompt assembly, initialization and inference code. It supplies the cached prefix, vocabulary-indexed random races, cache rebuilding and sampler. `run_strength.py` uses the archived fitted vectors and pilot’s initial embedding sequence. `tension.py` and `limits.py` implement the added task-specific score contrasts. These contrasts are new experimental controls built on that runtime. The vector checkpoint itself was fitted to induce repetition.

For each condition and step, the intervention and its reference see the very same generated history for that condition. The guidance score is `z_easy + g * (z_hard - z_easy)`. The sampler retains the top 20 tokens and samples at 0.6 for the guided arms. At step 64 it removes both guidance contexts, rebuilds the cache from the shared opening plus generated tokens and continues. The sustained 1.1 reference stays hot. Early EOS is respected. The archived full-vocabulary Jensen–Shannon values use the actual guided history and precede top-20 truncation. Sampled entropy uses the normalized top 20. Separate first-step diagnostics in the first series compare to the zero-reversal prompt only.

## Data handling

This directory contains research generations, including incomplete text, multilingual fragments, repetitions and speculative claims. They are observations from Qwen. Generated recommendations have no endorsement. The large Qwen and sentence encoder weights are excluded. No model training, remote inference or publishing is needed to inspect the results.
