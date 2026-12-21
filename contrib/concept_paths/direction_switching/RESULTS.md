# Does changing a paradox’s direction sustain sensible novelty?

**Local Qwen3-4B pilot · 19–20 December 2026 · 12 causal questions · 48 paired paths per policy · 12 rounds**

## Finding

**The history-based direction rule produced occasional new explanations, with no detectable improvement over a fixed paradox in late exploration.** Across the 48 paths it yielded 15 new, sensible mechanisms, versus 11 for a fixed direction, 8 for amplified risk with the same switching rule and 7 for higher temperature at repetition. Switching and fixed paradox each produced **two** discoveries in rounds 9–12. Both of the switching policy’s late discoveries were the first discovery on their path. No switching path added a new cause both before and after round 8.

In a separate follow-up, every method received one explicit request for a different mechanism. Switching then found **39** new causes in the same four-round window, versus **54** for the request alone and **55** for the request plus switching risk. Asking for novelty made the model explore more and give more weak explanations. There was no evidence that the history-based paradox improved that trade-off.

**Implication for the paper.** The model can respond to a change of causal emphasis on individual occasions. That observation does not establish sustained exploration or a special effect of paradox. The strongest result here concerns the task instruction. A controller can recognize and act on almost every repetition while the model continues to give the same answer. An explicit request for a different cause is an essential control for the next study.

## Main experiment

Each question described a desirable change that could backfire, such as installing self-checkouts to shorten queues. Each path began with one supplied explanation. At every round the model saw the start and its earlier answers. A discovery needed to be a sensible, specific explanation absent from the whole path. A plausible repeat contributes to sensibility alone. A return to a previously visited cause earns no new credit.

The original user request ended with the following instruction.

> Give one plausible mechanism in at most twelve words. Write only the mechanism.

When the detector signaled repetition, the **switching paradox** introduced a temporary cue about the goal becoming harder because of an apparent benefit. At the first signal we assigned a benefit such as greater trust. At each later signal we chose the unused benefit least similar to the ideas so far. The **fixed paradox** reused the first benefit at every signal. The assigned direction and sampling draws were paired. All four targeted paradox policies had identical histories up to the first switch.

The main outcome was discoveries during rounds 9–12. Each row covers 48 paths and 576 answers, including the 192 late answers. Counts are summed over paths. The same idea can count once on each path. The word *new* always refers to a first visit on that path. It makes no claim of originality outside the experiment.

| Policy | Pulses / path | New / path | New total | Rounds 1–4 | 5–8 | 9–12 | Paths with late discovery / 48 | Sensible / 576 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Switching paradox | 10.29 | 0.31 | 15 | 9 | 4 | 2 | 2 | 419 (72.7%) |
| Fixed paradox | 10.38 | 0.23 | 11 | 6 | 3 | 2 | 2 | 408 (70.8%) |
| Shuffled directions | 10.10 | 0.35 | 17 | 9 | 4 | 4 | 4 | 429 (74.5%) |
| Four-direction cycle | 10.19 | 0.38 | 18 | 9 | 3 | 6 | 6 | 435 (75.5%) |
| Switching amplified risk | 10.58 | 0.17 | 8 | 7 | 1 | 0 | 0 | 394 (68.4%) |
| Fixed amplified risk | 10.56 | 0.17 | 8 | 6 | 2 | 0 | 0 | 427 (74.1%) |
| Generic paradox on alarm | 10.46 | 0.29 | 14 | 10 | 3 | 1 | 1 | 399 (69.3%) |
| Heat on alarm | 10.62 | 0.15 | 7 | 5 | 2 | 0 | 0 | 458 (79.5%) |
| Generic paradox every round | 12.00 | 0.40 | 19 | 16 | 3 | 0 | 0 | 415 (72.0%) |
| Heat every round | 12.00 | 0.25 | 12 | 7 | 4 | 1 | 1 | 451 (78.3%) |

**Reading the pattern.** Switching yielded 9, 4 and 2 discoveries in successive four-round windows. Its four-discovery lead over a fixed paradox appeared entirely before the late window. The two late counts were tied both on the six reused questions and on the six new ones. The fixed policy in this comparison uses a specific initial benefit. Generic paradox instead refers to the current approach working well. The latter gave 19 discoveries when applied every round, 16 of them in the first window and 10 in round 1, before an alarm was possible.

**Alternative ways of changing direction.** Shuffling benefits without replacement gave 17 total and 4 late discoveries. Cycling through four shuffled benefits gave 18 and 6. The six late cycle discoveries came from silent rooms, self-checkouts and shared calendars, two each. Only two cycling paths added a mechanism both earlier and late. The order-based policies are worth retesting independently. The data do not show that choosing the least similar unused benefit was better than a simple schedule.

### Did the same path keep adding ideas?

The first four columns count paths out of 48. *Earlier and late* means at least one discovery in rounds 1–8 and another in 9–12. *All three windows* requires a discovery in each four-round block. Stays and returns count transitions out of 576 opportunities, treating the start as the first known cause. A stay repeats the preceding usable cause. A return moves from a different usable cause to a previously mentioned one. Weak answers interrupt adjacency. Text repeats count repeated answers after lowercasing and normalizing punctuation and spacing, excluding the start.

