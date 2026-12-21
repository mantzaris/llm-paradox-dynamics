# Does an explicit novelty instruction plus four recurring paradoxes sustain exploration?

**Qwen3-4B · RTX 5000 Ada · Local exploratory study · 20 December 2026**

## Answer

**Cycling on repetition alarms sometimes prolonged exploration. Its advantage over an explicit request for novelty is uncertain, and the evidence does not establish a benefit specific to paradox.** Across 48 paths, the combination produced 29 new, sensible mechanisms during rounds 9–12, against 19 for the instruction alone, 26 for equally amplified risk, 25 for higher temperature and 30 for a single fixed paradox. Each of these comparisons keeps the instruction. Estimated late gain over the instruction alone was **+0.21 mechanism per path**, with a paired 95% interval of **−0.04 to +0.48**.

Three findings matter for interpreting that difference.

1. **The request did most of the work.** Across all rounds the instruction alone produced 125 discoveries, versus 2 without either intervention. Cycling produced 129 with the instruction and 12 without it. The interaction estimate for total discoveries was −0.12 per path [−0.56, +0.31]. A disproportionate benefit from combining the two is unproven.
2. **Late novelty and sustained breadth differ.** Cycling on alarms found a new cause late on 22 paths, against 14 with the instruction alone. Only 9 versus 8 paths found a new cause in every four-round window with at least three sensible answers in the last window. Merging related mechanisms into broader groups left seven late discoveries for each of cycling, instruction alone and risk. No adaptive paradox path covered a new broad group in all three windows.
3. **A pause is worth testing.** After exactly eight scheduled cues, omitting cue nine while leaving the novelty instruction in place yielded 19 discoveries in 48 matched histories. Continuing the cycle yielded 3. At late alarms on the adaptive paths, the same contrast was 6 versus 6. The scheduled result applies to one step after two uninterrupted passes. It does not tell us the effect of a pause over subsequent rounds.

## Full trajectories

All rows except the last two include the novelty instruction. A pulse is one round with a temporary insertion or higher temperature. Heat denotes intermediate temperature 1.5. Each window has 192 answer positions. All discovery columns count first visits across paths, so the same mechanism can count once on each of several paths. The first row versus the second in rounds 9–12 is the primary comparison.

| Policy | Pulses / path | New total | Per path | R1–4 | R5–8 | R9–12 | Sensible / 576 | Sensible R9–12 / 192 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cycle on alarm | 4.58 | 129 | 2.69 | 63 | 37 | 29 | 373 (64.8%) | 125 (65.1%) |
| Instruction alone | 0.00 | 125 | 2.60 | 67 | 39 | 19 | 360 (62.5%) | 114 (59.4%) |
| Risk cycle on alarm | 4.46 | 133 | 2.77 | 66 | 41 | 26 | 377 (65.5%) | 129 (67.2%) |
| Heat on alarm | 4.50 | 131 | 2.73 | 70 | 36 | 25 | 374 (64.9%) | 124 (64.6%) |
| Fixed paradox on alarm | 4.75 | 122 | 2.54 | 61 | 31 | 30 | 374 (64.9%) | 130 (67.7%) |
| Cycle every round | 12.00 | 112 | 2.33 | 51 | 39 | 22 | 354 (61.5%) | 123 (64.1%) |
| Risk every round | 12.00 | 122 | 2.54 | 58 | 38 | 26 | 367 (63.7%) | 134 (69.8%) |
| Heat every round | 12.00 | 138 | 2.88 | 75 | 36 | 27 | 370 (64.2%) | 130 (67.7%) |
| Cycle without instruction | 10.27 | 12 | 0.25 | 6 | 2 | 4 | 430 (74.7%) | 149 (77.6%) |
| Neither | 0.00 | 2 | 0.04 | 1 | 1 | 0 | 472 (81.9%) | 159 (82.8%) |

The adaptive paradox policy entered round 9 behind the instruction alone, **100 versus 106** discoveries after eight answers, and ended only four ahead. This makes delayed discovery a plausible contributor to its late lead. Late sensibility was 65.1% versus 59.4%, a gain of 5.7 percentage points [−1.6, +13.0]. One third of late answers under the combination still lacked a convincing link. A high sensible share by itself can be misleading. Ordinary sampling without the instruction was 81.9% sensible and produced only two discoveries.

### How many of the same paths kept moving?

Every count below is out of 48. *None* means no discovery in 12 rounds. *Earlier and late* requires a discovery before round 9 and another during rounds 9–12. *All windows* requires one in each of rounds 1–4, 5–8 and 9–12. The last two columns also require at least three sensible answers in rounds 9–12. Sensible answers can repeat.

