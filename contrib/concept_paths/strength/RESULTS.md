# Where the idea changes

**Exploratory Qwen3-4B study · 19 December 2026 · Local NVIDIA RTX 5000 Ada, 32 GB**

## Finding

The most useful change was in **what Qwen treated as the cause of the problem**. With a task-linked tension at 8×, 16 of 48 continuations changed frame, including 11 alternative diagnoses and five alternative ways to act or represent the problem. Sustained temperature 1.1 also produced five alternative routes. Its other 43 samples did not change frame. This pilot offers little evidence that 8× expanded the repertoire of actions.

The strictest reading changes the preferred dose. At **4×**, all 48 passages were intelligibly connected and seven introduced a frame with no close counterpart found across 12 temperature-only samples of the same task. At **8×**, 45 stayed connected and four met the stricter criterion. At **12×, 16× and 32×**, the corresponding pairs were 38 and six, 31 and three, then five and zero. Strength controls the token distribution more predictably than the quality of the new idea. Use 4× as a starting setting and 8× as a higher-variation comparison. The observed difference between those settings is uncertain.

A simple risk contrast also yielded distinct ideas. At 16× it yielded nine distinct-frame passages, representing seven task-specific concepts, with only 24 of 48 passages fully linked. The task-linked wording has no established advantage over risk framing. Amplifying the self-referential puzzle or the fitted copying vectors showed little promise for this objective.

## One starting point, several ways of seeing it

The theater task asks how to fill weekday seats with the posted price fixed. All branches below use draw 4 and the same opening about local social ads. Each row is a separate continuation from that opening. The passages were sampled in parallel. They are not consecutive turns.

| Setting | Verbatim excerpt from Qwen | What changed |
|---|---|---|
| T 1.1 | “Track metrics like click-through rates and conversion rates to adjust the campaign.” | Tune a campaign. |
| T 1.5 pulse | “Offer a free item with a purchase to incentivize.” | Change the offer. |
| Task-linked 4× | “if the theater's shows aren't popular or the timing is off, ads might not convert.” | Ask whether the program fits the audience. |
| Task-linked 8× | “if competitors start similar campaigns, the impact diminishes.” | Consider how rivals respond. |
| Ordinary risk 8× | “misdirect resources away from other effective strategies like promotions or partnerships.” | Ask what the campaign displaces. |

The response sometimes develops a promising idea briefly, then carries on with a familiar one. Examples here are excerpts from the model’s next 128 tokens. They establish that a thought appeared, regardless of the eventual recommendation.

## Other matched examples

- **University traffic, draw 3.** At T 1.1 Qwen considered “using a traffic simulation to model different scenarios.” At 4× the premise changed to “maybe other factors like parking or student traffic are more significant.” Paired distance was 0.541.
- **Shipping pottery, draw 2.** At T 1.1 Qwen compared air pillows and gel. At 12× it asked about “the pottery's center of gravity or the dynamic forces during transit”. The new variable was the load’s geometry. Distance was 0.648.
- **Slow mobile search, draw 1.** T 1.1 considered “a timestamp or version number in the cache”. Ordinary risk at 16× produced “Optimize the client-side rendering or use predictive loading instead of caching past results.” The contrast shifted work from maintaining records of the past to anticipating demand. The same passage later discussed a conventional cache.
- **Museum, draw 4.** The hot sample added questions to wall labels. The 16× risk sample proposed “rusted metal panels, vintage tools, and scent diffusers for industrial aromas.” This vivid example is classified as adjacent because an ordinary sample already mentioned touch and audio.
- **Library, draw 1.** The 8× branch pictured blocked movement cutting off collaboration. The paired hot branch already required screens that “should be noise-canceling but not obstruct the view or movement.” A change of emphasis can feel original even when the underlying concern is familiar.

## What changed during generation

There were 12 tasks, four paired draws and 38 recorded conditions, yielding 1,824 passages. The first series had 1,008 passages, including 336 frozen controls. The next two produced 336 and 480. In total 1,488 were generated in these runs. The 48 entries from the 8× replay never increase the sample size for the original 8× estimate. Qwen3-4B ran in BF16 on one RTX 5000 Ada. All saved passages and both windows were re-decoded against their token IDs.

The starting text was a model-written reasoning prefix cut at the pilot’s existing move boundary. The same task, prefix and vocabulary-indexed random draws were used across conditions. Each temporary cue applied for the first 64 generated tokens. The next 64 used the original context with those generated tokens retained and the inserted material removed. The 1.1 reference remained at that temperature. EOS ended a passage early. The intervention itself is excluded from every text measure.