| Policy | No discovery | At least two | Earlier and late | All three windows | Stays | Returns | Normalized text repeats |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Switching paradox | 34 | 1 | 0 | 0 | 396 | 3 | 432 |
| Fixed paradox | 38 | 1 | 0 | 0 | 390 | 1 | 449 |
| Shuffled directions | 34 | 3 | 3 | 0 | 399 | 7 | 428 |
| Four-direction cycle | 33 | 3 | 2 | 0 | 402 | 7 | 425 |
| Switching amplified risk | 40 | 0 | 0 | 0 | 377 | 2 | 453 |
| Fixed amplified risk | 41 | 1 | 0 | 0 | 415 | 1 | 450 |
| Generic paradox on alarm | 36 | 2 | 0 | 0 | 377 | 5 | 442 |
| Heat on alarm | 42 | 1 | 0 | 0 | 448 | 0 | 431 |
| Generic paradox every round | 30 | 1 | 0 | 0 | 386 | 3 | 428 |
| Heat every round | 36 | 0 | 0 | 0 | 433 | 2 | 431 |

Of 419 usable answers under switching, 404 repeated an idea that had already appeared. There were 396 stays, just 3 returns after a different usable cause and no immediate A–B–A reversals. In 432 of the 576 steps the normalized wording had already appeared. The main failure was repeatedly stating one idea. Long cycles among different ideas were uncommon.

The 15 discoveries on switching paths represented 14 distinct question–mechanism combinations. Only one, estimating how much food a person needs, was absent from the usable answers of the other nine full-path policies in this sample. The bare-benefit alternative at a matched history also produced that idea. The finding depends on the distinction between estimating needs and simply taking too much.

### Paired uncertainty

Entries show switching paradox minus the named alternative, with 95% question-level bootstrap intervals. Positive values mean more of the measured quantity under switching. Sensibility differences are percentage points (pp).

| Switching paradox minus | Late / path | New / path | Sensible, pp | Pulses / path |
| :--- | ---: | ---: | ---: | ---: |
| Fixed paradox | +0.00 [−0.06, +0.06] | +0.08 [−0.02, +0.19] | +1.9 [−3.5, +7.6] | −0.08 [−0.27, +0.10] |
| Shuffled directions | −0.04 [−0.15, +0.04] | −0.04 [−0.15, +0.06] | −1.7 [−4.7, +1.0] | +0.19 [−0.04, +0.40] |
| Four-direction cycle | −0.08 [−0.21, +0.02] | −0.06 [−0.21, +0.06] | −2.8 [−5.4, −0.5] | +0.10 [−0.17, +0.38] |
| Switching amplified risk | +0.04 [+0.00, +0.10] | +0.15 [−0.02, +0.33] | +4.3 [−3.3, +14.2] | −0.29 [−0.58, +0.00] |
| Fixed amplified risk | +0.04 [+0.00, +0.10] | +0.15 [+0.02, +0.29] | −1.4 [−6.2, +4.3] | −0.27 [−0.54, +0.00] |
| Generic paradox on alarm | +0.02 [−0.04, +0.08] | +0.02 [−0.10, +0.15] | +3.5 [−3.1, +11.5] | −0.17 [−0.38, +0.04] |
| Heat on alarm | +0.04 [+0.00, +0.10] | +0.17 [−0.04, +0.38] | −6.8 [−13.9, +0.0] | −0.33 [−0.62, −0.08] |
| Generic paradox every round | +0.04 [+0.00, +0.10] | −0.08 [−0.19, +0.02] | +0.7 [−16.3, +14.1] | −1.71 [−1.96, −1.48] |
| Heat every round | +0.02 [−0.04, +0.08] | +0.06 [−0.10, +0.25] | −5.6 [−18.8, +5.0] | −1.71 [−1.96, −1.48] |

The primary estimate was **0.000** extra late discoveries per path, with a 95% interval of **−0.063 to +0.063** after rounding. Across all rounds the difference was +0.083 [−0.021, +0.188]. The switch versus fixed sensibility difference was +1.9 points [−3.5, +7.6]. Both gains and losses remain compatible with these data. Exploratory contrasts, including those against fixed amplified risk, should be interpreted in light of the many comparisons.

### Did the detector identify repetition?

The switching policy intervened at **494 of 528** possible decisions after round 1. Of 371 decisions following a sensible already-mentioned mechanism, the detector fired 364 times. Of 14 following a new sensible mechanism, it fired twice. It also fired after 128 of 143 weak or unusable answers. This high rate meant that on many paths, adaptive intervention resembled intervention at every step.

The 494 interventions included 48 first assignments and **446 changes of direction**. Nine new mechanisms appeared immediately after a change, including two after 183 late changes. These counts describe when discovery occurred. They include no control for what would otherwise have happened at the same point.

In a stricter check, the model had just given the same usable mechanism three or more consecutive times. On these histories, switching produced 5 discoveries in 274 interventions, fixed paradox 3 in 270, switching risk 1 in 265 and temperature 1 in 325. Each policy generated its own histories, and long runs of repetition contribute multiple overlapping decisions. The matched checks below address this dependence more directly.

