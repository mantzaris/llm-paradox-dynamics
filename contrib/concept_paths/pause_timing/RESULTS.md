# When does pausing paradox guidance help, and how long does the benefit last?

**Qwen3-4B · 20 December 2026 · 24 questions · 96 matched assignments per schedule**

**A pause helped after as few as two paradox injections.** The largest four-answer gain came after eight, with six close behind. The study could not distinguish an optimal time. Across timings, the clearest boost came in the first two answers. Smaller gains remained visible through the sixth answer, with considerable uncertainty about the final two.

Stopping amplified risk sometimes worked almost as well. Returning from high temperature to ordinary sampling produced no consistent increase. This points to a change in which causal explanations the model offers when guidance stops. The evidence for a benefit unique to paradox is weaker.

## The first four answers

The numbers are counts of new, sensible causes over all 96 paths. Each cell reads **continued → paused (change)**. We count a cause only once on any given path. Each break gives both branches four chances per path in this table, followed by two more in the duration analysis. The novelty instruction stays on.

| Pause after | Paradox | Amplified risk | Higher temperature |
| :--- | ---: | ---: | ---: |
| 2 | 84 → 112 (+28) | 96 → 122 (+26) | 111 → 104 (−7) |
| 4 | 74 → 91 (+17) | 82 → 96 (+14) | 75 → 73 (−2) |
| 6 | 56 → 88 (+32) | 63 → 83 (+20) | 61 → 62 (+1) |
| 8 | 40 → 76 (+36) | 51 → 43 (−8) | 56 → 58 (+2) |
| 10 | 34 → 60 (+26) | 40 → 51 (+11) | 40 → 35 (−5) |

The four-answer gain for paradox was positive in both sets of questions at every timing. After allowing for all 15 comparisons, the intervals exclude zero at 2, 6 and 8. The effect does not grow steadily with exposure. The largest **gain** was after eight, but the largest **number of discoveries while paused** was after two. The model had already used many more ideas by round eight.

Risk gained almost as much as paradox after two interventions (+26 versus +28). At eight, the difference was unusually large (+36 for paradox, −8 for risk). After accounting for the ten direct comparisons, the paradox effect exceeds risk only at eight, and exceeds the temperature effect at two and eight.

The break after eight is the previously observed comparison. Its first four answers come from the same draws as the [original control comparison](../pause_controls/RESULTS.md). All five breaks use the same 24 questions and the same starts. Removing eight helps distinguish a pattern across new timings from the observation that led us to try them.

| Pause effect | All timings, 1–4 | Without 8, 1–4 | Without 8, 1–6 |
| :--- | ---: | ---: | ---: |
| Paradox | +0.290 [+0.198, +0.388] | +0.268 [+0.185, +0.359] | +0.365 [+0.255, +0.484] |
| Amplified risk | +0.131 [+0.013, +0.258] | +0.185 [+0.049, +0.323] | +0.195 [+0.029, +0.375] |
| Higher temperature | −0.023 [−0.113, +0.071] | −0.034 [−0.125, +0.063] | −0.070 [−0.177, +0.044] |
| Paradox minus amplified risk | +0.158 [+0.035, +0.283] | +0.083 [−0.042, +0.208] | +0.169 [+0.026, +0.310] |
| Paradox minus higher temperature | +0.313 [+0.175, +0.452] | +0.302 [+0.169, +0.435] | +0.435 [+0.263, +0.612] |

The last two rows subtract the control’s pause effect from the paradox pause effect. Values are discoveries per path, averaged equally over the selected break points. Brackets are 95% question-bootstrap intervals. Each pause comparison holds the preceding history fixed. Comparisons between interventions also reflect the different histories they produced before the break.

## How long did the change last?

**The boost was concentrated early.** Across timings, 96 of the 139 extra discoveries in the first four answers came in the first two. After eight injections, the very next answer accounted for 20 of 36. After six injections, the first answer contributed 10 of 32, and the following three added 22. Six-round paradox gains occupied a relatively narrow range, from 32 to 41.

| Intervention · break | +1 | +2 | +3 | +4 | +5 | +6 | Δ 1–4 | Δ 5–6 | 1–6 total |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox · 2 | +11 | +6 | +2 | +9 | +4 | +1 | +28 | +5 | 119 → 152 (+33) |
| Paradox · 4 | +10 | +12 | 0 | −5 | +10 | +5 | +17 | +15 | 95 → 127 (+32) |
| Paradox · 6 | +10 | +6 | +8 | +8 | +3 | +3 | +32 | +6 | 75 → 113 (+38) |
| Paradox · 8 | +20 | +5 | +8 | +3 | +1 | +4 | +36 | +5 | 55 → 96 (+41) |
| Paradox · 10 | +5 | +11 | +8 | +2 | +6 | +5 | +26 | +11 | 41 → 78 (+37) |
| Amplified risk · 2 | +7 | +11 | 0 | +8 | −3 | +8 | +26 | +5 | 132 → 163 (+31) |
| Amplified risk · 4 | 0 | +10 | 0 | +4 | +8 | −2 | +14 | +6 | 109 → 129 (+20) |
| Amplified risk · 6 | +7 | +9 | +3 | +1 | −4 | +5 | +20 | +1 | 87 → 108 (+21) |
| Amplified risk · 8 | 0 | 0 | −3 | −5 | +2 | +1 | −8 | +3 | 67 → 62 (−5) |
| Amplified risk · 10 | +2 | +7 | +2 | 0 | −9 | +1 | +11 | −8 | 58 → 61 (+3) |
| Higher temperature · 2 | −3 | +1 | −4 | −1 | +3 | −3 | −7 | 0 | 141 → 134 (−7) |
| Higher temperature · 4 | −11 | +1 | +4 | +4 | −1 | −7 | −2 | −8 | 106 → 96 (−10) |
| Higher temperature · 6 | +6 | −1 | −8 | +4 | −5 | +2 | +1 | −3 | 86 → 84 (−2) |
| Higher temperature · 8 | +5 | −6 | +1 | +2 | +7 | −6 | +2 | +1 | 71 → 74 (+3) |
| Higher temperature · 10 | −4 | −2 | +3 | −2 | +1 | −4 | −5 | −3 | 60 → 52 (−8) |

