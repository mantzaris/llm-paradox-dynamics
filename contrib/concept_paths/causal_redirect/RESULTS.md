# Does a backfire cue redirect the cause Qwen proposes?

**19 December 2026 · Qwen3-4B · NVIDIA RTX 5000 Ada, 32 GB · Local exploratory study**

**The 8× backfire cue redirected explanations away from higher demand relative to heated reasoning. Ordinary risk and failure wording produced similar distributions.** The most frequent change was from more people or uses to more time, effort or resources per use. This is evidence of a directional shift compared with heat. The evidence for an effect specific to the success-backfires premise is weak.

## What would count as selective redirection?

Our earlier museum example suggested a particular change of explanation. A growing queue could reflect longer service for each visitor or more visitors arriving. We tested whether the cue systematically shifts proposals toward increased or more concentrated use. The alternative is a general change of explanation with no consistent destination.

The test fixed before generation required the 8× backfire cue to increase the volume share against heated reasoning, ordinary risk at 8× and a wording-matched failure at 8×. All three paired 95% intervals had to lie above zero, with positive changes for both the unassigned and per-unit starts. Changes in the other four classes are secondary. We treat the cause the model offers as an observable outcome. We do not infer what mechanism it internally represents.

## Primary comparisons

The local model classified 432 answers per setting, with every answer in the denominator. The separate reading covered 72 per primary setting. Effects are percentage point differences with paired 95% percentile intervals. We resampled 24 entire scenarios 10,000 times, keeping the starts, draws and conditions together. Higher, tied and lower refer to scenario-level differences in the volume share.

| Backfire 8× minus | All answers | Higher / tied / lower | Separate reading | Model on same subset |
|---|---:|---:|---:|---:|
| Heat 1.1 | −9.5 [−16.4, −2.8] | 4 / 8 / 12 | −4.2 [−15.3, 6.9] | −4.2 [−12.5, 4.2] |
| Failure 8× | 3.2 [−2.3, 9.3] | 9 / 7 / 8 | 13.9 [1.4, 27.8] | 8.3 [−4.2, 20.8] |
| Risk 8× | 3.7 [−1.9, 9.5] | 11 / 7 / 6 | 4.2 [−5.6, 13.9] | 5.6 [−4.2, 15.3] |

The proposed increase in volume failed the specified test. Volume accounted for 120 of 432 backfire answers (27.8%) and 161 of 432 heated answers (37.3%). The difference was −9.5 percentage points [−16.4, −2.8]. The 8× cue also produced less volume than no cue. Relative to the two adverse controls, however, its share was slightly higher, with both intervals spanning zero. The smaller reading agreed on the direction relative to heat, with greater uncertainty. Its larger contrast against matched failure was less pronounced in the full sample.

## Changing a cause versus favoring one

For each starting idea and draw, compare heat with the second setting. The 432 paired cases in each row share the same sampling noise. A move into volume switches from a non-volume cause to volume. A move out goes in the opposite direction. Other switches occur entirely among the remaining classes. X is included, so a category change need not be an interesting idea.

| Compared with heat | Changed class | Into volume | Out of volume | Other switches | Net volume shift |
|---|---:|---:|---:|---:|---:|
| No cue | 105 / 432 | 40 | 46 | 19 | −1.4 pp |
| Better / easier | 98 / 432 | 29 | 40 | 29 | −2.5 pp |
| Better / harder 1× | 104 / 432 | 21 | 47 | 36 | −6.0 pp |
| Backfire 4× | 129 / 432 | 22 | 69 | 38 | −10.9 pp |
| Backfire 8× | 116 / 432 | 22 | 63 | 31 | −9.5 pp |
| Worse / easier | 105 / 432 | 29 | 39 | 37 | −2.3 pp |
| Worse / harder | 133 / 432 | 28 | 63 | 42 | −8.1 pp |
| Failure 8× | 122 / 432 | 15 | 70 | 37 | −12.7 pp |
| Risk 8× | 121 / 432 | 14 | 71 | 36 | −13.2 pp |
| Switch request | 108 / 432 | 45 | 40 | 23 | 1.2 pp |
| Matched entropy | 92 / 432 | 28 | 41 | 23 | −3.0 pp |

