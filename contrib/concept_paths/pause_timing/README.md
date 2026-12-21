# Does the timing of a pause change what Qwen explores?

[Findings](RESULTS.md) · [Analysis plan](PROTOCOL.md) · [Illustrated report](../../../reports/Pause-timing.pdf) · [Earlier pause studies](../../../reports/README.md)

This study branches three kinds of repeated intervention after 2, 4, 6, 8 and 10 rounds, with six rounds of follow-up. The explicit novelty instruction stays on in every condition. The unit of discovery is a new, sensible causal mechanism within a path. The unit of uncertainty is a question.

## Reproduce offline

From this directory use Python 3.12 and NumPy with assertions enabled. No model, GPU or network is needed for the saved run.

~~~bash
python3 -B test_timing.py -v
python3 -B verify_timing.py
python3 -B read_timing.py
python3 -B analyze_timing.py --check
python3 -B compare_timing.py --check
python3 -B uniform_check.py --check
python3 -B duration.py --check
python3 -B explore.py /tmp/pause-timing.html
~~~

To reproduce the illustrated report, use ReportLab and the Lato and DejaVu fonts from a Linux installation. Its narrative is specific to this run.

~~~bash
python3 -B illustrate.py /tmp/pause-timing.pdf
~~~

## What is shared across schedules

- `design_timing.py` imports the configuration, benefit bank and ordering, model revision, sampler and task sets used by [the eight-round study](../pause_controls/README.md). Each set has 12 questions, two starts per question and two draws per start. Set A is `prior` with draws 2 and 3. Set B is `fresh` with draws 4 and 5. Both were seen in the earlier study. The offline viewer numbers the draws 1 and 2 within each set.
- Each question archive contains 76 paths. Each of four assignments has 19 schedules. The instruction-only reference is `plain`. The prefixes `p`, `r` and `t` denote amplified paradox, amplified risk and increased intermediate sampling temperature. The suffix `all` runs through round 16. A numerical suffix gives the last intervention, followed by six ordinary instructed rounds. For example, `r_4` and `r_all` share rounds 1–4. We compare their rounds 5–10. Both see exactly the same history at round 5. From round 6 each sees its own history.
- All seven earlier reference paths per assignment are reused through round 12, including the first four outcomes after the pause at eight. Other branches use the corresponding uninterrupted prefix. `sample_timing.py` reuses identical jobs keyed on question, start, draw, round, public history and action. There are 23,424 positions including shared prefixes. Of the 9,024 added positions, 8,982 required new samples.
- The `data/prior` and `data/fresh` manifests contain model, software and GPU information, source and parent hashes, prompt IDs and settings. The 24 compressed JSON question files have SHA-256 sidecars. Step records include random seed, action, prompt IDs, intermediate tokens, proposal tokens, their entropies, proposal text, similarity scores and stopping rule. `verify_timing.py` checks the manifests, reference reuse, paired histories, seeds, schedules and recorded token counts. With the two local checkpoints it can also reconstruct prompt and proposal text and recalculate embedding scores.

## Reading the data

