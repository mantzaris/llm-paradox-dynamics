# Does a pause after eight rounds work for risk and temperature too?

**Qwen3-4B · 20 December 2026 · Local NVIDIA RTX 5000 Ada, 32 GB · 24 questions**

## Finding

**Neither control showed a comparable boost.** Across 96 matched paths per schedule, pausing paradox after eight rounds increased sensible first visits in rounds 9–12 from 40 to 76. Pausing amplified risk changed 51 to 43. Returning intermediate temperature from 1.5 to 0.6 changed 56 to 58. The estimated differences for both controls are small enough that their uncertainty intervals include zero. The two direct comparisons of pause effects favor paradox in this sample.

| Intervention for rounds 1–8 | Continue | Stop | Change | Per path and 95% interval | 97.5% interval for primary tests |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Paradox | 40 | 76 | +36 | +0.375 [+0.177, +0.573] | Historical comparison |
| Amplified risk | 51 | 43 | −8 | −0.083 [−0.250, +0.083] | [−0.271, +0.104] |
| Higher temperature | 56 | 58 | +2 | +0.021 [−0.125, +0.167] | [−0.135, +0.188] |

Each entry in Continue and Stop counts discoveries across 384 late answer positions. The comparison unit is the question. Each of 24 questions contributes two starts and two draws. A discovery is the first sensible explanation of a particular mechanism on that path. The same mechanism can earn credit on different paths.

**The clearest effect is when ideas appear.** Before the break, paradox had found 189 mechanisms and the instruction alone had found 216. Over the final four rounds, paused paradox gained 28 relative to the instruction alone. The twelve-round totals were **265 versus 264**, a difference of +0.010 [−0.427, +0.448] per path. The large increase over continuous paradox partly reflects how few discoveries that schedule made. Continuous temperature reached 284 and paused temperature 286 over all rounds. A larger response to switching does not establish the best overall search strategy.

### What the previous study showed

In the [previous pause experiment](../paradox_pauses/RESULTS.md), regular alternation from round one yielded 20 late first visits on 48 paths in set B, compared with 18 for continuous paradox and 29 for the instruction alone. A delayed break looked more promising. In set B, stopping after eight gave 38, and pausing then resuming on alternate rounds gave 39. In set A, the corresponding counts were also 38 and 39, against 22 for continuous paradox. Set A was the first four-cue study. Set B was introduced in the pause study. Both sets are reused here.

The paradox stop and resume outcomes were **already known** when the [follow-up plan](PROTOCOL.md) was written. This study adds the corresponding risk and temperature endings plus a single omitted intervention for each family. The combined paradox estimate is a benchmark from those same questions. It is subject to selection because the earlier late gain prompted this comparison.

## What changed on round nine?

All twelve rounds, including every pause, kept this request.

> Use a different causal mechanism from every idea listed so far, including the current idea.

Within each intervention, the branches have the identical opening, starting idea and eight public proposals at round 9. All keep the complete public history. A pause generates one more answer at ordinary settings. From round 10 onward each branch uses its own preceding answers. The first eight histories may differ **between** interventions.

| Ending | R9 | R10 | R11 | R12 | Purpose |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Continue | 9 | 10 | 11 | 12 | Uninterrupted comparison |
| Stop | – | – | – | – | Primary four-round break |
| Skip R9 only | – | 10 | 11 | 12 | Restore the original cue order |
| Resume alternate rounds | – | 9 | – | 10 | Repeat the earlier delayed schedule |

Numbers identify interventions in the sequence. A dash means ordinary instructed generation. Risk and paradox cycle four benefits twice before branching. Their ninth intervention would repeat the first benefit. Temperature interventions raise intermediate sampling temperature with no inserted phrase. For temperature, skip and resume share round 10 as well as round 9. The plain schedule uses ordinary generation on every round.

### Direct comparisons