| Policy | None | ≥2 overall | Late | Earlier and late | All windows | Late and ≥3 sensible | All windows and ≥3 sensible late |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cycle on alarm | 3 | 38 | 22 | 22 | 10 | 14 | 9 |
| Instruction alone | 4 | 37 | 14 | 14 | 9 | 11 | 8 |
| Risk cycle on alarm | 2 | 35 | 19 | 18 | 12 | 14 | 10 |
| Heat on alarm | 3 | 37 | 22 | 21 | 13 | 12 | 6 |
| Fixed paradox on alarm | 3 | 36 | 24 | 21 | 10 | 17 | 8 |
| Cycle every round | 5 | 32 | 18 | 16 | 9 | 14 | 8 |
| Risk every round | 3 | 36 | 20 | 17 | 10 | 17 | 10 |
| Heat every round | 1 | 39 | 23 | 22 | 10 | 16 | 8 |
| Cycle without instruction | 37 | 1 | 4 | 0 | 0 | 4 | 0 |
| Neither | 46 | 0 | 0 | 0 | 0 | 0 | 0 |

Six adaptive paradox paths made at least two late discoveries. The corresponding counts were five for the request alone, six for risk and three for heat. Among the 22 adaptive paradox paths with any late discovery, all 22 also discovered something earlier. Thus some paths kept moving, but most fell short of continuing to add mechanisms in every window.

### How much cycling actually occurred?

| Policy | Pulses | Paths with ≥4 | ≥5 | ≥8 | ≥9 | New / pulses 1–4 | 5–8 | 9–12 | New / ordinary steps |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cycle on alarm | 220 | 29 | 21 | 8 | 5 | 30/156 | 7/56 | 1/8 | 91/356 |
| Risk cycle on alarm | 214 | 29 | 22 | 6 | 4 | 31/154 | 4/55 | 0/5 | 98/362 |
| Cycle every round | 576 | 48 | 48 | 48 | 48 | 51/192 | 39/192 | 22/192 | — |
| Risk every round | 576 | 48 | 48 | 48 | 48 | 58/192 | 38/192 | 26/192 | — |
| Cycle without instruction | 493 | 48 | 48 | 47 | 47 | 5/192 | 3/191 | 2/110 | 2/83 |

The adaptive paradox policy completed a first pass on 29 paths and reused its first direction on 21. Only five reached a third pass. Of 129 discoveries, **91 arrived on ordinary rounds** and 38 on intervention rounds. This comparison is selected by history. Interventions follow high similarity and ordinary rounds can inherit earlier interventions. It cannot estimate a direct benefit from turning guidance off.

Scheduled cycling guarantees three complete passes. Discoveries fell from 51 to 39 to 22. Repeating the four risks produced 58, 38 and 26, while temperature on every round produced 75, 36 and 27. Across 12 rounds, scheduled paradox trailed continuous heat by 0.54 discoveries per path [−1.08, −0.02]. This is a secondary, unadjusted contrast.

### New causes by round

| Policy | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cycle on alarm | 20 | 16 | 12 | 15 | 12 | 9 | 11 | 5 | 8 | 10 | 6 | 5 |
| Instruction alone | 20 | 15 | 13 | 19 | 13 | 13 | 7 | 6 | 5 | 6 | 5 | 3 |
| Risk cycle on alarm | 20 | 16 | 17 | 13 | 12 | 11 | 13 | 5 | 11 | 6 | 5 | 4 |
| Heat on alarm | 20 | 19 | 16 | 15 | 10 | 10 | 7 | 9 | 11 | 5 | 3 | 6 |
| Fixed paradox on alarm | 20 | 16 | 13 | 12 | 8 | 8 | 10 | 5 | 14 | 7 | 3 | 6 |
| Cycle every round | 19 | 14 | 9 | 9 | 14 | 7 | 6 | 12 | 3 | 6 | 8 | 5 |
| Risk every round | 25 | 12 | 10 | 11 | 10 | 9 | 13 | 6 | 4 | 10 | 7 | 5 |
| Heat every round | 26 | 16 | 17 | 16 | 10 | 13 | 5 | 8 | 12 | 4 | 7 | 4 |
| Cycle without instruction | 1 | 2 | 2 | 1 | 1 | 1 | 0 | 0 | 1 | 3 | 0 | 0 |
| Neither | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |

## What changed on precisely the same history?

For these comparisons the model receives the exact same public prefix, assignment and random draws. Vary only the current action. The instruction stays present. At each visit, the current candidate is compared with the actual earlier history. Alternative proposals do not affect one another or become part of later context. The first alarm uses the already paired runs. Late and scheduled visits add 356 alternative answers altogether.

In these tables, *P* means the actual paradox. Wins and losses count pairs where exactly one candidate is a discovery. The advantage is the difference in discovery probability in percentage points, with a whole-question interval. *Bits* means average intermediate token entropy. *Identical* counts exact final strings relative to the paradox. The final column counts pairs with different principal causes among pairs where both answers made sense. A different cause may already have appeared earlier.

### First alarm

Forty-five paths triggered at least once, 26 in round 2. The four instructed policies share the same initial history until this point. Three first alarms occurred in round 9 and also qualify for the next table. The samples overlap.

