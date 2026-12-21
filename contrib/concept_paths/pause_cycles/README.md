# Repeating six or eight interventions and two ordinary rounds

[Detailed findings](RESULTS.md) · [Analysis plan](PROTOCOL.md) · [Illustrated report](../../../reports/Pause-cycles.pdf) · [Report index](../../../reports/README.md)

This study extends the [single-pause experiment](../pause_timing/RESULTS.md). It tests how many plausible mechanisms appear for the first time **late in the full search**. For each break it also tests the effect of taking that particular pause from the same history. All arms keep the novelty instruction and all earlier public answers. Every answer is a proposed cause. We never restart the list of mechanisms already used.

## Reproduce the saved analysis

Use Python 3.12 and NumPy with assertions enabled. The tests, integrity checks, analyses and offline viewer require no GPU, network access or model weights. Run these commands in this directory.

~~~bash
python3 -B test_rhythm.py -v
python3 -B verify_rhythm.py
python3 -B read_rhythm.py
python3 -B analyze_rhythm.py --check
python3 -B overlap_rhythm.py --check
python3 -B sensitivity_rhythm.py --check
python3 -B tables_rhythm.py
python3 -B explore_rhythm.py /tmp/pause-cycles.html
~~~

Open the HTML file locally. Its two tables separate the entire path from a single intervention decision. Switch schedules or choose a different question, start and draw. The color strip selects any of 30 rounds. The three pause buttons compare two answers with their local continuation. Use the comparison menu to see other schedules at the same absolute rounds. Those schedules have different earlier histories. The reader grades can be hidden.

The report uses ReportLab, Lato and DejaVu Serif on Linux. Its interpretation and selected examples refer to this specific run.

~~~bash
python3 -B illustrate_rhythm.py /tmp/pause-cycles.pdf
~~~

## Schedule and archives

- Set A (`prior`) and set B (`fresh`) are the two sets of 12 questions from the earlier comparison. The latter name is inherited. Both have already been used. Each question has two starts and two paired draws per start. The archived draw IDs are 2 and 3 for set A, 4 and 5 for set B. The viewer and report use draw numbers 1 and 2 within each set.
- `design_rhythm.py` reuses the earlier task bank, four benefits assigned to each path, prompt, seed function and saved prefixes. The seven main arms are `plain` and the six combinations of intervention (`p` for paradox, `r` for amplified risk, `t` for high temperature) and spacing (`6` or `8`). The number denotes consecutive guided rounds before a two-round pause. The benefits advance once per active intervention. The 6+2 schedule uses benefits 1–4 then 1–2 before its first break and resumes at benefit 3. The 8+2 schedule resumes at benefit 1.
- Each main arm has 30 steps. The suffixes `_1`, `_2`, `_3` denote two-step comparison branches. For example, `p6_2` stores only the extra guided answers for rounds 15 and 16. Its first 14 answers come from `p6`. Use `cfg.history(cfg.index(block), start, draw, arm)` with `import design_rhythm as cfg` to reconstruct any branch. Both sides receive the same history and token-indexed noise at round 15. Each side sees its own round-15 answer at round 16. The branch is then discarded.
- `sample_rhythm.py` calls the established `sample_direction.generate_jobs` sampler, which uses Mehdi’s embedding-level prompt assembly, contrastive guidance and paired vocabulary draws. There is no training. Each question archive contains 28 full paths and 72 two-step comparisons, or 984 answer positions. Across the 24 questions this gives 20,160 main answers plus 3,456 two-step control answers. Of these, 7,872 positions come from the earlier study and 15,744 are added. Identical jobs within an assignment share a result. The run used 15,742 new model samples.
- Each set’s manifest records the model revision, prompts, generation settings, source digests, parent archive digests, local device and library versions. The gzip files store questions, initial text, prompt token IDs, public answers, intermediate and final samples, entropy, cue, random seed and similarity scores. Sidecar SHA-256 files protect each archive. `verify_rhythm.py` checks dose, placement, branches, reuse, histories, seeds, token bounds, stops and metadata. With the local checkpoints it can also verify decoded prompts, final proposals and embeddings. The full run passed both modes.

## Reading, measurements and uncertainty