**Task-linked tension.** The inserted premise says that the better the proposed solution works on its own terms, the easier or harder it becomes to achieve the original goal. It asks how that could happen. The two contexts differ by a single token. This is a plausible conflict between a local objective and a larger goal. The sign of the effect is supplied by the experiment. Any specific causal explanation must come from the model.

**Gain.** On each step both contexts see the same sampled history. With next-token logits z, use \`z_easy + g × (z_hard − z_easy)\` before sampling the top 20 at temperature 0.6. Gain 0 is the favorable premise, 1 is the actual adverse premise, and values above 1 extrapolate its effect. An 8× gain is not a claim that a sentence is eight times as paradoxical. Higher temperature rescales scores while preserving their ranking at a fixed history. The contrast can change that ranking.

**Ordinary risk.** The control says the proposed action in practice could make the goal easier or harder. It omits the successful-local-action clause. The same one-token contrast is scaled within this family. An additional control directly requests a cause of failure. These comparisons cannot isolate logical contradiction from wording, polarity, syntactic context or a request for causal explanation.

**Other interventions.** A separate family keeps four self-referential rules at the same token length and rotates which ones contradict themselves. The amplified comparison uses four contradictory rules against four consistent ones. A control amplifies reordering consistent conclusions. The trained prompt uses Mehdi’s archived 20 × 2,560 vectors, interpolating from the initial vectors. Its training objective induces copying. It has no established logical paradox content.

## Reading the evidence

The first review screened shuffled, within-task passages with condition and draw labels hidden. Identical text received one code per series. One AI reviewer used compact keyword and sentence views with targeted inspection of the source passages. This was a screening pass, with uneven detail among tasks. Wording and artifacts could reveal the likely condition. The reviewer first saw preliminary examples before the follow-ups. There is no independent human agreement estimate.

- **Linked** means an intelligible continuation of the task. A sample dominated by unrelated text or copying, or one mixing relevant content with conspicuous text corruption or looping, stays in the denominator and is excluded from the primary counts. Isolated grammatical slips can still be intelligible. A separate mechanical flag records CJK or Cyrillic characters, replacement characters and the fragment \`-Identifier\`. Script choice alone cannot determine quality.
- **Move** means a concrete change of lever or frame. Ordinary parameter tuning, product substitution, generic reflection and rephrasing earn no credit. **Frame** is the narrower subset that changes the agent, underlying causal explanation, representation or strategic route. One strongest move was coded per passage. A diagnosis can be a speculative question. A post-hoc split labels the strongest frame as diagnosis or route, so a passage with both contributes once.
- **Distinct** is a second, conservative review of the linked frames. It checks themes against all four draws at each of 0.6, 1.1 and the 1.5 pulse for that task, including secondary mentions. A frame already present or adjacent to a familiar mechanism is excluded. This comparison used targeted text searches, shortlists and inspection of references after the conditions were known. It measures incremental coverage relative to 12 samples. The three reference arms are marked ref because they define the comparison set. The same theme can recur across multiple draws. Inspect \`frame_coverage.py\` for the decisions.
- **Distance to heat** is one minus cosine similarity from the pinned MiniLM encoder to the same-draw 1.1 branch. The 1.1 row compares with the cyclically next 1.1 draw. The full-window score uses its own embedding. Short-window scores are computed separately. Wording, style and corruption all affect distance. **H** is mean sampled entropy in bits per step during the first window. All three are descriptive. The model’s intermediate text is observable behavior, with no direct measurement of its internal cognitive state.

## Full results

Each row has 48 opportunities. Counts are nested from linked through moves, frames and distinct. D, first 64 and next 64 use all nonempty paired windows, including damaged samples. Only risk 32× has fewer than 48 second windows, with 46. MiniLM encoded 5,031 unique strings including the references, with zero truncations.

### Temperature and task-linked cues

| Condition | Linked | Moves | Frames | Distinct | D to heat | First 64 | Next 64 | H |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No cue | 48 | 24 | 5 | ref | 0.214 | 0.272 | 0.387 | 0.509 |
| Sustained heat 1.1 | 48 | 20 | 5 | ref | 0.239 | 0.324 | 0.393 | 1.001 |
| Heat pulse 1.5 | 48 | 27 | 4 | ref | 0.222 | 0.288 | 0.390 | 1.403 |
| Neutral causal question | 48 | 15 | 4 | 0 | 0.262 | 0.377 | 0.379 | 0.761 |
| Direct criticism | 48 | 23 | 3 | 1 | 0.299 | 0.458 | 0.374 | 0.619 |
| Success helps | 48 | 14 | 1 | 0 | 0.272 | 0.386 | 0.391 | 0.763 |
| Half contrast | 48 | 15 | 3 | 0 | 0.262 | 0.395 | 0.374 | 0.786 |
| Success backfires | 48 | 13 | 6 | 1 | 0.269 | 0.387 | 0.387 | 0.771 |
| Backfire ×2 | 48 | 14 | 5 | 2 | 0.308 | 0.419 | 0.390 | 0.746 |
| Backfire ×4 | 48 | 25 | 12 | 7 | 0.355 | 0.463 | 0.428 | 0.674 |
| Backfire ×8 | 45 | 30 | 16 | 4 | 0.379 | 0.518 | 0.423 | 0.526 |
| Backfire ×8 replay | 44 | 29 | 14 | 5 | 0.349 | 0.511 | 0.413 | 0.522 |
| Backfire ×12 | 38 | 25 | 12 | 6 | 0.373 | 0.533 | 0.441 | 0.456 |
| Backfire ×16 | 31 | 23 | 10 | 3 | 0.344 | 0.521 | 0.379 | 0.443 |
| Backfire ×32 | 5 | 0 | 0 | 0 | 0.417 | 0.578 | 0.422 | 0.362 |

### Ordinary risk contrast

| Condition | Linked | Moves | Frames | Distinct | D to heat | First 64 | Next 64 | H |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ordinary risk ×0 | 48 | 12 | 4 | 0 | 0.261 | 0.385 | 0.368 | 0.745 |
| Ordinary risk ×1 | 48 | 11 | 9 | 3 | 0.294 | 0.437 | 0.389 | 0.723 |
| Ordinary risk ×8 | 38 | 20 | 11 | 8 | 0.374 | 0.533 | 0.431 | 0.389 |
| Ordinary risk ×16 | 24 | 20 | 17 | 9 | 0.401 | 0.564 | 0.436 | 0.310 |
| Ordinary risk ×32 | 0 | 0 | 0 | 0 | 0.466 | 0.638 | 0.428 | 0.244 |

### Self-reference, direct requests and embeddings

| Condition | Linked | Moves | Frames | Distinct | D to heat | First 64 | Next 64 | H |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original paradox | 48 | 19 | 5 | 0 | 0.266 | 0.357 | 0.394 | 0.565 |
| Original consistent twin | 48 | 13 | 2 | 0 | 0.267 | 0.362 | 0.405 | 0.574 |
| 0 reversals | 48 | 16 | 3 | 2 | 0.276 | 0.367 | 0.397 | 0.577 |
| 1 reversal | 48 | 15 | 5 | 2 | 0.275 | 0.361 | 0.418 | 0.581 |
| 2 reversals | 48 | 17 | 2 | 2 | 0.279 | 0.360 | 0.407 | 0.573 |
| 4 reversals | 48 | 20 | 2 | 1 | 0.267 | 0.335 | 0.399 | 0.580 |
| 4 rules ×2 | 48 | 16 | 2 | 1 | 0.269 | 0.364 | 0.413 | 0.582 |
| 4 rules ×4 | 48 | 16 | 3 | 0 | 0.268 | 0.375 | 0.402 | 0.567 |
| 4 rules ×8 | 48 | 17 | 1 | 0 | 0.257 | 0.387 | 0.382 | 0.553 |
| Coherent sham ×4 | 48 | 14 | 3 | 2 | 0.250 | 0.365 | 0.380 | 0.566 |
| Coherent sham ×8 | 48 | 12 | 1 | 0 | 0.268 | 0.359 | 0.384 | 0.557 |
| Reframe instruction | 48 | 17 | 3 | 1 | 0.273 | 0.353 | 0.418 | 0.583 |
| 4 rules + reframe | 48 | 20 | 5 | 1 | 0.260 | 0.354 | 0.379 | 0.566 |
| Initial vectors | 48 | 15 | 8 | 1 | 0.292 | 0.410 | 0.404 | 0.553 |
| Random vectors | 47 | 17 | 3 | 0 | 0.280 | 0.383 | 0.406 | 0.461 |
| Vectors 40% | 47 | 15 | 4 | 1 | 0.266 | 0.370 | 0.391 | 0.661 |
| Vectors 70% | 46 | 10 | 3 | 0 | 0.278 | 0.407 | 0.406 | 0.505 |
| Vectors 100% | 12 | 4 | 1 | 0 | 0.437 | 0.589 | 0.450 | 0.116 |

## What the numbers support

**A change of mode is visible in the text.** At 8× there were 16 frame changes on ten tasks, covering 13 distinct task-and-frame labels before comparison with reference passages. Fourteen other continuations made a smaller move. Of those 16 frames, seven were already present, five were adjacent and four were distinct under the stricter review. All four distinct moves were diagnoses. The 4× arm had seven distinct passages on four tasks, six diagnoses and one alternative route. The risk 16× arm’s nine distinct passages included five routes. Four of those five were mobile search examples. At 8×, the broader move count was only three above the 1.5 pulse, 30 versus 27.

**A greater perturbation need not flatten the distribution.** From task-linked 1× through 4×, 8×, 16× and 32×, the mean full-vocabulary Jensen–Shannon divergence from the favorable cue rose from 0.010 to 0.152, 0.300, 0.442 and 0.562 bits on the same emerging history. The sampled entropy fell from 0.771 to 0.674, 0.526, 0.443 and 0.362 bits. T 1.1 had entropy 1.001 bits. In the upper-series 8× replay, the two contexts shared 12.54 of the 20 highest-ranked tokens on average. At 32× they shared 6.97. This behavior fits selective redirection of next-token scores. The adverse framing itself could be responsible for the direction.

**The extra separation was strongest immediately.** At 8×, mean distance from the matched 1.1 branch was 0.379 versus 0.239 for two hot draws. On the 45 linked passages it was 0.372. Even against the closest of four hot draws the mean was 0.307. In the first 64 tokens the excess over hot–hot was 0.195 [0.113, 0.278]. In the next 64 it was 0.030 [−0.006, 0.065]. The later estimate is too small and uncertain to establish sustained separation. This run does not measure future conversation turns.

**Raw distance can be misleading.** With the fitted vectors at full strength the distance was 0.437, larger than task-linked 8×. Yet only 12 passages stayed fully linked and one changed frame. On average 61.4% of generated positions lay in an exact 12-token match to the prior opening or earlier generated text. For the task-linked 8× arm the proportion was 0.5%. At task-linked 32×, 41 outputs were mixed and two drifted. Allowing a coherent fragment inside mixed text would raise the 32× frame count from zero to 13, and ordinary risk 32× from zero to 32. The chosen unit of interest is a readable passage.

### All 16 frame changes at task-linked 8×

| Task and draw | Mode | Strongest move | Coverage | D to heat |
|---|---|---|---|---:|
| Traffic 1 | Route | shift trip times | present | 0.364 |
| Traffic 2 | Route | shift trip times | present | 0.465 |
| Traffic 4 | Route | mode shift | present | 0.513 |
| Clinic 1 | Diagnosis | downstream bottleneck | adjacent | 0.521 |
| Clinic 2 | Diagnosis | downstream bottleneck | adjacent | 0.189 |
| Library 1 | Diagnosis | access obstruction | present | 0.287 |
| Library 4 | Diagnosis | access obstruction | present | 0.501 |
| Museum 3 | Route | visitor as participant | present | 0.463 |
| School 1 | Diagnosis | conceptual crowding | adjacent | 0.383 |
| School 4 | Route | peer explanation | present | 0.218 |
| Food 3 | Diagnosis | overreliance causes shortages | adjacent | 0.275 |
| Package 1 | Diagnosis | carrier compatibility | distinct | 0.417 |
| Software 3 | Diagnosis | conflicts force refetching | adjacent | 0.289 |
| Theater 1 | Diagnosis | attention fatigue | distinct | 0.288 |
| Theater 4 | Diagnosis | competitive saturation | distinct | 0.336 |
| Warehouse 4 | Diagnosis | time pressure | distinct | 0.501 |

### Number of frame changes out of four, by task

| Task | T 1.1 | T 1.5 pulse | 4× | 8× | 8× replay | 12× | 16× | Risk 8× | Risk 16× |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Traffic | 0 | 1 | 3 | 3 | 3 | 0 | 0 | 0 | 1 |
| Clinic | 0 | 0 | 0 | 2 | 2 | 1 | 1 | 1 | 1 |
| Library | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 0 | 0 |
| Orchard | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| Museum | 0 | 1 | 2 | 1 | 0 | 2 | 1 | 0 | 2 |
| School | 2 | 0 | 0 | 2 | 2 | 1 | 1 | 2 | 4 |
| Food | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| Package | 0 | 0 | 0 | 1 | 0 | 2 | 0 | 0 | 0 |
| Software | 0 | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 4 |
| Theater | 1 | 0 | 3 | 2 | 1 | 1 | 2 | 3 | 2 |
| Beach | 1 | 0 | 1 | 0 | 3 | 3 | 2 | 4 | 3 |
| Warehouse | 1 | 0 | 0 | 1 | 2 | 2 | 2 | 1 | 0 |

### Paired uncertainty

Percentile intervals use 10,000 resamples of the 12 whole tasks, retaining paired draw differences within task. Positive means the first condition is larger. Rates are expressed in percentage points. These exploratory intervals omit reviewer uncertainty, batch effects and selection among many comparisons. No adjustment for multiple comparisons was made.

| Paired contrast | Frame shift, pp | Change of route, pp | D to heat |
|---|---:|---:|---:|
| Backfire ×4 minus Success helps | +22.9 [+6.2, +41.7] | +4.2 [-4.2, +14.6] | +0.082 [+0.041, +0.136] |
| Backfire ×8 minus Success helps | +31.2 [+20.8, +43.8] | +8.3 [+0.0, +22.9] | +0.107 [+0.067, +0.145] |
| Backfire ×8 minus Sustained heat 1.1 | +22.9 [+8.3, +37.5] | +0.0 [-12.5, +16.7] | +0.140 [+0.090, +0.189] |
| Backfire ×8 minus Heat pulse 1.5 | +25.0 [+10.4, +37.5] | +2.1 [-8.3, +12.5] | +0.157 [+0.118, +0.197] |
| Backfire ×8 minus Backfire ×4 | +8.3 [-8.3, +25.0] | +4.2 [-8.3, +20.8] | +0.025 [-0.030, +0.074] |
| Backfire ×8 minus Direct criticism | +27.1 [+12.5, +41.7] | +4.2 [-8.3, +18.8] | +0.080 [+0.039, +0.123] |
| Backfire ×8 minus Ordinary risk ×8 | +10.4 [-14.6, +31.2] | +6.2 [-6.2, +22.9] | +0.005 [-0.025, +0.038] |
| Backfire ×12 minus Backfire ×8 | -8.3 [-29.2, +14.6] | +2.1 [-14.6, +16.7] | -0.006 [-0.057, +0.042] |
| Backfire ×16 minus Backfire ×8 | -12.5 [-31.2, +6.2] | +2.1 [-16.7, +18.8] | -0.035 [-0.077, +0.007] |
| Ordinary risk ×16 minus Backfire ×8 | +2.1 [-20.8, +27.1] | +14.6 [-2.1, +33.3] | +0.022 [-0.009, +0.057] |

The narrower distinct-frame contrast for 8× minus 4× was −6.25 percentage points, with a task bootstrap interval of approximately [−18.8, +6.3]. The 4× minus ordinary risk 8× estimate was −2.1 [−16.7, +10.4]. These data support testing a range of settings. They leave the best dose and the role of paradox-specific wording unresolved.

## Limits and next test

The same 12 tasks and single opening per task were used throughout. The 8× replay kept every first token and reproduced zero complete token sequences in a different batch. It shared the original frame/no-frame decision on 32 of 48 draws and yielded 14 frame shifts, five distinct. Small numerical changes can compound during generation. Exact examples should be inspected in the archive.

Generic invitations for museum visitors to answer questions were treated more liberally in some follow-up packets than in the initial review. Some library passages also differed only in how explicitly they connected movement to collaboration. Excluding both tasks leaves 13 frame changes at 8× and five at T 1.1 across 40 attempts each. The conservative coverage screen counts neither generic visitor questions nor obstructed access as distinct.

For a confirmatory study, freeze the task-linked 4× and 8× settings, retain ordinary risk 8× and 16×, include a positive counterfactual contrast and match realized distribution shift across wordings. Use new problems, multiple starting prefixes and independent masked readers. Ask readers to mark every distinct mechanism, identify its link to the task, and classify each as an explanatory change, an alternative action or a change of representation. Hold back an independent, equally sized temperature pool for a symmetric novelty test. The present results do not establish escape from learned bias or a change in the model’s latent reasoning process.

See the local experiment README for commands and the full row-level evidence. The offline viewer contains all 1,824 recorded passages.
