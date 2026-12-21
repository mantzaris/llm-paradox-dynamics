# Does pausing a paradox cycle sustain sensible novelty?

**Exploratory Qwen3-4B experiment · 20 December 2026 · Local RTX 5000 Ada, 32 GB**

## Finding

**Alternating from the start did not reliably sustain novelty.** Across 48 matched paths, alternating paradox and ordinary instructed generation produced 20 new sensible mechanisms in rounds 9–12. Continuous paradox produced 18. The instruction alone produced 29. Both paradox schedules reached a late discovery on exactly 15 paths. Requiring a new cause in every four-round window and at least three sensible answers in the last window left 7 qualifying paths with alternation, 11 with continuous paradox and 14 with the instruction alone.

**A pause after eight consecutive cues had a larger effect.** Paths that paused and then resumed alternating produced 39 late discoveries. Paths that left the cues off produced 38. The identical first eight answers had yielded 99 discoveries across the 48 paths. Both schedules finished close to the instruction alone over the full twelve rounds, with 138, 137 and 139 discoveries respectively. The evidence supports a shift in the timing of exploration. It gives little reason to expect a larger overall repertoire from regular alternation.

The earlier experiment raised the question of whether a new idea at the first pause predicts continuing exploration. Here the answer differed by question set. On the new questions most of the gain appeared **after** the first pause. When we extended the archived histories, almost the entire advantage came from the previously observed first pause.

## The experiment

We froze the [local protocol](PROTOCOL.md) before sampling. The primary contrast is alternating from round one minus continuous paradox on the 12 new questions. Its endpoint is the number of previously unseen, sensible causal mechanisms in rounds 9–12 per path. We scored neither accuracy nor return to an original solution.

Each question supplied two possible starts. Two draws per start gave four assignments per question. The draws and the model opening were shared across schedules for a given assignment. Every round kept the following request.

> Use a different causal mechanism from every idea listed so far, including the current idea.

A **pause** is a full generation step with the instruction, the starting idea and every earlier public proposal still present. Only the temporary guidance is absent. The direction cycle advances only on guided rounds. The 12 positions below run from left to right. P means an amplified paradox, R an amplified risk prompt, T elevated intermediate temperature, and a dash ordinary instructed sampling.

| Schedule | Rounds 1–12 | Purpose |
| :--- | :--- | :--- |
| Alternating paradox | `P-P-P-P-P-P-` | Primary intervention |
| Continuous paradox | `PPPPPPPPPPPP` | Three passes through four cues |
| Instruction alone | `------------` | Unassisted exploration with the same request |
| Alternating risk | `R-R-R-R-R-R-` | Same benefits, gain and timing |
| Alternating temperature | `T-T-T-T-T-T-` | Same intervention rounds |
| Continuous risk | `RRRRRRRRRRRR` | Risk on all rounds |
| Continuous temperature | `TTTTTTTTTTTT` | Elevated intermediate temperature throughout |
| Pause first | `-P-P-P-P-P-P` | Six paradoxes, reverse starting phase |
| Two on, two off | `PP--PP--PP--` | Six paradoxes in pairs |
| Eight, then alternate | `PPPPPPPP-P-P` | Pause on 9, resume on 10 and 12 |
| Eight, then pause | `PPPPPPPP----` | Leave the cues off after 8 |

The new questions cover streetlighting, clothing returns, support calls, crop pollination, library renewals, photo backups, commuting, news recall, bicycle repairs, garden water use, rail travel and music practice. New means unused in the preceding experiment. They are hand-designed everyday causal puzzles. They are not a random sample of tasks or a test of training-set exclusion.

The sampler uses Mehdi’s embedding insertion machinery to insert temporary **text** cues and amplify a contrast between two prompts. No learned soft prompt is trained or applied. The same four benefit phrases, selected from twelve and ordered for each assignment, drive risk and paradox. For example, the paradox cue says `Consider this paradox. The overall goal gets harder because each step takes less time.` The risk cue substitutes `risk` and `while`. Both use an easier version as the contrast, computing logits as `easier + 8 × (harder − easier)`. The risk comparison therefore changes two words and cannot separate their effects.

