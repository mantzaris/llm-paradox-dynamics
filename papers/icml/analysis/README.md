# When Does Steering a Language Model Yield a New Idea?

## What can be checked

This supplement starts at the level of scored, public proposals. It reproduces the five figures and ten tables of the paper, including the two-run analysis. It also includes foil answers, failed responses and the data for the whole-question bootstrap. Four linked studies supply the observations. Some branches share many answers, so do not sum array lengths to estimate independent sample size.

Python 3.12 with NumPy 2.2.3 is sufficient for the statistics and tables. The figures also use Matplotlib 3.10.0. Run from the extracted `analysis` directory. Enable assertions and use the pinned dependencies for an exact numerical check.

```sh
python3 -m pip install -r requirements.txt
python3 -B test_analysis.py
python3 -B reproduce.py --check
python3 -B tables.py regenerated/tables
python3 -B figures.py regenerated/figures
```

The last two commands read `results.json`. The check recomputes it in memory, including all bootstrap draws. To replace the JSON after modifying the analysis, run `python3 -B reproduce.py` without `--check`. The scripts need no network access after installation, no model weights and no GPU.

## Reading the evidence

Each gzipped UTF-8 JSON file contains a list of question blocks. Each block supplies `id`, `question`, the two starting ideas `a` and `b`, a common `opening`, the fine-to-broad mapping and a list of `paths`. Codes have meaning only within a question. Each path has an assigned start, a draw ID, an arm and ordered steps. Topic draw IDs are 0 and 1. The two sets of causal questions use 4 and 5 for `fresh` and 2 and 3 for `prior`. They are local labels, with no ranking of draws. The bank names reflect when the questions entered the series. Both banks were reused.

Each answer includes public `text`, primary `code`, a `name`, a `broad` group and `valid`. A valid answer may be an old idea. An invalid answer with an identifiable code still adds that code to the seen set. Code `x` is unidentifiable. The assigned starting category is in the set before the first answer. Each path earns one point only for a valid first mention of a previously unseen category. Do not reset the set at a pause, a block boundary or a branch.

Some steps add a sampling action, nearest-history distance, intermediate entropy or final entropy. Entropy is in bits per token. Topic paths preserve all 40 intermediate values. The other entropy summaries are per-answer means. At each guided topic step `probe` contains the strict winner-change indicator, probability below the old top-20 threshold, total variation and absolute entropy mismatch, in that order. The probe uses the unamplified harder cue at the same evolving prefix. In contrast, the entropy-matched path controls evolve on their own answers.

| File | How to interpret the records | Results and displays |
| --- | --- | --- |
| `data/ideas.json.gz` | 12 questions, 48 paths per policy, 8 rounds. The extra `fifth` and `greedy` lists name a source path. Reconstruct its first four proposals before scoring the new answer. The greedy list also contains a sustained-temperature comparison. | `topics`, Figure 2, Tables 1, 4 and 5 |
| `data/timing.json.gz` | 24 questions, 96 paths per policy. Continuous paths run 16 answers. A branch `p_6` has the same first six answers as `p_all` followed by six ordinary answers. Other cutoffs work the same way. | `timing`, Figures 1, 3 and 5, Tables 3, 6 and 7 |
| `data/cycles.json.gz` | Seven full schedules of 30 answers. Each suffix such as `p8_2` holds just two additional guided proposals from the onset of break two. Reattach the first 18 answers of `p8` before scoring it. | `cycles`, Figure 4, Tables 2, 8 and 9 |
| `data/tone.json.gz` | Each assignment has eight ordinary answers in `history` and 26 continuations of two answers each. Prepend the history separately to each continuation. | `tone`, Table 10 |

### Policy keys

- For topics, `base` uses ordinary drafting. `hot` changes its temperature. `match` tunes the no-cue temperature and `cue` tunes the single harder cue to the reversal entropy. `p` is reversal, `r` is risk with *while*, `rb` is risk with *because*, `once` applies reversal only once, `ask` requests a new theme and `both` adds reversal to the request.
- For cause searches, `plain` uses only the explicit request for a different cause. The prefixes `p`, `r` and `t` denote reversal, amplified risk and temperature. In the long schedules the number gives the length of the active block. A suffix 1, 2 or 3 marks the continued alternative at a specific break.
- For tone, `p` and `r` keep those meanings, `n` means a remark with just the lead-in and `hot` is the heated control. No tone is selected based on prior failure. The file contains generated language that may be offensive.

### Inference and checks

An interval vector is [estimate, pointwise lower, pointwise upper, simultaneous lower, simultaneous upper]. All intervals are on the per-path scale unless specified. `intervals` resamples complete questions within banks. Each call defines one family. The mean-lag family contains 18 contrasts. The paired schedule sets for late and total yield each have seven. The two-run family has six. See Appendix D for the formula. Estimates from the same question remain paired throughout. Rounding or reshuffling the bootstrap seed may change the last decimal of a percentile.

The `diagnostics` object reports [stays, switches, returns] for adjacent usable topics, fifth-answer results by prefix source, [same answer, later, absent, all exclusive] counts for cross-branch overlap, validity over answers 9–12, [new, valid repeat, invalid] in the last ten answers and the [active, paused] differences for reversal 8+2 versus instruction. In the overlap vector, “same answer” means a mention of the same category at the first follow-up, potentially with weak validity. The fourth value uses all six answers.

The two-run calculation uses twelve answers from each of two distinct draws for a given question and start. Compare sets of credited causes, average the two possible orders, then average the two starts. Replaying the same draw as both anchor and alternative would artificially favor different policies.

## Boundaries

The judgments are inherited from a single masked AI reading. The scripts check numerical scores and study structure. They cannot replicate or validate those judgments independently. They do not resample model generations. The early pilot screens, additional endings and alternative classifier mentioned in the prose come from separate archived studies and are outside these four extracts. Their results are contextual evidence. The small question sets, method selection and repeated use of existing records limit generalization.
