# Matched pauses after eight interventions

Read the [full findings](RESULTS.md), the [prospective plan](PROTOCOL.md) and the [illustrated reports for both studies](../../../reports/README.md). This follow-up completes the risk and temperature comparisons suggested by the [preceding study](../paradox_pauses/RESULTS.md). It also skips a single intervention in all three histories. The first eight public answers are fixed within intervention, start and draw.

## Offline reproduction

Use Python 3.12 and NumPy with assertions enabled from this directory. The following commands need no model weights, network access or GPU.

~~~bash
python3 -B test_controls.py -v
python3 -B verify_controls.py
python3 -B read_controls.py
python3 -B analyze_controls.py --check
python3 -B compare_controls.py --check
python3 -B sensitivity.py --check
python3 -B explore.py /tmp/pause-controls.html
~~~

To reproduce the illustrated summary, install ReportLab, Lato and DejaVu Serif. The narrative in this script describes the archived run.

~~~bash
python3 -B illustrate.py /tmp/pause-controls.pdf
~~~

## Design and provenance

- `design_controls.py` imports the same sampler configuration, cue bank and benefit order from the adjacent experiments. It uses all 12 earlier questions (set A, `prior`, draws 2 and 3) and 12 later questions (set B, `fresh`, draws 4 and 5). The viewer labels the draws 1 and 2 within each set. Each question has two starting explanations, a and b. The common instruction appears in `../direction_switching/sample_request.py`.
- `plain` is the explicit novelty instruction alone. The p, r and t prefixes refer to paradox, amplified risk and elevated intermediate temperature. For each prefix, `all` continues the first eight interventions, `stop` turns them off, `skip` omits round 9 and restores the original order on round 10, and `resume` uses interventions 9 and 10 on rounds 10 and 12. The histories for the three interrupted branches coincide through the ninth answer. Interventions 9 and 10 for risk and paradox use the first and second benefits in the cycle.
- `sample_controls.py` initializes from `../paradox_pauses/data` and `../novelty_cycles/data/ask`. It removes one-step alternatives from archived records and retains all actual answers on the path. The six inherited arms are specified in `REF`. Each new job is keyed by question, start, draw, full public history, round and intervention. Identical jobs reuse the same sample. The actual GPU run generated 1,999 jobs for 2,592 missing positions.
- Each of `data/fresh` and `data/prior` has 12 gzipped JSON records with SHA-256 sidecars, plus a manifest. Each record includes the task and opening and 52 paths. Each of 12 step records stores the action, seed, tokenized history, intermediate and final token IDs, token entropies, public answer, stopping rule and similarity measurements. The manifests identify the source files, parent data hashes, model, GPU and software. The local sample used the RTX 5000 Ada with PyTorch in BF16.
- `verify_controls.py` validates all inherited records, shared jobs, ordering, seeds, token counts and entropy bounds. The optional model and encoder arguments additionally rebuild the prompt tokens, decode all public proposals and recompute similarity values from the local MiniLM checkpoint. These checks do not resample Qwen.
- `read_controls.py alerts` prints a shuffled packet. Common opening words were sometimes shortened for reading. The saved packets preserve full wording apart from whitespace presentation. The reader inherited earlier exact and normalized grades for the same question, then scored only unseen text, without schedule, benefit, assigned start, draw or position. `ratings.json` holds packet hashes and sequences of grades. Frozen SHA-256 was `26e35085e5b249f905e11028fef6816aca4c53aedc939aa5482af2b1ce4e46f2`. The codebooks, including merged groups, come from the earlier studies. A question mark marks a weak identifiable mechanism. An x marks an unusable proposal. Only a sensible first visit earns credit, and any weak mention blocks later first visits. This is a single AI reading without independent agreement estimates.
- `analyze_controls.py` stores raw totals, round curves, per-question means, matched round-nine counts and paired effects in `data/summary.json`. Each set has 48 assignments per arm, pooled 96. The totals of count metrics sum over assignments. Entropies and distances are means. `late` means rounds 9–12 and `post` means 10–12. `repeat_gain` requires novelty at round 9 and again later. `strong` requires novelty in each four-round block and at least three sensible answers in the final block. A contrast like `r_stop-all` means stopped minus uninterrupted within the family. The suffix `-paradox_effect` subtracts the corresponding paradox effect. Each metric array gives the estimate followed by the 95% endpoints and then the 97.5% endpoints. The wider intervals were specified for the two primary comparisons only. The paired question bootstrap uses seed 20261220 and resamples within each set. Late sensible counts per path divide by four to obtain shares.
- `compare_controls.py` checks both directions of mechanism overlap, with and without weak mentions. `sensitivity.py` assesses similarly worded answers with conflicting grades, the number of distinct mechanisms over all four paths of each question, and subsets tied on early discoveries. Their results are in `data/overlap.json` and `data/sensitivity.json`. These analyses are exploratory.
- `explore.py` builds an offline viewer with all 13 schedules for each assignment. The three round-nine views compare paired answers on the same history. The plots in the full-path view use only the selected set of 12 questions. Hide judgments to read the proposals without the reader labels. The viewer requires no external scripts.

## Resample the added endings

Use the [pilot environment](../requirements-pilot.txt), with one BF16 CUDA GPU, the pinned Qwen3-4B revision, and the encoder whose hashes are listed in `../direction_switching/encoder.json`. The model cache is excluded. All sampling runs locally without training. The strict replication checks compare the device name with the previous study. The original run used a 32 GB RTX 5000 Ada and the CUDA 12.8 PyTorch wheel.

~~~bash
export CUDA_VISIBLE_DEVICES=GPU-REPLACE_WITH_LOCAL_UUID
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
MODEL=/path/to/Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c
MINI=/path/to/all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf
RUN=$(mktemp -d)
python3 -B sample_controls.py "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B verify_controls.py --data "$RUN" --model-dir "$MODEL" --encoder "$MINI"
python3 -B read_controls.py --data "$RUN" alerts
~~~

The sampler reads all inherited openings, interventions and controls from the two adjacent studies. Only missing continuations are sampled. The exact archived answers remain fixed. Use a fresh copy before changing the ratings. Numerical ties, software and hardware can change exact generations. Recode any changed packets before inspecting new treatment totals. Run `python3 -B analyze_controls.py --data "$RUN"` to write fresh summaries. The viewer and report read the adjacent data folder.
