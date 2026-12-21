# Experiments on conceptual exploration in Qwen3-4B

The studies ask when a language model reaches a different, sensible idea. Each study links to the detailed findings and examples. For offline interaction, download the HTML file and open it locally. The report on tone includes profanity and insults directed at the model.

[Read the ICML-format research draft](../papers/icml/main.pdf) · [Paper source and evidence map](../papers/icml/README.md) · [Reproduce its figures and tables](../papers/icml/analysis/README.md)

[Methods and replication](../contrib/concept_paths/README.md) · [Pilot scoring audit](../contrib/concept_paths/pilot/audit.csv)

| No. | Question or experiment | Illustrated report | Interactive viewer |
| ---: | :--- | :--- | :--- |
| 1 | [Single insertion in an unfinished answer](../contrib/concept_paths/RESULTS.md) | [PDF](Paradox-pilot-results.pdf) | [HTML](Reasoning-paths.html) |
| 2 | [Divergence over five follow-ups](../contrib/concept_paths/longitudinal/RESULTS.md) | [PDF](Longitudinal-results.pdf) | [HTML](Conversation-paths.html) |
| 3 | [Cue strength and changes of frame](../contrib/concept_paths/strength/RESULTS.md) | [PDF](Paradox-strength.pdf) | [HTML](Paradox-strength.html) |
| 4 | [Idea inventories and executable routes](../contrib/concept_paths/creative_trials/RESULTS.md) | [PDF](Creative-trials.pdf) | [HTML](Creative-trials.html) |
| 5 | [Demand versus work per case](../contrib/concept_paths/causal_redirect/RESULTS.md) | [PDF](Causal-redirect.pdf) | [HTML](Causal-redirect.html) |
| 6 | [Steering toward specific causes](../contrib/concept_paths/targeted_paradoxes/RESULTS.md) | [PDF](Targeted-paradoxes.pdf) | [HTML](Targeted-paradoxes.html) |
| 7 | [Label and connective controls](../contrib/concept_paths/mechanism_discovery/RESULTS.md) | [PDF](Mechanism-discovery.pdf) | [HTML](Mechanism-discovery.html) |
| 8 | [Topic discovery and token entropy](../contrib/concept_paths/repeated_injections/RESULTS.md) | [PDF](Repeated-injections.pdf) | [HTML](Repeated-injections.html) |
| 9 | [Acting on a repetition alarm](../contrib/concept_paths/adaptive_injections/RESULTS.md) | [PDF](Adaptive-injections.pdf) | [HTML](Adaptive-injections.html) |
| 10 | [Changing the cue at a repeat](../contrib/concept_paths/direction_switching/RESULTS.md) | [PDF](Direction-switching.pdf) | [HTML](Direction-switching.html) |
| 11 | [Explicit novelty requests and four cues](../contrib/concept_paths/novelty_cycles/RESULTS.md) | [PDF](Novelty-cycles.pdf) | [HTML](Novelty-cycles.html) |
| 12 | [Alternation and a delayed pause](../contrib/concept_paths/paradox_pauses/RESULTS.md) | [PDF](Paradox-pauses.pdf) | [HTML](Paradox-pauses.html) |
| 13 | [Pausing risk and temperature](../contrib/concept_paths/pause_controls/RESULTS.md) | [PDF](Pause-controls.pdf) | [HTML](Pause-controls.html) |
| 14 | [Five stopping points and six follow-ups](../contrib/concept_paths/pause_timing/RESULTS.md) | [PDF](Pause-timing.pdf) | [HTML](Pause-timing.html) |
| 15 | [Thirty rounds of repeated breaks](../contrib/concept_paths/pause_cycles/RESULTS.md) | [PDF](Pause-cycles.pdf) | [HTML](Pause-cycles.html) |
| 16 | [Profanity, emphasis and interpersonal tone](../contrib/concept_paths/tone_injections/RESULTS.md) | [PDF](Tone-and-novelty.pdf) | [HTML](Tone-and-novelty.html) |

The studies share prompts and observations. Later experiments often extend a saved history or reuse a comparison condition. Adding sample sizes across reports would double-count observations. The data and executable analyses sit next to each study's results.

## Five studies with an explicit novelty instruction

These five studies examine when a model offers a previously unmentioned, plausible explanation. Every round kept the instruction to use a different causal mechanism. A pause leaves the starting idea and all earlier public proposals in place. All five reports are exploratory supplements to the released project report.

### 1. Alternating paradox with ordinary instructed rounds

[Illustrated report](Paradox-pauses.pdf) · [Results, examples and sensitivity checks](../contrib/concept_paths/paradox_pauses/RESULTS.md) · [Replication instructions](../contrib/concept_paths/paradox_pauses/README.md)

On 48 paths covering 12 added questions, alternating from the first round yielded 20 new sensible mechanisms in rounds 9–12. Continuous paradox yielded 18 and the instruction alone 29. After eight consecutive paradox cues, pausing for four rounds yielded 38. Resuming on alternate rounds yielded 39. The earlier 12 questions showed the same two paused totals, but most of the gain there appeared immediately.

### 2. Pausing paradox, amplified risk or increased temperature

[Illustrated report](Pause-controls.pdf) · [Results, examples and sensitivity checks](../contrib/concept_paths/pause_controls/RESULTS.md) · [Replication instructions](../contrib/concept_paths/pause_controls/README.md)

The follow-up reuses both sets, with 96 paths per schedule. The four-round break added 36 discoveries after paradox, lost eight after amplified risk and added two after elevated temperature. The intervals for both controls include zero. Each column counts previously unseen plausible mechanisms across rounds 9–12.

