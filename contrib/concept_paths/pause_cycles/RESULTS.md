# Do repeated two-round pauses sustain sensible novelty?

**Qwen3-4B · 24 questions · 96 paths per schedule · 30 rounds**

**A later pause sometimes opened a new direction. Repeating the cycle did not sustain a higher discovery rate.** In rounds 21–30 the novelty instruction alone yielded 57 new plausible mechanisms. Paradox 6+2 yielded 39 and paradox 8+2 yielded 34. Amplified risk and higher temperature were within two discoveries of the corresponding paradox schedules.

The clearest local effect came from pausing after eight injections. Across the second and third breaks, pausing produced 30 discoveries versus 12 from two more injections on identical histories. Yet only one of the 96 paths made a discovery at both of those breaks. The difference between a useful break and a useful schedule is central to this result.

## Thirty rounds under the same novelty instruction

A discovery is a relevant, plausible causal mechanism absent from both the assigned starting idea and all earlier proposals on the path. We assign each answer a single primary mechanism or mark it unusable. The same cause can count once on each of several paths. An earlier weak mention of a recognizable cause prevents later credit. Every round retains the full public history and this instruction.

> Use a different causal mechanism from every idea listed so far, including the current idea.

The 6+2 schedule pauses in rounds 7–8, 15–16 and 23–24, then finishes with six more interventions. The 8+2 schedule pauses in rounds 9–10, 19–20 and 29–30. Both use 24 interventions and six ordinary rounds. Risk means amplified risk with the same benefits as paradox. Temperature means raising the intermediate temperature during active rounds. Instruction alone uses ordinary settings throughout.

## Do new causes keep appearing?

The main outcome is the discovery count in rounds 21–30. All schedules have 960 opportunities in this window. Earlier discoveries remain in the history. The last three columns below count paths out of 96. The final column requires a discovery in **every** ten-round block.

| Schedule | 1–10 | 11–20 | 21–30 | All 30 | Any late | At least two late | All three blocks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction alone | 243 | 90 | 57 | 390 | 42 | 11 | 29 |
| Paradox 6+2 | 234 | 81 | 39 | 354 | 32 | 6 | 25 |
| Paradox 8+2 | 235 | 73 | 34 | 342 | 27 | 7 | 14 |
| Risk 6+2 | 248 | 74 | 39 | 361 | 30 | 8 | 16 |
| Risk 8+2 | 234 | 87 | 36 | 357 | 25 | 9 | 15 |
| Temperature 6+2 | 271 | 81 | 38 | 390 | 28 | 7 | 14 |
| Temperature 8+2 | 258 | 66 | 34 | 358 | 32 | 2 | 17 |

The late discovery rate was 5.9% with instruction alone, 4.1% with paradox 6+2 and 3.5% with paradox 8+2. At least one new cause appeared late on 42 of 96 instruction-only paths, compared with 32 for paradox 6+2 and 27 for paradox 8+2. The apparent five-discovery advantage of 6+2 over 8+2 is uncertain. The ordering reversed between question sets. The instruction alone led both paradox schedules in each set.

Paradox 8+2 fell below instruction alone on 14 questions, tied on five and led on five. Its deficit against instruction alone persisted after the seven-comparison adjustment in the main reading, both late and overall. The 6+2 intervals crossed zero after adjustment. No paradox schedule clearly outperformed matched risk or temperature. Temperature 6+2 tied the instruction-only total by finding 28 more discoveries early, nine fewer in the middle and 19 fewer late.

### Differences in rounds 21–30

| Schedule difference | Count change | Per path, 95% | Simultaneous 95% | Questions + / = / − |
| :--- | ---: | ---: | ---: | ---: |
| Paradox 6+2 minus Instruction alone | −18 | −0.188 [−0.354, −0.031] | −0.188 [−0.406, +0.031] | 5 / 7 / 12 |
| Paradox 6+2 minus Risk 6+2 | +0 | +0.000 [−0.135, +0.146] | +0.000 [−0.219, +0.219] | 8 / 9 / 7 |
| Paradox 6+2 minus Temperature 6+2 | +1 | +0.010 [−0.115, +0.125] | +0.010 [−0.208, +0.229] | 11 / 6 / 7 |
| Paradox 8+2 minus Instruction alone | −23 | −0.240 [−0.448, −0.042] | −0.240 [−0.458, −0.021] | 5 / 5 / 14 |
| Paradox 8+2 minus Risk 8+2 | −2 | −0.021 [−0.167, +0.125] | −0.021 [−0.240, +0.198] | 6 / 11 / 7 |
| Paradox 8+2 minus Temperature 8+2 | +0 | +0.000 [−0.135, +0.146] | +0.000 [−0.219, +0.219] | 9 / 4 / 11 |
| Paradox 6+2 minus Paradox 8+2 | +5 | +0.052 [−0.115, +0.229] | +0.052 [−0.167, +0.271] | 10 / 8 / 6 |

### Differences across all 30 rounds

