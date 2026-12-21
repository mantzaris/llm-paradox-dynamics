# Pausing the paradox cycle

Read the [results](RESULTS.md) and the [protocol fixed before sampling](PROTOCOL.md). This study tests a schedule suggested by a single late comparison in the [preceding study](../novelty_cycles/RESULTS.md). It includes a new set of 12 questions and a separate continuation of the earlier 12.

## Reproduce the analysis

Use Python 3.12, NumPy and assertions enabled from this directory. These commands read the local data and the bundled parent studies. No GPU or network connection is needed.

~~~bash
python3 -B test_pauses.py -v
python3 -B verify_pauses.py
python3 -B read_pauses.py
python3 -B analyze_pauses.py --check
python3 -B compare_paths.py --check
python3 -B explore.py /tmp/paradox-pauses.html
~~~

For the illustrated report install ReportLab and the Lato and DejaVu Serif system fonts used by `illustrate.py`. The narrative in that script describes the archived results.

~~~bash
python3 -B illustrate.py /tmp/paradox-pauses.pdf
~~~

## Inspect the experiment

- `design_pauses.py` defines the 11 schedules, draws and fresh questions. Letters P, R, T and a dash mean amplified paradox, amplified risk, increased temperature and an ordinary instructed answer. The instruction is constant throughout. The parent design chooses four benefit phrases from a bank of twelve. The schedule advances to the next benefit only on a guided round. The base sampler in `../direction_switching` handles temporary text insertion and paired random draws.
- `sample_pauses.py` runs Qwen3-4B locally. Each job uses the full public history, the same initial opening within a question, and a stream fixed by question, start, draw, round and token position. Identical jobs on the same stream share a result. Only the final answer enters the next history. The extra next-cue alternatives on rounds 10 and 12 never advance the alternating path.
- `data/fresh` holds 528 complete paths plus 96 matched alternatives. `data/prior` holds 144 paths, including the archived continuous paths and both extensions of the earlier round-nine pause. Each study uses 48 matched assignments. The viewer numbers each pair of draw indices 1 and 2. The original IDs are 4 and 5 for fresh questions and 2 and 3 for earlier ones. Gzipped JSON files have companion checksums. The manifests include source hashes, model, user instruction, cue tokens, software versions and hardware. The recorded row fields include token IDs, entropy, output text, cosine similarities and stopping reason.
- `verify_pauses.py` checks hashes, the inherited histories, action order, paired jobs, random seeds and token limits. With the model directories supplied it re-encodes the user prompts, verifies decoded public proposals and recomputes embedding comparisons. This verification does not resample the model.
- Run `python3 -B read_pauses.py alerts` to inspect an example shuffled packet. For each question, the reader uses Unicode NFKC normalization, case folding and word tokens to deduplicate public answers. An exact or normalized match on an earlier question inherits its last frozen grade. New questions start with the codes in `anchors.json`. New grades and any additional categories are in `ratings.json`, stored as a space-separated sequence in packet order with a digest for the text. The letters a and b denote the two supplied starts. A suffix ? marks a weak but identifiable cause. The letter x marks an unusable answer. The groups in `merge` define a second, coarser partition.
- Scoring used one AI reader. During reading, some masked packets were grouped by keyword and common subjects or endings were shortened for display. These groupings suggested initial codes that the reader reviewed and amended. Treatment, assigned start, round, cue, draw and the other proposals on that path were hidden. The saved packets contain the original answers. These judgments are provisional. For an independent reading, export the packets before sharing the viewer or the codebook.
- `analyze_pauses.py` joins grades to paths and writes `data/summary.json`. Each part has schedules, totals, curves, averages for each question, paired effects and matched single-round comparisons. Effects are stored as estimate, lower and upper bounds, using 10,000 paired bootstrap samples of the 12 questions. Count contrasts are per path. Divide sensible-count contrasts by 12, 4 or 3 for whole, late or post-round-nine shares. Matched contrasts use pause minus next cue per opportunity. The pooled round-10 and round-12 comparison keeps both observations with their question.
- A discovery is the first sensible appearance of a mechanism, including the starting idea as already seen. Prior weak mentions block first visits. A stay repeats the previous sensible mechanism. A revisit in the transition counts requires two consecutive sensible answers. The viewer also calls a known mechanism after a weak answer revisited. The `strong` flag requires a new mechanism in all three windows plus at least three sensible proposals in rounds 9–12. `post` counts discoveries in rounds 10–12. `repeat_gain` indicates a round-nine discovery followed by another in rounds 10–12.
- `compare_paths.py` adds an exploratory comparison after the planned totals were opened. It writes `data/overlap.json` using the same frozen judgments. It checks whether other schedules mention each late cause on the same draw or anywhere on the same question. The five non-paradox comparators are the instruction alone and the two schedules each for risk and temperature. The broader six-arm control set adds uninterrupted paradox. These overlap counts are sensitive to how many comparison paths are pooled.
- `explore.py` builds a self-contained HTML viewer with full paths, the shared history at round 9 and two extra one-step comparisons late in the alternating policy. Hide the judgments to read the proposals without labels. Per-schedule charts always use the 12 questions in the selected set.

## Generate a fresh sample

Use the [pilot environment](../requirements-pilot.txt), with one BF16 CUDA GPU, the pinned Qwen3-4B revision, and the encoder whose hashes are listed in `../direction_switching/encoder.json`. The model cache is excluded. All sampling runs locally without training. The strict replication checks compare the device name with the previous study. The original run used a 32 GB RTX 5000 Ada and the CUDA 12.8 PyTorch wheel.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_pauses.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B verify_pauses.py --data "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B read_pauses.py --data "$RUN" alerts
~~~

Use a fresh copy before changing the ratings. Numerical ties, software and hardware can change exact generations. Recode any changed packets before inspecting new treatment totals. Run `python3 -B analyze_pauses.py --data "$RUN"` to write fresh summaries. The viewer and report read the adjacent data folder.