| Contrast | Late new per path, 95% interval | R9, percentage points | R10–12 new per path | Late sensible, percentage points |
| :--- | ---: | ---: | ---: | ---: |
| Paradox · stop minus continue | +0.375 [+0.177, +0.573] | +20.8 [+11.5, +30.2] | +0.167 [0.000, +0.333] | +1.8 [−5.5, +9.4] |
| Amplified risk · stop minus continue | −0.083 [−0.250, +0.083] | 0.0 [−8.3, +7.3] | −0.083 [−0.240, +0.083] | −6.3 [−13.5, +0.5] |
| Higher temperature · stop minus continue | +0.021 [−0.125, +0.167] | +5.2 [−3.1, +14.6] | −0.031 [−0.156, +0.104] | +1.0 [−4.2, +6.3] |
| Risk effect minus paradox effect | −0.458 [−0.708, −0.208] | −20.8 [−34.4, −7.3] | −0.250 [−0.490, −0.021] | −8.1 [−18.0, +2.1] |
| Temperature effect minus paradox effect | −0.354 [−0.646, −0.063] | −15.6 [−28.1, −4.2] | −0.198 [−0.427, +0.042] | −0.8 [−6.8, +5.5] |
| Paused paradox minus instruction alone | +0.292 [+0.042, +0.542] | +19.8 [+8.3, +31.3] | +0.094 [−0.083, +0.271] | +2.3 [−5.7, +10.7] |

Each difference of effects subtracts the paradox stop-minus-continue difference from the corresponding control difference, matching the same question, start and draw. Both are below zero. This directly tests the gap between pause effects. The final row instead compares two different histories. The two primary tests are the risk and temperature changes in the opening table. Other uncertainty intervals are exploratory.

| Intervention | R9 only pause new | Only continue new | Both new | Neither new | Both sensible | Different causes when both sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox | 27 | 7 | 5 | 57 | 48 | 31 |
| Amplified risk | 8 | 8 | 3 | 77 | 55 | 31 |
| Higher temperature | 16 | 11 | 7 | 62 | 56 | 37 |

All three paused endings share the same ninth proposal within each family. This table counts each matched comparison once. For risk, the pause and continuation each found 11 new mechanisms. In 31 of the 55 pairs where both answers were sensible, the proposed causes differed. A switch can change the topic without increasing how often a new mechanism appears.

### What remained after round nine?

| Schedule | R9 | R10 | R11 | R12 | Late | R10–12 | Any after 9 | New at 9 and later | Late sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox · continuous | 12 | 9 | 12 | 7 | 40 | 28 | 25 | 4 | 62.2% |
| Paradox · stop | 32 | 14 | 20 | 10 | 76 | 44 | 34 | 18 | 64.1% |
| Paradox · skip R9 only | 32 | 12 | 11 | 9 | 64 | 32 | 26 | 12 | 64.8% |
| Paradox · resume alternate rounds | 32 | 12 | 21 | 13 | 78 | 46 | 39 | 17 | 66.1% |
| Amplified risk · continuous | 11 | 16 | 15 | 9 | 51 | 40 | 34 | 3 | 69.5% |
| Amplified risk · stop | 11 | 16 | 12 | 4 | 43 | 32 | 25 | 5 | 63.3% |
| Amplified risk · skip R9 only | 11 | 12 | 18 | 8 | 49 | 38 | 34 | 6 | 67.2% |
| Amplified risk · resume alternate rounds | 11 | 10 | 18 | 11 | 50 | 39 | 31 | 7 | 67.4% |
| Higher temperature · continuous | 18 | 13 | 15 | 10 | 56 | 38 | 34 | 7 | 65.6% |
| Higher temperature · stop | 23 | 7 | 16 | 12 | 58 | 35 | 30 | 8 | 66.7% |
| Higher temperature · skip R9 only | 23 | 11 | 11 | 11 | 56 | 33 | 28 | 7 | 63.8% |
| Higher temperature · resume alternate rounds | 23 | 11 | 11 | 6 | 51 | 28 | 25 | 8 | 66.1% |
| Instruction alone | 13 | 14 | 10 | 11 | 48 | 35 | 32 | 7 | 61.7% |

R9 through R12 count first visits. Any after 9 counts paths with at least one new mechanism in rounds 10–12. New at 9 and later requires both events on the same path. Both path counts are out of 96. Sensible shares include reasonable repeats and use 384 late positions.