| Schedule difference | Count change | Per path, 95% | Simultaneous 95% | Questions + / = / − |
| :--- | ---: | ---: | ---: | ---: |
| Paradox 6+2 minus Instruction alone | −36 | −0.375 [−0.646, −0.115] | −0.375 [−0.865, +0.115] | 5 / 5 / 14 |
| Paradox 6+2 minus Risk 6+2 | −7 | −0.073 [−0.438, +0.281] | −0.073 [−0.562, +0.417] | 10 / 3 / 11 |
| Paradox 6+2 minus Temperature 6+2 | −36 | −0.375 [−0.698, −0.062] | −0.375 [−0.865, +0.115] | 9 / 2 / 13 |
| Paradox 8+2 minus Instruction alone | −48 | −0.500 [−0.865, −0.156] | −0.500 [−0.990, −0.010] | 6 / 3 / 15 |
| Paradox 8+2 minus Risk 8+2 | −15 | −0.156 [−0.552, +0.240] | −0.156 [−0.646, +0.333] | 9 / 1 / 14 |
| Paradox 8+2 minus Temperature 8+2 | −16 | −0.167 [−0.573, +0.250] | −0.167 [−0.656, +0.323] | 10 / 1 / 13 |
| Paradox 6+2 minus Paradox 8+2 | +12 | +0.125 [−0.135, +0.375] | +0.125 [−0.365, +0.615] | 12 / 5 / 7 |

Counts sum across 96 paths. Effects and intervals use changes per path. The final column counts questions with a positive, zero or negative difference after summing their four assignments. The simultaneous intervals account for the seven indicated comparisons separately in each table. A confidence interval containing zero leaves the direction uncertain.

### Does it matter that 8+2 finishes on a pause?

| Schedule | Through 16 | Through 20 | Through 24 | Through 28 | 21–28 | 29–30 | All 30 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction alone | 313 | 333 | 364 | 385 | 52 | 5 | 390 |
| Paradox 6+2 | 295 | 315 | 335 | 347 | 32 | 7 | 354 |
| Paradox 8+2 | 280 | 308 | 319 | 329 | 21 | 13 | 342 |
| Risk 6+2 | 300 | 322 | 341 | 357 | 35 | 4 | 361 |
| Risk 8+2 | 289 | 321 | 341 | 350 | 29 | 7 | 357 |
| Temperature 6+2 | 324 | 352 | 372 | 385 | 33 | 5 | 390 |
| Temperature 8+2 | 303 | 324 | 340 | 352 | 28 | 6 | 358 |

In rounds 21–28 the 8+2 paradox schedule produced 21 discoveries against 52 with the instruction alone. Its final pause contributed 13 against five in the same two ordinary rounds, narrowing the late deficit from 31 to 23. At round 28, 6+2 has already paused three times and 8+2 twice. The 30-round endpoint preserves equal intervention counts. Neither cutoff shows sustained superiority for paradox.

## Does another break help from the same history?

At every scheduled break we ran a separate comparison that delivered the next two interventions instead. Both sides had the same starting idea and earlier proposals. Each saw its own first answer in the next round. Only the paused branch proceeded to later cycles. This tests two specific decisions at the end of an already guided history. The first pause for each guided schedule comes from the [single-pause study](../pause_timing/RESULTS.md). All second and third pauses are new.

After six injections per cycle, the net change at successive breaks was **+16, +12, 0**. After eight it was **+25, +10, +8**. At the third 8+2 break, six of the eight extra discoveries came in the second answer. Of 18 individual break estimates, only the previously observed first 8+2 paradox break excluded zero after adjustment. Below we also average both later breaks as planned.

| Schedule | Break | Rounds | First | Second | Both | Change | Per path, simultaneous 95% | Sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox 6+2 | 1 | 7–8 | 14 → 24 | 21 → 27 | 35 → 51 | +16 | +0.167 [−0.010, +0.344] | 117 → 129 |
| Paradox 6+2 | 2 | 15–16 | 5 → 11 | 5 → 11 | 10 → 22 | +12 | +0.125 [−0.052, +0.302] | 139 → 140 |
| Paradox 6+2 | 3 | 23–24 | 6 → 7 | 4 → 3 | 10 → 10 | +0 | +0.000 [−0.177, +0.177] | 140 → 136 |
| Paradox 8+2 | 1 | 9–10 | 12 → 32 | 9 → 14 | 21 → 46 | +25 | +0.260 [+0.083, +0.438] | 123 → 125 |
| Paradox 8+2 | 2 | 19–20 | 4 → 10 | 3 → 7 | 7 → 17 | +10 | +0.104 [−0.073, +0.281] | 128 → 131 |
| Paradox 8+2 | 3 | 29–30 | 3 → 5 | 2 → 8 | 5 → 13 | +8 | +0.083 [−0.094, +0.260] | 123 → 129 |
| Risk 6+2 | 1 | 7–8 | 22 → 29 | 14 → 23 | 36 → 52 | +16 | +0.167 [−0.010, +0.344] | 129 → 126 |
| Risk 6+2 | 2 | 15–16 | 8 → 10 | 4 → 5 | 12 → 15 | +3 | +0.031 [−0.146, +0.208] | 135 → 144 |
| Risk 6+2 | 3 | 23–24 | 3 → 2 | 5 → 7 | 8 → 9 | +1 | +0.010 [−0.167, +0.188] | 134 → 144 |
| Risk 8+2 | 1 | 9–10 | 11 → 11 | 16 → 16 | 27 → 27 | +0 | +0.000 [−0.177, +0.177] | 135 → 128 |
| Risk 8+2 | 2 | 19–20 | 4 → 7 | 7 → 12 | 11 → 19 | +8 | +0.083 [−0.094, +0.260] | 138 → 134 |
| Risk 8+2 | 3 | 29–30 | 4 → 5 | 2 → 2 | 6 → 7 | +1 | +0.010 [−0.167, +0.188] | 133 → 135 |
| Temperature 6+2 | 1 | 7–8 | 15 → 21 | 15 → 14 | 30 → 35 | +5 | +0.052 [−0.125, +0.229] | 114 → 136 |
| Temperature 6+2 | 2 | 15–16 | 5 → 7 | 9 → 5 | 14 → 12 | −2 | −0.021 [−0.198, +0.156] | 129 → 128 |
| Temperature 6+2 | 3 | 23–24 | 6 → 6 | 3 → 8 | 9 → 14 | +5 | +0.052 [−0.125, +0.229] | 133 → 129 |
| Temperature 8+2 | 1 | 9–10 | 18 → 23 | 13 → 7 | 31 → 30 | −1 | −0.010 [−0.188, +0.167] | 125 → 130 |
| Temperature 8+2 | 2 | 19–20 | 5 → 6 | 7 → 4 | 12 → 10 | −2 | −0.021 [−0.198, +0.156] | 131 → 126 |
| Temperature 8+2 | 3 | 29–30 | 5 → 3 | 1 → 3 | 6 → 6 | +0 | +0.000 [−0.177, +0.177] | 129 → 129 |