| First eight rounds | Continue | Stop | Skip only round 9 | Resume on 10 and 12 |
| :--- | ---: | ---: | ---: | ---: |
| Paradox | 40 | 76 | 64 | 78 |
| Amplified risk | 51 | 43 | 49 | 50 |
| Higher temperature | 56 | 58 | 56 | 51 |

The immediate paradox effect accounted for 20 of the 24 extra discoveries after skipping just one round. Across all 12 rounds, paused paradox found 265 mechanisms and the instruction alone 264. The companion reports share data. The earlier paradox result motivated the follow-up, so these totals should be counted once. Both studies use one model and a single AI reader.

### 3. When to pause and how long the boost lasts

[Illustrated report](Pause-timing.pdf) · [Timing, duration and examples](../contrib/concept_paths/pause_timing/RESULTS.md) · [Replication instructions](../contrib/concept_paths/pause_timing/README.md)

The next study follows every break for six answers on the same 96 assignments. Changes below count additional plausible mechanisms relative to uninterrupted guidance within each condition. The first three outcome columns cover four answers. The last covers six. The four-answer result after eight is the same observation as in study 2.

| Pause after | Paradox | Amplified risk | Higher temperature | Paradox over six answers |
| :--- | ---: | ---: | ---: | ---: |
| 2 | +28 | +26 | −7 | +33 |
| 4 | +17 | +14 | −2 | +32 |
| 6 | +32 | +20 | +1 | +38 |
| 8 | +36 | −8 | +2 | +41 |
| 10 | +26 | +11 | −5 | +37 |

Across timings, the chance of a new sensible explanation rose by 11.7 and 8.3 percentage points on the first two answers after pausing paradox. The final two answers together showed a smaller, less certain gain. No timing clearly maximized the benefit or prolonged it. Amplified risk also benefited at early breaks. Cooling produced little consistent gain. No paused paradox schedule showed a clear advantage over the instruction alone in total discoveries from the start.

### 4. Repeating six or eight interventions followed by two ordinary rounds

[Illustrated report](Pause-cycles.pdf) · [Detailed findings and paired examples](../contrib/concept_paths/pause_cycles/RESULTS.md) · [Replication instructions](../contrib/concept_paths/pause_cycles/README.md)

This study kept the novelty instruction and all earlier proposals for 30 rounds. Each cycling schedule had 24 interventions and six ordinary rounds. The first two numeric columns count new plausible causes across 96 paths. The last three give the change from pausing for two rounds instead of continuing the intervention from the same history.

| Schedule | Rounds 21–30 | All 30 | Pause 1 | Pause 2 | Pause 3 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Instruction alone | 57 | 390 | — | — | — |
| Paradox 6+2 | 39 | 354 | +16 | +12 | 0 |
| Paradox 8+2 | 34 | 342 | +25 | +10 | +8 |
| Amplified risk 6+2 | 39 | 361 | +16 | +3 | +1 |
| Amplified risk 8+2 | 36 | 357 | 0 | +8 | +1 |
| Higher temperature 6+2 | 38 | 390 | +5 | −2 | +5 |
| Higher temperature 8+2 | 34 | 358 | −1 | −2 | 0 |

Across the two later 8+2 paradox breaks, pausing yielded 30 discoveries compared with 12 for continued guidance. In each paradox schedule only one path found a new cause at both later breaks. Neither schedule sustained a higher late discovery rate than the instruction alone or clearly surpassed the other interventions. Alternative grading weakened the evidence for the local 8+2 gain. The same 24 questions and first breaks reappear from study 3. Only the later breaks provide new paired observations.

### 5. Swearing, rude commands and insults before a paradox

[Illustrated report](Tone-and-novelty.pdf) · [Detailed findings and paired examples](../contrib/concept_paths/tone_injections/RESULTS.md) · [Replication instructions](../contrib/concept_paths/tone_injections/README.md)

After eight ordinary answers with the novelty instruction, the model received one intervention and then gave one ordinary follow-up. Each condition covered the same 96 histories from study 4. Counts below combine new plausible causes on both answers. The plain lead-in adds no causal claim. Instruction alone yielded 28 discoveries and higher intermediate temperature yielded 34.

| Tone | Paradox | Risk | Plain lead-in | Paradox − risk | Paradox − plain |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Neutral | 30 | 20 | 23 | +10 | +7 |
| Emphatic | 30 | 21 | 25 | +9 | +5 |
| Mild | 27 | 24 | 27 | +3 | 0 |
| Strong | 19 | 24 | 21 | −5 | −2 |
| Polite | 27 | 24 | 26 | +3 | +1 |
| Rude | 28 | 23 | 17 | +5 | +11 |
| Condescending | 22 | 24 | 32 | −2 | −10 |
| Demeaning | 29 | 33 | 24 | −4 | +5 |

Strong profanity yielded 11 fewer discoveries than paradox alone. The change was −0.115 per path with a simultaneous 95% interval of −0.281 to +0.052. Rudeness gave a different immediate cause on 37 of the 59 histories where both versions gave a sensible answer. Just two of those pairs offered two distinct new causes. No added remark showed a clear gain in total discoveries. A screen of generated text found no clear safety refusal. The findings use one model, two phrasings per marked tone and one AI reader.

## Rebuilding the illustrations

The first three studies use `illustrate.py` in their respective study directories with the evidence folder and a destination PDF as arguments. The evidence folders are `pilot`, `longitudinal/data` and `strength/data` relative to the [study root](../contrib/concept_paths/). They require ReportLab, pypdf and the system Lato and DejaVu fonts. Later studies document their renderers in the study folders. The HTML files contain the corresponding samples.
