# Cycling four paradoxes with an explicit novelty request

Read the [results](RESULTS.md) and the [local protocol](PROTOCOL.md). This is a separate experiment from the earlier [direction study](../direction_switching/README.md). The common question set and model are deliberate. The prior study suggested the four-cue policy. These are fresh draw indices on those same questions, with the instruction present from round 1.

## Rebuild from the archive

Run in this directory with Python 3.12, NumPy and assertions enabled. These checks need no GPU or network. The offline verification reuses the bundled parent study for its opening text, matched text judgments, encoder specification and generator definitions.

~~~bash
python3 -B test_cycles.py -v
python3 -B verify_cycles.py
python3 -B read_cycles.py
python3 -B analyze_cycles.py --check
python3 -B explore.py /tmp/novelty-cycles.html
~~~

Use ReportLab and the system fonts Lato and DejaVu Serif for the illustrated report.

~~~bash
python3 -B illustrate.py /tmp/novelty-cycles.pdf
~~~

The PDF contains a narrative and selected examples specific to this archived run. For the masked packet of one question, run `python3 -B read_cycles.py trees`. The identifiers are in the earlier study’s topics file. The order of the ratings is protected by each packet's digest.

## Inspect the experiment

- `design_cycles.py` specifies the four benefits per path, policy timing, temporary frames and late matched alternatives. The first benefit is balanced. The remaining three come from a seeded ordering without replacement. All four are held fixed for that assignment. The instruction comes from `../direction_switching/sample_request.py`.
- `sample_cycles.py` calls the earlier Qwen3-4B sampler and sentence encoder. The user prompt and temporary intervention are separate. Requests remain visible during both intermediate and final sampling. Temporary cues are removed before generating the final answer. All public proposals remain in history and no hidden continuation carries into the next round. Identical histories, actions and sampling streams within a round use the same job. The two instruction strata are sampled separately.
- `data/controls` holds the two conditions without the request. `data/ask` holds the eight instructed policies. Each has checksummed gzip JSON by question and a manifest with source hashes, environment, cue tokens and settings. Draw IDs 2 and 3 are labeled 1 and 2 in the viewer and report. Each path has twelve rows. A row records the action, seed, public history tokens, intermediate tokens, output tokens and original text, entropy, similarities, end reason and any same-history alternatives. Only the parent answer advances a path.
- `read_cycles.py` reuses earlier question-specific judgments on matching text. For deduplication it applies Unicode NFKC, case folding and separation of word tokens. Empty responses are unusable. The prior dictionary has no conflicting normalized codes. Remaining texts were read in shuffled order without treatment, direction, position, draw or starting assignment. `ratings.json` holds the new judgments. Codes a and b denote the two candidate starts, x denotes no usable cause and a question mark flags a weak identifiable idea. A weak mention blocks a later first visit. Merge groups are the coarser sensitivity analysis. Each occurrence of the same normalized text has the same code on its question.
- `analyze_cycles.py` counts first visits to a sensible cause, including returns only in the repeat statistics. The primary window covers rounds 9–12. Consecutive stays and returns require usable adjacent answers. The viewer also marks a previously seen cause following an unclear answer as revisited. Each policy has 48 paths. `data/summary.json` contains total counts, per-round curves, question means, paired differences, visit timing, matched contrasts and pulse histograms. Estimates are stored as estimate, lower bound and upper bound. Sensible counts are per path before converting to shares using 12 or 4 opportunities. All intervals resample whole questions 10,000 times using the previous study’s analysis functions. A matched contrast is the actual paradox branch minus the indicated alternative. Eligibility for the adaptive late comparison depends on the actual path.
- An extra descriptive analysis in `coverage()` compares four policies per schedule. It counts a discovery as unshared if the other three do not mention its code even weakly anywhere on the same start and draw. Exclusivity uses all four starts and draws on that question across those three policies and excludes both supplied starts. It is possible to be exclusive on one schedule and shared on the other. These outputs are stored under `coverage`, with the original draw indices on the example records.
- `third_pass()` audits the scheduled round-9 comparisons after viewing their primary counts. It recalculates novelty from each shared history using broader groups, excluding both starts, enforcing answer length and accepting weak mentions. The new interval rows under `third_pass` use the alternative minus paradox, reversing the sign used in `forks`.
- `verify_cycles.py` checks parent and output hashes, decisions, seeds, the common initial job, prefix pairing, cycle order, cue tokens, sampling limits and internal consistency. With local model arguments it also verifies the original user prompts, decodes saved outputs and re-embeds the public histories. It does not generate new model outputs.
- `explore.py` builds a self-contained viewer. Choose full paths, the first eligible late alarm or the beginning of the third scheduled pass. The charts aggregate the 48 paths per policy. The selected text below the charts follows one path. The controls let you hide reader judgments and compare any two policies.

## Generate a fresh sample

Use the [pilot environment](../requirements-pilot.txt), with one BF16 CUDA GPU, the pinned Qwen3-4B revision, and the encoder whose hashes are listed in `../direction_switching/encoder.json`. The model cache is excluded. No training or hosted inference is used. The original run used a 32 GB RTX 5000 Ada and the CUDA 12.8 PyTorch wheel.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_cycles.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B verify_cycles.py --data "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B read_cycles.py --data "$RUN" trees
~~~

Use a fresh copy before changing the ratings. Numerical ties, software and hardware can change exact generations. Recode any changed packets before inspecting new treatment totals. Run `python3 -B analyze_cycles.py --data "$RUN"` to write fresh summaries. The viewer and report read the adjacent data folder.