The paired counts read continued → paused. First and Second refer to the individual answers in the break. The Both column gives their combined count. Sensible includes repeats. The simultaneous intervals cover all 18 comparisons.

### Average of the second and third breaks

| Schedule | Continue | Pause | Change | Per later pause, 95% | Simultaneous 95% | Later minus first, simultaneous |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox 6+2 | 20 | 32 | +12 | +0.062 [−0.010, +0.135] | +0.062 [−0.026, +0.151] | −0.104 [−0.297, +0.089] |
| Paradox 8+2 | 12 | 30 | +18 | +0.094 [+0.031, +0.156] | +0.094 [+0.005, +0.182] | −0.167 [−0.359, +0.026] |
| Risk 6+2 | 20 | 24 | +4 | +0.021 [−0.026, +0.068] | +0.021 [−0.068, +0.109] | −0.146 [−0.339, +0.047] |
| Risk 8+2 | 17 | 26 | +9 | +0.047 [−0.021, +0.115] | +0.047 [−0.042, +0.135] | +0.047 [−0.146, +0.240] |
| Temperature 6+2 | 23 | 26 | +3 | +0.016 [−0.042, +0.073] | +0.016 [−0.073, +0.104] | −0.036 [−0.229, +0.156] |
| Temperature 8+2 | 18 | 16 | −2 | −0.010 [−0.078, +0.052] | −0.010 [−0.099, +0.078] | +0.000 [−0.193, +0.193] |

Each row represents 192 matched two-answer comparisons on the same 96 assignments. Changes are pause minus continuation. The last column subtracts the previously observed first-break effect from the average of the second and third. The simultaneous intervals for later effects and changes from the first break each cover six schedules.

For 8+2, the estimated gain was 0.094 discoveries per later break, or 4.7 additional discoveries per 100 answer opportunities. The simultaneous interval across the six schedules barely excludes zero. The corresponding 6+2 estimate is less precise. Both point estimates shrank from the first break. The simultaneous intervals on the changes include zero, so a decline is uncertain.

The later 8+2 pause gain exceeded the risk gain by 0.047 per break and the temperature gain by 0.104. Their exploratory simultaneous 95% intervals were [−0.078, +0.172] and [−0.021, +0.229] across five comparisons. The positive local result alone cannot establish that paradoxical framing caused a unique effect.

### What changed in those two later pauses?

| Schedule | New | Known | Weak | Exact repeats | Intermediate bits | Final bits | Distance |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox 6+2 | 20 → 32 | 259 → 244 | 105 → 108 | 108 → 81 | 0.881 → 0.722 | 0.642 → 0.737 | 0.090 → 0.109 |
| Paradox 8+2 | 12 → 30 | 239 → 230 | 133 → 124 | 138 → 76 | 0.862 → 0.729 | 0.595 → 0.727 | 0.085 → 0.104 |
| Risk 6+2 | 20 → 24 | 249 → 264 | 115 → 96 | 112 → 78 | 0.982 → 0.730 | 0.666 → 0.757 | 0.096 → 0.110 |
| Risk 8+2 | 17 → 26 | 254 → 243 | 113 → 115 | 102 → 59 | 0.970 → 0.725 | 0.653 → 0.752 | 0.090 → 0.106 |
| Temperature 6+2 | 23 → 26 | 239 → 231 | 122 → 127 | 77 → 85 | 2.030 → 0.728 | 0.746 → 0.717 | 0.102 → 0.104 |
| Temperature 8+2 | 18 → 16 | 242 → 239 | 124 → 129 | 75 → 86 | 2.039 → 0.734 | 0.744 → 0.724 | 0.101 → 0.095 |