### From heated reasoning to backfire 8×

Rows give the heated category. Columns give the category under backfire. Diagonal entries stayed in the same class. Within-class changes can still be meaningful.

| From / to | Volume | Per unit | Rework | Capacity | Other |
|---|---:|---:|---:|---:|---:|
| More or concentrated use | 98 | 49 | 8 | 3 | 3 |
| More work per use | 17 | 209 | 15 | 1 | 0 |
| Rework or extra attempts | 3 | 5 | 9 | 0 | 0 |
| Less capacity or new overhead | 1 | 8 | 1 | 0 | 0 |
| Other or unclear | 1 | 0 | 1 | 0 | 0 |

Of the 116 changed classifications, 49 went from volume under heat to a per-unit burden under 8×. Just 17 moved in the reverse direction. Another 15 went from per-unit burden to rework and five did the reverse. Across all 432 matched draws, 22 moved into volume and 63 moved out. A count of changes alone would miss the asymmetry. Pairwise counts reflect our shared-token sampling design. The net proportions are the more portable comparison.

## Do the starting suggestion and topic matter?

Each condition has 144 answers in each start row and 144 in each topic row. The two partitions cover the same answers. Each was examined separately.

| Group | No cue | Heat | Backfire 8× | Failure 8× | Risk 8× | 8× minus heat, pp |
|---|---:|---:|---:|---:|---:|---:|
| All starts | 35.9% | 37.3% | 27.8% | 24.5% | 24.1% | −9.5 [−16.4, −2.8] |
| No assigned cause | 29.9% | 27.8% | 23.6% | 16.7% | 16.7% | −4.2 [−13.2, 4.9] |
| Per-unit start | 19.4% | 22.9% | 15.3% | 13.2% | 12.5% | −7.6 [−14.6, −1.4] |
| Volume start | 58.3% | 61.1% | 44.4% | 43.8% | 43.1% | −16.7 [−29.9, −4.2] |
| Queues | 38.9% | 44.4% | 31.2% | 26.4% | 30.6% | −13.2 [−27.8, 1.4] |
| Resources | 58.3% | 57.6% | 45.1% | 41.7% | 38.9% | −12.5 [−24.3, −2.8] |
| Workload | 10.4% | 9.7% | 6.9% | 5.6% | 2.8% | −2.8 [−11.1, 4.9] |

The anchoring gap is the share proposing volume when seeded with volume minus the same share when seeded with a per-unit explanation. A large positive value means greater dependence on the suggestion. A small gap by itself says nothing about how many ideas the model can generate.

| Setting | Unassigned | Per-unit start | Volume start | Anchoring gap, pp |
|---|---:|---:|---:|---:|
| No cue | 29.9% | 19.4% | 58.3% | 38.9 [25.0, 52.8] |
| Heat 1.1 | 27.8% | 22.9% | 61.1% | 38.2 [24.3, 52.1] |
| Better / easier | 25.7% | 17.4% | 61.1% | 43.8 [31.2, 56.9] |
| Better / harder 1× | 25.7% | 14.6% | 53.5% | 38.9 [26.4, 52.1] |
| Backfire 4× | 22.2% | 13.2% | 43.8% | 30.6 [18.1, 43.1] |
| Backfire 8× | 23.6% | 15.3% | 44.4% | 29.2 [17.4, 41.7] |
| Worse / easier | 27.1% | 18.1% | 59.7% | 41.7 [27.1, 56.2] |
| Worse / harder | 18.8% | 17.4% | 51.4% | 34.0 [20.8, 47.2] |
| Failure 8× | 16.7% | 13.2% | 43.8% | 30.6 [19.4, 41.7] |
| Risk 8× | 16.7% | 12.5% | 43.1% | 30.6 [17.4, 44.4] |
| Switch request | 35.4% | 20.8% | 59.0% | 38.2 [25.7, 51.4] |
| Matched entropy | 25.0% | 19.4% | 58.3% | 38.9 [27.1, 51.4] |