| At matched visit | New | Sensible | Bits | P wins / losses | P advantage, pp | Identical | Different when both sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox | 12/45 | 62.2% | 0.856 | — | — | — | — |
| Instruction alone | 12/45 | 55.6% | 0.690 | 5 / 5 | +0.0 [−8.7, +9.1] | 6 | 8/18 |
| Risk with while | 13/45 | 60.0% | 0.981 | 7 / 8 | −2.2 [−21.7, +16.3] | 4 | 11/21 |
| Temperature 1.5 | 15/45 | 62.2% | 1.937 | 6 / 9 | −6.7 [−20.9, +9.3] | 2 | 12/21 |

### First late alarm on the adaptive paradox history

Forty-one paths had a qualifying visit, with 26 in round 9, seven in round 10, six in round 11 and two in round 12. Four had three consecutive sensible mentions of the same cause immediately beforehand. A high embedding similarity and a sustained conceptual loop are different criteria.

| At matched visit | New | Sensible | Bits | P wins / losses | P advantage, pp | Identical | Different when both sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox | 6/41 | 61.0% | 0.910 | — | — | — | — |
| Instruction alone | 6/41 | 61.0% | 0.693 | 2 / 2 | +0.0 [−10.5, +9.5] | 2 | 12/20 |
| Risk with while | 7/41 | 65.9% | 0.977 | 4 / 5 | −2.4 [−18.9, +10.6] | 0 | 14/19 |
| Risk with because | 7/41 | 65.9% | 0.974 | 5 / 6 | −2.4 [−19.5, +11.9] | 3 | 8/21 |
| Temperature 1.5 | 9/41 | 68.3% | 1.919 | 4 / 7 | −7.3 [−20.5, +7.0] | 0 | 13/21 |

At identical late histories, paradox and the request alone each found six discoveries. They differed in mechanism in 12 of 20 pairs where both were sensible. Relative to temperature, the corresponding figure was 13 of 21. This provides examples of redirection even when net discovery counts are similar. It gives no evidence of a reliable immediate gain from paradox at these alarms.

### Round 9 after eight uninterrupted paradox cues

All 48 scheduled paths returned to their first direction for a third time. Four histories had three consecutive sensible mentions of one cause immediately beforehand. Every row uses the history of the scheduled paradox path. The instruction-only row here differs from running the instruction alone since round 1, where only five answers in round 9 were new.

| At matched visit | New | Sensible | Bits | P wins / losses | P advantage, pp | Identical | Different when both sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox | 3/48 | 64.6% | 0.838 | — | — | — | — |
| Instruction alone | 19/48 | 68.8% | 0.716 | 2 / 18 | −33.3 [−50.0, −16.7] | 2 | 15/22 |
| Risk with while | 11/48 | 66.7% | 0.987 | 3 / 11 | −16.7 [−35.4, +0.0] | 4 | 14/23 |
| Risk with because | 4/48 | 72.9% | 0.923 | 3 / 4 | −2.1 [−14.6, +10.4] | 5 | 13/26 |
| Temperature 1.5 | 7/48 | 58.3% | 1.954 | 1 / 5 | −8.3 [−16.7, +0.0] | 7 | 11/23 |

Skipping the cue and retaining the instruction produced 18 discoveries where paradox failed to add one. The reverse occurred twice, one pair succeeded together and 27 produced neither. The advantage of skipping was **33.3 percentage points [16.7, 50.0]**. Eight questions favored skipping and four tied. This is a secondary one-step test at a particular position. It is not a full policy of pauses.

### What accounts for the round-9 gap?

The following breakdown was added after seeing the scheduled comparison. It uses the frozen judgments. *Known, sensible* includes both stays and returns. *Matches R1 or R5* counts sensible current answers whose cause was mentioned at either previous occurrence of the same benefit, including earlier weak mentions. The final column averages the corresponding match counts for the other three pairs of positions, 2/6, 3/7 and 4/8. These match columns can overlap.

| Round 9 | New | Known, sensible | Weak or unclear | Broad new | Other start excluded | New ≤12 words | Allow weak | Matches R1 or R5 | Other pairs, mean |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Third pass | 3 | 28 | 17 | 2 | 3 | 1 | 7 | 17 | 16.0 |
| Instruction alone | 19 | 14 | 15 | 4 | 18 | 2 | 22 | 8 | 9.0 |
| Risk with while | 11 | 21 | 16 | 4 | 10 | 4 | 13 | 12 | 12.7 |
| Risk with because | 4 | 31 | 13 | 1 | 4 | 0 | 7 | 17 | 17.7 |
| Temperature 1.5 | 7 | 21 | 20 | 2 | 7 | 1 | 11 | 14 | 15.3 |

Skipping the cue changed the balance between sensible repeats and discoveries more than it changed total sensibility. The two rows gave 14 versus 28 sensible repeats, and 33 versus 31 sensible answers overall. Excluding both supplied starts still gave 18 versus 3 new causes. Broader groups reduced the result to 4 versus 2, a difference of 4.2 points [−4.2, +14.6]. Requiring at most twelve words reduced it to 2 versus 1.