The primary grades are in `ratings.json` (SHA-256 `f8c1e3f187ee4c2d2847279733fedd8101ec6e46156f157cd29455840c8d030a`). Every identical or normalized match within a question retains the earlier grade. Each additional normalized wording is represented by one proposal. Packet order is seeded and shuffled. The digest of the ordered texts must match before joining the grades. The suffix `?` denotes a weak, recognizable mechanism, and `x` is unusable. Every earlier recognizable mention consumes that mechanism on its path. Sensibility and novelty are scored separately. One AI reader assessed new text with access to prior suggested labels, with common wording condensed and selected cases checked in full. The schedule, round, history, draw and assigned start were masked. There is no independent human rating.

- `python3 -B read_rhythm.py lights` shows a packet of complete proposals without treatment information. The optional `--assist` adds suggested grades based on prior labels for that question. `audit_rhythm.py lights` shows near-matching word sequences with different grades. A zero ID identifies an earlier wording.
- `metrics_rhythm.py` uses the original first-visit rule. `analyze_rhythm.py` produces `data/summary.json`. The `prior`, `fresh` and `pooled` sections give separate and combined results. The keys `early`, `middle`, `late` and `full` refer to rounds 1–10, 11–20, 21–30 and 1–30. `late8` stops the late window at 28. Keys beginning with `at`, `on` and `cycle` measure the indicated two pause rounds, preceding active rounds and full cycle on either calendar. The same calendars apply to instruction alone.
- In `totals` the counts and continuous metrics are sums. Divide entropy and distance sums by the number of sampled answers in the window, and `valid_distance` by the number of sensible answers. Entropy first averages bits per token within each answer. The distance is one minus the largest MiniLM cosine similarity to the start or any prior public answer. `breadth` counts distinct question–mechanism pairs discovered outside the two starting ideas across draws, once per question. `forks` gives paused and continued counts. `later` averages the second and third pause effects. `attenuation` is later minus first, so negative values indicate a smaller later effect.
- `overlap_rhythm.py` produces `data/overlap.json`. It separates discovery counts on scheduled intervention and pause rounds at identical absolute times. The stricter `absent` measure excludes both offered starts and any cause mentioned, even weakly, by the other three arms through round 30 on that calendar. The `dry` subset contains pauses two and three with no new sensible cause in the preceding four answers. These are exploratory decompositions.
- `sensitivity_rhythm.py` produces `data/sensitivity.json`. It checks unchanged suggestions for new proposals, a uniform text classifier for all proposals and withholding credit from pairs of wordings with inconsistent grades at a word-sequence similarity of at least 0.90. Withholding does not remove earlier mentions. The uniform classifier excludes every evaluated normalized wording for the question from labeled training. Its TF-IDF vocabulary and weights include the unlabeled texts. `data/uniform_codes.json` is indexed by the hashed sorted nonempty normalized texts. `suggestions.json` follows the original shuffled packets. Use one BLAS thread with NumPy 2.2.3, SciPy 1.15.2 and scikit-learn 1.7.2 to refit both checks.
- Effects are paired changes per path or per two-answer pause. Three-number arrays contain an estimate and its 95% percentile limits. Five-number arrays also give simultaneous lower and upper limits. The earlier timing study’s resampler uses seed 202612205 and 10,000 draws of whole questions within set. It keeps all starts, draws and interventions together. Simultaneous limits use the 95th percentile of the largest absolute centered bootstrap error in each named family. See the [plan](PROTOCOL.md) and [findings](RESULTS.md) for the distinction between planned and exploratory analyses.

~~~bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B sensitivity_rhythm.py --rebuild --check
~~~

## Resampling the continuations

Use the [pilot dependencies](../requirements-pilot.txt), a single BF16 CUDA device and local copies of the two pinned snapshots below. The model weights are excluded from the archive. The standard run used the same RTX 5000 Ada, PyTorch 2.10.0+cu128 and Transformers 4.57.3 as the previous study. The manifests enforce a matching environment. Preserve the prior data and use a separate empty directory for sampling.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_rhythm.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B verify_rhythm.py --data "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B read_rhythm.py --data "$RUN" lights
~~~

Different devices or numerical settings can change the sampled text. Regrade changed packets in a separate copy before examining results. Use `--data "$RUN"` on the analysis commands to select that run. Omit `--check` when creating new summaries. The viewer and illustrated report read the adjacent data folder.