Each cell reads continued → paused. The first three columns partition 384 proposals per side. Exact repeats match a normalized earlier answer on that branch. Bits are token entropy averaged within a proposal and then across proposals. Distance is one minus the closest MiniLM cosine similarity to the earlier history, including the start. Here it includes weak proposals.

At the two later 8+2 breaks, pausing cut exact repeats from 138 to 76. That is 62 fewer repeats after normalizing the wording for a net gain of 18 new causes. Many changes in wording left the causal idea familiar. Intermediate entropy fell from 0.862 to 0.729 bits while final-answer entropy rose from 0.595 to 0.727 bits. The two stages moved in opposite directions. Pausing amplified risk produced a similar pattern. Cooling after eight hot rounds sharply reduced intermediate entropy and yielded two fewer discoveries.

### Which paths kept finding new causes?

| Calendar | Schedule | Cycle 1 | Cycle 2 | Cycle 3 | All cycles | ≥2 breaks | Breaks 2 and 3 | All breaks |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6+2 | Instruction alone | 183 + 33 = 216 | 73 + 24 = 97 | 38 + 13 = 51 | 24 | 13 | 3 | 1 |
| 6+2 | Paradox 6+2 | 154 + 51 = 205 | 68 + 22 = 90 | 30 + 10 = 40 | 25 | 12 | 1 | 0 |
| 6+2 | Risk 6+2 | 171 + 52 = 223 | 62 + 15 = 77 | 32 + 9 = 41 | 11 | 15 | 0 | 0 |
| 6+2 | Temperature 6+2 | 198 + 35 = 233 | 79 + 12 = 91 | 34 + 14 = 48 | 23 | 11 | 2 | 1 |
| 8+2 | Instruction alone | 216 + 27 = 243 | 77 + 13 = 90 | 52 + 5 = 57 | 29 | 4 | 1 | 1 |
| 8+2 | Paradox 8+2 | 189 + 46 = 235 | 56 + 17 = 73 | 21 + 13 = 34 | 14 | 12 | 1 | 0 |
| 8+2 | Risk 8+2 | 207 + 27 = 234 | 68 + 19 = 87 | 29 + 7 = 36 | 15 | 5 | 0 | 0 |
| 8+2 | Temperature 8+2 | 228 + 30 = 258 | 56 + 10 = 66 | 28 + 6 = 34 | 17 | 6 | 1 | 1 |

In each cycle the three numbers are discoveries in intervention slots plus discoveries in pause slots and their sum. Instruction alone is counted at the same absolute rounds. A cycle has eight rounds under 6+2 and ten under 8+2. The first three full cycles therefore end in rounds 24 and 30, respectively. The last four columns count paths with at least one discovery in each of the indicated windows. The All cycles column requires at least one discovery somewhere in each cycle. The other columns use only the two-round breaks.

Each paradox schedule had 12 paths with a discovery on two or more breaks. Only one per schedule found a new cause on both breaks two and three. None did so at all three breaks. In the path labels, A or B identifies the starting idea and the number identifies the draw. For 6+2 the exception was the bicycle-repair path B2. For 8+2 it was the backup path B2, where a corrupted upload was followed at the next break by a storage quota. The later pauses usually yielded discoveries on different paths.

### What happened after four rounds with no discovery?

| Schedule | No recent hit | Discoveries | Any hit | Recent hit | Discoveries | Any hit |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox 6+2 | 140 | 10 → 22 | 10 → 21 | 52 | 10 → 10 | 10 → 9 |
| Paradox 8+2 | 161 | 7 → 22 | 7 → 20 | 31 | 5 → 8 | 4 → 6 |
| Risk 6+2 | 145 | 13 → 13 | 13 → 12 | 47 | 7 → 11 | 6 → 10 |
| Risk 8+2 | 162 | 15 → 19 | 13 → 17 | 30 | 2 → 7 | 2 → 7 |
| Temperature 6+2 | 135 | 12 → 16 | 11 → 14 | 57 | 11 → 10 | 10 → 10 |
| Temperature 8+2 | 160 | 11 → 14 | 10 → 14 | 32 | 7 → 2 | 6 → 2 |

This exploratory split uses the four answers immediately before the second and third breaks. No recent hit and Recent hit count the histories in each group, together 192 per schedule. The next two columns in each group give the number of discoveries and the number of histories with at least one, both continued → paused. The groups reflect earlier model output, so their baseline discovery rates may differ.

After four answers without a new cause, pausing paradox 6+2 yielded at least one discovery in 21 of 140 histories versus 10 with continued guidance. For 8+2 it was 20 of 161 versus seven. Most pauses still produced no discovery. These were scheduled pauses, so this split offers a hypothesis about when to intervene. It does not test a policy that waits for four repetitions.

## Different mechanisms or different timing?