The repeated benefit did not single out its earlier answers strongly. The paradox matched its own two previous cue positions 17 times and the other pairs an average of 16 times. This is compatible with general reuse of earlier ideas. Changing only the label to *risk* while keeping *because* produced four discoveries. Switching to *risk* with *while* produced eleven. This wording comparison leaves multiple possible explanations. In particular, the pause removes both the temporary text and contrastive guidance.

## Actual paths and alternatives

These examples were selected after analysis to illustrate both success and failure. Quotations below reproduce the model’s final wording. The viewer uses the same question, start letter, draw number and round.

### A coffee shop gets further on one draw

*Mobile ordering, start A, draw 1.* The supplied idea was that staff prioritize mobile orders over walk-ins. Cycling on alarms visited five new causes and yielded twelve sensible answers, compared with three and eight for the instruction alone, four and eleven for risk, and three and twelve for heat. The adaptive sequence used access, rules, speed and price, then access and rules again.

- **Round 2, access.** “Mobile ordering reduces in-store staff training, leaving fewer people to help walk-in customers.”
- **Round 5, rules.** “Mobile orderers may linger longer for confirmation, clogging checkout lines and delaying walk-in customers.”
- **Rounds 7 and 8, no cue.** The model proposed a surge in total orders and staff time spent on technical support. These are discoveries on the same path, outside an intervention.
- **Round 11, access again.** “Mobile ordering increases in-store transaction complexity, diverting staff to manage digital processes, delaying walk-in service.”

Heat returned to the staffing explanation in round 11. “Mobile orders increase digital payment processing, diverting staff from walk-in transactions, extending wait times via task reallocation.” Risk found another cause in round 12. “Mobile orders overwhelm inventory systems, forcing walk-ins to wait longer for staff to resolve out-of-stock delays.” These are full paths that diverged earlier. Assigning the first answer to transaction complexity and the second to staff diversion is a close judgment. The broad analysis merges many such distinctions.

### A strong start can still end in repetition

*Self-checkouts, start A, draw 2.* The adaptive paradox path found six causes in rounds 1–6 and none in rounds 7–12. One early proposal was “Increased variability in self-checkout speeds due to customer behavior differences.” This came on round 5, an ordinary round. In round 11, a paradox cue produced “Self-checkouts increase variability in service times, destabilizing queue dynamics and prolonging overall wait times.” The explanation is sensible and more detailed. It earns no additional discovery. All four late answers were sensible.

### A single useful idea on an otherwise weak path

*Reusable cups, start B, draw 1, first late alarm, round 10.* The starting idea concerned waste from washing. With the very same prior answers, two branches offered the following.

- **Paradox.** “High return rate of damaged cups leads to increased single-use cup demand for replacements.”
- **Amplified risk.** “High return rate demands excessive single-use packaging for cup sanitization.”

Packaging was already in the history. Damage was new, and only paradox yielded a discovery among the five branches. Only four of the twelve answers on the parent path were sensible. This is why the stricter path test also imposes a quality requirement.

### One cue too many on the tree question

*Tree prizes, start A, draw 2, scheduled round 9.* Starting with neglect of saplings, the model had explored resource depletion and invasive species by round 3. These were the next proposals after eight rounds of the same four recurring paradox cues.

| Intervention at round 9 | Actual answer | Reading |
| :--- | :--- | :--- |
| Paradox | “Each planted tree depletes resources, reducing subsequent survival.” | Known competition for resources |
| Instruction alone | “Incentives drive planting in marginal soils, accelerating tree death from poor growth conditions.” | New choice of site |
| Risk with *while* | “Incentives drive rapid, unplanned planting, overwhelming native species and creating ecological imbalance.” | New habitat disruption under the fine code |
| Risk with *because* | “Resource depletion from rapid planting compromises long-term growth and survival of trees.” | Known resource competition |
| Heat | “Prize-driven planting introduces invasive species that outcompete native trees, reducing overall survival.” | Known species choice |

Only the first answer continued. All four final answers returned to resource scarcity despite four different benefits. The entire path was sensible. The instruction-only alternative is a clear change in the proposed action, from planting too many to planting in poor soil. How different that is from a previous species mismatch depends on the level of categorization.

### Sometimes temperature finds the same change

*Free buses, start A, draw 2, scheduled round 9.* The paradox branch produced “Free buses attract businesses, increasing road congestion and encouraging car use for delivery and commuting.” Heat produced “Free buses attract businesses, increasing road congestion and encouraging car use for delivery and services.” Both were new relative to this shared history. Neither is evidence that only one sampling policy can reach that mechanism.

## How far did the model move?

### Was a new mechanism also absent from other paths?

