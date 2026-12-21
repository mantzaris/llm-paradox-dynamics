# Mechanism discovery and topic movement

Read the [full results](RESULTS.md) for the causal and topic studies. The primary [protocol](PROTOCOL.md), [codebook](CODEBOOK.md), [causal questions](causes.txt) and [open questions](topics.txt) precede two additional experiments. The [challenge](FOLLOWUP.md) tests the most promising examples and the [isolation check](ISOLATION.md) fills the high-gain design and adds the external-claim control. The total is 2,112 + 912 + 688 = 3,712 answers from frozen Qwen3-4B. The primary endpoint concerns meaningful variation in proposed explanations. No accuracy or recovery scores enter this experiment.

## Check the archived results

Use Python 3.12 with NumPy. Run these commands in this directory with assertions enabled. There is no need to download the model for this part.

~~~bash
python3 -B verify.py
python3 -B test_discovery.py -v
python3 -B analyze_discovery.py --check
python3 -B analyze_followup.py --check
python3 -B analyze_isolation.py --check
python3 -B viewer.py /tmp/mechanism-discovery.html
~~~

For the illustrated four-page summary use `python3 -B illustrate.py /tmp/mechanism-discovery.pdf` with ReportLab and system fonts Lato and DejaVu Serif in the Linux locations configured in the script. The narrative, highlighting and examples in the reports concern this run only. The interactive viewer embeds all final texts. The extra unanchored comparison appears under both topic starts and is stored only once. Draw indices start at zero in data and one in the viewer and reports.

## Data and judgments

- `discovery.py`, `challenge.py` and `isolate.py` specify conditions and stream keys. `sample.py` uses the parent pilot's Qwen loader, Mehdi’s prompt assembly and the sampler shared with the creativity study. The new interventions use standard text tokens and guided decoding. There is no training step.
- `data/answers`, `data/challenge` and `data/isolate` each contain a manifest, compressed JSON records and SHA-256 sidecars. The first phase records the question, tokenized prompt, opening, prefixes and inserts. Later phases reuse that opening. Each row stores the arm, assigned start, draw, seed, intermediate token IDs, intermediate entropy in bits, answer IDs, termination status and text. Only final texts enter the outcome judgments.
- `reading.py` reproduces shuffled, deduplicated primary packets and maps each code to the corresponding text. `readings.json`, `challenge_readings.json` and `isolation_readings.json` store a digest of each ordered packet, local names and codes. Existing labels are restored for repeated responses where applicable. A trailing question mark marks a weak link and an exclamation mark marks visible cue intrusion. Topic codes a and b refer to the possible starts. For late causal draws the challenge uses candidate codes and one-based lists of narrow matches. The isolation file stores broad and narrow one-based packet indices in each hits pair. Prior exploratory codes on late isolation responses do not enter the discovery counts.
- `data/summary.json` contains the first comparisons, exclusion pools, yields, per-question discoveries, interval estimates and sensitivity checks. `data/followup.json` adds candidate matches, paired switches, agreement with unanchored starts and repetition. `data/isolation.json` completes the 2 × 2 design, the negative control and the retrospective tests. Rate intervals are [mean, lower, upper] in percent or percentage points. Mechanism contrasts are per question. Question-level topic rates before aggregation are fractions.
- To inspect the reading packets use `python3 -B reading.py data --begin 1 --end 2`, `python3 -B challenge.py data --packet notes` or `python3 -B isolate.py data --packet island`. To review identical strings across settings or compute alternative groupings, call `analyze_isolation.joined(discovery.HERE/"data")` after importing both modules. The joined object is indexed by question. Qwen did not judge its own answers.

## Sample again

Use the [pinned dependencies](../requirements-pilot.txt) and [local model instructions](../README.md). The original run used Python 3.12, PyTorch 2.10.0+cu128, Transformers 4.57.3 and one NVIDIA RTX 5000 Ada 32 GB. Select a single BF16-capable GPU with enough free memory. The loader limits PyTorch allocation to 30 GB.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
RUN=$(mktemp -d)
python3 -B sample.py --out "$RUN" --model-dir "$MODEL"
python3 -B challenge.py "$RUN" --model-dir "$MODEL"
python3 -B isolate.py "$RUN" --model-dir "$MODEL"
python3 -B verify.py data --model-dir "$MODEL"
~~~

The final command verifies the archived run with the tokenizer. For a new sample use a fresh working copy, collect condition-hidden judgments in each phase before proceeding to the next, and replace the corresponding reading files if the packet digests differ. Later manifests fingerprint earlier judgments. Use the new directory in place of `data` for verification and analysis. Omit `--check` when first producing new summaries. The review is a real dependency for reproducing the meaning-based metrics. Different hardware, batching or library revisions may change outputs despite paired pseudorandom streams. Base weights are not distributed here.