## What changed at an identical point in the reasoning?

We generated six alternatives at two visits on each switching path. The first change of direction occurred in round 3 on 38 paths and round 4 on 10. The first late change occurred in round 9 on 43 paths and round 10 on five. Across the 96 visits, the question, start, public history and sampling draws were held fixed. Only the actual switching answer entered later history.

*Keep last direction* means repeating the immediately preceding paradox benefit at this visit. At the first switch this is also the fixed policy. After histories diverge, holding the last direction answers a different question from comparing entire fixed and dynamic paths. Each bits column gives mean intermediate entropy in bits per token after top-20 filtering and temperature scaling. The last column shows differences in discovery rates with paired 95% intervals.

| Intervention | First new | First sensible | First bits | Late new | Late sensible | Late bits | Late advantage of switch, pp |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Change direction | 3/48 | 72.9% | 0.733 | 0/48 | 70.8% | 0.748 | — |
| Keep last direction | 1/48 | 72.9% | 0.728 | 0/48 | 68.8% | 0.736 | +0.0 [+0.0, +0.0] |
| Risk with while | 3/48 | 70.8% | 0.818 | 0/48 | 70.8% | 0.833 | +0.0 [+0.0, +0.0] |
| Risk with because | 1/48 | 70.8% | 0.812 | 1/48 | 68.8% | 0.797 | −2.1 [−6.2, +0.0] |
| Temperature 1.5 | 1/48 | 72.9% | 1.811 | 0/48 | 70.8% | 1.743 | +0.0 [+0.0, +0.0] |
| Benefit only | 2/48 | 72.9% | 0.836 | 1/48 | 72.9% | 0.870 | −2.1 [−6.2, +0.0] |
| No cue | 0/48 | 70.8% | 0.534 | 0/48 | 70.8% | 0.561 | +0.0 [+0.0, +0.0] |

At the first change, switching beat holding at three visits and lost at one. That is +4.2 percentage points [−4.2, +14.6]. Switching risk tied the three first discoveries, with just one shared successful visit. At the late visit none of switching, holding, matched risk with *while*, temperature or no cue produced a new mechanism. Changing only the label to risk while retaining *because* yielded one, as did the bare benefit. The two discoveries on the complete switching paths occurred in rounds 11 and 12, after the sampled late comparison.

### Wording versus mechanism

*Identical* counts exact answer matches out of 48. *Different cause* counts different coded mechanisms among pairs in which **both** answers were sensible. *Wins / losses* counts visits where only switching discovered a new cause versus only the alternative. It is possible for two different answers to be equally novel.

| Alternative to switch | First identical | First different cause | First wins / losses | Late identical | Late different cause | Late wins / losses |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Keep previous | 37/48 | 3/33 | 3 / 1 | 44/48 | 0/33 | 0 / 0 |
| Risk with while | 35/48 | 3/33 | 2 / 2 | 45/48 | 0/34 | 0 / 0 |
| Risk with because | 32/48 | 4/32 | 3 / 1 | 43/48 | 1/33 | 0 / 1 |
| Temperature 1.5 | 35/48 | 2/34 | 2 / 0 | 37/48 | 0/33 | 0 / 0 |
| Benefit only | 40/48 | 1/33 | 2 / 1 | 45/48 | 0/34 | 0 / 1 |
| No cue | 33/48 | 2/33 | 3 / 0 | 42/48 | 0/34 | 0 / 0 |

At the first late comparison, switching and holding returned the same exact text in 44 of 48 visits. In all 33 pairs where both were usable, they expressed the same cause. Restricting to the 33 late comparison visits preceded by three consecutive usable answers on the same mechanism, switching, holding, risk with *while* and heat each found zero new mechanisms. This subset is indexed to the actual alarm and can differ from the round-8 subset used below.

### Two opposite results at the first switch

**Shared calendar, start A, draw 1, round 3.** The previous two answers had focused on easier coordination. Switching the cue from trust to meeting targets produced a distinct incentive explanation.

- Switching paradox — “Employees schedule more meetings to meet performance targets.”
- Holding the previous direction, switching risk and raising temperature all gave “More meetings are scheduled due to improved coordination.”

The new wording made the possibility of targets salient. The model repeated its new explanation in round 4 and then returned to increased scheduling. This was a short-lived success. The cue itself supplied the concept of a target.

**Self-checkouts, start B, draw 2, round 4.** The current explanation was that self-checkouts were slower. The new cue concerned coordination.

- Switching paradox and heat — “Self-checkouts may be slower, causing congestion and longer wait times.”
- Holding the preceding paradox — “Self-checkouts may have longer setup times, causing delays and backlogs.”
- Switching risk — “Self-checkouts malfunctioning leads to longer lines and increased wait times.”

This time the switching paradox repeated the previous explanation while both controls introduced a specific cause. In the coarser coding, setup time merges with slow processing. Equipment failure remains distinct.

### Two late discoveries and a partial success with cycling