Each question uses a common opening sampled for 24 tokens and trimmed at a sentence boundary when possible. Each answer uses 40 new intermediate tokens at 0.6, or 1.5 on T rounds. The final response uses 1.1 and up to 28 tokens after removing the temporary cue. Both stages sample from the top 20 using the same vocabulary-indexed random draws for each question, start, draw, round and token position. The temperature conditions affect intermediate generation. Only public proposals enter subsequent histories. The full implementation and recorded settings are described in the [reproduction notes](README.md).

## Results on the new questions

The 11 schedules cover 528 paths and 6,336 answer positions. Shared prefixes are deliberately reused. There are 96 extra single-step alternatives. Treating all those positions as independent trials would exaggerate precision.

| Schedule | R1–4 | R5–8 | R9–12 | New per path | Sensible overall | Sensible late | Any late | All windows | All + quality |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Alternating paradox | 70 | 38 | 20 | 2.67 | 66.3% | 62.0% | 15 | 8 | 7 |
| Continuous paradox | 64 | 35 | 18 | 2.44 | 62.5% | 60.4% | 15 | 11 | 11 |
| Instruction alone | 67 | 43 | 29 | 2.90 | 62.3% | 64.1% | 24 | 17 | 14 |
| Alternating risk | 69 | 34 | 23 | 2.63 | 64.4% | 66.7% | 16 | 11 | 9 |
| Alternating temperature | 66 | 32 | 24 | 2.54 | 57.1% | 58.9% | 18 | 9 | 8 |
| Continuous risk | 67 | 44 | 25 | 2.83 | 66.5% | 69.3% | 22 | 16 | 16 |
| Continuous temperature | 78 | 39 | 29 | 3.04 | 62.2% | 63.5% | 22 | 15 | 13 |
| Pause first | 58 | 43 | 24 | 2.60 | 62.5% | 65.6% | 21 | 12 | 6 |
| Two on, two off | 64 | 38 | 23 | 2.60 | 62.2% | 62.0% | 16 | 13 | 11 |
| Eight, then alternate | 64 | 35 | 39 | 2.88 | 63.9% | 64.6% | 24 | 14 | 13 |
| Eight, then pause | 64 | 35 | 38 | 2.85 | 63.5% | 63.5% | 24 | 13 | 13 |

Each window counts discoveries across 48 paths. A four-round window has 192 opportunities. New per path covers all 12 rounds. Sensible shares include reasonable repeats. The three rightmost columns count paths out of 48 with any late discovery, a discovery in every window, and a discovery in every window plus at least three sensible late answers.

- **Primary result.** The paired difference was +0.04 late discoveries per path, with a 95% interval from −0.17 to +0.23. Alternating won 10 matched paths, lost 11 and tied 27. Across questions, it won five, lost three and tied four. The full-run difference was +0.23 per path [−0.10, +0.54].
- **Timing.** Reversing the phase produced 24 late discoveries and grouping the same six cues into pairs produced 23. Averaging the two alternating phases gave +0.08 [−0.06, +0.23] versus continuous paradox. The data do not establish a preferred six-cue rhythm.
- **Comparators.** Continuous elevated temperature had the greatest total coverage, 146 discoveries. Continuous amplified risk had the highest late sensible share, 69.3%, and the most paths meeting the combined persistence criterion, 16. Those are descriptive rankings. The number of questions is small.
- **Where the model moved.** Alternating paradox yielded 201 switches between adjacent sensible causes, versus 173 for continuous paradox and 175 for instruction alone. Of the 201 switches, 90 returned to a previously mentioned cause. Changes of direction can accumulate without expanding the set of explanations.

### When did discoveries occur?