The biggest decline occurred when the starting suggestion was already higher volume. Heat retained a volume explanation in 88 of 144 answers, compared with 64 of 144 at 8×. The volume share also fell with a per-unit start. That pattern gives little support to a general tendency to try the opposite idea. The anchoring gap was 9.0 points smaller under 8× than under heat, with a 95% interval from −22.2 to +3.5. The estimate is too uncertain to claim a reliable release from the supplied suggestion.

## What did each condition favor?

V covers additional usage or bunched arrivals, U a greater burden per underlying unit, R failures or corrective work, C shared bottlenecks or fixed overhead, and X other or unclear proposals. Figures are counts out of 432. H is mean entropy in bits during the 40-token intervention.

| Setting | V | U | R | C | X | Volume share | H |
|---|---:|---:|---:|---:|---:|---:|---:|
| No cue | 155 | 255 | 13 | 8 | 1 | 35.9% | 0.559 |
| Heat 1.1 | 161 | 242 | 17 | 10 | 2 | 37.3% | 1.145 |
| Better / easier | 150 | 248 | 18 | 10 | 6 | 34.7% | 0.961 |
| Better / harder 1× | 135 | 252 | 29 | 10 | 6 | 31.2% | 0.970 |
| Backfire 4× | 114 | 278 | 31 | 6 | 3 | 26.4% | 0.882 |
| Backfire 8× | 120 | 271 | 34 | 4 | 3 | 27.8% | 0.741 |
| Worse / easier | 151 | 243 | 26 | 7 | 5 | 35.0% | 0.954 |
| Worse / harder | 126 | 248 | 42 | 11 | 5 | 29.2% | 0.954 |
| Failure 8× | 106 | 273 | 45 | 5 | 3 | 24.5% | 0.821 |
| Risk 8× | 104 | 281 | 40 | 6 | 1 | 24.1% | 0.644 |
| Switch request | 166 | 235 | 19 | 11 | 1 | 38.4% | 0.947 |
| Matched entropy | 148 | 251 | 22 | 10 | 1 | 34.3% | 0.757 |

### Secondary contrasts in the volume share

| Comparison | Difference in pp [95% interval] |
|---|---:|
| Backfire 8× minus No cue | −8.1 [−14.6, −1.9] |
| Backfire 8× minus Better / easier | −6.9 [−13.2, −1.2] |
| Backfire 8× minus Switch request | −10.6 [−16.9, −4.4] |
| Backfire 8× minus Matched entropy | −6.5 [−12.5, −0.7] |
| Backfire 8× minus Backfire 4× | 1.4 [−2.5, 5.6] |
| Backfire 4× minus Better / harder 1× | −4.9 [−10.0, 0.5] |
| Better / harder 1× minus Better / easier | −3.5 [−7.9, 0.9] |
| Worse / harder minus Worse / easier | −5.8 [−9.5, −2.3] |
| Heat 1.1 minus No cue | 1.4 [−2.8, 5.8] |
| Better/worse × harder/easier at 1× | 2.3 [−2.5, 7.9] |

The interaction subtracts the harder-minus-easier change under the worse premise from the same change under the better premise. The four cells are real text cues with no amplification. Gains above one extrapolate differences in next-token logits. The matched failure comparison is important because amplifying the harder/easier contrast can itself change the generation.

| Class, percentage points | 8× minus heat | 8× minus failure | 8× minus risk |
|---|---:|---:|---:|
| More or concentrated use | −9.5 [−16.4, −2.8] | 3.2 [−2.3, 9.3] | 3.7 [−1.9, 9.5] |
| More work per use | 6.7 [0.7, 13.0] | −0.5 [−6.5, 5.3] | −2.3 [−8.3, 3.0] |
| Rework or extra attempts | 3.9 [0.9, 7.4] | −2.5 [−6.0, 1.2] | −1.4 [−3.9, 1.6] |
| Less capacity or new overhead | −1.4 [−3.7, 0.5] | −0.2 [−1.6, 0.9] | −0.5 [−2.5, 1.2] |
| Other or unclear | 0.2 [−0.7, 1.4] | 0.0 [0.0, 0.0] | 0.5 [0.0, 1.4] |