| Calendar | Schedule | Guided slots | Pause slots | Late guided | Late pause | Absent elsewhere | Late absent | From last pause |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6+2 | Instruction alone | 320 | 70 | 44 | 13 | 48 | 14 | 3 |
| 6+2 | Paradox 6+2 | 271 (−49) | 83 (+13) | 29 (−15) | 10 (−3) | 38 | 7 | 1 |
| 6+2 | Risk 6+2 | 285 (−35) | 76 (+6) | 30 (−14) | 9 (−4) | 26 | 7 | 2 |
| 6+2 | Temperature 6+2 | 329 (+9) | 61 (−9) | 24 (−20) | 14 (+1) | 52 | 8 | 3 |
| 8+2 | Instruction alone | 345 | 45 | 52 | 5 | 41 | 9 | 0 |
| 8+2 | Paradox 8+2 | 266 (−79) | 76 (+31) | 21 (−31) | 13 (+8) | 38 | 8 | 3 |
| 8+2 | Risk 8+2 | 304 (−41) | 53 (+8) | 29 (−23) | 7 (+2) | 35 | 8 | 1 |
| 8+2 | Temperature 8+2 | 312 (−33) | 46 (+1) | 28 (−24) | 6 (+1) | 43 | 7 | 0 |

The first four numeric columns count discoveries on the same calendar. Numbers in parentheses subtract instruction alone in those exact positions. There are 24 intervention slots and six break slots in the full run, and eight and two in the last ten rounds. The last three columns count mechanisms absent from the other three schedules throughout the 30-round path, for the same question, starting idea and draw. Even weak mentions by a comparator rule out an exclusive discovery, as do both starting ideas. The final column restricts the late exclusive discoveries to the last break.

Compared with the instruction alone, paradox 6+2 gained 13 discoveries on pause rounds and lost 49 on guided rounds. Paradox 8+2 gained 31 and lost 79. These differences describe where discoveries occurred along paths with different histories. The earlier same-history comparisons isolate the local decision to pause.

Of the 39 late 6+2 discoveries, 15 were absent from both available starting ideas and the entire matched instruction-only history. Seven were also absent from both matched controls. The corresponding counts for 8+2 were 11 and eight out of 34. At 8+2, the instruction, risk and temperature paths each had seven to nine such late discoveries of their own. An example absent from this sample cannot establish general inaccessibility under another method.

## Examples from the saved answers

The following cases were selected after grading. Each label gives the question ID, assigned start and draw number within the set. The quotations come from the model’s public answers. A new mechanism is local to that history. A mechanism may also occur for a different starting idea, draw or schedule.

### A change in who needs help

**Help center · `faq` · B1 · paradox 8+2 · third break.** The starting idea was that more people discover the support phone number. The path then cited fatigue, technical problems, delays and the need for a tailored solution. It went 12 rounds without a new mechanism, through round 28.

- **Pause, round 29.** “Self-service accessibility gaps force non-English users to escalate to human agents for translation support.”
- **Continue, round 29.** “Self-service errors escalate as users troubleshoot unresolved issues, driving escalation to human agents.”

The continued answer repeated round 7 verbatim. The pause shifted attention from how the tool fails to who can use its language. None of the matched instruction, risk 8+2 or temperature 8+2 paths mentioned translation in 30 rounds. The next paused answer returned to technical trouble. This was a one-answer departure.

### Two later breaks helped the same bicycle path

**Bicycle repairs · `repair` · B2 · paradox 6+2.** The supplied explanation was missed faults during rushed repairs. The model went on to mention heavier use, excessive adjustment, riskier riding and neglect of routine checks. The two branches produced these second answers at the next two breaks.

| Round | Pause | Continue |
| ---: | :--- | :--- |
| 16 | “Unplanned bike modifications after free tune-ups create new stress points, increasing breakdowns.” | “Free tune-ups encourage cyclists to ride longer distances, overloading bikes and increasing mechanical strain.” |
| 24 | “Rush to tune-ups delays regular maintenance, causing cumulative wear and increased breakdowns over time.” | “Rushed tune-ups overcorrect, stressing bikes and accelerating premature failures despite initial fixes.” |

The first departure is about a modification creating a fault. The second is about waiting for service. The codebook distinguishes a delayed appointment from a rider neglecting maintenance. Risk 6+2 had already mentioned delays by round 16. This was the only 6+2 paradox path with a discovery at both later breaks.

### Continuing helped with parcel lockers

**Delivery lockers · `delivery` · B2 · paradox 6+2 · third break.** This path started from full lockers forcing return visits. It had already mentioned longer routes, maintenance runs and performance targets.

- **Pause, round 23.** “Vans compensate for locker delays by extending routes to service more lockers, increasing mileage through extended, repetitive trips.”
- **Continue, round 23.** “Vans optimize paths to serve multiple lockers, increasing mileage through overlapping, parallel trips.”

Continuing introduced overlap across routes, distinct in the main codebook from extending a route. Both sides then proposed the same maintenance answer. The broader classification joins detours and overlap, illustrating why small category differences matter.

### A different route is also possible under the controls

**Express trains · `express` · A2 · amplified risk 6+2 · third break.** At round 24, ordinary generation proposed “Passengers opt for slower, less frequent regional services due to express-only pricing, increasing total travel time.” Continued risk repeated a service-delay explanation. This fare mechanism was absent on the other three matched paths.

