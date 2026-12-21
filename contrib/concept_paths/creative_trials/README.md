# Do new perspectives become new ideas?

Read [the results](RESULTS.md) for the main comparison. The [original protocol](PROTOCOL.md), [construction plan](MACHINES.md) and [reading rubric](RUBRIC.md) specify the main experiment. Three later checks have their own notes on [scientific causes](CAUSES.md), [answer temperature](CROSSOVER.md) and [GPU batch shape](MATCHED.md). The portfolio comparison is a retrospective analysis of the same eight coded tasks.

## Inspect the archive

Use Python 3.12 and NumPy from this directory, with assertions enabled. No GPU access or network connection is needed to run these commands.

~~~bash
python3 -B validate.py
python3 -B test_trials.py -v
python3 -B analyze_trials.py --check
python3 -B compare.py --check
python3 -B compare.py --matched --check
python3 -B portfolio.py --check
python3 -B warm_review.py --check
python3 -B explore.py /tmp/creative-trials.html
python3 -B report.py /tmp/creative-trials.md
~~~

The optional command `python3 -B illustrate.py /tmp/creative-trials.pdf` rebuilds the illustrated report with ReportLab, pypdf, and installed Lato and DejaVu fonts on Linux. Both report scripts contain the interpretation and examples of this archived run.

Open the generated HTML locally. Displayed draws 1 through 10 correspond to indices 0 through 9. The two common answer temperature views use the batch-matched crossover. In those views Heat 1.1 names the reasoning temperature. The original independent heat pool remains fixed. Only final answers, the supplied starting idea, simulated actions and ratings appear in the viewer.

### Evidence

- `data/open/` and `data/machines/` contain one gzip-compressed JSON file and SHA-256 sidecar per problem. Manifests record model, generation files, GPU, batch size and tokenizer exclusions. Each row contains a draw, treatment, seed, 40 intermediate token IDs and sampled top-20 entropies. Native IDs and injected cue IDs are stored separately. Only the final response or the simulated program is scored.
- `data/screen/` contains both signed margins from the arm-hidden local relevance check. The same checkpoint generated and screened the answers. The check was permissive. Read the disagreement counts in the results before treating semantic groups as useful ideas.
- `functions.json` and `causes.json` hold shuffled codes and rationales for 320 reviewed answers. Run `python3 -B blind.py data` and `python3 -B blind.py data --family Hypotheses` to see the matching order. Add `--join` for the treatment mapping. A dash indicates that the suggestion was excluded. The fingerprint binds each label set to its exact texts.
- `warm_labels.json` holds the post hoc reading of 160 batch-matched answers. Run `python3 -B warm_review.py data --blind` to recover the shuffled order. The two settings are unprompted thinking at 0.6 and 8× tension, both with the answer at 1.1. Use the same codes and exclusion rules as in the two original readings. We grouped a change of test instrument under the same cause, permitted weak indirect observations, and treated the named practical function as the grouping unit. The warm supplement records codes only.
- `data/embedding.npy` has axes for task, response and coordinate. Within each task there are 150 strings in draw-major order and then one starting idea. Each crossover matrix contains 100 response vectors per task. The adjacent JSON records encoder hashes, record hashes and clipping checks. We used the six encoder files identified in the original pilot provenance. Hashes, rather than a cache directory name, establish identity.
- `data/summary.json` contains per-task values, family means, task bootstrap intervals and alternate cutoffs. In paired comparisons, entries are the difference, lower and upper interval limits, and the numbers of tasks won, tied and lost. A missing reference comparison is null. `data/portfolio.json` gives task-specific categories found in just one or both pools, plus equal-budget split results.
- `data/crossover/` and `data/matched/` keep both answer-temperature experiments. Each contains the decoded texts, auxiliary votes and a summary. Matched records retain six control token sequences per draw for replay. Reruns are technical checks, never additional prompts. The analyses reference the same original ten independent hot answers for every comparison.
- `curated4.json` is the unmodified four-row public data response for [NoveltyBench](https://huggingface.co/datasets/yimingzhang/novelty-bench/tree/8d78adfc3896716724c6d8a8ad202bc77b8e3dff), curated IDs 15–18. The remaining tasks and machine inventories are local designs. The four rows are modified in the experiment by appending a response constraint and by imposing a common starting idea.

## Regenerate into a fresh directory

See the [parent environment](../requirements-pilot.txt) and [pilot instructions](../README.md). Use the pinned model snapshots on a single local BF16 GPU. Generation uses the parent loader and inference code, including Mehdi’s runtime, initial embedding sequence and archived 20-vector copying prompt. No weights are updated. The pilot loader checks the model revision and enforces a 30 GB allocation limit. We used NVIDIA RTX 5000 Ada, PyTorch 2.10.0+cu128, Transformers 4.57.3 and batches of ten draws. Avoid changing the batch size for the reproduction experiment.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
QWEN=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
ENC=/path/to/all-MiniLM-L6-v2/snapshots/1110a243fdf4706b3f48f1d95db1a4f5529b4d41
RUN=$(mktemp -d)
python -B generate.py --out "$RUN" --model-dir "$QWEN"
python -B construct.py --out "$RUN" --model-dir "$QWEN"
python -B judge.py --out "$RUN" --model-dir "$QWEN"
python -B semantic.py "$RUN" --encoder "$ENC"
python -B crossover.py --out "$RUN" --model-dir "$QWEN"
python -B compare.py "$RUN" --encoder "$ENC"
python -B full_batch.py --out "$RUN" --model-dir "$QWEN"
python -B compare.py "$RUN" --matched --encoder "$ENC"
python -B validate.py "$RUN" --model-dir "$QWEN" --skip-review
python -B analyze_trials.py "$RUN" --skip-review
~~~

For a fresh review, use `blind.py` with the new run directory. Keep the treatment key hidden until coding is complete. Store the fingerprint and code/rationale pairs in the supplied schema in the new study copy. Run validation and analysis again without `--skip-review`, then run the portfolio analysis and warm review on that directory before rebuilding the viewer. Only reuse archived ratings when their exact text fingerprints match.

## How the interventions work

The default sample is at temperature 0.6. Top-20 truncation precedes sampling with shared exponential noise indexed by token ID. One short initial segment and the same supplied idea precede every branch on a problem. A separate random stream supplies the independent comparison pool. The one-token change from easier to harder defines the contrast. At gain g the model uses `z_easy + g * (z_hard - z_easy)` on the branch’s current history. The companion context always receives the very same sampled token. The plain risk contrast uses a shorter sentence without the success premise. The positive-direction control reverses the contrast. Entropy matching uses bounded numerical bisection on the favorable context. Early end-of-thinking and EOS tokens are suppressed only during fixed-length thinking. After 40 tokens we discard the inserted material, rebuild the cache with the sampled continuation, and generate the answer.

The machine generator randomizes couplings and letters. There are four possible inputs and two legal choices at each later step. The grammar restricts each draw to working paths. A separate transition function replays the chosen actions. Source masks and replay are checked against exhaustive enumeration. The simulator implements symbolic interfaces, with no physical dynamics or independent model planning test. The stock and blocked variants share the same intermediate tokens and per-draw random numbers.