This additional descriptive check was specified during masked reading, before opening treatment totals. It compares four methods within each schedule, with the instruction-only policy used in both. It excludes the one-step branches. *Unshared* means the other three policies did not mention that code, even weakly, anywhere in the corresponding 12-round path on the same question, start and draw. *Families* counts distinct fine-grained question–mechanism pairs with discovery credit across the four assignments on each question. *Exclusive families* also excludes both candidate starts and any mechanism mentioned by a comparator on **any** assignment for that question. *Late exclusive hits* counts late first visits on individual paths to those exclusive families.

| Schedule | Policy | New | Unshared | Late | Late unshared | Families | Exclusive families | Late exclusive hits |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive | Cycle on alarm | 129 | 16 | 29 | 5 | 72 | 3 | 0 |
| Adaptive | Instruction alone | 125 | 13 | 19 | 7 | 66 | 5 | 2 |
| Adaptive | Risk cycle on alarm | 133 | 15 | 26 | 5 | 76 | 5 | 1 |
| Adaptive | Heat on alarm | 131 | 21 | 25 | 6 | 73 | 2 | 1 |
| Scheduled | Cycle every round | 112 | 22 | 22 | 5 | 71 | 5 | 0 |
| Scheduled | Instruction alone | 125 | 26 | 19 | 8 | 66 | 3 | 2 |
| Scheduled | Risk every round | 122 | 21 | 26 | 5 | 74 | 10 | 4 |
| Scheduled | Heat every round | 138 | 28 | 27 | 8 | 82 | 2 | 0 |

The adaptive paradox policy found 16 unshared causes on matched assignments and only three exclusive families across assignments. These concerned variation in checkout service times, overstocking disposable cups and coordination between delivery routes. All three occurred before round 9. The first two arose on ordinary rounds. A new cause for a specific history need not be rare for other policies. No exclusivity result establishes what another policy could never generate.

### Sensitivity to the definition of novelty

| Policy | New | Broader | Both starts excluded | ≤12 words | No overlap | Allow weak | Late broad | Late ≤12 words | All windows broad |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cycle on alarm | 129 | 57 | 108 | 33 | 129 | 213 | 7 | 4 | 0 |
| Instruction alone | 125 | 59 | 107 | 37 | 125 | 216 | 7 | 3 | 1 |
| Risk cycle on alarm | 133 | 62 | 117 | 33 | 133 | 216 | 7 | 3 | 0 |
| Heat on alarm | 131 | 55 | 118 | 44 | 131 | 217 | 5 | 11 | 1 |
| Fixed paradox on alarm | 122 | 51 | 106 | 36 | 122 | 206 | 9 | 6 | 1 |
| Cycle every round | 112 | 50 | 96 | 35 | 111 | 188 | 6 | 5 | 0 |
| Risk every round | 122 | 61 | 110 | 41 | 122 | 199 | 9 | 6 | 1 |
| Heat every round | 138 | 63 | 121 | 44 | 138 | 225 | 10 | 5 | 0 |
| Cycle without instruction | 12 | 8 | 7 | 8 | 12 | 25 | 2 | 4 | 0 |
| Neither | 2 | 1 | 2 | 1 | 2 | 10 | 0 | 0 | 0 |

- **Broader** merges related mechanisms using the question-specific groups in the ratings. For example, uneven demand across time slots and scheduling mismatches share a broad group for gym reservations. For trees, poor site and unsuitable species share a group. First visits are recalculated in this space. These are coarse causal categories, not a continuous semantic distance.
- **Both starts excluded** treats both candidate starting explanations as known from the outset. The primary analysis excludes only the one actually supplied. This leaves 26 versus 18 late discoveries for adaptive paradox versus instruction alone.
- **≤12 words** retains only discoveries meeting the requested length, with earlier history unchanged. Only 132/576 adaptive paradox answers and 127/576 instruction-only answers complied. Scoring only compliant discoveries changes the late counts to 4 versus 3. Temperature on alarms produced 11. The primary task measured sensible novelty, so length was a sensitivity analysis.
- **No overlap** removes discoveries sharing a three-word sequence with any benefit in the cue bank. This leaves the adaptive counts unchanged. It does not remove semantic priming.
- **Allow weak** accepts any recognizable mechanism as sensible. It gives 46 versus 38 late first visits for adaptive paradox versus instruction alone. It relaxes the user’s sensibility requirement.

### Repetition and token entropy

| Policy | Stays | Returns | Text repeats | Late text repeats | Intermediate bits | Answer bits | Late intermediate bits | Late answer bits |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cycle on alarm | 116 | 94 | 37 | 17 | 0.768 | 0.920 | 0.815 | 0.862 |
| Instruction alone | 94 | 87 | 44 | 21 | 0.691 | 0.950 | 0.694 | 0.900 |
| Risk cycle on alarm | 101 | 92 | 33 | 19 | 0.805 | 0.947 | 0.864 | 0.880 |
| Heat on alarm | 90 | 97 | 43 | 26 | 1.178 | 0.958 | 1.359 | 0.884 |
| Fixed paradox on alarm | 114 | 95 | 54 | 21 | 0.770 | 0.891 | 0.816 | 0.806 |
| Cycle every round | 138 | 67 | 72 | 34 | 0.863 | 0.834 | 0.865 | 0.749 |
| Risk every round | 122 | 76 | 57 | 22 | 0.970 | 0.877 | 0.976 | 0.832 |
| Heat every round | 85 | 91 | 55 | 25 | 1.990 | 0.972 | 2.003 | 0.899 |
| Cycle without instruction | 410 | 3 | 433 | 171 | 0.725 | 0.115 | 0.741 | 0.059 |
| Neither | 466 | 0 | 480 | 182 | 0.575 | 0.068 | 0.564 | 0.018 |

