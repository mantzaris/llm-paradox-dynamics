# Switching causal direction when an idea repeats

Start with the [results](RESULTS.md), [main protocol](PROTOCOL.md), [supplementary comparison](DIRECTION_GAIN.md), [explicit novelty request](NOVELTY_REQUEST.md) and [twelve questions](topics.txt). The experiment pairs policies at the level of question, assigned start, draw and round. It retains the local Qwen3-4B runtime and Mehdi’s onset assembly. The primary contrast is history-based switching versus repeating the same assigned paradox when the detector fires.

## Reproduce the evidence

Run these commands in this directory with Python 3.12, NumPy and assertions enabled. No model, network or GPU is needed for these checks. The offline viewer embeds all original answers, alternatives and judgments. Its charts aggregate over the 48 paths per policy. The cards below the charts follow a single path.

~~~bash
python3 -B test_direction.py -v
python3 -B verify_direction.py
python3 -B audit_readings.py
python3 -B analyze_direction.py --check
python3 -B analyze_gain.py --check
python3 -B analyze_request.py --check
python3 -B viewer.py /tmp/direction-switching.html
~~~

To rebuild the illustrated report, use `python3 -B illustrate.py /tmp/direction-switching.pdf` with ReportLab and the system fonts Lato and DejaVu Serif. Its narrative and examples refer to the archived run. The shorter PDF, full results and interactive browser complement one another.

## Data and implementation

- `design_direction.py` defines the direction library, score thresholds, seed mapping and ten policies. Use `inserts()` to see every treatment string. The first direction is balanced across the 48 assignments. Each fresh draw has a separate reproducible order for tie-breaking and the shuffled control. The four-direction policy uses the same first four entries and then cycles on alarms.
- `detector.py` checks the CPU all-MiniLM-L6-v2 files against `encoder.json`. It averages nonpadding hidden states and normalizes sentence vectors. The most recent answer is compared to the starter and all earlier proposals. The previous study’s 0.45 short-anchor threshold applies after the first answer. The threshold for later answers is 0.85. The largest similarity of each benefit phrase to the entire current history, including the latest answer, is archived under coverage. Similarities are rounded to six decimals before comparison.
- `sample_direction.py` commits all decisions for the current round together. It shares identical inputs and actions within the same random stream. When a batch would exceed 128 simultaneous contexts, it splits jobs into groups and reinitializes each stream at the same round seed. Exponential races use vocabulary IDs so different top-20 lists still receive paired noise. Guided branches advance lockstep on the same token. The final answer uses the public history and the 40 intermediate tokens with the text insert removed. Only public proposals enter the next round.
- `data/paths` contains checksummed compressed JSON by question. The manifest includes source hashes, Qwen revision, package versions, GPU, cue token IDs and settings. Each row records the action, random seed, prefix IDs, bridge IDs, final token IDs, entropy in bits, ending, original text, nearest previous index (zero denotes the starter), score and direction coverage. A fork contains matched alternatives for this visit. Only the original switching path advances. The selected comparison rows are the first actual direction switch and the first switch in rounds 9–12, where eligible.
- `sample_gain.py` reconstructs those branch points. It compares the original cue at 1× with two contrasts of the new versus prior benefit at 4× and 8×. Both sides retain harder. It does this separately for paradox and risk. The archived draws, prefix and code hashes are in `data/gain`. The original switching treatment instead contrasts harder with easier at the new direction.
- `sample_request.py` reuses each of the 48 switching histories through round 8. It adds the same one-sentence request to the user message in five branches for rounds 9–12. It preserves the starting direction history for switch and risk. Hold uses the last direction actually applied in rounds 1–8. The control with only the request uses no temporary intervention. Each branch then continues independently. `data/request` contains the new prompts and responses. The original opening and first eight steps are taken from `data/paths`. In the viewer, select policies marked R9+ to see the shared prefix and replayed steps.
- `analyze_request.py` reconstructs those paths and validates the supplementary judgments in `request_readings.json`. `data/request_summary.json` records the four-round comparison, paired differences and the subset with a three-answer streak immediately before round 9. `python3 -B analyze_request.py data trees` produces one masked packet. The strict length and broad coding checks reuse the earlier rules. New topic codes can be grouped with the old ones without changing the old broad assignments.
- `verify_direction.py` checks parent and raw hashes, seeds, matching, decisions, arm overlap, steps, token constraints, gain choices and context identity. Optional local model arguments verify the tokenization, answer decoding and embedding similarities. Verification does not regenerate the model’s sampled tokens.
- `previous.json` freezes the preceding adaptive study’s exact text judgments on the six reused questions. In a checkout that includes that study, `python3 -B freeze_previous.py` rebuilds and checks them. This optional source study is separate from the replication package. `readings.json` and `gain_readings.json` contain the new blinded judgments, with exact ordered packet hashes. Codes a and b are the possible starting ideas, x denotes an unusable answer and a trailing question mark flags a weak recognizable idea. Merge groups collapse related mechanisms for sensitivity analysis. `audit_readings.py` checks coverage and flags differences after normalizing punctuation and case.
- To read the new shuffled texts for a question, use `python3 -B read_direction.py data gym` and `python3 -B analyze_gain.py data gym`. Use the question keys from `topics.txt`. The second packet omits texts already present in the first study or primary packet. Each repeated text on a given question has one rating across all arms.
- `data/summary.json` includes per-policy totals, per-round counts and mean entropies, paired differences and question, direction and matched-history breakdowns. For a matched alternative, on is the actual switching paradox, off is the indicated comparison. A positive delta favors the actual branch for that metric. `data/gain_summary.json` uses the same first-minus-second convention for its named contrasts. Estimates and intervals are [value, lower, upper]. Rates use fractions. Question resampling retains within-question dependencies. The supplementary three-answer streak requires three contiguous usable answers on one mechanism before the decision. It excludes the starter. The wording sensitivity check ignores discoveries sharing any three consecutive lowercase word tokens with any of the twelve benefit phrases, using that same list across all policies.

## Sample fresh paths locally

Use the parent [environment](../requirements-pilot.txt), including the CUDA 12.8 PyTorch build on the original machine. The runtime selects one BF16 GPU and limits the PyTorch allocator to 30 GB. Use local snapshots matching the pinned revisions and keep the default batch size. Kernels and numerical ties can affect exact replay.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_direction.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B sample_gain.py "$RUN" --model-dir "$MODEL"
python3 -B sample_request.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B verify_direction.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
~~~

In a fresh copy, code any changed packets and check their digests before looking at treatment outcomes. Pass the new run directory as the positional argument of the analysis scripts without `--check` to write summaries. The viewer reads the adjacent data folder. Model weights are excluded.