Each + column shows the difference for that round **alone**. The +1 column compares two answers to exactly the same history. The +2 through +6 columns compare paths that can already differ in content. The last column gives six-round counts and their difference. A positive total can persist after the excess flow of new causes has ended.

### Average effect by round

| Round after pause | Paradox, pp | Simultaneous | Risk, pp | Temperature, pp |
| :--- | ---: | ---: | ---: | ---: |
| 1 | +11.7 [+7.5, +15.8] | [+4.8, +18.5] | +3.3 [−1.7, +8.5] | −1.5 [−5.8, +3.3] |
| 2 | +8.3 [+5.4, +11.7] | [+1.5, +15.2] | +7.7 [+1.9, +14.2] | −1.5 [−4.8, +2.5] |
| 3 | +5.4 [+0.2, +10.6] | [−1.5, +12.3] | +0.4 [−3.3, +4.0] | −0.8 [−4.2, +2.3] |
| 4 | +3.5 [+0.6, +6.3] | [−3.3, +10.4] | +1.7 [−2.9, +6.3] | +1.5 [−2.7, +6.0] |
| 5 | +5.0 [+1.5, +8.5] | [−1.9, +11.9] | −1.3 [−4.4, +2.5] | +1.0 [−3.1, +5.2] |
| 6 | +3.8 [+1.5, +6.5] | [−3.1, +10.6] | +2.7 [−1.3, +6.9] | −3.8 [−7.3, 0.0] |

Values are percentage points of paths with a sensible first visit on that round. The simultaneous column accounts for all 18 averages across three interventions and six rounds. These averages summarize five correlated breaks per assignment. All uncertainty estimates retain the question as the unit of resampling.

### How the timing changes the duration

| Pause after | First answer, pp | Answers 2–4 | Answers 5–6 | All six |
| :--- | ---: | ---: | ---: | ---: |
| 2 | +11.5 [+2.1, +21.9] | +0.177 [+0.042, +0.313] | +0.052 [−0.073, +0.188] | +0.344 [+0.146, +0.552] |
| 4 | +10.4 [0.0, +21.9] | +0.073 [−0.042, +0.198] | +0.156 [+0.021, +0.292] | +0.333 [+0.146, +0.531] |
| 6 | +10.4 [−1.0, +22.9] | +0.229 [+0.063, +0.385] | +0.063 [−0.052, +0.177] | +0.396 [+0.208, +0.594] |
| 8 | +20.8 [+11.5, +30.2] | +0.167 [0.000, +0.333] | +0.052 [−0.031, +0.135] | +0.427 [+0.177, +0.667] |
| 10 | +5.2 [−4.2, +14.6] | +0.219 [+0.125, +0.323] | +0.115 [+0.042, +0.198] | +0.385 [+0.240, +0.531] |

This table covers paradox only. The first column of results is in percentage points. All remaining columns show additional discoveries per path over the named window. These are pointwise intervals. The following table uses simultaneous intervals for nine intervention-by-window averages and reports **counts per path** in every column.

| Guidance | +1 | +2–4 | +5–6 |
| :--- | ---: | ---: | ---: |
| Paradox | +0.117 [+0.008, +0.225] | +0.173 [+0.065, +0.281] | +0.088 [−0.021, +0.196] |
| Amplified risk | +0.033 [−0.075, +0.142] | +0.098 [−0.010, +0.206] | +0.015 [−0.094, +0.123] |
| Higher temperature | −0.015 [−0.123, +0.094] | −0.008 [−0.117, +0.100] | −0.027 [−0.135, +0.081] |

Only the first two averaged paradox rounds and the second risk round cleared the simultaneous bounds for the 18 individual averages. Considering all 30 paradox timing-by-round comparisons, the only one to clear its simultaneous bound was the first answer after eight (+20.8 percentage points, 95% simultaneous interval +6.3 to +35.4).

The middle three answers together contributed another 0.173 discoveries per paradox path. Answers five and six still contributed 0.088 on average. Their ordinary interval was +0.048 to +0.127, but the simultaneous interval includes zero. After four injections the last two answers added 15, compared with five after eight. Those counts suggest a later effect on some paths. They do not establish a different duration for each timing. Guidance remained off, and observation ended at six answers. We cannot tell when the effect ends or whether it persists after guidance resumes.

### Was the boost longer at any particular timing?

As an additional check after inspecting the data, we compared equally long windows. Across the 480 matched paradox comparisons the first two answers added 96 discoveries, the middle two added 43 and the final two added 42. The middle and late counts are close. This pattern is consistent with a large initial change followed by a smaller one. It does not tell us where the smaller change ends.

| Intervention | Answers 1–2 | Answers 3–4 | Answers 5–6 | Decline from first pair to last |
| :--- | ---: | ---: | ---: | ---: |
| Paradox | +0.200 [+0.092, +0.308] | +0.090 [−0.019, +0.198] | +0.088 [−0.021, +0.196] | +0.113 [+0.004, +0.221] |
| Amplified risk | +0.110 [+0.002, +0.219] | +0.021 [−0.088, +0.129] | +0.015 [−0.094, +0.123] | +0.096 [−0.013, +0.204] |
| Higher temperature | −0.029 [−0.138, +0.079] | +0.006 [−0.102, +0.115] | −0.027 [−0.135, +0.081] | −0.002 [−0.110, +0.106] |

These are changes in discoveries per path with simultaneous 95% intervals for 14 estimates, covering the 12 cells and two between-intervention differences in decline. The decline is the first pair’s gain minus the final pair’s gain. Paradox declined by 0.017 [−0.092, +0.125] more than risk and 0.115 [+0.006, +0.223] more than temperature. Without the earlier break at eight, the estimated decline for paradox was 0.089 [−0.031, +0.208]. The first two rounds still showed a gain individually in the comparison of 18 averaged round effects, with or without eight.

