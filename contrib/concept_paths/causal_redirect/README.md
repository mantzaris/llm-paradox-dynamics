# Does the backfire cue redirect the proposed cause?

See [results and examples](RESULTS.md), the [prospective analysis plan](PROTOCOL.md), [reading definitions](CODEBOOK.md) and the [24 input scenarios](scenarios.txt). The main comparison concerns which variable Qwen proposes changing. Each scenario has six paired draws for all three starting ideas and twelve interventions.

## Inspect the completed run

From this directory, use Python 3.12 with NumPy and assertions enabled. The local archive needs no network access or GPU.

~~~bash
python3 -B validate.py
python3 -B test_redirect.py -v
python3 -B analyze.py --check
python3 -B viewer.py /tmp/causal-redirect.html
python3 -B report.py /tmp/causal-redirect.md
python3 -B audit.py data --begin 1 --end 2
~~~

Use `python3 -B illustrate.py /tmp/causal-redirect.pdf` to rebuild the illustrated report with ReportLab, pypdf, Lato and DejaVu Serif on Linux. Both report scripts use the archived interpretation and examples.

The reader is one HTML file with embedded data. Select two settings, an assigned starting idea and a topic. Each grid cell takes you to the actual final texts in that transition. The left rows supply the starting category and the right columns the comparison category. Draw numbers in the reader start at one. The archive uses zero-based indices. To see the assistant reading without the treatment key, run the last command above. The key becomes visible with `--join`. The unassigned start includes a short model-written opening but supplies no named cause.

- `data/answers/` stores a gzip JSON file and SHA-256 sidecar per scenario. Each file contains prompt IDs, the common sampled opening, three prefix ID lists, the insert IDs, and the 216 rows. Rows retain the seed, intermediate tokens, entropy in bits, final answer IDs and stop status. The recorded text starts immediately after the shared “Cause:” prefix. End tokens are preserved in the IDs. Interim inserts are absent during answer generation.
- `data/screen/` holds two five-way logit vectors per distinct question and response. Rows are already remapped to V, U, R, C, X before averaging. No class menu is visible during answer generation. The screen sees no condition or starting suggestion.
- `reading.json` stores one code per unique shuffled answer in the planned four-condition sample. The fingerprint covers the exact answers in their blinded order. Each code ends with the measurement indicator. A plus records an explicit local benefit prompting use. Read the codebook for the inclusion rules.
- `data/summary.json` records distributions, transitions, entropy diagnostics, effects in percentage points, whole-scenario bootstrap intervals, domain exclusions and the two readings on the same subset. Matrices follow the class order above. The directional tests compare the fraction of all answers proposing a volume mechanism. The paired changes use common token races. The unit for uncertainty is the scenario.
- `design_redirect.py` imports helpers from the adjacent creativity study. `run.py` uses the parent experiment, Qwen loader, runtime prompt assembly from Mehdi’s code, cached sampling and entropy adjustment. No parameter updates or learned copying vectors are used in this experiment.

## Generate new samples

Use the parent [pinned environment](../requirements-pilot.txt) and [model instructions](../README.md). The checkpoint is Qwen3-4B at revision 1cfa9a7208912126459214e8b04321603b3df60c. Select a single local BF16 device. The experiment was run on an RTX 5000 Ada with 32 GB. The inference process restricts PyTorch allocation to 30 GB.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
RUN=$(mktemp -d)
python -B run.py --out "$RUN" --model-dir "$MODEL"
python -B screen.py --out "$RUN" --model-dir "$MODEL"
python -B validate.py "$RUN" --model-dir "$MODEL" --skip-review
python -B analyze.py "$RUN" --skip-review
python -B audit.py "$RUN"
~~~

If GPU memory requires it, `--split` on the generation command processes the three starting ideas in separate batches. Changing batch size can alter the sampled strings despite fixed seeds. Never combine different batch layouts in a run. For a fresh review, present the shuffled audit packet without its key and save the new labels into a copy of this study. Reuse the archived labels only when the exact fingerprints match. After coding, omit `--skip-review` from the validation and analysis commands and pass `--data "$RUN"` to the viewer.

## Interpreting the controls

The 8× contrast is the easier context’s logits plus eight times the harder-minus-easier difference. Both contexts track the identical sampled history of that branch. The failure control changes the premise from succeeding to failing. The risk control lacks either premise. The 1×, 4× and 8× settings manipulate guidance intensity, not the logical strength of a contradiction. The 1× four-cell design separately tests the interaction between the two single-token changes. The no-cue control, heated reasoning and direct switch allow three simpler comparisons.

All final answers use temperature 1.1. Only the 40-token thinking period differs across the paired conditions. After it, the cache is rebuilt from the common question, the starting passage and sampled continuation, followed by the closing delimiter and answer label. A gain contrast needs an extra model context. Equal generation length does not imply equal compute.