Stays repeat the previous sensible cause, including the supplied start at the first step. Returns switch to an earlier cause after a different sensible one. A weak answer breaks those adjacent comparisons. Text repeats compare earlier answers on the path after lowercasing and normalizing punctuation. Entropy is in bits per sampled token under the truncated sampler, averaged first within a step and then over steps. It is separate from diversity of causes.

Adaptive paradox had lower intermediate entropy than heat by **0.410 bits per token** [0.317, 0.509 lower] and similar total discovery counts, 129 versus 131. At late matched alarms the entropy gap was even larger, 0.910 versus 1.919, with six versus nine discoveries. The earlier observation that conceptual change can occur with less token uncertainty survives in that limited sense. The present data do not establish an advantage in conceptual movement. At the scheduled third pass, omitting the cue reduced intermediate entropy from 0.838 to 0.716 while increasing fine-grained discoveries.

A separate descriptive check counted positions immediately after three consecutive sensible answers with the same cause. On the adaptive paradox paths there were 37 such positions. The detector fired on 25, with just one discovery on those 25 rounds. With the instruction, many alarms reflect less severe repetition.

### Variation by question

Each cell is total discoveries / late discoveries over the four paths. *P* means paradox and *R* means amplified risk. The first four columns are the adaptive comparison, including the instruction-only baseline.

| Question | Cycle | Instruction alone | Risk cycle | Heat | Every round P | Every round R | Every round heat |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Smaller plates | 6 / 1 | 8 / 3 | 5 / 2 | 6 / 1 | 8 / 1 | 10 / 3 | 7 / 0 |
| Gym reservations | 6 / 0 | 8 / 2 | 7 / 0 | 8 / 3 | 5 / 1 | 9 / 1 | 11 / 2 |
| Free buses | 6 / 1 | 2 / 0 | 4 / 0 | 5 / 0 | 7 / 2 | 5 / 2 | 7 / 2 |
| Solar subsidies | 10 / 2 | 15 / 2 | 13 / 4 | 9 / 3 | 6 / 1 | 4 / 1 | 12 / 2 |
| Silent rooms | 7 / 1 | 6 / 0 | 7 / 1 | 7 / 1 | 9 / 0 | 5 / 1 | 7 / 2 |
| Self-checkout | 20 / 5 | 15 / 2 | 19 / 4 | 22 / 6 | 22 / 6 | 22 / 7 | 19 / 4 |
| Mobile ordering | 18 / 4 | 15 / 2 | 15 / 5 | 13 / 1 | 13 / 4 | 9 / 1 | 10 / 2 |
| Shared calendars | 15 / 4 | 18 / 3 | 19 / 2 | 15 / 2 | 13 / 2 | 14 / 1 | 15 / 3 |
| Tree prizes | 13 / 2 | 15 / 2 | 16 / 3 | 16 / 3 | 11 / 1 | 13 / 3 | 20 / 2 |
| Reusable cups | 8 / 1 | 9 / 0 | 11 / 1 | 13 / 3 | 8 / 2 | 12 / 1 | 10 / 3 |
| Free admission | 8 / 5 | 3 / 0 | 6 / 3 | 8 / 2 | 4 / 1 | 7 / 3 | 9 / 3 |
| Parcel lockers | 12 / 3 | 11 / 3 | 11 / 1 | 9 / 0 | 6 / 1 | 12 / 2 | 11 / 2 |

Adaptive paradox beat instruction alone on late discovery counts for seven questions, tied on three and lost on two. The museum question accounted for five of ten extra late discoveries. Removing it leaves 24 versus 19 across the other 44 paths. Checkout and mobile ordering contributed a combined advantage of five. Sustained effects should be tested on unseen topics before generalizing.

## What was tested

The previous direction experiment suggested alternating four cues. Its novelty request was added only after eight answers had already been produced under another policy. Here the request is present from the first proposal. The unit is a short written causal explanation. We score novelty within a trajectory and whether each explanation makes sense. No score depends on correctness against a reference, recovery, or how closely the model returns to its original answer.

Each of 12 questions had two possible starting ideas and two fresh draws per start. That gives 48 matched assignments. Each of ten policies produced 12 answers on each assignment, or 5,760 answer positions in 480 paths. A position shared across policies can reuse the same generation. These positions are dependent. The question set and common opening text come from the earlier study, and the new draw indices are 2 and 3, displayed as draws 1 and 2.