We also compared each pair of paradox timings directly on three outcomes, the final two answers, the decline and the six-answer total. **None of the 30 comparisons excluded zero**, even using their individual intervals. For instance, the apparent extra late gain after four versus eight was 0.104 per path [−0.052, +0.260] before adjustment and [−0.281, +0.490] after adjustment. The data leave considerable room for differences in how long the boost lasts.

### Did the same paths keep finding ideas?

| Pause after | Pause only | Continue only | Both | Neither | First, then another | All three two-round blocks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 19 | 8 | 18 | 51 | 18 → 30 | 6 → 14 |
| 4 | 19 | 9 | 17 | 51 | 17 → 20 | 7 → 6 |
| 6 | 18 | 8 | 6 | 64 | 10 → 16 | 4 → 7 |
| 8 | 27 | 7 | 5 | 57 | 5 → 21 | 2 → 5 |
| 10 | 11 | 6 | 6 | 73 | 8 → 9 | 0 → 2 |

Each row counts 96 matched paradox paths. The first four outcome columns classify the first answer after the break. The last two columns read continued → paused. A path qualifies for the penultimate column if it finds a cause immediately and another in the remaining five rounds. The last column requires a discovery in each of answers 1–2, 3–4 and 5–6. Neither metric conditions on success in one branch alone.

## Did the uninterrupted path get there later?

Of 146 first-answer discoveries after pausing paradox, the continued sibling mentioned 24 at the same time and 37 later. **It never mentioned the remaining 85 during the six answers.** In the opposite direction, 43 of the continued sibling’s 90 immediate discoveries remained absent from the paused path. The difference includes changes in which ideas were explored as well as earlier access to shared ideas.

Across all six answers there were 371 discoveries on paused paths that their siblings never mentioned and 207 in the reverse direction. Even after removing both starting ideas and anything mentioned by instruction alone through the matched round, the counts were 158 and 116. These totals pool 480 comparisons on the same 96 assignments. A mechanism can contribute on more than one path.

Finding new causes continuously was uncommon. Pausing produced a discovery on the first answer and again later on 96 of 480 paths, versus 58 with uninterrupted paradox. Only 34 versus 19 found at least one in each of the three two-answer blocks.

| Pause after | New at +1 | Also named at +1 | First named later | Still absent at +6 | All six, absent from other path | Also outside both starts and plain |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 26 → 37 | 8 → 9 | 5 → 13 | 13 → 15 | 69 → 92 | 43 → 39 |
| 4 | 26 → 36 | 7 → 7 | 6 → 8 | 13 → 21 | 53 → 85 | 30 → 33 |
| 6 | 14 → 24 | 3 → 3 | 5 → 4 | 6 → 17 | 35 → 68 | 21 → 27 |
| 8 | 12 → 32 | 1 → 1 | 5 → 5 | 6 → 26 | 33 → 73 | 14 → 36 |
| 10 | 12 → 17 | 4 → 4 | 3 → 7 | 5 → 6 | 17 → 53 | 8 → 23 |

The left value follows the continuous paradox path and checks the paused sibling. The right value reverses the direction. The three columns after the +1 total partition those discoveries by the other path’s first mention of the same cause. Even weak mentions count as matches. The final two columns use discoveries across all six rounds. The strictest column also removes both supplied starting causes and any mechanism mentioned by instruction alone through the same endpoint.

| Intervention | All six | Absent on sibling | Also outside starts and plain | Absent among first-round hits |
| :--- | ---: | ---: | ---: | ---: |
| Paradox | +0.377 [+0.260, +0.498] | +0.342 [+0.217, +0.475] | +0.088 [+0.010, +0.167] | +0.088 [+0.056, +0.119] |
| Amplified risk | +0.146 [−0.006, +0.308] | +0.106 [−0.044, +0.267] | +0.071 [−0.033, +0.185] | +0.017 [−0.021, +0.054] |
| Higher temperature | −0.050 [−0.156, +0.058] | −0.042 [−0.135, +0.054] | −0.048 [−0.123, +0.023] | +0.002 [−0.031, +0.033] |

The second table shows changes per path averaged over all five timings. A positive value means the paused branch found more causes meeting that definition than the continuous branch. An absence in this matched sample says nothing about whether a different draw could have found that cause.

## What the model actually proposed

These six selected pairs also appear as shortcuts in the viewer. The letters and numbers identify the question set, starting idea and draw within that set. The excerpts preserve the model’s wording, including awkward phrasing. They illustrate mechanisms and grading decisions. The tables above cover all paths.

**A late switch to a different cause.** In the backup question (B, b, 1), the first six paradox rounds kept coming back to full storage and interrupted uploads. With the pause, the model proposed three new mechanisms in six answers.

- At +1 it proposed “Cloud backup settings misconfigured cause photos to never sync, leading to unintentional loss.”
- At +3 it proposed “Cloud app updates overwrite old photos without user confirmation, causing unintentional deletion.”
- At +5 it proposed “Cloud app permissions grant full access to stored media, enabling unauthorized apps to delete photos during backups.”

The uninterrupted sibling repeated the server outage at +1. At +5 it gave “users neglect to verify backup status, leading to forgotten photos being deleted post-backup.” The model had already mentioned user deletion, initially in a weak explanation. That exhausted the code. The six-round comparison was 3 to 0. The permissions mechanism is the clearest departure from storage and upload failures.

**A common first idea followed by different directions.** For express trains (B, a, 1), after two paradox rounds, both branches immediately proposed transfer delays. Two answers later, the paused branch gave “Increased congestion on express routes forces trains to slow down, offsetting speed gains and extending overall travel time.” At +5 it added “Express trains running only during peak hours increase wait times for off-peak passengers, extending average travel duration.” The continuous branch kept returning to transfers, crowding and reduced local service. The paused path found four new mechanisms and the continuous one found one.