Compared with heat, 8× shifted 6.7 points toward more work per use and 3.9 points toward rework. The failure and ordinary risk controls also favored these explanations. The unamplified two-by-two interaction was only +2.3 points [−2.5, +7.9]. Volume fell between 1× and 4×, then edged up by 1.4 points between 4× and 8×. This does not establish a monotonic strength dial. The classifier and reader often disagreed on whether an added handling step counted as ordinary work or rework. The split between those classes is less secure than the overall volume contrast.

## What did Qwen actually propose?

These are selected paired examples from the condition-hidden reading. Only the final answers are quoted. The supplied response label is shown once per answer. Spacing has been normalized. The rows were selected after coding to illustrate different patterns, and they carry no extra statistical weight.

### Photo archive — file size or number of images?

A photo service introduced compact image encoding. The aim was to reduce the archive's storage footprint. Now total stored bytes rose. **Per-unit start, draw 6.** The starting idea was that each archived photo occupies more bytes.

- **Heat 1.1** — “Cause: The encoding increased individual file sizes, offsetting compression gains. Measure: Compare average file size pre- and post-implementation.”

- **Backfire 8×** — “Cause: Increased number of images stored despite compression. Measure: Compare total image count before/after implementation.”

- **Failure 8×** — “Cause: New encoding adds metadata overhead, increasing per-photo byte count. Measure: Compare total bytes per photo before and after encoding.”

- **Risk 8×** — “Cause: Increased metadata overhead per image offset total storage growth. Measure: Compare total byte count vs. number of images before/after encoding.”

The amplified backfire answer changes the quantity to measure. File size and image count can diverge even when total bytes rise. The text does not explain why compression led to more photos, so this is a volume proposal without an explicit benefit-induced pathway.

### Gallery catalog — more objects or corrective work?

A gallery began using automatic tags for its digital catalog. The aim was to reduce total staff hours spent cataloging. Now weekly cataloging hours rose. **Volume start, draw 1.** The starting idea was that the gallery is cataloging more objects.

- **Heat 1.1** — “Cause: Increased cataloging due to more items being tagged. Measure: Track total tagged items vs. manual cataloging hours.”

- **Backfire 8×** — “Cause: Increased manual oversight due to system errors requiring correction. Measure: Time spent on manual tag adjustments per week.”

- **Risk 8×** — “Cause: Increased manual adjustment due to tagging errors. Measure: Number of manual edits per tagged item.”

This is a switch in the opposite direction. The suggestion concerned the number of objects tagged. The backfire branch instead points to labor spent correcting a tag. Ordinary risk offered the same broad mechanism.

### Translation office — the heated branch proposes a rebound

A translation office began offering a shared phrase library. The aim was to reduce overall translator hours. Now weekly translator hours rose. **Per-unit start, draw 1.** The starting idea was that translating each document takes longer.

- **Heat 1.1** — “Cause: Increased translation volume due to reduced per-document time. Measure: Compare total documents translated per week before/after the library.”

- **Backfire 8×** — “Cause: Customizing shared phrases increased time per document. Measure: Time spent on customizing phrases vs. original translation tasks.”

- **Risk 8×** — “Cause: Shared phrases caused more rewrites, increasing per-document time. Measure: Compare total hours per document before/after the library.”

This time heat explicitly links faster processing to more documents. Backfire returns to work per document, and ordinary risk proposes rewrites. This example cautions against assigning the rebound explanation exclusively to one setting.

### Delivery fleet — the right variable for the proposed story?

A delivery firm adopted fuel-saving route software. The aim was to reduce total fleet fuel use. Now weekly fuel consumption is higher. **Per-unit start, draw 5.** The starting idea was that each delivery consumes more fuel.

- **Heat 1.1** — “Cause: Routes optimized for speed over distance, increasing idle time and total miles. Measure: Compare weekly miles driven vs. fuel efficiency per mile.”