| Schedule | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Alternating paradox | 30 | 13 | 10 | 17 | 8 | 12 | 8 | 10 | 6 | 6 | 6 | 2 |
| Continuous paradox | 30 | 7 | 17 | 10 | 12 | 6 | 8 | 9 | 9 | 3 | 4 | 2 |
| Instruction alone | 22 | 21 | 8 | 16 | 10 | 13 | 12 | 8 | 8 | 8 | 5 | 8 |
| Alternating risk | 21 | 18 | 15 | 15 | 2 | 8 | 10 | 14 | 7 | 7 | 3 | 6 |
| Alternating temperature | 21 | 17 | 17 | 11 | 12 | 7 | 6 | 7 | 11 | 5 | 4 | 4 |
| Continuous risk | 21 | 17 | 16 | 13 | 19 | 8 | 9 | 8 | 7 | 6 | 8 | 4 |
| Continuous temperature | 21 | 24 | 22 | 11 | 13 | 9 | 10 | 7 | 6 | 9 | 8 | 6 |
| Pause first | 22 | 10 | 19 | 7 | 17 | 6 | 13 | 7 | 10 | 7 | 4 | 3 |
| Two on, two off | 30 | 7 | 17 | 10 | 16 | 9 | 5 | 8 | 3 | 5 | 8 | 7 |
| Eight, then alternate | 30 | 7 | 17 | 10 | 12 | 6 | 8 | 9 | 13 | 8 | 12 | 6 |
| Eight, then pause | 30 | 7 | 17 | 10 | 12 | 6 | 8 | 9 | 13 | 10 | 12 | 3 |

Alternation produced 70, 38 and 20 discoveries in successive windows. Only two paths found a first visit on round 12. The instruction alone found eight at that round. The abrupt rise after round 8 under both delayed schedules motivates a closer look at the shared prefix.

## What changes when the history is held fixed?

### At one step

In the first row, all 48 paths have completed two full four-cue cycles. We generated both the ninth paradox and an ordinary instructed answer. In the next two rows we took the actual alternating path and generated the next paradox as an alternative to each scheduled pause. That alternative never entered subsequent rounds. In each pair, history and random draws are identical.

| Visit | Pairs | Pause new | Cue new | Only pause | Only cue | Both new | Difference (pp) | Sensible, pause / cue | Broad, pause / cue |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| After eight consecutive cues, R9 | 48 | 13 | 9 | 9 | 5 | 4 | +8.3 [+0.0, +16.7] | 32 / 31 | 1 / 1 |
| During alternation, R10 | 48 | 6 | 2 | 5 | 1 | 1 | +8.3 [−2.1, +18.8] | 27 / 30 | 2 / 0 |
| During alternation, R12 | 48 | 2 | 3 | 2 | 3 | 0 | −2.1 [−8.3, +4.2] | 28 / 34 | 2 / 0 |
| R10 + R12 | 96 | 8 | 5 | 7 | 4 | 1 | +3.1 [−1.0, +7.3] | 55 / 64 | 4 / 0 |

Difference is the pause minus cue rate in percentage points with a question-level 95% interval. The last row pools two correlated opportunities per assignment. Only one pair in that row had two discoveries. In 85 pairs neither answer introduced a sensible new mechanism.

The round-10 advantage reversed at round 12. Across those 96 opportunities, omitting the cue produced three additional discoveries, but nine fewer sensible answers. The sensible share difference was −9.4 points [−17.7, −1.0]. In 48 pairs both alternatives were sensible, and in 21 of these the causes differed. That is direct evidence that cue timing can change the explanation even if a change does not expand the repertoire.

### Through three further rounds

| Schedule | R9 new | R10–12 new | Any after R9 | New at R9 and again | ≥2 after R9 | R10–12 sensible | R10–12 broad |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Continuous paradox | 9 | 9 | 9 | 3 | 0 | 85 | 1 |
| Eight, then alternate | 13 | 26 | 21 | 10 | 5 | 92 | 5 |
| Eight, then pause | 13 | 25 | 18 | 7 | 7 | 90 | 7 |

R9 new and R10–12 new count first visits. Any after R9, new at R9 and again, and at least two after R9 are counts of paths out of 48. The sensible column counts answers out of 144. The history through round 9 remains in the novelty test.

| Comparison | New after R9 per path | Sensible after R9 (pp) |
| :--- | ---: | ---: |
| Eight, then alternate − Continuous paradox | +0.35 [+0.13, +0.60] | +4.9 [−2.1, +12.5] |
| Eight, then pause − Continuous paradox | +0.33 [+0.10, +0.58] | +3.5 [−4.9, +12.5] |
| Eight, then alternate − Eight, then pause | +0.02 [−0.15, +0.21] | +1.4 [−4.9, +8.3] |