- **Paradox.** The four-round pause added 20 discoveries at round 9 and 16 over the remaining three rounds. Of 96 paths, 18 found a new cause at the break and again afterward, up from 4. The single skip produced 64 discoveries, 24 above continuous. Only four of that gain came after round 9, +0.042 [−0.083, +0.177] per path. Immediate change accounts for most of the single-skip gain.
- **Risk.** The ninth-round net change was zero. The four-round pause lost eight discoveries afterward. The sensible share also fell from 69.5% to 63.3%. There is no clear delayed benefit.
- **Temperature.** The pause added five discoveries on round 9 and lost three afterward. The number of paths with a late discovery remained 45. One missed hot round left the total at 56.
- **Restarting.** Paradox resumption and stopping differed by +0.021 [−0.104, +0.156] late discoveries per path. The estimate for a single skipped paradox versus stopping throughout was −0.125 [−0.271, +0.021]. The data leave uncertainty about the ideal duration.

## Timing across question sets

| Set and intervention | R9 on → off | R10–12 on → off | Late on → off | Skip R9 | Resume | Stop effect per path, 95% interval |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Paradox | 3 → 19 | 19 → 19 | 22 → 38 | 31 | 39 | +0.333 [+0.042, +0.604] |
| A · Amplified risk | 4 → 5 | 22 → 14 | 26 → 19 | 25 | 28 | −0.146 [−0.354, +0.063] |
| A · Higher temperature | 12 → 15 | 15 → 13 | 27 → 28 | 30 | 29 | +0.021 [−0.146, +0.208] |
| B · Paradox | 9 → 13 | 9 → 25 | 18 → 38 | 33 | 39 | +0.417 [+0.167, +0.708] |
| B · Amplified risk | 7 → 6 | 18 → 18 | 25 → 24 | 24 | 22 | −0.021 [−0.271, +0.229] |
| B · Higher temperature | 6 → 8 | 23 → 22 | 29 → 30 | 26 | 22 | +0.021 [−0.188, +0.250] |

Set A comprises the 12 earlier questions, with 48 assignments. Set B contains the 12 added for the preceding pause experiment, also with 48 assignments. On set A, all 16 additional paradox discoveries came on round 9. On set B, 16 of the 20 additional discoveries came in rounds 10–12. The earlier result is consistent in direction but the time course differs. Risk was lower by seven and one. Temperature was higher by one in each set.

| Intervention | Paths won / tied / lost | Questions won / tied / lost | Range omitting one question |
| :--- | ---: | ---: | ---: |
| Paradox | 35 / 47 / 14 | 16 / 4 / 4 | +0.326 to +0.424 |
| Amplified risk | 19 / 52 / 25 | 6 / 9 / 9 | −0.130 to −0.043 |
| Higher temperature | 20 / 54 / 22 | 9 / 5 / 10 | −0.011 to +0.043 |

Wins compare stopping with continuing on late discoveries. The last column recalculates the overall per-path difference on 23 questions after dropping each in turn. It weights the remaining questions equally.

## Did the sequence keep exploring?

| Schedule | R1–4 | R5–8 | R9–12 | Total new | New per path | Any late | All windows | All + quality | Sensible overall |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox · continuous | 115 | 74 | 40 | 229 | 2.39 | 33 | 20 | 19 | 62.0% |
| Paradox · stop | 115 | 74 | 76 | 265 | 2.76 | 48 | 22 | 21 | 62.6% |
| Paradox · skip R9 only | 115 | 74 | 64 | 253 | 2.64 | 46 | 21 | 19 | 62.8% |
| Paradox · resume alternate rounds | 115 | 74 | 78 | 267 | 2.78 | 54 | 26 | 23 | 63.3% |
| Amplified risk · continuous | 125 | 82 | 51 | 258 | 2.69 | 42 | 26 | 26 | 65.1% |
| Amplified risk · stop | 125 | 82 | 43 | 250 | 2.60 | 31 | 21 | 20 | 63.0% |
| Amplified risk · skip R9 only | 125 | 82 | 49 | 256 | 2.67 | 39 | 23 | 19 | 64.3% |
| Amplified risk · resume alternate rounds | 125 | 82 | 50 | 257 | 2.68 | 35 | 19 | 15 | 64.4% |
| Higher temperature · continuous | 153 | 75 | 56 | 284 | 2.96 | 45 | 25 | 21 | 63.2% |
| Higher temperature · stop | 153 | 75 | 58 | 286 | 2.98 | 45 | 30 | 21 | 63.5% |
| Higher temperature · skip R9 only | 153 | 75 | 56 | 284 | 2.96 | 44 | 25 | 20 | 62.6% |
| Higher temperature · resume alternate rounds | 153 | 75 | 51 | 279 | 2.91 | 40 | 25 | 19 | 63.4% |
| Instruction alone | 134 | 82 | 48 | 264 | 2.75 | 38 | 26 | 22 | 62.4% |