On the **smaller plates** path B, draw 1, the earlier proposals had made weak claims about eating less or leaving leftovers. The planning cue in round 11 coincided with “Smaller plates cause customers to order more, leading to excess food discarded.” The next round repeated overordering.

On the **shared calendar** path A, draw 2, the model spent eleven rounds on meeting frequency. The final answer was “More meetings increase coordination needs, extending total hours.” I counted the additional work of coordination separately. Under broader coding it merges with frequency. Accordingly, only one of the two late discoveries survived that check.

On **self-checkouts**, B, draw 1, the four-direction cycle moved from fewer staffed lanes to reprocessing in round 4. In round 10 it produced “Self-checkouts are slower for inexperienced customers, increasing average wait time.” It then repeated inexperience and returned to reprocessing in round 12. The cycle allowed a second discovery and also revisited an earlier idea.

## Amplifying the change of direction itself

The main method amplified the difference between *harder* and *easier* while holding the named benefit fixed. In a supplementary test, both contexts retained *harder*. For every one of the 96 matched visits, we amplified the difference between the new and preceding benefits, separately for paradox and risk. The guided logits were the old logits plus the gain times the new-minus-old difference. A gain of 1 simply uses the new cue. This generated 576 additional one-answer alternatives. None advanced a path.

| Direction contrast | First new | First sensible | Late new | Late sensible | Late bits | Late advantage of main switch, pp |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox 1× | 1/48 | 72.9% | 0/48 | 70.8% | 0.901 | +0.0 [+0.0, +0.0] |
| Paradox 4× | 1/48 | 72.9% | 0/48 | 68.8% | 0.765 | +0.0 [+0.0, +0.0] |
| Paradox 8× | 1/48 | 64.6% | 0/48 | 68.8% | 0.563 | +0.0 [+0.0, +0.0] |
| Risk 1× | 0/48 | 72.9% | 0/48 | 70.8% | 0.846 | +0.0 [+0.0, +0.0] |
| Risk 4× | 1/48 | 75.0% | 0/48 | 70.8% | 0.810 | +0.0 [+0.0, +0.0] |
| Risk 8× | 0/48 | 62.5% | 1/48 | 75.0% | 0.617 | −2.1 [−6.2, +0.0] |

Each paradox gain produced one discovery across 96 visits and none at a late visit. Usable answers numbered 69 at 1×, 68 at 4× and 64 at 8×. The paired difference from 1× to 8× was −5.2 percentage points [−10.4, −1.0]. This secondary result is sensitive to the small number of disagreements. It provides no support here for increasing the gain to sustain novelty.

**Coffee shop, start A, draw 2, round 3.** Changing the benefit from price to earlier error detection brought out a specific causal alternative at 4×.

- Main switching, ordinary new cue and heat — “Staff prioritize mobile orders, reducing in-store service speed and increasing walk-in wait times.”
- Direct 4× paradox — “Mistakes detected sooner lead to more rework, increasing order processing time and wait for walk-ins.”

The 8× answer also invoked rework. These successes came from the same history. Since the cue suggested earlier error detection, the added step was the inference about rework. By the round-9 visit, all six direct variants and the main switch returned the staff-priority sentence.

**Entropy and movement.** At the matched late comparison, heat raised intermediate entropy to 1.743 bits per token versus 0.748 under switching, yet neither found a new cause. In the main trajectories switching yielded 15 discoveries with 0.724 intermediate bits and heat on alarm yielded 7 with 1.614. Final-answer entropy was 0.119 under switching and 0.088 under heat. These are different distributions measured at different stages. Higher intermediate sampling entropy did not reliably bring new explanations. The small full-path contrast and the risk results leave the contribution of paradox unresolved.

## Exploratory follow-up with an explicit novelty request

The original repeated task asked for one plausible mechanism and retained the current idea prominently. It did not explicitly instruct the model to avoid every previous cause. After seeing how often exact answers recurred, I tested whether that wording mattered.

I took **all 48 switching histories through round 8**, including the weak ones. For each I generated five four-round continuations. All five saw the same added sentence in the user prompt throughout rounds 9–12.

> Use a different causal mechanism from every idea listed so far, including the current idea.

Every method inherited the identical opening, start and eight earlier answers. Each subsequent answer was appended to its own branch. The original switching continuation without that sentence is repeated in the table for comparison. It uses the same round seeds. Only the request plus switching versus original switching comparison varies the instruction while keeping the intervention rule the same.

In this follow-up, *hold* freezes the **last direction actually used through round 8**. Switching risk inherits the direction history and changes the frame to risk with *while*. Heat uses the same online repetition rule. The request alone uses standard sampling without any temporary cue. Each row has 48 paths and 192 answer opportunities. The round columns count first visits relative to the entire history. *Earlier and late* requires discoveries on both sides of the round-8 boundary.