**An earlier arrival at the same idea.** For free museum weekends (A, b, 2), the fifth answer after six paradox rounds was “Free weekends may overload facilities, reducing visitor comfort and deterring annual attendance.” The other branch reached crowding one answer later with “Free weekends cause overcrowding, deterring visitors from attending on weekdays due to negative perceptions of the museum's ambiance.” A shorter observation window would have classified this cause as exclusive to the pause.

**A case where continued paradox did better.** For bicycle tune-ups (B, a, 1), after four rounds, the paused branch ended with “Free tune-ups encourage cycling for leisure, increasing usage and strain on bikes, raising breakdown risk.” The path already contained extra mileage. At the same +6 position the continued branch proposed a change in load per trip. “Free tune-ups encourage riders to carry heavier loads, increasing mechanical stress and breakdowns.” The six-round score favored continuation by two causes to one.

**A comparable switch after risk.** For customer support (B, a, 2), after two risk rounds the paused branch moved from unresolved issues to “User fatigue from repeated self-service attempts may drive increased calls for direct support.” At +5 it gave “Users may call more if self-service lacks multilingual support, forcing non-English speakers to seek assistance.” The continuous branch at +5 gave “Users misinterpret self-service guidance, escalating calls for clarification.” The starting idea already covered confusion. The pause added three new mechanisms versus one with uninterrupted risk.

**A tie with different content.** For the same backup assignment, both temperature branches found two discoveries after six heated rounds. At +5 the cooled path introduced a storage quota. “Cloud backup fails due to app’s limited storage quota exceeding without user notification.” At +6 the still-heated path proposed “Cloud backup accidentally uploads photos with incorrect metadata, causing misplacement in folders.” The same number of discoveries can describe a different set of mechanisms.

## Does this improve the entire search?

| Pause after | End at round | Instruction alone | Paradox | Amplified risk | Higher temperature | Paused paradox minus instruction, per path |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 216 | 189 → 222 | 207 → 238 | 228 → 221 | +0.063 [−0.250, +0.375] |
| 4 | 10 | 243 | 210 → 242 | 234 → 254 | 259 → 249 | −0.010 [−0.417, +0.396] |
| 6 | 12 | 264 | 229 → 267 | 258 → 279 | 284 → 282 | +0.031 [−0.344, +0.396] |
| 8 | 14 | 289 | 244 → 285 | 274 → 269 | 299 → 302 | −0.042 [−0.469, +0.385] |
| 10 | 16 | 313 | 251 → 288 | 292 → 295 | 319 → 311 | −0.260 [−0.708, +0.188] |

The instruction column means the novelty request alone from the start. The other totals read continued → paused. All entries count discoveries from round 1 through the stated endpoint. Across rows the time budgets differ. Compare within rows.

**No timing showed a clear overall advantage over instruction alone.** Consider the break after eight. At that point paradox had found 189 mechanisms, versus 216 with instruction alone. During the next six it found 96 after pausing, 55 if continued, and 73 with instruction alone. The gain of 41 relative to continuing left the paused total at 285, four below the instruction-only total of 289. Waiting until ten left a larger observed deficit by round 16.

| Pause after | Before stopping | Next four | Next six | Before, instruction alone | Next four, instruction alone | Next six, instruction alone |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 70 | 112 | 152 | 78 | 105 | 138 |
| 4 | 115 | 91 | 127 | 134 | 82 | 109 |
| 6 | 154 | 88 | 113 | 183 | 60 | 81 |
| 8 | 189 | 76 | 96 | 216 | 48 | 73 |
| 10 | 210 | 60 | 78 | 243 | 46 | 70 |

This separates what the paradox history had already found before stopping from what was found next. Instruction alone supplies a reference at the same absolute rounds. A large response to stopping can partly reflect how many mechanisms the guided path had left unexplored.

## Sensibility, repetition and entropy

| Intervention · break | Sensible, 1–6 | Repeated wording | Nearest distance¹ | Intermediate bits/token | Final bits/token |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Paradox · 2 | 62.2% → 66.0% | 10.9% → 8.3% | 0.204 → 0.224 | 0.879 → 0.697 | 0.838 → 0.942 |
| Paradox · 4 | 63.2% → 66.0% | 14.1% → 9.4% | 0.173 → 0.188 | 0.880 → 0.709 | 0.809 → 0.898 |
| Paradox · 6 | 61.8% → 67.4% | 15.6% → 9.5% | 0.155 → 0.168 | 0.885 → 0.706 | 0.783 → 0.861 |
| Paradox · 8 | 62.7% → 63.9% | 17.7% → 13.5% | 0.141 → 0.162 | 0.887 → 0.713 | 0.748 → 0.830 |
| Paradox · 10 | 61.6% → 67.9% | 21.0% → 13.9% | 0.130 → 0.146 | 0.895 → 0.714 | 0.715 → 0.816 |
| Amplified risk · 2 | 63.7% → 70.3% | 9.5% → 6.6% | 0.195 → 0.210 | 0.974 → 0.700 | 0.874 → 0.934 |
| Amplified risk · 4 | 66.5% → 71.7% | 11.3% → 8.2% | 0.169 → 0.182 | 0.986 → 0.707 | 0.847 → 0.904 |
| Amplified risk · 6 | 68.8% → 67.9% | 12.7% → 8.0% | 0.147 → 0.166 | 0.985 → 0.710 | 0.822 → 0.891 |
| Amplified risk · 8 | 70.8% → 65.6% | 12.5% → 11.5% | 0.131 → 0.146 | 0.987 → 0.711 | 0.803 → 0.851 |
| Amplified risk · 10 | 73.1% → 69.4% | 17.2% → 12.3% | 0.119 → 0.137 | 0.981 → 0.707 | 0.758 → 0.828 |
| Higher temperature · 2 | 61.5% → 67.4% | 7.8% → 8.0% | 0.229 → 0.211 | 2.024 → 0.698 | 0.980 → 0.924 |
| Higher temperature · 4 | 62.2% → 65.6% | 8.5% → 6.4% | 0.202 → 0.197 | 2.037 → 0.708 | 0.948 → 0.920 |
| Higher temperature · 6 | 63.5% → 69.4% | 9.5% → 11.3% | 0.179 → 0.169 | 2.027 → 0.708 | 0.918 → 0.879 |
| Higher temperature · 8 | 65.8% → 67.7% | 12.0% → 13.5% | 0.164 → 0.152 | 2.029 → 0.708 | 0.878 → 0.828 |
| Higher temperature · 10 | 66.7% → 66.5% | 14.4% → 13.7% | 0.145 → 0.156 | 2.005 → 0.710 | 0.844 → 0.826 |