The three path columns count paths out of 96. All windows requires at least one discovery in each of the three four-round windows. All + quality additionally requires three or four sensible late answers. A window contains 384 opportunities per schedule and a full run contains 1,152. The overall sensible share counts both new and previously seen plausible explanations.

Stopping paradox increased the number of paths with a late discovery from 33 to 48. Requiring sustained novelty and late quality reduced the difference to 19 versus 21. The instruction alone reached 22, and continuous risk reached 26. No broad claim that paradox improves sustained, sensible search follows from the late surge.

### Repetition, distance and entropy

| Schedule | Intermediate bits | Final bits | Distance | Sensible distance | Known cause | Stayed | Returned | Text repeated |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox · continuous | 0.885 | 0.759 | 0.132 | 0.143 | 199 | 104 | 61 | 67 |
| Paradox · stop | 0.710 | 0.854 | 0.154 | 0.171 | 170 | 63 | 80 | 43 |
| Paradox · skip R9 only | 0.840 | 0.787 | 0.142 | 0.153 | 185 | 80 | 76 | 62 |
| Paradox · resume alternate rounds | 0.807 | 0.813 | 0.144 | 0.156 | 176 | 73 | 77 | 57 |
| Amplified risk · continuous | 0.992 | 0.823 | 0.139 | 0.138 | 216 | 95 | 76 | 46 |
| Amplified risk · stop | 0.705 | 0.858 | 0.148 | 0.147 | 200 | 69 | 89 | 41 |
| Amplified risk · skip R9 only | 0.919 | 0.823 | 0.143 | 0.145 | 209 | 91 | 79 | 44 |
| Amplified risk · resume alternate rounds | 0.841 | 0.846 | 0.146 | 0.149 | 209 | 68 | 96 | 41 |
| Higher temperature · continuous | 2.032 | 0.902 | 0.165 | 0.174 | 196 | 61 | 93 | 39 |
| Higher temperature · stop | 0.708 | 0.847 | 0.150 | 0.156 | 198 | 65 | 85 | 47 |
| Higher temperature · skip R9 only | 1.709 | 0.880 | 0.153 | 0.163 | 189 | 65 | 81 | 46 |
| Higher temperature · resume alternate rounds | 1.369 | 0.856 | 0.149 | 0.157 | 203 | 74 | 81 | 45 |
| Instruction alone | 0.696 | 0.888 | 0.154 | 0.159 | 189 | 78 | 74 | 37 |

All columns cover rounds 9–12. Bits are mean token-level Shannon entropy on the actual top-20 distribution, averaged within each step first. Distance is one minus the highest MiniLM cosine similarity to the starting idea or any earlier answer. Sensible distance uses only sensible proposals. Known cause counts sensible first-visit failures. Stayed repeats the previous sensible cause. Returned switches from an immediately preceding sensible answer to a previously mentioned cause. A known cause can also follow an unclear answer. Text matches ignore case, punctuation and whitespace.

Pausing paradox reduced intermediate entropy by 0.175 bits per token and increased mean distance by +0.022 [+0.002, +0.048]. It also reduced adjacent stays from 104 to 63 and text repetitions from 67 to 43. At the same time returns to an earlier cause increased from 61 to 80. Pausing risk also reduced stays, from 95 to 69, while its late discovery count fell. **Breaking a run of repetition and finding a fresh mechanism are different outcomes.**

The three pauses produced very similar intermediate entropy, 0.705 to 0.710 bits. Lowering the temperature produced the largest entropy drop, 1.325 bits, and reduced mean distance by about 0.015. Its late novelty was almost unchanged. This pattern is compatible with an influence of the accumulated history. It cannot identify entropy as a causal mediator.