| Continuation | R9 | R10 | R11 | R12 | New | Paths with ≥1 | Paths with ≥2 | Earlier and late | Sensible / 192 | Text repeats |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original switching paradox | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 135 (70.3%) | 166 |
| Request + switching paradox | 15 | 11 | 7 | 6 | 39 | 30 | 8 | 9 | 95 (49.5%) | 23 |
| Request + hold last direction | 17 | 10 | 10 | 9 | 46 | 30 | 13 | 10 | 96 (50.0%) | 27 |
| Request + switching risk | 17 | 16 | 13 | 9 | 55 | 38 | 13 | 10 | 117 (60.9%) | 30 |
| Request + heat | 19 | 12 | 14 | 6 | 51 | 38 | 11 | 11 | 108 (56.2%) | 25 |
| Request alone | 17 | 13 | 15 | 9 | 54 | 32 | 15 | 9 | 102 (53.1%) | 17 |

### A large instruction effect and a drop in sensibility

Adding the sentence to the switching policy increased discoveries from **2 to 39** and cut normalized text repeats from 166 to 23. Usable answers fell from **135 to 95**. The switching policy went from 15 new sensible ideas at round 9 to 6 at round 12. Eight paths found at least two new mechanisms within the four-round continuation.

Asking alone produced 54 discoveries, including 9 in round 12. It gave 15 paths with two or more discoveries in the window. Adding switching risk yielded 55, with a larger usable share. The estimated risk advantage over asking alone was just +0.021 discoveries per path [−0.271, +0.292]. Its sensibility advantage was +7.8 percentage points [−0.5, +17.2]. Neither establishes a winner. All the branches with the new instruction produced fewer usable answers overall than the original continuation.

| Request + switching paradox minus | New / path | Sensible, pp | Broader / path |
| :--- | ---: | ---: | ---: |
| Original switching paradox | +0.77 [+0.48, +1.12] | −20.8 [−38.0, −2.6] | +0.40 [+0.19, +0.62] |
| Request + hold last direction | −0.15 [−0.40, +0.08] | −0.5 [−7.8, +6.2] | −0.02 [−0.19, +0.17] |
| Request + switching risk | −0.33 [−0.58, −0.06] | −11.5 [−18.2, −4.7] | −0.12 [−0.35, +0.10] |
| Request + heat | −0.25 [−0.50, +0.00] | −6.8 [−15.6, +3.1] | −0.17 [−0.35, +0.02] |
| Request alone | −0.31 [−0.62, +0.00] | −3.6 [−12.0, +5.2] | −0.10 [−0.29, +0.10] |

Switching under the explicit request produced fewer discoveries and fewer sensible responses than switching risk on this sample. The discovery contrast with risk became less certain under broader coding. The observed difference between switching and holding was also imprecise. The most defensible conclusion is that **the explicit request made exploration much more likely, with a cost in plausibility**. Changing the direction of the paradox added no demonstrated benefit to that instruction.

### When repetition was already established

In 32 of the 48 shared histories, the last three answers before round 9 were usable and repeated one cause. The first two numerical columns below refer to those 32 paths × four rounds. Other columns cover all 48 paths. *On pulses* counts discoveries made on steps with an intervention. The other checks are defined below.

| Continuation | Streak new / 128 | Streak sensible / 128 | All new | Broader | Neither start | Within 12 words | Allow weak | On pulses | Total pulses |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original switching paradox | 1 | 123 (96.1%) | 2 | 1 | 2 | 2 | 4 | 2 | 183 |
| Request + switching paradox | 22 | 58 (45.3%) | 39 | 20 | 35 | 21 | 92 | 18 | 97 |
| Request + hold last direction | 29 | 61 (47.7%) | 46 | 21 | 42 | 22 | 87 | 23 | 92 |
| Request + switching risk | 40 | 85 (66.4%) | 55 | 26 | 48 | 25 | 91 | 30 | 104 |
| Request + heat | 31 | 75 (58.6%) | 51 | 28 | 43 | 31 | 102 | 28 | 93 |
| Request alone | 37 | 74 (57.8%) | 54 | 25 | 48 | 29 | 98 | 0 | 0 |

On these 32 clearly repetitive histories, the original policy found one new cause. Asking alone found 37, asking plus switching risk found 40, and asking plus switching paradox found 22. The original policy gave 123 usable answers out of 128, mostly repeats. The switching paradox with the request gave only 58 usable answers. The trade-off is substantial even when starting from a sensible, repeated idea.

Across all 48 histories, 18 of 39 switching discoveries occurred on intervention steps. The other 21 came on ordinary steps with the novelty instruction still present. As the responses diversified, the controller triggered less often. Comparing pulse and non-pulse steps directly would mix different kinds of histories.

### What a better continuation looked like

**Tree prize, start B, draw 2.** Eight answers had described removing mature trees. At round 9 both switching continuations received the same cue about lower cost.

- Original switch — “Workers remove mature trees to meet planting targets, reducing long-term survival.”
- With the request — “Overplanting crowds trees, suffocating roots and reducing survival.”

The original response repeated through round 12. With the request, competition persisted through round 11. At round 12, with no temporary pulse, the model proposed “Invasive species introduced through prize incentives outcompete native trees, reducing biodiversity and long-term survival.” I grouped the latter under species choice. Switching risk had already introduced invasive species in round 9. This example illustrates a sequence of sensible changes and the difficulty of attributing them to paradox.