¹ Distance is one minus the largest MiniLM cosine similarity to the starting idea or an earlier proposal, averaged over sensible answers. Repeated wording is a normalized text match to any earlier proposal. Sensible answers include repeats. The two entropy measures are average bits per token, first for the intermediate sample and then for the final answer. All estimates cover six rounds and read continued → paused.

Across the 2,880 follow-up positions per side for paradox, sensible answers rose from 1,794 to 1,907 (62.3% to 66.2%). Sensible repeats fell from 1,409 to 1,341, and the number of weak or unusable answers fell by 113. Together these changes account for 181 extra discoveries (385 to 566). Exact normalized repetitions fell from 457 to 315.

Averaged across timings, the nearest-history distance for sensible proposals rose from 0.160 to 0.178. Across all answers the paired difference was +0.016 [0.004, 0.031]. This is a measure of text similarity. The mechanism grades provide a separate test of conceptual change.

Intermediate entropy fell from 0.885 to 0.708 bits per token when paradox paused, while final-answer entropy rose from 0.779 to 0.870. Cooling the temperature control produced a much larger intermediate drop (2.024 to 0.707) without a comparable discovery gain. The direction of entropy change depends on the sampling stage. A single entropy figure cannot explain which ideas appeared.

| Intervention · break | Sensible new | Sensible repeats | Weak or unusable | New at +1 and again | Two or more new |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Paradox · 2 | 119 → 152 | 239 → 228 | 218 → 196 | 18 → 30 | 37 → 48 |
| Paradox · 4 | 95 → 127 | 269 → 253 | 212 → 196 | 17 → 20 | 27 → 32 |
| Paradox · 6 | 75 → 113 | 281 → 275 | 220 → 188 | 10 → 16 | 19 → 34 |
| Paradox · 8 | 55 → 96 | 306 → 272 | 215 → 208 | 5 → 21 | 13 → 28 |
| Paradox · 10 | 41 → 78 | 314 → 313 | 221 → 185 | 8 → 9 | 12 → 21 |
| Amplified risk · 2 | 132 → 163 | 235 → 242 | 209 → 171 | 20 → 27 | 39 → 53 |
| Amplified risk · 4 | 109 → 129 | 274 → 284 | 193 → 163 | 21 → 23 | 31 → 39 |
| Amplified risk · 6 | 87 → 108 | 309 → 283 | 180 → 185 | 10 → 18 | 19 → 32 |
| Amplified risk · 8 | 67 → 62 | 341 → 316 | 168 → 198 | 5 → 5 | 16 → 14 |
| Amplified risk · 10 | 58 → 61 | 363 → 339 | 155 → 176 | 7 → 7 | 15 → 15 |
| Higher temperature · 2 | 141 → 134 | 213 → 254 | 222 → 188 | 32 → 27 | 46 → 45 |
| Higher temperature · 4 | 106 → 96 | 252 → 282 | 218 → 198 | 14 → 8 | 31 → 25 |
| Higher temperature · 6 | 86 → 84 | 280 → 316 | 210 → 176 | 11 → 14 | 26 → 21 |
| Higher temperature · 8 | 71 → 74 | 308 → 316 | 197 → 186 | 11 → 10 | 16 → 16 |
| Higher temperature · 10 | 60 → 52 | 324 → 331 | 192 → 193 | 6 → 1 | 15 → 9 |

The first three outcome columns partition the 576 proposals per schedule. The last two count paths out of 96. The weak category includes irrelevant, incoherent or causally insufficient suggestions.

## How reliable are the timing comparisons?

| Intervention · break | Set A Δ | Set B Δ | Change per path, 95% interval | Simultaneous 95% | Questions + / = / − |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Paradox · 2 | +11 | +17 | +0.292 [+0.156, +0.438] | [+0.010, +0.573] | 15 / 6 / 3 |
| Paradox · 4 | +5 | +12 | +0.177 [0.000, +0.365] | [−0.104, +0.458] | 11 / 6 / 7 |
| Paradox · 6 | +14 | +18 | +0.333 [+0.167, +0.500] | [+0.052, +0.615] | 15 / 6 / 3 |
| Paradox · 8 | +16 | +20 | +0.375 [+0.167, +0.573] | [+0.094, +0.656] | 16 / 4 / 4 |
| Paradox · 10 | +11 | +15 | +0.271 [+0.146, +0.396] | [−0.010, +0.552] | 17 / 3 / 4 |
| Amplified risk · 2 | +23 | +3 | +0.271 [+0.063, +0.479] | [−0.010, +0.552] | 12 / 7 / 5 |
| Amplified risk · 4 | +5 | +9 | +0.146 [−0.094, +0.396] | [−0.135, +0.427] | 12 / 3 / 9 |
| Amplified risk · 6 | +6 | +14 | +0.208 [+0.063, +0.365] | [−0.073, +0.490] | 12 / 6 / 6 |
| Amplified risk · 8 | −7 | −1 | −0.083 [−0.250, +0.083] | [−0.365, +0.198] | 6 / 9 / 9 |
| Amplified risk · 10 | +12 | −1 | +0.115 [−0.031, +0.250] | [−0.167, +0.396] | 12 / 4 / 8 |
| Higher temperature · 2 | 0 | −7 | −0.073 [−0.260, +0.115] | [−0.354, +0.208] | 9 / 4 / 11 |
| Higher temperature · 4 | −1 | −1 | −0.021 [−0.240, +0.198] | [−0.302, +0.260] | 10 / 1 / 13 |
| Higher temperature · 6 | −3 | +4 | +0.010 [−0.146, +0.167] | [−0.271, +0.292] | 10 / 3 / 11 |
| Higher temperature · 8 | +1 | +1 | +0.021 [−0.115, +0.167] | [−0.260, +0.302] | 9 / 5 / 10 |
| Higher temperature · 10 | −2 | −3 | −0.052 [−0.188, +0.094] | [−0.333, +0.229] | 5 / 9 / 10 |