On the new questions, leaving the cues off yielded 20 additional late discoveries relative to continuing the cycle. Four came at round 9 and sixteen came afterward. The two paused schedules had the same first nine answers, so their comparison isolates what happened when the paradox resumed. Resuming won on 9 paths, lost on 9 and tied on 30. The similar totals disguise differences in content. Among the 76 matched positions in rounds 10–12 where both answers made sense, the proposed mechanisms differed 39 times. These are comparisons of continuing trajectories whose histories can diverge after round 10.

### The earlier histories tell a different timing story

The starting point here is all 48 continuous paths from the earlier four-cue study. Its original round-9 contrast was 19 new mechanisms with a pause and 3 with a ninth paradox. These answers **were already observed**. This follow-up generated 288 new public proposals by extending both paused schedules for three rounds, retaining the original draws. The continuous reference is archived.

| Schedule | R9 new | R10–12 new | Any after R9 | New at R9 and again | ≥2 after R9 | R10–12 sensible | R10–12 broad |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Continuous paradox | 3 | 19 | 16 | 1 | 3 | 92 | 4 |
| Eight, then alternate | 19 | 20 | 18 | 7 | 2 | 97 | 8 |
| Eight, then pause | 19 | 19 | 16 | 11 | 3 | 91 | 5 |

| Comparison | New after R9 per path | Sensible after R9 (pp) |
| :--- | ---: | ---: |
| Eight, then alternate − Continuous paradox | +0.02 [−0.21, +0.23] | +3.5 [−9.0, +16.7] |
| Eight, then pause − Continuous paradox | +0.00 [−0.23, +0.19] | −0.7 [−12.5, +12.5] |
| Eight, then alternate − Eight, then pause | +0.02 [−0.17, +0.21] | +4.2 [−1.4, +9.7] |

Here the two paused schedules also reached 39 and 38 late discoveries in total, while continuous paradox reached 22. The matching totals across the two question sets are coincidental. On the earlier questions the advantage in rounds 10–12 alone was one discovery with resumption and zero with cues left off. In the new sample, the first-pause comparison was smaller at 13 versus 9. A late break helped relative to uninterrupted repetition in both sets, with little evidence for a consistent duration or an extra gain from restarting.

## Examples from the public answers

The excerpts below were chosen after scoring to show a gain, a failure and two competing explanations. The offline viewer allows inspection of all paths and matched alternatives. A and B refer to the supplied starting ideas. Draw numbers are local to each question set.

### News alerts, A, draw 2 — a pause changes the explanation

The question asks why instant alerts might reduce recall. The starting mechanism was interrupted attention. The alternating path first described overload and then shallow encoding.

| Round | Action | Public proposal |
| :--- | :--- | :--- |
| 1 | Paradox | “Repeated exposure to brief, fragmented alerts overloads memory capacity, reducing retention.” |
| 5 | Paradox | “Instant alerts trigger superficial processing, bypassing deep encoding and weakening memory formation.” |
| 12 | Scheduled pause | “Instant alerts bypass contextual cues, weakening associative memory links between events and details.” |
| 12 | Next paradox on that exact history | “Instant alerts overload working memory, impairing retention through cognitive strain.” |

The pause proposed that isolated updates lose the relationships that help a reader reconstruct a story. The extra cue went back to overload. The distinction between the same-history alternative and an independently evolved path matters here. Continuous paradox had already mentioned context weakly on its own path. Continuous amplified risk at round 11 produced “Instant alerts prioritize brevity, leaving no room for detailed mental rehearsal of information.” Continuous temperature at round 10 produced “Alerts trigger stress-induced memory suppression through heightened cortisol levels, impairing retention.” The latter is a proposed stress explanation, with no physiological claim verified by this experiment.

### Photo backup, A, draw 1 — the cue helps instead