## Examples from public proposals

These examples were chosen after scoring. Draw numbers are local to each set. The two responses at round 9 for a given intervention always have the same prior text and draws. Later responses can have different histories. Only the public proposals are quoted.

### Bicycle repairs · set B, start B, draw 2

The question asks why free tune-ups could increase breakdowns. The starting cause was rushed mechanics missing faults. By round 8, the paradox sequence had already covered extra riding, excessive adjustment and risky riding. Continuous paradox found no new sensible cause in the last four rounds. Its last answer was “Over-tuned bikes develop new failure points from excessive adjustments, compensating for original issues and increasing breakdowns.”

| Round | Stop after eight paradoxes | Skip only the ninth paradox |
| :--- | ---: | ---: |
| 9 | “Cyclists misuse bikes for heavy loads, overwhelming components and causing breakdowns despite maintenance.” | Same answer |
| 10 | “Cyclists replace parts too frequently, introducing flaws that worsen performance and increase breakdowns.” | “Cyclists replace worn parts with cheaper, less durable alternatives, accelerating breakdowns.” |
| 11 | “Cyclists prioritize speed over maintenance, neglecting essential checks that exacerbate existing breakdowns.” | “Cyclists replace worn parts with cheaper, less durable alternatives, accelerating breakdowns.” |
| 12 | “Cyclists over-repair bikes, negating natural wear cycles and causing premature failure.” | “Free tune-ups lead to over-reliance on maintained bikes, reducing repairs and increasing breakdowns from neglectful usage.” |

Both endings introduced three causes. With guidance off, the model moved from heavy loads to faults introduced by repairs and then to skipped checks. Restoring the original cue order introduced cheap parts and eventually neglected upkeep. With that same start and draw, both risk and temperature had one discovery under continuous intervention and zero after stopping. Their first eight answers were different from the paradox history.

### News alerts · set B, start B, draw 1

At the break, continuing risk produced “Instant alerts create habituation, reducing readers' emotional engagement and memory retention.” The next answer was “Instant alerts divert attention to urgency, reducing readers' capacity for semantic encoding of news details.” Habituation and urgency were new on that path. With risk removed, the first answer was “Instant alerts create an information saturation state, diluting memory strength through repetitive exposure and reduced encoding focus.” The model had already discussed overload. It went on to repeat a distraction explanation twice in identical language. The late score was two with continued risk and zero when risk stopped.

### The controls sometimes open a different path

- **Delivery lockers, set A, B, draw 2.** Continuous risk gave “Vans operate longer shifts to maintain locker inventory, increasing total mileage through extended daily routes.” It had already covered replenishment. The pause gave “Vans travel to monitor locker status, increasing mileage for real-time adjustments.” The new cause was monitoring or servicing the lockers. At round 11 the model elaborated on servicing, which earned no second discovery.
- **Photo backup, set B, B, draw 2.** Continuous temperature gave “Cloud backups overwrite photos when users manually edit files on non-connected devices.” The next three proposals stayed on overwrites. Returning temperature to 0.6 gave “Cloud backups are disabled during app updates, leaving local photos vulnerable to accidental deletion.” A coverage gap was new, but the next three proposals returned to overwriting.
- **Support calls, set B, A, draw 2.** After lowering temperature, the model proposed anxiety, checking the automated solution and finally “Users may misinterpret self-service instructions, worsening issues and escalating to calls.” This last answer introduced a specific way the tool itself can generate demand for help. The paused path found three late causes and the continuous temperature path found one.

### The same explanation can follow several pauses

On the clothing returns question, set B, A, draw 2, all three paused histories produced a fatigue explanation at round 9.

| History | First answer on the pause | Late discoveries, continue → stop |
| :--- | ---: | ---: |
| Paradox | “Returns trigger customer fatigue, reducing long-term engagement with the store's loyalty incentives.” | 0 → 3 |
| Amplified risk | “Returns trigger customer fatigue, reducing long-term engagement and repeat visits.” | 0 → 2 |
| Higher temperature | “Returns trigger overbuying, causing customers to purchase less frequently to avoid return fatigue, reducing repeat engagement.” | 2 → 3 |