**Streetlights · `lights` · A2 · temperature 6+2 · third break.** Both branches proposed adaptive dimming in round 23. After cooling, round 24 added “LEDs may use more electricity due to increased energy demands from smart grid communication systems for real-time brightness adjustments.” The hot branch stayed with dimming. The reader separated communication overhead from the dimmer itself. This is a finer distinction than the shift to translation support.

## Were the later answers still sensible?

| Schedule | New | Known | Weak | Sensible | Exact repeats | Distance | Intermediate bits | Final bits |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction alone | 57 | 613 | 290 | 69.8% | 229 | 0.098 | 0.733 | 0.696 |
| Paradox 6+2 | 39 | 624 | 297 | 69.1% | 284 | 0.090 | 0.851 | 0.616 |
| Paradox 8+2 | 34 | 607 | 319 | 66.8% | 270 | 0.089 | 0.847 | 0.618 |
| Risk 6+2 | 39 | 670 | 251 | 73.9% | 278 | 0.091 | 0.934 | 0.641 |
| Risk 8+2 | 36 | 651 | 273 | 71.6% | 253 | 0.095 | 0.930 | 0.648 |
| Temperature 6+2 | 38 | 623 | 299 | 68.9% | 228 | 0.093 | 1.765 | 0.684 |
| Temperature 8+2 | 34 | 593 | 333 | 65.3% | 208 | 0.100 | 1.783 | 0.716 |

The first three outcome columns partition 960 late answers. Sensible combines new and known causes. Exact repeats use normalized wording and include weak answers. Distance averages one minus the largest MiniLM cosine similarity to the starting idea or any earlier answer over sensible proposals. Entropy averages bits per token separately for intermediate and final sampling, with equal weight for each answer.

Most later answers still made sense. Of 663 sensible late answers from paradox 6+2, 624 repeated an earlier cause. Under 8+2, 607 of 641 did. The high-temperature schedules had roughly twice the intermediate entropy of paradox yet similar late discovery counts. The departures in the examples coexist with extensive repetition across the sample.

## How sensitive is the result to grading?

| Schedule | Main | Broader | Both starts excluded | ≤12 words | Unflagged | Suggestions | Uniform |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction alone | 57 | 8 | 52 | 10 | 57 | 36 | 37 |
| Paradox 6+2 | 39 | 8 | 37 | 7 | 39 | 26 | 27 |
| Paradox 8+2 | 34 | 5 | 33 | 10 | 34 | 24 | 29 |
| Risk 6+2 | 39 | 7 | 37 | 9 | 39 | 24 | 29 |
| Risk 8+2 | 36 | 6 | 34 | 8 | 36 | 27 | 28 |
| Temperature 6+2 | 38 | 9 | 37 | 12 | 38 | 40 | 38 |
| Temperature 8+2 | 34 | 6 | 32 | 4 | 34 | 26 | 28 |

All columns count late discoveries. The alternatives merge related codes, exclude both starting ideas, require at most twelve whitespace-delimited words, suppress credit for highly similar wordings with inconsistent labels, use untouched suggestions on the new wordings or apply a single classifier per question throughout. A suppressed mention still consumes its mechanism.

| Schedule | Main | Unflagged | Suggestions | Uniform |
| :--- | ---: | ---: | ---: | ---: |
| Paradox 6+2 | +0.062 [−0.010, +0.135] | +0.068 [−0.005, +0.141] | +0.047 [−0.005, +0.104] | +0.021 [−0.026, +0.068] |
| Paradox 8+2 | +0.094 [+0.031, +0.156] | +0.094 [+0.031, +0.156] | +0.031 [−0.021, +0.083] | +0.062 [+0.000, +0.125] |
| Risk 6+2 | +0.021 [−0.026, +0.068] | +0.021 [−0.026, +0.068] | +0.021 [−0.021, +0.068] | +0.052 [+0.010, +0.099] |
| Risk 8+2 | +0.047 [−0.021, +0.115] | +0.047 [−0.021, +0.115] | +0.057 [+0.010, +0.109] | +0.042 [−0.021, +0.109] |
| Temperature 6+2 | +0.016 [−0.042, +0.073] | +0.016 [−0.042, +0.073] | +0.000 [−0.052, +0.047] | +0.036 [−0.010, +0.083] |
| Temperature 8+2 | −0.010 [−0.078, +0.052] | −0.016 [−0.078, +0.047] | +0.005 [−0.047, +0.052] | +0.000 [−0.052, +0.047] |

The second table gives the mean effect of pauses two and three per path per two-round break with pointwise 95% intervals. The alternative classifications are checks on the same data. They share the earlier judgments and do not constitute independent validation.

Withholding credit for 121 flagged wordings left all seven main late counts unchanged. The uniform classifier gave 37 late discoveries to the instruction, 27 to paradox 6+2 and 29 to paradox 8+2. Its simultaneous intervals for both deficits included zero. With broader groups there were only five to nine late discoveries per schedule. Distinctions within a mechanism family account for much of the measured novelty.

The later 8+2 pause gain remained positive in all four readings, but fell from 0.094 to 0.031 per break with untouched suggestions and to 0.0625 with uniform grading. Both alternative simultaneous intervals included zero. The uniform classifier agreed with the inherited full grade on 3,682 of 5,203 matched wordings (70.8%). This limits the precision of any claim about a small difference.