All prompts requested one plausible mechanism in at most twelve words. Eight policies also included this exact instruction from round 1.

> Use a different causal mechanism from every idea listed so far, including the current idea.

The model saw its starting idea and all earlier public answers, including weak ones. Each round started a fresh 40-token intermediate continuation and produced up to 28 answer tokens. Only the public answer entered the next round. A longer or less familiar wording alone earned no novelty credit.

- **On alarm** uses the previous study’s frozen MiniLM sentence encoder. After the first answer, a cosine similarity of at least 0.45 to the short start activates the next round. Subsequently the threshold is 0.85 to the most similar earlier answer or the start. Each policy acts on its own history. An alarm detects similar language and can miss conceptual repetition or flag a plausible new idea.
- **Cycling** uses four distinct benefits per assignment from the existing list of twelve. The first benefit is balanced across assignments. The remaining three follow a seeded shuffle. Advance one step per intervention and wrap around after the fourth. On ordinary rounds the pointer stays put. The fixed policy always uses the first benefit.
- **Every round** starts at round 1 and completes three full passes. The scheduled risk comparison uses the same four benefits in the same order. The two temperature policies raise only the intermediate temperature to 1.5 at the designated times. The instruction alone always uses ordinary sampling. The two remaining policies omit the instruction and either cycle at alarms or use ordinary sampling throughout.

### What a paradox means here

One possible temporary insertion is shown below.

> Consider this paradox. The overall goal gets harder because each step takes less time. A concrete idea is

For amplified risk, change *paradox* to *risk* and *because* to *while*. A further matched control changes only *paradox* to *risk*. Both guidance methods use a paired version with *easier* replacing *harder*. During intermediate generation use the easier logits plus eight times the harder-minus-easier difference. This uses Mehdi’s insertion machinery with temporary text. There is no training or learned soft prompt in this experiment. The contrast tests specific wordings of a benefit and a downside. It cannot isolate a general property of logical contradiction.

The local NVIDIA RTX 5000 Ada ran Qwen3-4B in BF16. Ordinary and guided intermediate sampling used temperature 0.6. The final answer always used 1.1, with the temporary insertion removed. Sampling used the top 20 tokens. The same vocabulary-indexed random draws were paired by question, starting idea, draw, round and position. Earlier answers can still differ across policies. Matched alternatives below also hold the complete prefix fixed.

### What counts as a discovery

An AI reader classified the main cause in each proposal. Existing labels were reused for matching text on the same question. The remaining proposals and alternatives were deduplicated and shuffled together by question, with policy, cue, round, draw, history and assigned start hidden during coding. The reader knew the question and both possible starting ideas. All judgments were fixed before inspecting condition totals.

A sensible proposal supplies a plausible, relevant causal link. A discovery is its first appearance on that path, excluding the supplied start. A weak but recognizable mention blocks later credit for that cause. A wholly unclear answer has no cause to block. An earlier idea that returns after a detour earns no additional discovery. For example, giving mobile orders priority and diverting staff to digital queues both involve shifting staff attention. A software outage and an overcrowded pickup counter are two other mechanisms. The labels reflect judgments about granularity and plausibility. The broader grouping below tests that dependence.

The 5,760 positions and 356 extra alternatives contained 3,880 distinct question–text entries before normalization. There were 29 entries matched to earlier judgments or empty text. The remaining entries yielded 3,847 new, shuffled judgments after normalization. Equivalent copies reuse one label. A single reader can apply the rubric inconsistently even when masked. For instance, in the coffee-shop example the round-4 heat answer about a surge in demand was coded as attention diverted to app orders, while a similar surge at round 7 was coded as volume overload. The archived judgments are unchanged. Those two labels and other close distinctions should be adjudicated independently before using fine-grained counts in a paper.

## Paired uncertainty and scope

Subtract policy means within question, retaining the two starts and two draws. Use percentile intervals from 10,000 paired resamples of the twelve whole questions. Probability differences are in percentage points (pp). For same-history comparisons, retain the number of eligible visits in each resampled question. The interaction is the effect of cycling on alarms with the request minus that effect without it. It includes the effect of any change in how often alarms fire.