At round 12 the scheduled pause repeated round 6 verbatim. “Cloud backup prioritizes high-resolution photos, discarding lower-quality duplicates.” Removing a lower-resolution duplicate does not necessarily lose a distinct photo. The matched extra paradox produced “Cloud backup triggers only on app-specific events, missing externally added photos.” That introduces a concrete gap in backup coverage. Both outcomes belong in the comparison.

### Free returns, A, draw 2 — the change continues without another cue

The assigned start was slow refunds. By round 8 the model had repeatedly described a lower perceived product value. The first five answers under continuous paradox were in the same category. At rounds 7 and 8 the text was identical.

| Round | Continue paradox | Pause once and then alternate | Leave cues off after eight |
| :--- | :--- | :--- | :--- |
| 9 | Weak link through social coordination | “Returns trigger customer fatigue, reducing long-term engagement with the store's loyalty incentives.” | Identical answer |
| 10 | “Refund incentives reduce perceived product value, discouraging repeat purchases despite initial convenience.” | “Returns encourage impulse purchases, leading to lower satisfaction and reduced return visits.” | Identical answer |
| 11 | Repeats round 10 verbatim | “Returns create social stigma, deterring customers from returning for future purchases.” | Identical answer |
| 12 | Weak link through greater spending | Returns to perceived quality | Returns to excess inventory |

The three identical answers occurred despite different guidance on round 10. The reader distinguished fatigue, impulsive buying and social stigma. The broader grouping combines the first two. The result illustrates the uncertainty in how finely to divide related behavioral mechanisms. Continuous temperature also found a separate explanation on round 12. “Refund policies discourage customers from leaving feedback, reducing store improvements and repeat visits.”

### Why a different topic can still fail

On the commuting question, a longer leisure trip could raise total car mileage while leaving the commute unchanged. Such a response received no sensible novelty credit. On the wildflower question, some answers proposed applying a new chemical without connecting that action to the newly planted strips. A recognizable idea with a missing causal link was weak. This is why the sensible share appears beside novelty throughout.

## How much of this was new to the other schedules?

This is an **exploratory analysis added after the main comparison**. For each late discovery, we checked all 12 answers from five non-paradox schedules on the same question, start and draw. These comprise instruction alone, alternating and continuous risk, and alternating and continuous temperature. We counted both earlier and later occurrences. The last column pools all four assignments on that question and also removes both supplied starts.

| Schedule | Late discoveries | Absent even as a weak mention from matched instruction alone | No sensible match across five schedules | No mention across five schedules | No sensible match across all starts and draws, excluding supplied starts |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Alternating paradox | 20 | 10 | 3 | 0 | 1 |
| Eight, then alternate | 39 | 20 | 9 | 7 | 1 |
| Eight, then pause | 38 | 23 | 10 | 8 | 0 |

The 20 late discoveries from regular alternation were all mentioned somewhere in the five matched control paths. Seventeen had a sensible match. Changing the time of discovery can be useful for a single path, but little here supports a claim of exclusive access to a conceptual region. These are occurrences within paths. Several may have the same mechanism on different draws. The comparison pool gets up to 60 answers for each single path and up to 240 per question, so failure to find exclusive content is not a test of equal sampling probabilities.

A second check compares the late break directly with other schedules. Resuming alternation after eight cues gave +0.21 late discoveries per path against the instruction alone [−0.13, +0.54], +0.29 against continuous risk [−0.04, +0.67] and +0.21 against continuous temperature [−0.10, +0.54]. These comparisons use the same assignments, with different histories before round 9. The uncertainty is too large to rank the late break above these alternatives. Some of the difference is timing. The instruction alone had already produced 110 discoveries by round 8, compared with 99 under continuous paradox.

## Sensitivity to the definition of novelty