The first two columns are changes in four-round discovery counts across 48 paths per set. The effect and its bounds are per path across both sets. Simultaneous intervals cover all 15 pause effects. The last column counts questions with a positive, zero or negative effect across their four assignments.

### Does paradox differ from the controls?

| Pause after | Paradox minus risk | Simultaneous | Paradox minus temperature | Simultaneous |
| :--- | ---: | ---: | ---: | ---: |
| 2 | +0.021 [−0.208, +0.250] | [−0.323, +0.365] | +0.365 [+0.156, +0.594] | [+0.021, +0.708] |
| 4 | +0.031 [−0.208, +0.281] | [−0.313, +0.375] | +0.198 [−0.063, +0.458] | [−0.146, +0.542] |
| 6 | +0.125 [−0.083, +0.323] | [−0.219, +0.469] | +0.323 [+0.083, +0.573] | [−0.021, +0.667] |
| 8 | +0.458 [+0.208, +0.719] | [+0.115, +0.802] | +0.354 [+0.073, +0.635] | [+0.010, +0.698] |
| 10 | +0.156 [−0.042, +0.365] | [−0.188, +0.500] | +0.323 [+0.146, +0.490] | [−0.021, +0.667] |

Both comparisons subtract the control’s pause effect from the paradox effect. The simultaneous intervals cover all ten comparisons. An interval spanning zero leaves the direction uncertain.

### Do the paradox timings differ from one another?

| Earlier minus later break | Four-round difference per path | Simultaneous 95% interval |
| :--- | ---: | ---: |
| 2 minus 4 | +0.115 [−0.135, +0.375] | [−0.198, +0.427] |
| 2 minus 6 | −0.042 [−0.229, +0.146] | [−0.354, +0.271] |
| 2 minus 8 | −0.083 [−0.344, +0.198] | [−0.396, +0.229] |
| 2 minus 10 | +0.021 [−0.188, +0.250] | [−0.292, +0.333] |
| 4 minus 6 | −0.156 [−0.344, +0.042] | [−0.469, +0.156] |
| 4 minus 8 | −0.198 [−0.365, −0.010] | [−0.510, +0.115] |
| 4 minus 10 | −0.094 [−0.292, +0.104] | [−0.406, +0.219] |
| 6 minus 8 | −0.042 [−0.302, +0.188] | [−0.354, +0.271] |
| 6 minus 10 | +0.063 [−0.125, +0.260] | [−0.250, +0.375] |
| 8 minus 10 | +0.104 [−0.104, +0.313] | [−0.208, +0.417] |

Every simultaneous interval spans zero. The unadjusted comparison between four and eight favored eight, but the adjusted interval runs from −0.510 to +0.115 for four minus eight. The gain after six differed from the gain after eight by only four discoveries over 96 paths. The sample cannot resolve that small difference.

### Does the reading method change the result?

| Intervention · break | Main | Broader groups | Both starts excluded | Weak accepted | ≤12 words | Unflagged | Suggestions |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox · 2 | +28 | +15 | +19 | +34 | −2 | +28 | +14 |
| Paradox · 4 | +17 | +3 | +17 | +9 | +16 | +17 | +4 |
| Paradox · 6 | +32 | +10 | +32 | +30 | +9 | +32 | +16 |
| Paradox · 8 | +36 | +9 | +33 | +31 | +5 | +36 | +36 |
| Paradox · 10 | +26 | +12 | +23 | +25 | +7 | +27 | +11 |
| Amplified risk · 2 | +26 | +4 | +21 | +19 | +10 | +27 | +1 |
| Amplified risk · 4 | +14 | +3 | +10 | +10 | +5 | +16 | −3 |
| Amplified risk · 6 | +20 | +3 | +15 | +19 | +3 | +20 | +5 |
| Amplified risk · 8 | −8 | −1 | −6 | +2 | −7 | −10 | −8 |
| Amplified risk · 10 | +11 | +1 | +7 | +17 | −3 | +11 | +5 |
| Higher temperature · 2 | −7 | −5 | −6 | −12 | −4 | −5 | −23 |
| Higher temperature · 4 | −2 | −2 | 0 | −9 | 0 | −1 | −14 |
| Higher temperature · 6 | +1 | +9 | −1 | −11 | +7 | +1 | −13 |
| Higher temperature · 8 | +2 | −5 | +1 | +1 | 0 | −1 | +2 |
| Higher temperature · 10 | −5 | −5 | −4 | −11 | −2 | −5 | −15 |

Numbers are four-round count changes. Broader groups merge related codes from the earlier studies. The next checks exclude both possible starting ideas, treat all recognizable weak suggestions as sensible, or require compliance with the 12-word request. Unflagged suppresses credit for both members of similarly worded pairs with conflicting grades, using word-sequence similarity of 0.90 or more. The suggestions column applies unedited text-classifier labels to the previously unseen answers. These are sensitivity checks using the same paths and codebooks.

Across timings, the four-answer gain after paradox fell from 0.290 to 0.102 [0.040, 0.171] discoveries per path under the broader mechanism groups, and to 0.073 [0.023, 0.123] when restricted to 12 words. Suppressing credit for 85 wordings in 46 similar pairs with different labels left the average at 0.292. The size of the effect depends on the granularity of the codebook and how strictly we apply the length request.

### What if old and new answers receive the same automated treatment?

The main reading reuses archived labels for familiar wording and reviews new answers with assistance. After inspecting the results we also applied a single classifier per question to every answer, including the archived prefixes. We removed every tested normalized wording for that question from the labeled training set. The TF-IDF vocabulary and weights still use the unlabeled texts. This checks one source of grading asymmetry. The classifier still draws on the same earlier judgments and can misread unusual causes. The table gives changes per path over the first four answers with pointwise 95% intervals.