All three paths then proposed impulsive purchases at round 10. These are useful variations relative to each path’s history. They are also evidence against assigning exclusive ownership of an explanation to one intervention.

## How often was the new cause absent from the comparison path?

This supplementary analysis searches all twelve rounds of the matched alternative, including weak mentions and any later appearance. It checks both directions. The strictest column also excludes both supplied starts and anything mentioned on the matching instruction-only path. The counts are path-level discoveries. Two draws can discover the same mechanism.

| History | Late discoveries | Absent from counterpart | Absent and outside both starts | Also absent from instruction alone | Absent from counterpart in R10–12¹ |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Paradox · stop | 76 | 64 | 60 | 30 | 35 |
| Paradox · continue | 40 | 29 | 28 | 14 | 21 |
| Amplified risk · stop | 43 | 31 | 29 | 18 | 22 |
| Amplified risk · continue | 51 | 39 | 35 | 18 | 33 |
| Higher temperature · stop | 58 | 41 | 37 | 24 | 23 |
| Higher temperature · continue | 56 | 37 | 34 | 23 | 25 |

¹ The last column restricts the discovery to rounds 10–12. The search still covers the full other path.

Of 76 late discoveries with paradox off, 64 had no mention on the continuous counterpart. Thirty survived both the supplied-start and instruction-only exclusions. For uninterrupted paradox the reverse counts were 29 of 40 and 14. The strictest risk counts were 18 versus 18, and the temperature counts were 24 versus 23. The two branches can reach different explanations even when they produce the same number of discoveries.

A separate breadth check merges all four paths per question and counts each sensible question–mechanism pair once over the full twelve rounds. It removes both supplied starts. Continuous and paused paradox covered **129 and 142** such pairs, risk **137 and 134**, temperature **144 and 140**, and instruction alone **133**. Of the 142 for paused paradox, 11 were absent as sensible responses from the instruction alone and all eight risk and temperature schedules on that question. The analogous numbers were 8 for paused risk and 9 for paused temperature. The comparison sets have many more opportunities to produce each cause. These are finite-sample absences, with no evidence of impossibility for another sampler.

## Sensitivity and reader audit

| Schedule | Late | Broader causes | Exclude starts | ≤12 words | No cue phrase | Allow weak | Remove conflicts | Clean history |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox · continuous | 40 | 8 | 36 | 9 | 40 | 62 | 39 | 38 |
| Paradox · stop | 76 | 17 | 69 | 14 | 76 | 93 | 76 | 72 |
| Paradox · skip R9 only | 64 | 14 | 61 | 11 | 64 | 84 | 64 | 60 |
| Paradox · resume alternate rounds | 78 | 18 | 74 | 22 | 78 | 90 | 78 | 71 |
| Amplified risk · continuous | 51 | 15 | 45 | 15 | 51 | 72 | 51 | 45 |
| Amplified risk · stop | 43 | 14 | 39 | 8 | 43 | 74 | 41 | 35 |
| Amplified risk · skip R9 only | 49 | 17 | 45 | 12 | 49 | 77 | 47 | 44 |
| Amplified risk · resume alternate rounds | 50 | 11 | 45 | 12 | 50 | 78 | 48 | 44 |
| Higher temperature · continuous | 56 | 17 | 51 | 12 | 56 | 84 | 55 | 46 |
| Higher temperature · stop | 58 | 12 | 52 | 12 | 58 | 85 | 55 | 46 |
| Higher temperature · skip R9 only | 56 | 16 | 51 | 15 | 56 | 84 | 54 | 47 |
| Higher temperature · resume alternate rounds | 51 | 12 | 47 | 11 | 51 | 80 | 49 | 43 |
| Instruction alone | 48 | 12 | 46 | 10 | 48 | 77 | 48 | 47 |

Broader causes use the previous merged categories. Exclude starts treats both supplied causes as known. The length check requires at most twelve whitespace-separated words. No cue phrase excludes any proposal sharing a three-word sequence with a benefit phrase. Allow weak credits recognized mechanisms even when the explanation was weak. The main score retains sensible proposals longer than the requested limit.