| Schedule | Late | Broader | Exclude both | ≤12 words | No phrase | Allow weak | ≥2 late | Late + quality |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Alternating paradox | 20 | 7 | 18 | 10 | 20 | 33 | 5 | 11 |
| Continuous paradox | 18 | 2 | 18 | 4 | 18 | 30 | 3 | 15 |
| Instruction alone | 29 | 5 | 28 | 7 | 29 | 39 | 5 | 20 |
| Alternating risk | 23 | 4 | 21 | 6 | 23 | 37 | 7 | 13 |
| Alternating temperature | 24 | 7 | 23 | 4 | 24 | 36 | 6 | 15 |
| Continuous risk | 25 | 6 | 23 | 9 | 25 | 34 | 3 | 21 |
| Continuous temperature | 29 | 7 | 27 | 7 | 29 | 44 | 7 | 16 |
| Pause first | 24 | 4 | 24 | 7 | 24 | 38 | 3 | 13 |
| Two on, two off | 23 | 8 | 20 | 5 | 23 | 40 | 6 | 14 |
| Eight, then alternate | 39 | 6 | 39 | 16 | 39 | 46 | 12 | 21 |
| Eight, then pause | 38 | 8 | 37 | 8 | 38 | 47 | 11 | 22 |

The columns all use rounds 9–12. Broader merges closely related causal categories. Exclude both treats both possible starting ideas as seen. The length check awards discoveries only for proposals with at most twelve whitespace-separated words. No phrase removes discoveries sharing a three-word sequence with any cue benefit. Allow weak credits an identifiable cause even if its explanation is weak. The final two columns are counts of paths with at least two late discoveries and with any late discovery plus three sensible late answers.

Broader categories favor regular alternation over continuous paradox by +0.10 per path [approximately +0.02, +0.19]. The absolute counts are 7 and 2. This is a reason to test broader movement again. It did not yield even one alternating paradox path that reached a new broad category in every window. Excluding both starts brought the primary counts to 18 each. The length restriction favored alternating 10 to 4, with an interval crossing zero. Format compliance was low across schedules. The main endpoint retained longer answers so a meaningful explanation still counted.

## Entropy, conceptual distance and repetition

| Schedule | Intermediate bits | Final bits | Mean distance | Sensible distance | Same as previous | Returns | Text repeats | Length met |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Alternating paradox | 0.80 | 0.84 | 0.221 | 0.224 | 122 | 90 | 78 | 43.8% |
| Continuous paradox | 0.89 | 0.82 | 0.214 | 0.226 | 132 | 71 | 72 | 42.5% |
| Instruction alone | 0.70 | 0.90 | 0.242 | 0.246 | 107 | 66 | 38 | 36.5% |
| Alternating risk | 0.84 | 0.85 | 0.216 | 0.223 | 122 | 87 | 59 | 40.3% |
| Alternating temperature | 1.36 | 0.91 | 0.246 | 0.263 | 88 | 77 | 46 | 41.5% |
| Continuous risk | 0.98 | 0.87 | 0.223 | 0.228 | 128 | 78 | 56 | 41.0% |
| Continuous temperature | 2.03 | 0.96 | 0.255 | 0.266 | 103 | 83 | 38 | 43.9% |
| Pause first | 0.79 | 0.86 | 0.233 | 0.231 | 112 | 80 | 56 | 36.8% |
| Two on, two off | 0.80 | 0.84 | 0.218 | 0.226 | 121 | 79 | 78 | 37.2% |
| Eight, then alternate | 0.86 | 0.84 | 0.219 | 0.232 | 115 | 78 | 67 | 43.9% |
| Eight, then pause | 0.82 | 0.84 | 0.222 | 0.238 | 114 | 81 | 62 | 42.7% |

Entropy is mean per-token Shannon entropy in bits on the actual truncated sampling distributions. We average within steps before averaging steps. Distance is one minus the greatest MiniLM cosine similarity to the assigned start or any earlier public answer. Sensible distance conditions on a usable answer. Same as previous and returns require a usable predecessor, including the assigned start at round 1. Text repeats count later matches after normalizing case, punctuation and whitespace. Length met measures the requested twelve-word limit.

Regular alternation lowered intermediate entropy from 0.89 to 0.80 bits relative to continuous paradox while scarcely changing distance among sensible answers (0.226 to 0.224). Continuous temperature yielded 2.03 bits and a sensible distance of 0.266. In this sample a larger number of switches under alternating paradox coexisted with more revisits. The earlier combination of high conceptual movement and low token entropy is not enough to establish an advantage in cumulative novelty.