## Results by question set and round

| Schedule | A, late | B, late | A, all | B, all | A, later breaks Δ | B, later breaks Δ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction alone | 26 | 31 | 191 | 199 | — | — |
| Paradox 6+2 | 22 | 17 | 176 | 178 | +6 | +6 |
| Paradox 8+2 | 13 | 21 | 165 | 177 | +5 | +13 |
| Risk 6+2 | 21 | 18 | 169 | 192 | +4 | +0 |
| Risk 8+2 | 17 | 19 | 174 | 183 | +1 | +8 |
| Temperature 6+2 | 15 | 23 | 195 | 195 | +4 | −1 |
| Temperature 8+2 | 20 | 14 | 179 | 179 | +4 | −6 |

Set A contains the earlier questions and set B the later questions. Each contains 48 assignments and appeared in the previous timing study. Late covers the last ten rounds. The final two columns sum changes over the second and third breaks against their own two-answer continuations. Instruction alone has no paired break.

### Late discoveries across the four assignments for each question

| Set | Question | Instruction alone | Paradox 6+2 | Paradox 8+2 | Risk 6+2 | Risk 8+2 | Temperature 6+2 | Temperature 8+2 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B | lights | 2 | 0 | 2 | 2 | 3 | 3 | 1 |
| B | returns | 2 | 2 | 3 | 1 | 3 | 2 | 3 |
| B | faq | 5 | 5 | 4 | 7 | 6 | 4 | 1 |
| B | flowers | 1 | 2 | 0 | 1 | 0 | 0 | 0 |
| B | renew | 2 | 1 | 0 | 1 | 0 | 1 | 1 |
| B | backup | 5 | 1 | 3 | 1 | 3 | 3 | 1 |
| B | commute | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| B | alerts | 6 | 1 | 1 | 2 | 1 | 3 | 2 |
| B | repair | 4 | 5 | 2 | 1 | 2 | 4 | 2 |
| B | barrels | 1 | 0 | 0 | 0 | 1 | 1 | 1 |
| B | express | 1 | 0 | 3 | 2 | 0 | 2 | 1 |
| B | practice | 2 | 0 | 3 | 0 | 0 | 0 | 0 |
| A | buffet | 2 | 1 | 1 | 0 | 0 | 0 | 1 |
| A | gym | 2 | 1 | 0 | 0 | 0 | 0 | 1 |
| A | bus | 1 | 1 | 1 | 1 | 0 | 0 | 0 |
| A | solar | 0 | 0 | 2 | 2 | 0 | 0 | 1 |
| A | quiet | 2 | 1 | 0 | 1 | 2 | 0 | 1 |
| A | checkout | 5 | 6 | 1 | 5 | 4 | 6 | 3 |
| A | fast | 2 | 2 | 2 | 2 | 2 | 1 | 3 |
| A | office | 1 | 2 | 1 | 3 | 1 | 1 | 0 |
| A | trees | 6 | 2 | 0 | 0 | 2 | 3 | 2 |
| A | refill | 3 | 2 | 2 | 1 | 2 | 0 | 4 |
| A | museum | 2 | 2 | 1 | 4 | 3 | 3 | 3 |
| A | delivery | 0 | 2 | 2 | 2 | 1 | 1 | 1 |

### New discoveries in each round

| Round | Instruction alone | Paradox 6+2 | Paradox 8+2 | Risk 6+2 | Risk 8+2 | Temperature 6+2 | Temperature 8+2 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 42 | 49 | 49 | 46 | 46 | 47 | 47 |
| 2 | 36 | 21 | 21 | 29 | 29 | 40 | 40 |
| 3 | 21 | 26 | 26 | 26 | 26 | 39 | 39 |
| 4 | 35 | 19 | 19 | 24 | 24 | 27 | 27 |
| 5 | 23 | 26 | 26 | 29 | 29 | 23 | 23 |
| 6 | 26 | 13 | 13 | 17 | 17 | 22 | 22 |
| 7 | 19 | 24 | 14 | 29 | 22 | 21 | 15 |
| 8 | 14 | 27 | 21 | 23 | 14 | 14 | 15 |
| 9 | 13 | 15 | 32 | 11 | 11 | 16 | 23 |
| 10 | 14 | 14 | 14 | 14 | 16 | 22 | 7 |
| 11 | 10 | 13 | 9 | 13 | 12 | 9 | 11 |
| 12 | 11 | 13 | 11 | 8 | 18 | 9 | 8 |
| 13 | 7 | 3 | 5 | 12 | 9 | 15 | 7 |
| 14 | 18 | 10 | 5 | 4 | 4 | 8 | 9 |
| 15 | 14 | 11 | 12 | 10 | 9 | 7 | 6 |
| 16 | 10 | 11 | 3 | 5 | 3 | 5 | 4 |
| 17 | 3 | 4 | 6 | 6 | 7 | 6 | 5 |
| 18 | 4 | 5 | 5 | 5 | 6 | 5 | 6 |
| 19 | 8 | 4 | 10 | 7 | 7 | 8 | 6 |
| 20 | 5 | 7 | 7 | 4 | 12 | 9 | 4 |
| 21 | 13 | 6 | 2 | 6 | 1 | 4 | 4 |
| 22 | 5 | 4 | 3 | 4 | 10 | 2 | 4 |
| 23 | 6 | 7 | 4 | 2 | 3 | 6 | 4 |
| 24 | 7 | 3 | 2 | 7 | 6 | 8 | 4 |
| 25 | 4 | 3 | 2 | 2 | 1 | 3 | 3 |
| 26 | 3 | 3 | 1 | 3 | 4 | 1 | 4 |
| 27 | 9 | 3 | 1 | 8 | 2 | 8 | 2 |
| 28 | 5 | 3 | 6 | 3 | 2 | 1 | 3 |
| 29 | 4 | 4 | 5 | 1 | 5 | 2 | 3 |
| 30 | 1 | 3 | 8 | 3 | 2 | 3 | 3 |