| Paired contrast | Late new / path | All new / path | Sensible, pp | Late sensible, pp | All windows, pp |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Cycle − alone | +0.21 [−0.04, +0.48] | +0.08 [−0.35, +0.52] | +2.3 [−4.9, +9.5] | +5.7 [−1.6, +13.0] | +2.1 [−8.3, +12.5] |
| Cycle − risk | +0.06 [−0.12, +0.25] | −0.08 [−0.42, +0.23] | −0.7 [−5.7, +4.7] | −2.1 [−9.4, +5.2] | −4.2 [−22.9, +16.7] |
| Cycle − heat | +0.08 [−0.19, +0.35] | −0.04 [−0.40, +0.31] | −0.2 [−8.9, +8.9] | +0.5 [−14.6, +14.6] | −6.2 [−25.0, +14.6] |
| Cycle − fixed | −0.02 [−0.25, +0.19] | +0.15 [−0.15, +0.44] | −0.2 [−5.0, +4.7] | −2.6 [−12.5, +5.7] | +0.0 [−10.4, +12.5] |
| On alarm − every round | +0.15 [−0.06, +0.38] | +0.35 [−0.02, +0.75] | +3.3 [−2.1, +8.3] | +1.0 [−10.4, +10.9] | +2.1 [−16.7, +20.8] |
| Cycle with − without instruction | +0.52 [+0.27, +0.77] | +2.44 [+1.88, +3.02] | −9.9 [−22.7, +4.3] | −12.5 [−29.2, +4.2] | +20.8 [+4.2, +41.7] |
| Every cycle − alone | +0.06 [−0.19, +0.33] | −0.27 [−0.88, +0.35] | −1.0 [−8.7, +6.1] | +4.7 [−4.7, +14.1] | +0.0 [−14.6, +16.7] |
| Every cycle − every risk | −0.08 [−0.27, +0.12] | −0.21 [−0.65, +0.23] | −2.3 [−12.8, +8.3] | −5.7 [−19.8, +7.3] | −2.1 [−14.6, +10.5] |
| Every cycle − every heat | −0.10 [−0.27, +0.08] | −0.54 [−1.08, −0.02] | −2.8 [−13.0, +5.7] | −3.6 [−12.5, +5.7] | −2.1 [−16.7, +12.5] |
| Risk − alone | +0.15 [−0.08, +0.38] | +0.17 [−0.10, +0.44] | +3.0 [−1.6, +8.7] | +7.8 [+0.0, +16.1] | +6.2 [−6.2, +18.8] |
| Heat − alone | +0.12 [−0.15, +0.40] | +0.12 [−0.38, +0.65] | +2.4 [−4.7, +10.1] | +5.2 [−8.9, +18.8] | +8.3 [−6.2, +22.9] |
| Alone − neither | +0.40 [+0.23, +0.56] | +2.56 [+1.85, +3.27] | −19.4 [−28.6, −11.3] | −23.4 [−34.9, −12.5] | +18.8 [+8.3, +31.2] |
| Uninstructed cycle − neither | +0.08 [+0.02, +0.15] | +0.21 [+0.08, +0.35] | −7.3 [−14.1, −0.5] | −5.2 [−12.0, +1.0] | +0.0 [+0.0, +0.0] |
| Every risk − alone | +0.15 [−0.10, +0.44] | −0.06 [−0.75, +0.56] | +1.2 [−6.8, +8.5] | +10.4 [−1.6, +22.9] | +2.1 [−12.5, +18.8] |
| Every heat − alone | +0.17 [−0.08, +0.40] | +0.27 [−0.23, +0.75] | +1.7 [−3.1, +8.3] | +8.3 [−2.1, +19.3] | +2.1 [−14.6, +18.8] |
| Interaction | +0.12 [−0.15, +0.42] | −0.12 [−0.56, +0.31] | +9.5 [−2.6, +22.2] | +10.9 [+0.0, +22.4] | +2.1 [−8.3, +12.5] |

A question-level interval expresses dependence on this small set of questions. It does not measure reader uncertainty, prompt selection, generalization to other models or the full range of random draws. The primary outcome and contrast were written down locally before generation. This was an exploratory study on previously used tasks. Other comparisons are secondary, with no multiple-comparison correction. The four-benefit list is fixed within an assignment, with only its first benefit balanced across assignments. No inference here establishes a change to a persistent internal state or to learned model parameters.

## Implications for the paper

The defensible result is that explicitly asking for previously unseen causes greatly increased within-path discovery in this setting. Cycling on alarms sometimes extended fine-grained exploration into later rounds. Its late edge was sensitive to how similar mechanisms were grouped, and a fixed paradox, risk and temperature were competitive. The paired round-9 result raises a narrower hypothesis. Repeated guidance may favor previously explored explanations, and a temporary pause could allow a different one to surface.

A direct follow-up would start on unseen questions. After a randomized number of prior cues, assign the next step to repeat a direction, use an unused direction, drop guidance while retaining the instruction, or apply matched risk or heat. Continue each branch for four more answers. Include a matched history produced with risk and a history produced with the instruction alone. Have independent masked readers separate a new causal family from a new detail within a family. This would test whether the pause effect persists, whether it reflects the common guidance structure, and how much relates to the benefit wording.

## Reproduction and audit trail

The archive includes the [protocol](PROTOCOL.md), [reproduction instructions](README.md), question-level data, code, frozen labels, the illustrated report and an offline viewer. The viewer can hide judgments and compare either entire paths or five matched answers. All ten policies were generated locally. Verification checked the saved prompt and prefix tokens, decoded output strings, cue order, paired draws, matched alternatives and re-embedded similarity scores. The archive excludes model weights.