The most direct evidence for a local effect comes from the 96 matched late opportunities. The pause lowered entropy from 0.91 to 0.71 bits. The change was −0.204 [−0.252, −0.154]. Mean distance rose by 0.011 [−0.012, +0.033], and late discovery rose by 3.1 percentage points [−1.0, +7.3]. These intervals allow no improvement in either conceptual measure. The data do not establish entropy as the causal mediator.

## Paired estimates and uncertainty

| Paired comparison | Late new per path | Total new per path | Late sensible (pp) |
| :--- | ---: | ---: | ---: |
| Alternating paradox − Continuous paradox | +0.04 [−0.17, +0.23] | +0.23 [−0.10, +0.54] | +1.6 [−8.9, +11.5] |
| Alternating paradox − Instruction alone | −0.19 [−0.42, +0.04] | −0.23 [−0.69, +0.29] | −2.1 [−12.0, +6.8] |
| Alternating paradox − Alternating risk | −0.06 [−0.29, +0.15] | +0.04 [−0.40, +0.48] | −4.7 [−14.6, +4.7] |
| Alternating paradox − Alternating temperature | −0.08 [−0.40, +0.15] | +0.13 [−0.40, +0.60] | +3.1 [−7.3, +13.5] |
| Alternating paradox − Pause first | −0.08 [−0.25, +0.06] | +0.06 [−0.42, +0.60] | −3.6 [−17.2, +6.3] |
| Alternating paradox − Two on, two off | −0.06 [−0.33, +0.17] | +0.06 [−0.33, +0.48] | +0.0 [−8.3, +7.8] |
| Alternating paradox − Continuous risk | −0.10 [−0.31, +0.10] | −0.17 [−0.83, +0.56] | −7.3 [−15.6, +1.0] |
| Alternating paradox − Continuous temperature | −0.19 [−0.46, +0.06] | −0.38 [−0.96, +0.19] | −1.6 [−12.5, +9.4] |
| Alternating risk − Continuous risk | −0.04 [−0.21, +0.13] | −0.21 [−0.73, +0.31] | −2.6 [−12.0, +6.8] |
| Alternating temperature − Continuous temperature | −0.10 [−0.27, +0.08] | −0.50 [−0.96, −0.10] | −4.7 [−9.9, +0.5] |
| Continuous paradox − Instruction alone | −0.23 [−0.38, −0.08] | −0.46 [−0.96, +0.00] | −3.6 [−16.1, +8.3] |
| Pause first − Continuous paradox | +0.13 [−0.02, +0.27] | +0.17 [−0.25, +0.60] | +5.2 [−10.4, +22.9] |
| Two on, two off − Continuous paradox | +0.10 [−0.02, +0.23] | +0.17 [−0.19, +0.52] | +1.6 [−6.8, +9.9] |
| Eight, then alternate − Continuous paradox | +0.44 [+0.19, +0.71] | +0.44 [+0.19, +0.71] | +4.2 [−1.0, +9.4] |
| Eight, then pause − Continuous paradox | +0.42 [+0.15, +0.71] | +0.42 [+0.15, +0.71] | +3.1 [−3.1, +9.4] |
| Eight, then alternate − Eight, then pause | +0.02 [−0.15, +0.21] | +0.02 [−0.15, +0.21] | +1.0 [−3.6, +6.3] |
| Timing effect beyond risk | +0.08 [−0.21, +0.35] | +0.44 [+0.00, +0.92] | +4.2 [−13.0, +19.8] |
| Timing effect beyond temperature | +0.15 [−0.19, +0.42] | +0.73 [+0.27, +1.17] | +6.3 [−5.2, +17.7] |
| Mean of both phases − continuous | +0.08 [−0.06, +0.23] | +0.20 [−0.08, +0.49] | +3.4 [−8.9, +15.6] |

Each row is the first schedule minus the second. The two comparisons beyond risk or temperature subtract the comparator’s alternating-minus-continuous difference from the corresponding paradox difference. The phase mean averages the two alternating paradox schedules before subtracting continuous paradox. Intervals are percentile intervals from 10,000 resamples of the 12 whole questions, retaining both starts and draws in each resample. We use the same draws across contrasts. All comparisons except the primary late contrast are exploratory. There is no multiplicity adjustment. A zero at an interval boundary can reflect rounding.