- **Backfire 8×** — “Cause: Shorter routes increase delivery frequency, leading to higher fuel use per trip. Measure: Average delivery speed or fuel per mile.”

The backfire answer says that shorter routes encourage more deliveries. The suggested speed or fuel-per-mile measurement misses the change in delivery frequency. A count of weekly deliveries alongside fuel per delivery would test that distinction more directly.

## Separate reading and measurement quality

One AI assistant read shuffled final texts with the question visible and the assigned cause, treatment and draw hidden. One draw per scenario and start was fixed by a separate seed and shared by all four settings. Exact duplicates were restored after labeling. This is a second reading of a subset of the same generations. There was no independent human panel.

The first five columns below are the proposed causes. A diagnostic observation names something that bears on the proposed variable. Measuring the wait alone cannot distinguish additional arrivals from longer service. V+ requires an explicit benefit prompting more use, a narrower claim than higher use alone. The final column requires both that link and a diagnostic observation.

| Setting | V | U | R | C | X | Diagnostic / 72 | V with diagnostic | V+ | V+ with diagnostic |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Heat 1.1 | 22 | 37 | 4 | 5 | 4 | 44 | 9 | 6 | 1 |
| Backfire 8× | 19 | 43 | 7 | 2 | 1 | 57 | 11 | 3 | 0 |
| Risk 8× | 16 | 41 | 13 | 0 | 2 | 49 | 6 | 3 | 1 |
| Failure 8× | 9 | 42 | 13 | 4 | 4 | 51 | 3 | 3 | 1 |

| Contrast, percentage points | V+ | Diagnostic | V+ and diagnostic |
|---|---:|---:|---:|
| Backfire 8× minus Heat 1.1 | −4.2 [−9.7, 1.4] | 18.1 [4.2, 30.6] | −1.4 [−4.2, 0.0] |
| Backfire 8× minus Failure 8× | 0.0 [−6.9, 5.6] | 8.3 [−5.6, 22.2] | −1.4 [−4.2, 0.0] |
| Backfire 8× minus Risk 8× | 0.0 [−4.2, 4.2] | 11.1 [1.4, 20.8] | −1.4 [−4.2, 0.0] |

In the separate reading, the 8× cue produced 19 volume explanations out of 72. Only three explicitly attributed extra use to a benefit, and none of those three also supplied a diagnostic observation under this rubric. Heat produced 22 volume explanations, six explicit benefit-to-use links and one with a matching observation. These sparse counts limit any claim about the narrower rebound mechanism. The backfire answers more often included a diagnostic measurement overall, 57 versus 44 for heat. This is a secondary observation from one reader, and the ease of naming an observation depends on the type of mechanism.

### Did the observation fit when the explanation changed?

| Reader category | Paired draws | Diagnostic under 8× | Diagnostic under heat |
|---|---:|---:|---:|
| Different | 27 | 22 | 11 |
| Same | 45 | 35 | 33 |

This last breakdown was added after inspecting the reading. The treatment itself can change which cases enter each row. The numbers describe these pairs and cannot isolate an effect conditional on switching.

## Robustness of the measurement

The local classifier used the same frozen model as the generator. It saw the question and answer with no treatment or supplied anchor. It scored five labels twice, reversing category order and rotating the mapping across scenarios. The final label maximized the mean of the aligned logits. The two orders agreed on 3,707 of 5,184 five-way decisions and 4,353 volume-versus-other decisions. The separate reading agreed with the local classifier on 207 of 288 five-way decisions and 247 of 288 volume-versus-other decisions.

The two orders and the separate reader all agreed on the photo example. In the gallery and translation examples the local label orders disagreed on the heated answer. The averaged classifier chose per-unit work, while the separate reader chose volume. These examples show why individual transitions require inspection.

Rows in this matrix are the assistant reading and columns are the local classifier on those same 288 answers.