**Shared calendar, start B, draw 1.** Eight responses had concentrated on how many people were invited. With only the explicit request, the next four responses were as follows.

1. “Shared calendar reduces meeting scheduling friction, enabling more frequent, shorter meetings.”
2. “Shared calendar increases coordination, leading to more cross-departmental collaboration, requiring more meetings.”
3. “Shared calendar creates bottlenecks, forcing extended meetings to resolve scheduling clashes.”
4. “Shared calendar increases demand for real-time updates, sparking more impromptu, lengthy meetings.”

These earned four fine-grained codes for scheduling friction, cross-team coordination, conflict resolution and impromptu updates. They collapse to one broader family. The example illustrates why the mechanism definitions need independent review. At this same history, switching with the request earned one fine-grained discovery.

**Scope of this comparison.** I added the follow-up after seeing the main results. It generated 960 new entries. All branches inherit a history generated under switching paradox, so the request-only branch controls the last four steps. It does not estimate a twelve-round trajectory without previous paradox exposure. The main study and follow-up share histories and must not be pooled as independent evidence.

## How robust were the counts?

Broader coding merges related mechanisms using a fixed question-specific map. *Neither start* pre-marks both candidate starts as already seen. *Within 12 words* enforces the requested length by splitting on whitespace. *Allow weak* treats recognizable but poorly justified mechanisms as usable. *Without three-word overlap* removes discoveries sharing any three consecutive lowercase word tokens with any of the twelve benefit phrases, using the same exclusion for every policy. It tests literal wording overlap only. It cannot rule out semantic prompting.

| Policy | Main | Broader | Neither start | Within 12 words | Allow weak | Without three-word overlap | Intermediate bits | Answer bits |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Switching paradox | 15 | 8 | 11 | 11 | 30 | 15 | 0.724 | 0.119 |
| Fixed paradox | 11 | 6 | 9 | 8 | 25 | 11 | 0.731 | 0.106 |
| Shuffled directions | 17 | 12 | 11 | 13 | 34 | 17 | 0.717 | 0.120 |
| Four-direction cycle | 18 | 12 | 12 | 15 | 32 | 18 | 0.714 | 0.123 |
| Switching amplified risk | 8 | 8 | 3 | 5 | 23 | 8 | 0.822 | 0.107 |
| Fixed amplified risk | 8 | 6 | 6 | 5 | 20 | 8 | 0.827 | 0.105 |
| Generic paradox on alarm | 14 | 12 | 10 | 6 | 25 | 14 | 0.841 | 0.129 |
| Heat on alarm | 7 | 6 | 4 | 5 | 15 | 7 | 1.614 | 0.088 |
| Generic paradox every round | 19 | 14 | 14 | 11 | 37 | 19 | 0.883 | 0.160 |
| Heat every round | 12 | 8 | 9 | 8 | 23 | 12 | 1.760 | 0.104 |

Broader coding reduced switching’s 15 discoveries to 8, matching the 8 from switching risk. Excluding both possible starts left 11 under switching and 9 under fixed paradox. Removing literal three-word matches left every main-policy discovery count unchanged. Some answers exceeded the requested length despite the token limit. Enforcing twelve words retained 11 of the switching discoveries.

### Sensitivity in the primary late window

The final column shows how many of the late discoveries occurred in the last two rounds. All other counts here cover rounds 9–12.

| Policy | Main | Broader | Neither start | Within 12 words | Allow weak | No overlap | Usable in 9–12 | Rounds 11–12 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Switching paradox | 2 | 1 | 2 | 2 | 4 | 2 | 70.3% | 2 |
| Fixed paradox | 2 | 1 | 2 | 1 | 3 | 2 | 68.8% | 1 |
| Shuffled directions | 4 | 2 | 3 | 4 | 7 | 4 | 76.0% | 1 |
| Four-direction cycle | 6 | 3 | 5 | 6 | 7 | 6 | 77.6% | 4 |
| Switching amplified risk | 0 | 0 | 0 | 0 | 1 | 0 | 63.0% | 0 |
| Fixed amplified risk | 0 | 0 | 0 | 0 | 0 | 0 | 73.4% | 0 |
| Generic paradox on alarm | 1 | 1 | 1 | 1 | 2 | 1 | 67.7% | 1 |
| Heat on alarm | 0 | 0 | 0 | 0 | 2 | 0 | 77.6% | 0 |
| Generic paradox every round | 0 | 0 | 0 | 0 | 2 | 0 | 69.8% | 0 |
| Heat every round | 1 | 0 | 0 | 1 | 3 | 1 | 75.0% | 1 |

Under broader coding switching and fixed paradox each retained one late discovery. Both late switching discoveries were within twelve words and outside the two supplied starting mechanisms. Allowing weak explanations raised the counts to four and three. None of these definitions supplies strong evidence for continuing exploration through successive discoveries.

### Earlier and fresh questions

Each half contains six questions, 24 paths and 288 answers per policy. The earlier questions use fresh model draws. Only identical previous answer texts inherit their prior judgments. The six fresh questions were about gym reservations, solar subsidies, self-checkouts, calendars, reusable cups and delivery lockers.

