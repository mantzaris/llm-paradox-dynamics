# Adaptive injection after a repeated idea

This folder contains the [results](RESULTS.md), [prospective local protocol](PROTOCOL.md), [questions](topics.txt) and the evidence behind the report. The experiment follows Qwen3-4B through twelve short proposals. It compares adaptive paradox, repeated paradox, a schedule copied from another draw, a pause after each pulse, risk and heat controls and no intervention. All cues use Mehdi’s onset assembly for text tokens.

## Reproduce the analysis offline

Use Python 3.12 with NumPy and assertions enabled. From this directory run the following commands. The offline checks need neither the model nor a GPU.

~~~bash
python3 -B calibrate.py
python3 -B test_adaptive.py -v
python3 -B verify_adaptive.py
python3 -B audit_readings.py
python3 -B analyze_adaptive.py --check
python3 -B analyze_late.py --check
python3 -B viewer.py /tmp/adaptive-injections.html
~~~

The viewer embeds all proposals. Choose two policies to see their paths from the same starting idea, or choose the same-history view to inspect each adaptive paradox intervention with and without its pulse. Five late alternatives shows the additional draws at the first eligible late alarm. The two plots aggregate over all questions. The entries below them follow the selected path. To rebuild the illustrated report, install ReportLab, Lato and DejaVu Serif, then run `python3 -B illustrate.py /tmp/adaptive-injections.pdf`. Its narrative and examples refer to this frozen sample.

## Evidence and checks

- `calibration.json` stores one triple for each usable answer in the prior eight-round study. The fields give the one-based round, maximum similarity in millionths and whether the reader topic was already seen. `calibrate.py` verifies the grid and selection. To independently re-extract the triples from a complete local checkout, use `python3 -B calibrate.py --prior ../repeated_injections` in a fresh copy. The archive includes the triples. The source study is separate.
- `design_adaptive.py` defines the decision rule, seeds, prompt histories and controls. `detector.py` checks the sentence encoder against `encoder.json`, removes bold delimiters and normalizes whitespace for embedding. The score is a cosine rounded to six decimals. Nearest index zero means the anchor. The first answer uses the short-anchor threshold. The later threshold applies to the best match against the entire history, including that same anchor.
- `sample_adaptive.py` freezes every round’s decisions before advancing a single branch. It shares identical jobs within a paired draw and uses a vocabulary-indexed exponential race in each step. The matched no-pulse answer never enters the next context. Draws are indexed from zero in code and one in the report. The 40 intermediate tokens are sampled with top 20 and are retained when the text cue is removed. The answer has its own common sampling temperature. Only final proposals enter future rounds.
- `data/paths` contains per-question compressed JSON, SHA-256 files and a manifest with the source hashes, GPU, versions, cue token IDs and excluded token IDs. Each step includes the seed, prefix, intermediate and answer token IDs, entropies, stop condition, raw text, action, nearest idea, similarity score and adjacent similarity. The optional `off` field holds the matched continuation. `verify_adaptive.py` checks source integrity, path lengths, actions, seeds, sharing, pulse eligibility, pairing and token constraints. With both model arguments it reconstructs the prompt tokens, decodes each answer and independently re-embeds texts to check scores and decisions. This verifies the archive without resampling Qwen.
- `python3 -B read_adaptive.py data market` yields one shuffled packet, including matched controls. Replace market with another ID from `topics.txt` as needed. `readings.json` binds the ordered exact texts by hash to their topic codes. Letters a and b denote the two possible starting ideas. A trailing question mark marks a weak but recognizable mention and x is unusable. Each merge string groups similar topics for the broader reading. The audit checks coverage and flags differences after punctuation and case normalization.
- `analyze_adaptive.py` recomputes `data/summary.json`. Intervals are [mean or rate, lower, upper] from whole-question resamples. For paired path comparisons the sign is first policy minus second. For forks and the shared first pulse, on is adaptive paradox and off is the comparator, including the risk and heat arms in the first-pulse table. Fork estimates divide the total paired effect by the number of observed triggers in each resample. Rounds 9–12 define late discovery. A supplementary count uses whitespace word limits of nine for themes and twelve for causes. Earlier mentions still block later novelty. A separate lenient analysis accepts all recognizable mentions, even weak ones.
- The [supplementary design](LATE.md) uses `sample_late.py` and stores two fresh draws per eligible history in `data/late`. To inspect a shuffled packet, run `python3 -B analyze_late.py data market`. Only previously unseen strings need a reading in `late_readings.json`. The remaining answers reuse the primary labels. The summary in `data/late_summary.json` uses the same on versus off convention as the first pulse. Selection depends only on the online rule and prior adaptive answers.
- Arm keys ap, p, yoke and cool are adaptive paradox, every-round paradox, replay and paused adaptive paradox. Keys ar, r and arb denote adaptive risk, repeated risk and adaptive risk with because. Keys ah, hot and base denote adaptive heat, repeated heat and no intervention.

## Generate a new sample

Use the parent [tested requirements](../requirements-pilot.txt) with CUDA BF16 and the local model snapshots below. The sampler caps the PyTorch memory allocator at 30 GB on one device. The original run used a 32 GB RTX 5000 Ada. Keep the same batch size and software for best replay. GPU kernels and token ties can still affect exact paths.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_adaptive.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B sample_late.py "$RUN" --model-dir "$MODEL"
python3 -B verify_adaptive.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
~~~

For changed packets, work in a fresh copy and record a new blinded reading before comparing outcomes. Run `python3 -B analyze_adaptive.py "$RUN"` to create its summary. After scoring the supplementary packets run `python3 -B analyze_late.py "$RUN"` as well. The full interactive viewer reads the adjacent data directory. The model weights are excluded from the replication archive.