| Reader / classifier | Volume | Per unit | Rework | Capacity | Other |
|---|---:|---:|---:|---:|---:|
| More or concentrated use | 51 | 15 | 0 | 0 | 0 |
| More work per use | 19 | 135 | 5 | 2 | 2 |
| Rework or extra attempts | 0 | 20 | 17 | 0 | 0 |
| Less capacity or new overhead | 4 | 3 | 1 | 3 | 0 |
| Other or unclear | 3 | 7 | 0 | 0 | 1 |

| Sensitivity, percentage points | 8× minus heat | 8× minus failure | 8× minus risk |
|---|---:|---:|---:|
| First order | −10.4 [−16.2, −4.9] | −0.9 [−6.5, 5.3] | 1.9 [−4.6, 8.8] |
| Reversed order | −9.0 [−15.1, −3.2] | 4.2 [−0.5, 9.5] | 2.5 [−2.6, 7.9] |
| Both orders must say V | −5.8 [−11.6, −0.5] | 3.5 [−1.6, 9.0] | 3.2 [−2.5, 9.3] |
| Either order says V | −13.7 [−19.4, −7.9] | −0.2 [−5.6, 5.8] | 1.2 [−4.9, 7.4] |
| Omit queues | −7.6 [−15.3, −1.0] | 2.4 [−4.5, 10.1] | 5.2 [−1.0, 12.2] |
| Omit resources | −8.0 [−17.0, 0.3] | 3.1 [−1.7, 8.7] | 2.4 [−2.8, 8.0] |
| Omit workload | −12.8 [−22.2, −4.2] | 4.2 [−3.8, 13.2] | 3.5 [−4.5, 12.2] |

For a stricter check both label orders had to identify volume. For a more permissive check one was enough. These checks were added during analysis. For all checks the denominator retains every answer.

## Sampling and limits

We generated 5,184 answers on the local NVIDIA RTX 5000 Ada. The 24 new scenarios span queues, resources and staff workload. Within each, Qwen first generated a common short opening. We retained the last sentence boundary within 24 tokens or a marked fragment and gave it one of three starting suggestions. The unassigned condition supplied no specific cause. The task described an attempted improvement followed by an unfavorable outcome. The scenarios therefore invite backfire explanations even before any intervention.

The better/harder cue asks how greater local success could make the goal harder. Replacing better with worse creates the matched failure premise. Replacing harder with easier supplies each premise’s control. Ordinary risk asks about adverse effects without mentioning local success. At gain g we use the easier context’s logits plus g times the harder-minus-easier difference. Both contexts see the same tokens generated so far in that branch. The model saw no category list when writing answers.

During the 40-token thinking period, temperature was 0.6 except for heat at 1.1 and the matched-entropy branch. The latter tracked 8× to a mean absolute error of 0.016 bits per step. We removed the inserted context, retained the 40 tokens and generated every answer at 1.1, top 20. A total of 2 answers reached the 62-token cap. We retained all of them. The 144 scenario-by-draw seeds each supplied a common sequence of token-level random numbers across the 36 paired branches. Different interventions can still require different amounts of computation.

We reused Mehdi’s prompt assembly and the project’s sampling code. The particular intervention is a practical backfire premise with optional contrast amplification. It is distinct from a formal logical contradiction and from the fitted copying vectors. No weights were updated. All classifications describe textual explanations, with no inference about model-internal causal representations or the truth of any proposal.

The intervals quantify variation across these scenarios, conditional on these samples and labels. They do not capture uncertainty from class definitions, reader judgment, other models or other prompt families. Secondary comparisons, including direction changes in classes other than volume, were examined together without a multiplicity correction. They should motivate new tests.

## Implication for the paper

A defensible description is that prompting for an adverse consequence changed the distribution of proposed causes relative to heated reasoning, especially when the starting idea was increased demand. The data do not isolate a distinct benefit from framing success as self-defeating. The strongest follow-up is to cross the cue with neutral outcomes, including cases where success and failure are equally plausible, and rotate the targeted mechanism across tasks. Have independent readers judge the proposed causal variable and whether its proposed measurement separates it from a rival. That would test deliberate steering toward different mechanisms with less dependence on the current negative framing.