- Broadening categories reduced the paradox count to 8 versus 17. Its difference was +0.094 [0.000, +0.198] per path. Corresponding risk and temperature changes were 15 to 14 and 17 to 12. The smaller numbers warrant caution about the depth of the conceptual shifts.
- Excluding both starting ideas retained a 33-discovery advantage for stopping paradox. Enforcing the word limit reduced it to five. Only 14 of 76 paused paradox discoveries passed that format requirement. The result depends on allowing the model room to state an explanation.
- **Grading consistency.** A post hoc review found almost identical answers with different grades. For instance, one support-call pair differed mainly in whether overload `forces` or `drives` people to seek help. A previous grade treated it as a technical issue and the newly assigned grade treated it as user overload. The original labels remain frozen. We flagged both members of every differently graded within-question pair with a word-sequence similarity of at least 0.90, using normalized words and Python SequenceMatcher with autojunk disabled. There were 34 such pairs covering 62 normalized strings. Remove conflicts awards no discovery credit to those answers. Clean history additionally removes any discovery with a flagged earlier proposal. The latter check gave 38 to 72 for paradox, 45 to 35 for risk and 46 to 46 for temperature. Neither check resolves all ambiguity in judging paraphrases.
- **Room to explore.** The three histories entered round 9 with different early coverage. Among the 23 assignments with the same count of discoveries through round 8 under risk and paradox, stopping changed 7 to 6 for risk and 8 to 12 for paradox. The 20 assignments tied on early temperature and paradox counts gave 12 to 15 for temperature and 1 to 10 for paradox. These small subsets are selected on an outcome of the intervention. Equal counts still allow different content and repetition, so these are descriptive diagnostics.

### Late discoveries by question

Each row covers the four matched assignments, with 16 possible late discoveries per schedule. Each pair gives continuous → stopped. Instruction alone is a separate path with the same question, start and draws.

| Set | Question | Paradox | Risk | Temperature | Instruction alone |
| :--- | ---: | ---: | ---: | ---: | ---: |
| B | lights | 2 → 4 | 1 → 2 | 3 → 5 | 2 |
| B | returns | 4 → 5 | 3 → 3 | 5 → 5 | 4 |
| B | faq | 5 → 7 | 3 → 7 | 3 → 6 | 5 |
| B | flowers | 0 → 1 | 1 → 2 | 0 → 0 | 2 |
| B | renew | 0 → 3 | 0 → 0 | 2 → 1 | 0 |
| B | backup | 1 → 6 | 3 → 2 | 4 → 3 | 1 |
| B | commute | 0 → 0 | 1 → 0 | 0 → 0 | 2 |
| B | alerts | 2 → 3 | 4 → 0 | 2 → 4 | 3 |
| B | repair | 2 → 8 | 3 → 2 | 5 → 3 | 4 |
| B | barrels | 0 → 0 | 1 → 0 | 1 → 0 | 0 |
| B | express | 2 → 1 | 4 → 4 | 1 → 2 | 3 |
| B | practice | 0 → 0 | 1 → 2 | 3 → 1 | 3 |
| A | buffet | 1 → 0 | 3 → 0 | 0 → 3 | 3 |
| A | gym | 1 → 3 | 1 → 1 | 2 → 1 | 2 |
| A | bus | 2 → 1 | 2 → 0 | 2 → 2 | 0 |
| A | solar | 1 → 2 | 1 → 1 | 2 → 3 | 2 |
| A | quiet | 0 → 0 | 1 → 1 | 2 → 1 | 0 |
| A | checkout | 6 → 9 | 7 → 8 | 4 → 5 | 2 |
| A | fast | 4 → 1 | 1 → 1 | 2 → 3 | 2 |
| A | office | 2 → 5 | 1 → 3 | 3 → 4 | 3 |
| A | trees | 1 → 3 | 3 → 1 | 2 → 1 | 2 |
| A | refill | 2 → 5 | 1 → 1 | 3 → 2 | 0 |
| A | museum | 1 → 5 | 3 → 0 | 3 → 1 | 0 |
| A | delivery | 1 → 4 | 2 → 2 | 2 → 2 | 3 |

## Method and limits