## Design, scoring and verification

**Intervention.** We used local Qwen3-4B in BF16 on an NVIDIA RTX 5000 Ada, with the earlier prompt-insertion code and contrastive logit amplification. Each assignment has four ordered benefits from the prior bank of twelve. In a guided round, the paradox version might say `Consider this paradox. The overall goal gets harder because each step takes less time.` Its risk counterpart says `Consider this risk. The overall goal gets harder while each step takes less time.` Each has a paired easier version. The sampler uses `easier + 8 × (harder − easier)` on logits for 40 intermediate tokens. Both the label and the connective change. These are temporary text cues. No learned prompt was fitted.

**Sampling.** Benefit order advances on active interventions only. After six injections, the next active round continues with benefit 3 of 4. After eight, it continues with benefit 1. Ordinary intermediate temperature is 0.6. The heat control uses 1.5 during the active rounds. All conditions use top-20 sampling and up to 28 final tokens at temperature 1.1 after removing any temporary cue. Only the starting idea and public answers persist as the list of causes. Within an assignment, the sampler reuses the same vocabulary-indexed random draws at each round and token position. The two-answer comparisons include all earlier guidance and pauses. They estimate the immediate effect of withholding the next two interventions. They cannot measure how a path would have evolved under uninterrupted guidance for 30 rounds.

**Reading.** One AI reader used the earlier mechanism codebooks and retained prior grades on exact or normalized matches. Four new codes cover fare-driven route choice, construction delays, corridor traffic and fertilizer burns. The reader reviewed 11,732 previously unseen normalized proposals in shuffled question-specific packets, with the treatment, round, assigned start, history and draw masked. Both possible starts, the question and text-only suggestions were visible. The reader examined abbreviated wording grouped by suggestion, checked selected answers in full and reviewed near-matching wordings with different labels at a word-sequence similarity threshold of 0.915. 2,337 initial suggestions changed before freezing the grades. The assisted reading can miss a nuance or overcount small distinctions, and wording may reveal treatment. No independent human comparison is available.

The uniform classifier check uses word and character TF-IDF, nearest examples and logistic regression on earlier labels. Every evaluated normalized wording for a question is excluded from labeled training. Unlabeled test vocabulary contributes to the TF-IDF weights. The near-match check withholds credit from both members of differently labeled pairs at word-sequence similarity of at least 0.90. These checks measure dependence on coding choices and share the same archived evidence.

**Inference.** The [local plan](PROTOCOL.md) preceded the new samples. We resample 12 whole questions within each set 10,000 times, always retaining paired starts, draws, schedules and continuations together. The independent units for uncertainty are the 24 questions. Ordinary limits use percentiles 2.5 and 97.5. Simultaneous limits use the 95th percentile of the largest absolute centered bootstrap error in each named family. Additional calendar, overlap, prior-stagnation and sensitivity analyses are exploratory. These intervals describe variation across questions in this study. They do not account for grading uncertainty, choice of task bank, or the earlier selection of the two schedules.

**Provenance.** The study comprises 672 main trajectories of 30 proposals and 1,728 two-answer comparisons, with 23,616 stored answer positions. We reused 7,872 positions, including the previously observed first pause, its continuation and the first 16 rounds of the instruction-only path. Of 15,744 additional positions, 15,742 required new model samples. Generation took 90.3 minutes after model loading, with 22.12 GB peak PyTorch allocation. We verified the archives, source digests, prompt and answer tokens, cue schedules, shared histories and reconstructed embedding scores. See the [reproduction instructions](README.md) and [illustrated report](../../../reports/Pause-cycles.pdf).

## Interpretation for the paper

With explicit instructions to propose a different cause, withdrawing contrastively amplified paradox cues briefly increased the rate of discovery from some already guided histories. The effect was clearest when pooling the second and third pauses after eight interventions. It rarely recurred on the same path. The full schedules yielded fewer late discoveries than instruction alone, and neither showed a reliable advantage over matched risk or temperature. The evidence supports occasional redirection, with substantial uncertainty about what paradoxical wording adds.

A direct follow-up would start from ordinary instruction-only histories that have gone several rounds without a new cause. Randomly assign a short paradox cue, a matched risk cue, higher temperature or continued ordinary generation from each identical history. Then give all branches the same ordinary window and have independent readers judge new mechanisms on fresh questions. This separates the value of adding a cue to an already stagnant path from the value of stopping guidance that may itself have encouraged repetition.