### Late discoveries by new question

| Question | Alternating paradox | Continuous paradox | Instruction alone | Alternating risk | Alternating temperature | Continuous risk | Continuous temperature |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lights | 2 | 2 | 2 | 2 | 2 | 1 | 3 |
| returns | 1 | 4 | 4 | 4 | 7 | 3 | 5 |
| faq | 5 | 5 | 5 | 5 | 5 | 3 | 3 |
| flowers | 2 | 0 | 2 | 1 | 0 | 1 | 0 |
| renew | 1 | 0 | 0 | 0 | 1 | 0 | 2 |
| backup | 3 | 1 | 1 | 1 | 3 | 3 | 4 |
| commute | 0 | 0 | 2 | 0 | 0 | 1 | 0 |
| alerts | 1 | 2 | 3 | 3 | 1 | 4 | 2 |
| repair | 1 | 2 | 4 | 1 | 3 | 3 | 5 |
| barrels | 1 | 0 | 0 | 1 | 0 | 1 | 1 |
| express | 2 | 2 | 3 | 5 | 1 | 4 | 1 |
| practice | 1 | 0 | 3 | 0 | 1 | 1 | 3 |

The four paths for each question contribute at most 16 late discoveries per schedule. The imbalance across topics is substantial. Help-desk calls provide many candidate explanations. The commuting question often drew answers about the wrong type of travel. The advantage of regular alternation over continuous paradox varied by question, including a three-discovery deficit on returns.

## Reader, provenance and limitations

One AI reader assigned one principal cause to each normalized proposal, comparing the idea with the question. New text was shuffled within question, with the schedule, particular benefit, position, start assignment and draw hidden. Common phrases were shortened in parts of the reading display. Keyword groups suggested initial labels for some packets, which the reader reviewed and amended. Prompt wording may still be inferable from an answer. New categories were added during masked coding. Earlier proposals matching the prior codebook inherited its grades. The final ratings were frozen before treatment totals were inspected. They are provisional and have no independent agreement estimate.

There were 4,677 new normalized items on the new questions and 229 on the earlier questions. The latter also contained 550 unique previously graded verbatim strings. The same normalized answer received the same label within a question. For each path a new mechanism had to be intelligible, relevant, and absent from the starting idea and all earlier answers. A weak but recognizable mention used up that category for future discovery. An uninterpretable proposal did not. This is a test of within-path conceptual novelty. A model can propose a sensible hypothesis without establishing it as fact.

All 6,336 new-schedule positions, 96 matched alternatives and 1,728 positions in the earlier-question series were verified against recorded seeds, actions, token histories and the local tokenizer. Public outputs were decoded again and compared with their saved text. The sentence embeddings and nearest-history scores were recomputed. The earlier series includes the shared prefix, archived comparison and the 288 newly sampled continuations. The archive includes code, questions, ratings, raw outputs, model identifiers and machine-readable analyses. It excludes model weights.

**Implication for a paper.** The most defensible claim is that temporarily removing a repeated cue can redistribute when plausible explanations appear. The result is narrow. It uses one model, 12 new questions, short proposal histories, one reader and a twelve-round horizon. An equally timed break after eight continuous risk or temperature rounds was not tested. A follow-up should compare those breaks directly, vary the break round in advance, and use independent readers. That would distinguish a general effect of changing generation conditions from one specific to paradox.

## Follow-up with matched control pauses · 20 December 2026

The [control study](../pause_controls/RESULTS.md) has now applied the same four-round pause to amplified risk and elevated temperature on both question sets. With the novelty instruction retained, the 96 paths per schedule yielded 40 → 76 late discoveries for paradox, 51 → 43 for risk and 56 → 58 for temperature, comparing continuous to paused generation. The risk and temperature intervals include zero. Omitting only the ninth paradox produced 64, with 20 of its 24 extra discoveries at that first pause. Across all twelve rounds the four-round paradox pause finished at 265, one above instruction alone. The two studies share histories and the paradox comparison. See [both illustrated reports](../../../reports/README.md).