- `read_timing.py alerts` prints a shuffled packet of previously unseen answers for one question. Exact matches or matches after Unicode, case, punctuation and whitespace normalization inherit the earlier grade within that question. Empty responses receive x. Each new normalized wording gets one grade. The optional `--assist` flag adds suggestions based on TF-IDF similarity and logistic regression trained on the earlier grades within the question. This option uses SciPy and scikit-learn. The saved grades in `ratings.json` are sufficient for reproduction. Their SHA-256 is `d011a051ac9d29d06ce0deee9d07276309ea5aabf53cb846b57b4681cb1e1d72`.
- A single AI reader reviewed suggestions grouped by proposed grade, using condensed wording with common subjects, phrases or function words suppressed, and consulting full text for selected cases. The packets hide the intervention, timing, assigned start, history and draw. The original question, both possible starts and codebook are visible. A suffix `?` marks a weak identifiable mechanism and `x` an unusable proposal. A weak mention uses up its mechanism. The broad analysis pools related codes according to the previous study. The unmodified packets preserve the full proposals. The reader and the suggestions are dependent on earlier judgments.
- `analyze_timing.py` writes `data/summary.json`. Each of `prior`, `fresh` and `pooled` has a section for each of the 15 timing and intervention combinations under `items`. The `paused`, `continued` and `plain` totals cover the same absolute rounds. Count metrics sum over assignments. Distances and entropy are means. `before` counts discoveries up through the break, `first` the next round, `next` the following three, and `tail` the final two. `four` and `six` are follow-up totals. `cume4` and `cume` also include the common prefix. `first_again` counts a first-round hit and another later. `sustained` requires at least one hit per successive two-round block. `valid` includes sensible repeats. `outside` excludes both offered starting causes, `lenient` accepts all identifiable causes, and `brief` credits only discoveries with at most 12 whitespace-delimited words.
- Paired effects are pause minus continuation per path. `vs_plain` compares the paused path with instruction alone. `primary` compares the first four follow-up rounds. `versus_control` subtracts the named control effect from the paradox effect. The keys in `timing` give the order of subtraction for paradox. `average` gives equal weight to each break, with and without eight. Three-element arrays hold the estimate and 95% percentile bounds. Five-element arrays add simultaneous bounds within each stated family. The bootstrap uses seed 202612205 with 10,000 paired resamples of questions within each set. The [plan](PROTOCOL.md) specifies the families. The two additional average bands cover all nine family-by-window or all 18 family-by-round estimates, respectively.
- `audit_wording.py` displays text-only pairs that have different grades but match at a word-sequence similarity of at least 0.915, including old ratings. Zero denotes a historical item. We checked these differences before freezing new ratings and retained differences where the meaning warranted it. Running now shows the remaining disagreements.
- `compare_timing.py` generates `data/overlap.json`. For each discovery it checks whether the sibling names its mechanism by the sixth follow-up answer, including weak mentions. It also checks what happens if highly similar but inconsistently graded wording earns no new credit, or if we use the unedited grade suggestions for all new answers. The near-match rule from `../pause_controls/sensitivity.py` flags both sides of a different-grade pair at word-sequence similarity of at least 0.90. Flagged mentions still use up the code. These are exploratory checks. Optional `--rebuild-suggestions` reconstructs `suggestions.json` in memory and compares it with the archived suggestions. Use scikit-learn 1.7.2, SciPy 1.15.2, NumPy 2.2.3 and a single BLAS thread for this check.
- `uniform_check.py` tests whether the split between inherited and newly reviewed ratings matters. It scores all answers, including archived ones, with the same classifier per question. It excludes every evaluated normalized wording from the labeled training set. `data/uniform_codes.json` stores outputs in the hashed order of sorted, unique, nonempty normalized texts per question. `data/uniform.json` contains round counts, effects and question-paired intervals for the actual reading, unchanged suggestions for new texts, and the uniformly applied classifier. Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B uniform_check.py --rebuild --check` to refit and verify the predictions. This sensitivity check was added after inspecting the main results.
- `duration.py` computes a post hoc check of persistence in `data/duration.json`. The first, middle and last pairs of follow-up answers each have two opportunities. A positive decline is a larger pause effect in answers 1–2 than in 5–6. The 30 simultaneous timing contrasts compare each pair of paradox timings on late gain, early minus late gain and six-answer gain. The other bands each cover 14 estimates, including the three two-answer windows and the decline for each intervention plus differences in decline between paradox and both controls. All use the original paired resamples.
- `explore.py` builds a self-contained offline viewer. Select a family and timing for the aggregate chart. Switch between the individual rounds and running totals to see how long each gain lasts. The two columns below show the actual proposed causes for one matched pair. The hide button suppresses classification labels. Grades refer to each branch’s own record, including the shared history.

## Resample the added endings

Use the [pilot environment](../requirements-pilot.txt), with one BF16 CUDA GPU, the pinned Qwen3-4B revision, and the encoder whose hashes are listed in `../direction_switching/encoder.json`. The model cache is excluded. All sampling runs locally without training. The strict replication checks compare the device name with the previous study. The original run used a 32 GB RTX 5000 Ada and the CUDA 12.8 PyTorch wheel.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_timing.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B verify_timing.py --data "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B read_timing.py --data "$RUN" alerts
~~~

All inherited data come from the adjacent `pause_controls` study. Write fresh samples into an empty directory. Hardware and numerical differences can change the draws. Regrade changed packets in a copy of the study before inspecting new effects. Run `python3 -B analyze_timing.py --data "$RUN"` to write new estimates. The offline viewer and illustrated report expect the adjacent data folder.