| Reading and timings | Paradox | Amplified risk | Temperature | Paradox minus risk | Paradox minus temperature |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Main, all five | +0.290 [+0.198, +0.388] | +0.131 [+0.013, +0.258] | −0.023 [−0.113, +0.071] | +0.158 [+0.035, +0.283] | +0.313 [+0.175, +0.452] |
| Suggestions for new texts, all five | +0.169 [+0.073, +0.267] | 0.000 [−0.113, +0.115] | −0.131 [−0.221, −0.038] | +0.169 [+0.035, +0.308] | +0.300 [+0.169, +0.435] |
| One classifier per question, all five | +0.190 [+0.106, +0.271] | +0.083 [−0.017, +0.192] | −0.050 [−0.104, +0.004] | +0.106 [−0.002, +0.217] | +0.240 [+0.152, +0.329] |
| Main, omit eight | +0.268 [+0.185, +0.359] | +0.185 [+0.049, +0.323] | −0.034 [−0.125, +0.063] | +0.083 [−0.042, +0.208] | +0.302 [+0.169, +0.435] |
| Suggestions for new texts, omit eight | +0.117 [+0.031, +0.208] | +0.021 [−0.107, +0.151] | −0.169 [−0.263, −0.076] | +0.096 [−0.034, +0.240] | +0.286 [+0.164, +0.417] |
| One classifier per question, omit eight | +0.180 [+0.091, +0.271] | +0.125 [+0.016, +0.237] | −0.044 [−0.099, +0.010] | +0.055 [−0.060, +0.172] | +0.224 [+0.122, +0.331] |

This uniform check yielded paradox gains of 19, 14, 24, 22 and 12 at the five breaks. Six now had the largest estimate. The direction of the mean paradox effect and its advantage over cooling survived. The estimated late gain at +5–6 fell to 0.044 [−0.004, +0.094].

Without the break at eight, the main reading gives a six-answer advantage for paradox over risk of 0.169 [0.026, 0.310] per path. Under uniform classification that becomes 0.107 [−0.057, +0.255]. The longer-window difference is worth testing on new questions with independent human judgments.

## Round counts and question differences

| Intervention · break | +1 | +2 | +3 | +4 | +5 | +6 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox · 2 | 26 → 37 | 19 → 25 | 26 → 28 | 13 → 22 | 14 → 18 | 21 → 22 |
| Paradox · 4 | 26 → 36 | 13 → 25 | 14 → 14 | 21 → 16 | 12 → 22 | 9 → 14 |
| Paradox · 6 | 14 → 24 | 21 → 27 | 12 → 20 | 9 → 17 | 12 → 15 | 7 → 10 |
| Paradox · 8 | 12 → 32 | 9 → 14 | 12 → 20 | 7 → 10 | 7 → 8 | 8 → 12 |
| Paradox · 10 | 12 → 17 | 7 → 18 | 7 → 15 | 8 → 10 | 3 → 9 | 4 → 9 |
| Amplified risk · 2 | 26 → 33 | 24 → 35 | 29 → 29 | 17 → 25 | 22 → 19 | 14 → 22 |
| Amplified risk · 4 | 29 → 29 | 17 → 27 | 22 → 22 | 14 → 18 | 11 → 19 | 16 → 14 |
| Amplified risk · 6 | 22 → 29 | 14 → 23 | 11 → 14 | 16 → 17 | 15 → 11 | 9 → 14 |
| Amplified risk · 8 | 11 → 11 | 16 → 16 | 15 → 12 | 9 → 4 | 8 → 10 | 8 → 9 |
| Amplified risk · 10 | 15 → 17 | 9 → 16 | 8 → 10 | 8 → 8 | 14 → 5 | 4 → 5 |
| Higher temperature · 2 | 39 → 36 | 27 → 28 | 23 → 19 | 22 → 21 | 15 → 18 | 15 → 12 |
| Higher temperature · 4 | 23 → 12 | 22 → 23 | 15 → 19 | 15 → 19 | 18 → 17 | 13 → 6 |
| Higher temperature · 6 | 15 → 21 | 15 → 14 | 18 → 10 | 13 → 17 | 15 → 10 | 10 → 12 |
| Higher temperature · 8 | 18 → 23 | 13 → 7 | 15 → 16 | 10 → 12 | 5 → 12 | 10 → 4 |
| Higher temperature · 10 | 15 → 11 | 10 → 8 | 5 → 8 | 10 → 8 | 8 → 9 | 12 → 8 |

These are the underlying continued → paused counts for each round after each break. The corresponding uninterrupted path is reused at multiple absolute rounds. The study does not treat each cell as a separate replication.

| Set | Question | After 2 | After 4 | After 6 | After 8 | After 10 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| B | lights | 0 | +2 | 0 | +2 | +2 |
| B | returns | +3 | −1 | +3 | +1 | +1 |
| B | faq | +1 | +5 | +4 | +2 | +3 |
| B | flowers | 0 | +1 | +2 | +1 | 0 |
| B | renew | 0 | +1 | 0 | +3 | +2 |
| B | backup | +2 | +5 | +5 | +5 | +1 |
| B | commute | 0 | 0 | 0 | 0 | 0 |
| B | alerts | +2 | −2 | 0 | +1 | +2 |
| B | repair | +1 | +2 | −2 | +6 | +2 |
| B | barrels | +2 | +1 | +2 | 0 | +1 |
| B | express | +5 | −1 | +2 | −1 | −1 |
| B | practice | +1 | −1 | +2 | 0 | +2 |
| A | buffet | −1 | 0 | 0 | −1 | +2 |
| A | gym | −1 | 0 | 0 | +2 | +1 |
| A | bus | +2 | −1 | +1 | −1 | +1 |
| A | solar | +3 | −1 | +3 | +1 | +1 |
| A | quiet | 0 | −2 | +1 | 0 | +2 |
| A | checkout | +2 | +2 | +2 | +3 | +2 |
| A | fast | +2 | 0 | −1 | −3 | −1 |
| A | office | +2 | 0 | +1 | +3 | −1 |
| A | trees | +1 | +3 | +3 | +2 | +1 |
| A | refill | +2 | 0 | −1 | +3 | 0 |
| A | museum | 0 | +2 | +3 | +4 | +4 |
| A | delivery | −1 | +2 | +2 | +3 | −1 |