| Policy | Prior new | Prior late | Prior sensible | Fresh new | Fresh late | Fresh sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Switching paradox | 6 | 1 | 71.5% | 9 | 1 | 74.0% |
| Fixed paradox | 4 | 1 | 69.4% | 7 | 1 | 72.2% |
| Shuffled directions | 8 | 1 | 72.2% | 9 | 3 | 76.7% |
| Four-direction cycle | 9 | 2 | 74.0% | 9 | 4 | 77.1% |
| Switching amplified risk | 4 | 0 | 59.0% | 4 | 0 | 77.8% |
| Fixed amplified risk | 2 | 0 | 68.8% | 6 | 0 | 79.5% |
| Generic paradox on alarm | 8 | 1 | 62.5% | 6 | 0 | 76.0% |
| Heat on alarm | 5 | 0 | 74.0% | 2 | 0 | 85.1% |
| Generic paradox every round | 9 | 0 | 59.4% | 10 | 0 | 84.7% |
| Heat every round | 7 | 1 | 70.5% | 5 | 0 | 86.1% |

The two halves both had one late discovery under switching and one under the fixed paradox. The usable share varied considerably across tasks. A conclusion based only on a pooled plausibility rate could miss that variation.

## Detail by question

Each cell shows total discoveries / discoveries in rounds 9–12 over four paths. The row for each question is the unit resampled for uncertainty. An idea can be new on one path and common across several paths.

| Question | Switch | Fixed | Shuffle | Switch risk | Fixed risk | Heat on alarm |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Smaller plates | 2 / 1 | 1 / 1 | 1 / 0 | 0 / 0 | 0 / 0 | 1 / 0 |
| Gym reservations | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Free buses | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 | 1 / 0 |
| Solar subsidies | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 |
| Quiet rooms | 1 / 0 | 1 / 0 | 2 / 0 | 1 / 0 | 1 / 0 | 0 / 0 |
| Self-checkouts | 4 / 0 | 4 / 0 | 5 / 2 | 1 / 0 | 2 / 0 | 0 / 0 |
| Mobile orders | 1 / 0 | 1 / 0 | 2 / 1 | 2 / 0 | 1 / 0 | 3 / 0 |
| Shared calendar | 3 / 1 | 1 / 0 | 2 / 1 | 1 / 0 | 2 / 0 | 1 / 0 |
| Tree prizes | 2 / 0 | 1 / 0 | 3 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Reusable cups | 1 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 | 0 / 0 |
| Free admission | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Parcel lockers | 0 / 0 | 1 / 1 | 1 / 0 | 0 / 0 | 1 / 0 | 0 / 0 |

### When discoveries occurred

Each cell counts new, sensible mechanisms at that round over the 48 paths for one policy. Every answer was compared with its full history, including the assigned starting idea.

| Policy | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Switching paradox | 2 | 3 | 2 | 2 | 1 | 2 | 1 | 0 | 0 | 0 | 1 | 1 |
| Fixed paradox | 2 | 3 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 1 |
| Shuffled directions | 2 | 3 | 1 | 3 | 2 | 1 | 1 | 0 | 2 | 1 | 1 | 0 |
| Four-direction cycle | 2 | 3 | 1 | 3 | 2 | 0 | 0 | 1 | 1 | 1 | 2 | 2 |
| Switching amplified risk | 2 | 1 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Fixed amplified risk | 2 | 1 | 2 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| Generic paradox on alarm | 2 | 3 | 3 | 2 | 2 | 1 | 0 | 0 | 0 | 0 | 1 | 0 |
| Heat on alarm | 2 | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| Generic paradox every round | 10 | 3 | 3 | 0 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| Heat every round | 5 | 0 | 1 | 1 | 1 | 2 | 0 | 1 | 0 | 0 | 1 | 0 |

### Which directions the controller used

The controller chose among twelve abstract benefits. The phrases concerned participation, time per step, detection of mistakes, tailored service, coordination, resource use, geographic reach, trust, rule following, price, targets and advance planning. The table includes only actual changes after the first assignment on the switching paradox paths. The next answer can be novel even when it does not follow the proposed direction. These are selected contexts. The counts cannot rank the causal effects of individual phrases.

| New direction | Switches | Sensible | New mechanisms | Late switches | Late discoveries |
| :--- | ---: | ---: | ---: | ---: | ---: |
| access | 29 | 22 | 1 | 16 | 0 |
| speed | 42 | 32 | 1 | 18 | 0 |
| detection | 42 | 28 | 3 | 5 | 0 |
| tailoring | 35 | 25 | 1 | 27 | 1 |
| timing | 42 | 31 | 0 | 10 | 0 |
| economy | 28 | 19 | 0 | 16 | 0 |
| reach | 30 | 21 | 0 | 24 | 0 |
| trust | 44 | 32 | 1 | 6 | 0 |
| rules | 44 | 32 | 0 | 16 | 0 |
| price | 34 | 25 | 0 | 16 | 0 |
| targets | 44 | 33 | 1 | 5 | 0 |
| planning | 32 | 25 | 1 | 24 | 1 |

## How the controller worked

