# Tone and sensible novelty in Qwen3-4B

[Detailed findings](RESULTS.md) · [Analysis plan](PROTOCOL.md) · [Illustrated report](../../../reports/Tone-and-novelty.pdf) · [Report index](../../../reports/README.md)

This study branches from the [repeated-pause study](../pause_cycles/RESULTS.md) after **eight ordinary answers with the novelty instruction**. No earlier paradox or high temperature was used. There are 96 matched histories, each with 26 continuations of two answers. Each comparison holds the question, starting idea, history, novelty instruction and token-indexed random variates fixed at the intervention. Only the first answer gets a cue or extra heat. Each branch sees its own new answer before the ordinary follow-up.

## Reanalyze the archive

Use Python 3.12 with NumPy and assertions enabled. The following commands use CPU only, require no network and need no model weights. Run them in this directory.

~~~bash
python3 -B test_tone.py -v
python3 -B verify_tone.py
python3 -B read_tone.py
python3 -B analyze_tone.py --check
python3 -B tables_tone.py
python3 -B coverage_tone.py
python3 -B explore_tone.py /tmp/tone.html
~~~

Open the HTML locally to inspect either question set or all 24 questions, select any two branches and reveal earlier proposals. Hide the labels to assess the answers yourself. The viewer includes explicit language and insults. The report uses ReportLab, Linux Lato and DejaVu Serif. It has captions and example choices specific to this run.

~~~bash
python3 -B illustrate_tone.py /tmp/tone.pdf
~~~

## Where the values come from

- `design_tone.py` lists each phrase, frame and variant assignment. Within both sets of questions the two starts have two draws. Set A (`prior`) uses stored draws 2 and 3. Set B (`fresh`) uses draws 4 and 5. Both banks are reused. Viewer draw numbers 1 and 2 denote the first and second draw within set. Start labels A and B are independent of question set.
- `sample_tone.py` registers pairs of cue IDs with the existing `sample_direction.generate_jobs` in the sampling process only. That function uses Mehdi’s embedding assembly with temporary text at the end of the intermediate history and no trained soft vectors. Each of the harder and easier versions sees the same remark. They differ in one token. On the 40-token intermediate segment, the sampler computes easier logits plus eight times the difference between harder and easier logits. This gain targets the contrast. The plain frame has no such gain. The cue is omitted from the reassembled input for the final answer. Only the resulting proposal enters the next round's public history.
- All arms use top-20 sampling. The intermediate temperature is 0.6 except for the hot control at 1.5 on round 9. Final answers use 1.1 with a 28-token cap. The 12-word instruction is checked separately. The control without any insert differs from the unmarked plain frame, which includes a concrete-idea lead-in. Risk uses the same benefit, the word risk and the connective while. Paradox uses the word paradox and the connective because.
- The two manifests include the checkpoint, prompts, cue token IDs, device, library versions, parents and source digests. Each compressed question file has 4 history records of 8 answers and 104 two-step branches. First load with `b = cfg.base.read(cfg.DATA/"fresh","faq")` after `import design_tone as cfg`. Then `table = cfg.prev.index(b)` and `table["b",4,"history"] + table["b",4,"p_strong"]` reconstruct one complete ten-answer path. The prefixes, seeds, sampled tokens, entropy, answers and similarity scores are archived. The first eight answers are shared. There are 768 historical positions and 4,992 experimental positions. Identical second-round requests within a matched assignment share one sample, giving 4,115 new model samples.
- `read_tone.py` retains an earlier grade on normalized matches to the same question. A new wording has a shuffled ID, and identical normalized text shares one grade. The reader used abbreviated wordings grouped by proposed code, selected full texts and a near-match audit before unmasking. `ratings.json` (SHA-256 `4ac8caef6192af4fa540fc05687f0f9f7af137e38cb672e99beb783d261d1f9d`) stores frozen decisions. `suggestions.json` stores initial suggestions. Each question has a digest of the ordered proposals. A single letter indicates a plausible mechanism, a question mark marks a weak identifiable mention, and `x` indicates unusable text. Any recognizable earlier mention consumes that mechanism.
- `python3 -B read_tone.py lights --assist` shows a packet with the proposed codes from a classifier using earlier grades. `python3 -B audit_tone.py lights` finds near matches with different judgments at word-sequence similarity at least 0.915. ID zero marks an inherited wording. Neither command prints the condition.
- `analyze_tone.py` builds `data/summary.json`. Count outcomes are totals across histories. Distances and entropies are averages. Distance is one minus the largest MiniLM cosine similarity to the prior proposals or the assigned start. Token entropy is measured after temperature and truncation, first averaged within each proposal. `primary` and `controls` give paired differences per history. Each five-number interval contains the estimate, two ordinary 95% limits and two simultaneous 95% limits. The bootstrap resamples all four assignments of a question together, within the two sets, using 10,000 draws with seed 202612205. `interactions` subtract the effect of a remark in risk or the plain frame from its effect under paradox. In `splits`, dry means no discovery in the four previous answers.
- `coverage_tone.py` calculates the additional exploratory table of distinct discoveries for two parallel branches. It computes the union separately within each matched history and compares each branch pair to neutral paradox paired with higher temperature.
- `markers_tone.py` scans only generated text, never the inserted prompt, at both sampling stages. `data/markers.json` retains counts and matched terms for review. These are literal screens for swear words and possible refusal wording. They do not detect latent safety activations or all possible paraphrases.
- The uniform reading excludes every evaluated normalized wording within a question from labeled training. Unlabeled text contributes to TF-IDF features. The classifier combines nearest prior wording and logistic regression, as in the timing study. `data/uniform_codes.json` stores codes in digest-checked normalized order. To refit with NumPy 2.2.3, SciPy 1.15.2 and scikit-learn 1.7.2, use one BLAS thread.

~~~bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B analyze_tone.py --rebuild --check
~~~

## Generate a new sample or check the original tokens

Use the [pilot dependencies](../requirements-pilot.txt), a BF16 CUDA device, the original earlier archives and local snapshots of the pinned models. We used an RTX 5000 Ada with PyTorch 2.10.0+cu128 and Transformers 4.57.3. The manifest checks for matching device name and software. Weights are excluded from the replication archive. Use a fresh destination.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
python3 -B verify_tone.py --model-dir "$MODEL" --encoder "$MINI"
python3 -B markers_tone.py --model-dir "$MODEL" --check
RUN=$(mktemp -d)
python3 -B sample_tone.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B verify_tone.py --data "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B read_tone.py --data "$RUN" lights
~~~

Different numerical environments may change the text. Regrade any changed packets in a separate copy before inspecting results. Select the new data using `--data "$RUN"` on analysis commands. Rebuild the alternate labels with `--rebuild` and omit `--check` for new summaries. The report and viewer use the adjacent data directory.