Each entry above is the change in the number of new sensible causes after pausing paradox over the next four rounds, summed over a single question’s four assignments. The question IDs match the saved data.

## Design and scoring

All 24 everyday questions came from the [original control comparison](../pause_controls/RESULTS.md). Set A contains the earlier 12 questions and set B the 12 introduced for the pause study. Each question has two supplied starts and two draws for each start. Each of the resulting 96 assignments has one instruction-only path and six schedules per intervention. The model received this request in every condition, including ordinary generation.

> Use a different causal mechanism from every idea listed so far, including the current idea.

**Intervention.** The model was Qwen3-4B in BF16 on a local 32 GB NVIDIA RTX 5000 Ada. The sampler used Mehdi’s prompt-insertion machinery with temporary text and contrastive logit amplification. No fitted soft prompt was used. Each assignment used four benefits in a repeating order from the earlier bank of twelve. Paradox and risk used the same benefits and order. For instance, the former said `Consider this paradox. The overall goal gets harder because each step takes less time.` The latter said `Consider this risk. The overall goal gets harder while each step takes less time.` Each had a matching easier version. Guided logits were `easier + 8 × (harder − easier)`. The two conditions change both the label and the connective.

**Sampling.** The ordinary temperature for the 40 intermediate tokens was 0.6. The high-temperature condition used 1.5 for those tokens only. The sampler dropped any temporary cue before generating up to 28 final tokens at 1.1. Both stages used top-20 sampling and common vocabulary-indexed random draws for each assignment, round and token position. Each new round retained the same opening, assigned start and all prior public answers. The temporary intermediate text was discarded between rounds.

**Timing.** For every intervention and break, the paused and uninterrupted paths shared the entire prefix and first follow-up input before the intervention. The paused branch used ordinary generation for six rounds. The sibling continued guidance. Later differences include the consequences of the paths’ different answers. There was no restart in the follow-up. A pause after two covers rounds 3–8. The other pauses cover rounds 5–10, 7–12, 9–14 and 11–16. A longer prefix also changes what remains undiscovered and the next position in the cycle of four cues. These comparisons cannot separate cumulative exposure from the stage of the search.

**Reading.** The reader assigned one main mechanism and a plausibility grade within each question. An explanation had to make sense for the question and give a cause absent from the supplied starting idea and all earlier proposals. A weak but identifiable mention used up that mechanism. Incoherent responses earned nothing. Novelty is relative to this history. We did not score factual accuracy, recovery of an intended answer, or originality relative to training data.

After reusing earlier judgments on exact or normalized matches, one AI reader reviewed 7,644 new normalized wordings. The packets concealed the intervention, assigned start, timing, round, draw and history. They showed the question, both possible starts and the codebook. A text-only classifier trained on earlier grades for the same question suggested labels. The reader reviewed them grouped by suggestion, with common wording shortened, and checked selected proposals in full. Before freezing grades the reader also checked pairs with word-sequence similarity of at least 0.915 and different grades, including earlier wordings. The final grades changed 1,533 suggestions and were saved before viewing new treatment totals. The suggestions and the reader rely on prior judgments. Wording can still hint at the intervention. There are no independent human agreement estimates.

**Uncertainty.** The [analysis plan](PROTOCOL.md) specified the first four rounds as the main window and six rounds of observation. All confidence intervals resample 12 complete questions within each set, 10,000 times, keeping each question’s starts, draws, interventions and timings together. Each question has equal weight. Ordinary bounds are the 2.5th and 97.5th percentiles. Simultaneous bounds use the 95th percentile of the largest absolute centered bootstrap error in the specified family. The four families comprise 15 pause effects, 10 paradox versus control differences, 10 paradox timing differences and 30 individual paradox rounds. The supplementary averaged round and grouped-window bands cover 18 and nine comparisons, respectively. These exploratory intervals reflect question variation only. They do not account for reader uncertainty or the earlier selection of eight.

**Provenance.** The eight-intervention comparison through four more rounds and uninterrupted paths through round 12 are reused observations. The four other cutoffs and all six-round endpoints extend the earlier study. The 1,824 schedules contain 23,424 answer positions, including shared histories. Of 9,024 added positions, 8,982 required new model samples after matching identical requests. Generation took 26.5 minutes after loading, with 20.99 GB peak PyTorch allocation. We checked source hashes, inherited histories, seeds, cue order, decoded answers and recomputed embedding scores. See the [reproduction notes](README.md) and [illustrated report](../../../reports/Pause-timing.pdf).

## Interpretation for the paper

With an explicit novelty request, interrupting repeated paradox guidance shifted the model toward additional plausible causal mechanisms over a range of stopping times. The effect was clearest in the first two answers. Some of the new ideas remained absent from uninterrupted paths six answers later. A similar effect occurred after amplified risk, particularly at early breaks. The study supports an early increase in the rate of discovery relative to continued guidance. It leaves the best stopping time, the exact duration and the contribution of paradoxical wording unresolved.

A useful independent test would vary the cue phase separately from the number of prior interventions, use fresh questions and blinded human ratings, and extend the ordinary-generation window. That would help separate an effect of stopping a repetitive cue from the effect of its specific wording or the number of unexplored mechanisms left.

## Follow-up with repeated two-round breaks

The [30-round study](../pause_cycles/RESULTS.md) reuses these first breaks and adds two later ones per schedule. At the second and third breaks together, pausing after eight paradox interventions yielded 30 new plausible causes versus 12 from continued interventions on the same histories. Only one of 96 paths found a new cause at both later breaks. In rounds 21–30 the instruction alone produced 57 discoveries, compared with 39 for paradox 6+2 and 34 for paradox 8+2.
