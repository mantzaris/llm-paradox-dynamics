# Repeated injections and token entropy

Read the [results](RESULTS.md), [primary protocol](PROTOCOL.md), [shared-history design](FORK.md), [deterministic answer check](READOUT.md) and [questions](topics.txt). This study follows Qwen3-4B through eight successive short proposals, then tests the next intervention from fixed histories and reuses the same intermediate sequences to test final decoding. It uses the parent pilot’s Qwen loader and Mehdi’s prompt assembly with ordinary text tokens.

## Verify and reanalyze offline

From this folder with Python 3.12, NumPy and assertions enabled, run the following commands. Base model weights and GPU access are unnecessary for the analyses. The optional logit test uses the sampling dependencies.

~~~bash
python3 -B verify_repeat.py
python3 -B test_repeat.py -v
python3 -B analyze_repeat.py --check
python3 -B analyze_fork.py --check
python3 -B analyze_readout.py --check
python3 -B viewer.py /tmp/repeated-injections.html
~~~

Render the illustrated report using `python3 -B illustrate.py /tmp/repeated-injections.pdf` with ReportLab and the system Lato and DejaVu Serif fonts. The narrative and examples are specific to these samples. The HTML viewer embeds all outputs without network resources. Choose eight rounds for paths, or one of two shared-history options for round 5 and the alternate final answers.

## Audit the evidence

- `design_repeat.py` defines the prompts, conditions, counterfactuals and random streams. `sample_repeat.py` constructs the context from the original question, model opening, start and each branch’s exact public proposals with whitespace normalized. It pairs vocabulary-indexed exponential noise across treatments for each question, start, draw and round. Intermediate temperature is 0.6 except for heat and fitted controls. The reference and guided histories advance on the same token. The first repeated-paradox output is also used as the first one-shot entry.
- `data/paths` stores compressed JSON for each question, checksums and the generation manifest. Rows include prefix IDs, seeds, intermediate token IDs, temperatures, entropy, answer token IDs, ending, answer entropy and text. The repeated paradox has a per-step probe with four fields. These are strict winner change, guided mass below the original top-20 cutoff, total variation on the union of supports and absolute entropy mismatch. The reference for these measurements is the same harder cue at ordinary gain on the identical evolving token prefix.
- `fork_repeat.py` uses the same sampler with a separate stream numbered 104. `data/fork` stores nine branches for each shared history and fingerprints the parent samples. `readout.py` retains the sampled intermediate IDs and changes only final decoding. `data/readout` contains five greedy proposals and a sustained-temperature branch per history, plus replay checks. The 96 replay checks are excluded from the 5,280 entries.
- `read_repeat.py`, `fork_repeat.py` and `readout.py` reproduce shuffled packets. Use `python3 -B read_repeat.py data island`, `python3 -B fork_repeat.py data --packet island` or `python3 -B readout.py data --packet island`. Later packets omit exact prior answers. The three reading JSON files bind topic codes and names to ordered packet hashes. The letters a and b denote the question’s two possible starts, x is unusable, and a trailing question mark indicates a weak recognizable topic. Each merge group identifies nearby topics combined for sensitivity analysis. The river packet correction is documented in the results.
- `data/summary.json` gives question-level estimates, discovery and entropy curves, event totals, diagnostics and paired contrasts. `data/fork_summary.json` and `data/readout_summary.json` give conditional comparisons. Interval arrays are [mean, lower, upper] with probabilities expressed as fractions. Main event totals sum counts within paths. Each round contributes once per path. No hypothesis tests use tokens or repeated paths as independent questions.
- `encode_repeat.py` builds one 9 × 9 cosine-distance matrix per path, including the starting topic. It uses attention-mask mean pooling and L2 normalization of frozen all-MiniLM-L6-v2 representations on CPU. `encoder.json` pins the local snapshot by file hashes. `data/embedding.json` fingerprints the inputs and the stored distance matrices. A second installation may introduce small floating-point differences.
- The reader and code use zero-based draw and round indices internally. The reports and interface start at 1. A full rerun requires a new blinded reading if any packet hash changes. The model does not judge its own answers.

## Generate a fresh sample

Use the parent [tested environment](../requirements-pilot.txt) and a local BF16 GPU, with the archived model revision available. The local run used PyTorch 2.10.0+cu128, Transformers 4.57.3 and an RTX 5000 Ada 32 GB. The loader selects one device and caps PyTorch allocation at 30 GB.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_repeat.py "$RUN" --model-dir "$MODEL"
python3 -B fork_repeat.py "$RUN" --model-dir "$MODEL"
python3 -B readout.py "$RUN" --model-dir "$MODEL"
python3 -B encode_repeat.py "$RUN" "$MINI"
python3 -B verify_repeat.py "$RUN" --model-dir "$MODEL"
~~~

In a fresh working copy, score the shuffled new packets before inspecting treatment outcomes. Update the reading files for that copy and run the three analysis programs with the new directory as their positional argument, omitting `--check` to create new summaries. The original non-registered protocol preceded sampling. The follow-ups were exploratory. The archive excludes model weights.