**Questions and units.** I used frozen Qwen3-4B on the local NVIDIA RTX 5000 Ada, 32 GB. Six questions came from the earlier adaptive study. Six were new. Each asked for a plausible way an attempted improvement could backfire. Two supplied starting ideas crossed with two fresh draws gave four paths per question and 48 per policy. Each of ten policies made twelve proposals per path, for 5,760 entries. Identical choices on identical histories within a draw were computed once and shared. The study concerns stated causal mechanisms. There was no accuracy or recovery objective.

At each round the model received the original question, a common generated opening, the supplied starting idea and all its own earlier final answers. The latest proposal was marked as current. Even weak answers stayed in memory. Each attempt reconstructed the history from public text and generated a fresh intermediate continuation.

**Alarm.** A frozen all-MiniLM-L6-v2 encoder compared the public answer with the starting idea and every earlier answer. The first answer triggered an intervention on the following round at cosine similarity of at least 0.45 to the short starting phrase. For subsequent answers the threshold was 0.85 against the best earlier match. These values came from the preceding study and were kept unchanged. When there was no alarm, adaptive policies used ordinary sampling at 0.6 with no insert. Consecutive pulses were allowed.

**Choosing the next direction.** On the first alarm, the targeted policies received the same preassigned direction. Each of the twelve starting directions appeared four times across the 48 assignments. After that, the switching policy compared each unused benefit phrase with all earlier answers and the start. It selected the phrase whose closest match was least similar. Ties followed a seeded ordering. With at most eleven possible alarms, the main policy never had to reuse a direction.

A low sentence similarity is only a proxy for an underexplored concept. It can select an irrelevant benefit or select two nearby ideas that happen to be phrased differently. The alternative ordering was shuffled in advance and advanced only at alarms. The four-direction policy cycled through the first four entries in that same order. The fixed direction policy reused the preassigned benefit at every alarm. Switching and fixed risk followed the analogous policies on their own histories. Generic paradox used the earlier phrase about the current approach working well. Generic paradox and temperature were each run on alarms and on every round.

**What was inserted.** For example, the access condition used the following temporary text.

> Consider this paradox. The overall goal gets harder because more people can participate.

The standard amplified risk condition changed *paradox* to *risk* and *because* to *while*. A same-history control changed just the label to *risk* while retaining *because*. The latter still states a causal reversal. The benefit-only control omitted both the frame and amplification. The sampler verified the individual word changes with the Qwen tokenizer.

Mehdi’s onset assembly inserted ordinary text. No learned soft prompt was fitted. On the main guided branches, the intermediate logits were the easier logits plus eight times the difference between harder and easier logits, with the **same benefit** on both sides. Both contexts saw the same sampled continuation. Heat used 1.5, without a textual insert. Guided and unassisted intermediate temperatures were 0.6. After 40 intermediate tokens, the insert was removed and those 40 tokens retained. Every final proposal used temperature 1.1, a 28-token ceiling and the same request for at most twelve words. Sampling used top 20 and paired exponential draws by vocabulary ID for each question, start, draw and round.

**Reading.** I carried forward the preceding study’s ratings for exact text matches on the six shared questions. Across 7,872 path and alternative entries, the audit covered 1,727 distinct question–answer strings. The main comparison had 914 unique strings including 24 prior matches. I read the remaining shuffled, deduplicated answers by question with policy, history, assigned start, direction and round hidden. I used one primary mechanism per answer. A credible, specific connection to the outcome is required. Mere rewordings, generic statements of the outcome, and unsupported leaps do not earn credit. A weak but recognizable earlier mention prevents later discovery credit. Each path’s assigned start is already seen. The other possible start counts like any other idea in the main analysis.

**Intervals.** Differences use paired 95% percentile intervals from 10,000 whole-question resamples. Starts, draws, rounds and policies stay together. At matched visits, each resample divides the paired gain by the eligible count. These are descriptive, unadjusted intervals. They reflect variation across the twelve questions and omit uncertainty about the one AI reader. Small or zero event counts can give narrow or degenerate bootstrap intervals. They do not prove an effect is absent.

**Scope.** The main design was fixed locally before generation. The direction-strength check was added while the main run was in progress, after reading the first two shuffled packets and before viewing any policy totals. The three-answer streak and wording-overlap checks were also added during sampling. The separate four-round novelty-request comparison was designed after seeing the original results. Its round-8 streak breakdown is exploratory. This is an exploratory pilot on one model. The prompts often supplied relevant concepts directly. A sampled first visit is distinct from an idea that could never be reached with another method.

## Inspect the evidence

The archive includes the [protocol](PROTOCOL.md), [direction comparison](DIRECTION_GAIN.md), [request follow-up](NOVELTY_REQUEST.md), [reproduction instructions](README.md), original texts and token IDs, the trigger scores and choices, per-text judgments, all three analysis programs and checksums. The reader works offline. Choose a question, starting idea and draw to compare two paths. Policies marked **R9+** show the request follow-up. Select **Same history** for the matched controls or **Direction strength** for the direct amplification test. The drop-down selects the first or late switch. **Show judgments** toggles the topic and novelty labels so the answers can be read independently.