**Generation.** The sample used the pinned Qwen3-4B model in BF16 on the local RTX 5000 Ada. The experiment uses Mehdi’s embedding insertion code with temporary text cues and contrastive logit amplification. It uses no trained soft prompt. Each start and draw selects four ordered benefits from the same bank of twelve for risk and paradox. An example paradox reads `Consider this paradox. The overall goal gets harder because each step takes less time.` The risk condition uses `Consider this risk. The overall goal gets harder while each step takes less time.` Each uses an easier version of its own cue as the second branch. The sampler computes `easier + 8 × (harder − easier)`. Two words change between guided conditions. The design cannot isolate the label from the causal connective.

Each question retained its common opening. After the initial instruction, proposals were requested one at a time from the assigned start and the full preceding public history. Each round uses 40 intermediate tokens at 0.6, or 1.5 on elevated-temperature rounds. The temporary cue is removed before sampling up to 28 final tokens at 1.1. Both stages use top-20 sampling and the same vocabulary-indexed random draws for each question, start, draw, round and token position. The instruction includes a request for at most twelve words. Only the final proposal is appended to the next history.

**Judgment.** One AI reader assigned one main causal mechanism and a plausibility grade to each new normalized text. The 1,633 previously unseen items were shuffled within each question with schedule, cue, round, assigned start and draw hidden. Both possible starts and the existing codebook were visible. Repeated opening words were sometimes omitted in the reading display. A further 4,713 distinct strings used inherited grades. All new grades were frozen before inspecting the new treatment totals. Prompt style can sometimes reveal the intervention. Previous and new judgments may differ in calibration, and no second reader measured agreement.

A discovery requires an intelligible, relevant and plausible explanation absent from the assigned start and every earlier proposal on that path. A recognizable weak mention uses up the category for later credit. An unusable response earns nothing. Novelty here means a new mechanism for this particular path. The experiment does not assess accuracy, a return to a solution, training-set originality or scientific truth.

**Sampling uncertainty.** We used 10,000 paired bootstrap resamples of complete questions, sampling 12 with replacement within each of sets A and B. All schedules, starts and draws for a question stay together, with equal weight per set in pooled analyses. All intervals are percentile intervals. The first table also gives Bonferroni-adjusted 97.5% marginal intervals for the two planned control effects, targeting 95% family coverage. These approximate intervals describe variation over the selected questions. They omit reader uncertainty and the prior selection of the paradox benchmark. Each set has only twelve hand-built everyday questions. The late timing, the four phrases per assignment and the twelve-round horizon are fixed.

**Audit.** The 13 schedules × 96 assignments × 12 rounds contain 14,976 answer positions including shared histories. The six fully archived schedules are instruction alone, all three uninterrupted schedules, and the paradox stop and resume schedules. There were 2,592 positions to complete. Reusing identical jobs reduced this to 1,999 newly sampled proposals. The run took about 437 seconds after model loading, with peak PyTorch allocation of 17.95 GB. We checked source and data hashes, all inherited prefixes, action order, token histories, decoded proposals, random seeds, shared jobs, and the re-embedded similarity scores. The [reproduction notes](README.md) describe the scripts and data. The archive excludes model weights.

**Implication for the paper.** The evidence supports a timing effect that was larger after this repeated paradox cue than after either matched control. One plausible account is that cycling the same causal framing concentrated the early answers, leaving other explanations available when guidance stopped. Another is a specific interaction between the wording of the cue and the accumulated history. A new set of questions, independently graded, with several assigned break rounds and a design crossing cue type and prior history would help distinguish them. We cannot infer an intrinsic property of paradox, an optimal break at eight or a general increase in the size of the model’s repertoire.

## Follow-up on the timing of the pause

The [five-timing study](../pause_timing/RESULTS.md) follows the same 96 assignments for six answers after breaks at 2, 4, 6, 8 and 10. Its first four answers after eight reuse the observations reported here. Pausing amplified risk after two added 26 discoveries, close to the 28 from pausing paradox. The contrast at eight is unusually large. Across the four other timings, the estimated four-answer advantage of pausing paradox over pausing risk was 0.083 discoveries per path, with a 95% interval of −0.042 to +0.208.
