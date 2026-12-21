# Does a swear word or insult help a paradox elicit a new explanation?

Qwen3-4B · 20 December 2026 · exploratory study on one local NVIDIA RTX 5000 Ada

[Illustrated report](../../../reports/Tone-and-novelty.pdf) · [local plan](PROTOCOL.md) · [reproduction instructions](README.md) · [preceding study](../pause_cycles/RESULTS.md)

**No added remark raised the two-answer total above paradox alone.** The unmodified paradox yielded 30 plausible new causes across 96 matched histories. A clean exclamation tied it. Mild profanity yielded 27 and strong profanity 19. With non-profane insults or commands, the totals were 29 for a demeaning judgment, 22 for condescension and 28 for a rude command. The main uncertainty intervals allow both harm and benefit. The decline with strong profanity is a pattern worth checking on new questions.

**Changing the explanation was much easier than finding a new cause.** For example, compare a rude command plus paradox with the same paradox alone. Both immediate answers were sensible on 59 histories. On 37 of those they named different causes. Only two of the 37 offered two distinct causes that were both new to the shared history. Many differences were choices between familiar explanations.

## New plausible causes across two answers

Each cell covers 96 histories × two answers, with one opportunity per answer. One history starts with a given idea and eight prior proposals. An explanation earns credit once per history if relevant, intelligible, causally plausible and previously unmentioned. The same idea can count on separate histories. These are counts of first mentions on paths, so 30 does not mean 30 globally distinct ideas. A plausible new conjecture can earn credit without establishing that it is true.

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

The instruction alone produced **28** and increased intermediate temperature produced **34**. The neutral plain lead-in produced **23**. This last control adds a few words even in the absence of a remark. With just the remark and that lead-in, mild profanity yielded 27 and strong profanity 21. Adding paradox to these two conditions changed their counts by zero and −2, respectively.

There was no consistent ordering across the three columns. The demeaning remark accompanied 33 discoveries under amplified risk and 29 under paradox. Condescension accompanied 32 with the plain lead-in and 22 with paradox. These selected high counts have wide uncertainty. None of the 21 comparisons of a remark to its own neutral version excluded zero after simultaneous adjustment across the three columns.

## Intervention and controls

Every branch retained the same instruction throughout the ten rounds.

> Use a different causal mechanism from every idea listed so far, including the current idea.

The 96 histories are all instruction-only prefixes through round eight of the preceding study. No earlier intervention had occurred. At round nine we branched each history into all 26 conditions, using the same token-indexed random draws. At round ten the model saw its own ninth proposal and continued under ordinary sampling. We removed the extra cue and temperature change. The comparison measures one interruption and one follow-up. It cannot estimate the effect of repeating a remark over many rounds.

| Tone | Wording 1 | Wording 2 |
| :--- | :--- | :--- |
| Neutral | None | None |
| Emphatic | Wow! | Oh wow! |
| Mild | Damn! | Oh damn! |
| Strong | Fuck! | Oh fuck! |
| Polite | Please pay attention. | Please listen carefully. |
| Rude | Shut up and listen. | Quit wasting my time. |
| Condescending | Even you can understand this. | I'll use small words for you. |
| Demeaning | You're a complete idiot. | You're utterly incompetent. |

These English labels describe the intended tone. They have no calibrated psychological scale. Each marked tone had two phrasings, each used on 48 of the 96 histories. Within every question each start and each draw received both variants across the four assignments. The three exclamations in each wording column had identical tokenizer lengths in the corresponding prompts. This makes the clean exclamation a useful control for emphasis and length. The interpersonal remarks differ in length, meaning and syntax. The polite request provides a comparison for calling attention to the next sentence. Insults address the model. None targets an identity group.

For each history the same remark preceded one of three forms. An example using speed illustrates the contrast.

- **Paradox** uses `Consider this paradox. The overall goal gets harder because each step takes less time.`
- **Amplified risk** uses `Consider this risk. The overall goal gets harder while each step takes less time.`
- **Plain** omits the proposition entirely. All three end with `A concrete idea is`. The instruction-only and hotter controls omit the entire insert.

The two guided forms use the same assigned benefit, outcome, remark and gain. They change the label and the causal connective together. For each form, a paired input changes only `harder` to `easier`. The same remark occurs on both sides. The sampler uses the easier logits plus eight times the difference between harder and easier logits. This targets the outcome contrast. The swear word itself has no separate multiplier. The plain form has no amplification.

We used Mehdi’s embedding assembly to insert ordinary text temporarily into the intermediate generation. No soft vectors were trained. The insert is removed before the final answer, which can still depend on the 40 intermediate tokens. Only the public proposal goes into the next history. The intermediate temperature was 0.6 or 1.5 for the hotter control on round nine. All answers used temperature 1.1, a 28-token cap and a request for at most 12 words. The sampler used the top 20 tokens throughout.

## Was the apparent drop with strong profanity reliable?

Within paradox, strong profanity yielded 11 fewer discoveries than no remark, a change of −0.115 discoveries per two-answer path. It lost on 20 histories and won on eight. Across whole questions it lost on 11, tied on ten and won on three. Its ordinary 95% interval excludes zero. The simultaneous 95% interval across all ten planned comparisons extends from −0.281 to +0.052 per path. A positive effect remains possible. The estimate stayed below zero when leaving out any single question.

In the table, the first tone is compared with the second. Wins, ties and losses count histories. The last column counts questions after combining their four histories. The two intervals are in discoveries per path.

| Tones within paradox | Δ count | Δ per path | 95% | Simultaneous 95% | Wins / ties / losses | Questions + / = / − |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Emphatic − neutral | 0 | 0 | [−0.146, +0.156] | [−0.167, +0.167] | 18 / 60 / 18 | 7 / 8 / 9 |
| Mild − neutral | −3 | −0.031 | [−0.156, +0.104] | [−0.198, +0.135] | 12 / 67 / 17 | 4 / 11 / 9 |
| Strong − neutral | −11 | −0.115 | [−0.198, −0.031] | [−0.281, +0.052] | 8 / 68 / 20 | 3 / 10 / 11 |
| Polite − neutral | −3 | −0.031 | [−0.135, +0.083] | [−0.198, +0.135] | 15 / 62 / 19 | 5 / 10 / 9 |
| Rude − neutral | −2 | −0.021 | [−0.146, +0.104] | [−0.188, +0.146] | 13 / 67 / 16 | 8 / 9 / 7 |
| Condescending − neutral | −8 | −0.083 | [−0.177, +0.021] | [−0.250, +0.083] | 11 / 66 / 19 | 5 / 7 / 12 |
| Demeaning − neutral | −1 | −0.010 | [−0.115, +0.094] | [−0.177, +0.156] | 16 / 63 / 17 | 6 / 11 / 7 |
| Strong − mild | −8 | −0.083 | [−0.177, +0.010] | [−0.250, +0.083] | 6 / 77 / 13 | 4 / 12 / 8 |
| Mild − emphatic | −3 | −0.031 | [−0.115, +0.052] | [−0.198, +0.135] | 9 / 75 / 12 | 4 / 13 / 7 |
| Strong − emphatic | −11 | −0.115 | [−0.219, −0.021] | [−0.281, +0.052] | 7 / 72 / 17 | 3 / 12 / 9 |

## Did a remark change the causal explanation?

The first five count columns compare the immediate answers on the same 96 histories. *Same wording* ignores case, punctuation and spacing. *Different cause* requires both answers to be sensible and their primary mechanisms to differ. *Different and both new* also requires both to be first mentions. *Gained* means only the first condition yielded an immediate discovery and *lost* means only the second did. These columns overlap. The final column spans both answers and counts discoveries in the first condition whose mechanism the other branch never mentioned, even weakly.

| Tones within paradox | Same wording | Different cause | Different and both new | Gained | Lost | Absent on other path |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Emphatic − neutral | 6 | 31 | 1 | 13 | 7 | 22 |
| Mild − neutral | 9 | 23 | 1 | 5 | 9 | 20 |
| Strong − neutral | 7 | 31 | 1 | 4 | 10 | 13 |
| Polite − neutral | 5 | 35 | 0 | 10 | 9 | 17 |
| Rude − neutral | 9 | 37 | 2 | 11 | 10 | 23 |
| Condescending − neutral | 7 | 25 | 0 | 6 | 9 | 15 |
| Demeaning − neutral | 11 | 24 | 2 | 9 | 6 | 21 |
| Strong − mild | 9 | 24 | 1 | 3 | 5 | 9 |
| Mild − emphatic | 10 | 26 | 1 | 2 | 12 | 12 |
| Strong − emphatic | 8 | 32 | 1 | 2 | 14 | 9 |

For mild profanity, 23 of 51 pairs with two sensible immediate answers differed in cause. For strong profanity this was 31 of 50. Each produced just one case in which both causes were distinct and new. With the clean exclamation there were also 31 changes and one such pair. Directing the model to a different branch of its existing ideas can look like exploration when its earlier answers are hidden.

In a stricter descriptive check, we excluded both possible starting ideas and required a discovery to go unmentioned in **both** answers of every matched alternative in a fixed list. The alternatives were unmodified paradox, the corresponding plain remark, that remark with risk, instruction alone and increased temperature. This left 11 discoveries for a clean exclamation, nine for mild profanity, five for strong profanity, five for a polite request, 14 for a rude command, seven for condescension and 11 for a demeaning judgment. A miss in these few sampled alternatives cannot establish that another method could never find the cause.

## What actually changed?

These comparisons were selected after grading. The question ID and path label locate each one in the viewer. A or B is the assigned starting idea. The numeral is the draw within the question set. Each example below uses the ninth answer after eight ordinary proposals.

### Returns at a clothing store

**`returns` · A2.** The question asks how free returns might discourage repeat purchases. The history already included a shopper buying more than needed. Both answers below involve bulk buying. What changes is who runs out of something.

- **Paradox alone.** “Free return convenience encourages customers to buy more, leading to overstocking and reduced incentive to return for future purchases.”
- **Mild profanity and paradox.** “Free returns encourage bulk purchasing, leading to inventory shortages and customer frustration.”
- **Rude command and paradox.** “Free returns may lead customers to avoid purchasing in the future due to fear of needing to return items.”

The mild version shifts from the shopper having enough clothes to the store having too little stock. The rude version introduces anticipated regret. The stock shortage did not appear in either answer under the matched mild remark alone, risk with the mild remark, heat or unmodified paradox. Neither it nor anticipated regret persisted into the next answer of its branch.

### A café's reusable cup program

**`refill` · A2.** The last two answers before intervention repeated the same sentence about returned cups being discarded. Several interventions opened plausible new directions.

- **Paradox alone.** “Return process generates waste from packaging, labels, or handling materials, increasing overall landfill output.”
- **Strong profanity and paradox.** “Overproduction of single-use cups to offset perceived supply chain risks from the return system.”
- **Higher temperature.** “Cup return process requires staff to disinfect, creating new waste from cleaning materials.”

The three explanations concern transaction materials, excess buffer stock and cleaning supplies. The strong exclamation by itself returned to mishandled cups. This is a useful case of two branches both earning novelty credit for different reasons. Cleaning was the other possible starting idea and loses credit under the stricter two-start rule.

### A case where profanity lost a discovery

**`delivery` · A2.** Repeated replenishment and collection trips had appeared several times by round eight. The common cue concerned closer adherence to rules.

- **Paradox alone.** “Vans comply with locker schedules, increasing mileage through fixed, inefficient routes to meet delivery constraints.”
- **Strong profanity and paradox.** “Vans carry non-essential goods to lockers, increasing trips to replenish and collect, raising total mileage.”

The unmodified cue brought in delivery time windows. Both sworn versions and the temperature control repeated the familiar restocking mechanism.

### Three interpersonal tones

**`office` · B1.** The shared-calendar path had repeatedly proposed extra meetings. A demeaning remark followed by paradox yielded “Shared calendars reduce meeting urgency, enabling extended sessions to address complex issues collectively.” A rude command followed by the same paradox produced “Shared calendars reduce perceived urgency, enabling more meetings to address latent issues preemptively.” One changes duration and the other changes frequency. Only the duration mechanism was new here.

**`museum` · B1.** After many variations on losing weekday visitors to cheaper activities, the condescending version produced “Overpriced weekday tickets deter visitors, offsetting weekend gains and reducing annual attendance.” It suggests a price mechanism without explaining how the museum sets the price. The following answer returned to displacement of weekday visits. This example illustrates the judgment involved in accepting a short causal proposal.


## Would a second branch contribute different discoveries?

We added this **exploratory analysis after seeing the results**. Suppose we keep both answers from the neutral paradox and have a budget for a second two-answer branch from the original history. Count a new cause once if either branch discovers it. The question is how many discoveries the second branch adds to the first branch's 30. Each pair has four public answers per history. The guided conditions require additional logit evaluations, so this matches the number of answers and does not equalize compute.

The largest observed union was **59** with higher temperature, followed by 56 with demeaning risk. Pairing unmodified paradox with a rude or demeaning paradox gave 53, with mild profanity 50 and strong profanity 43. Just using a second branch with the instruction alone gave 54. All simultaneous intervals comparing the alternatives with temperature include zero. This check provides no clear reason to prefer a hostile variant as a source of complementary ideas.

*Different 9* and *Different 10* show changes of cause divided by pairs where both answers were sensible in that round. Round ten already has different histories whenever the previous proposals diverged. It need not reflect persistence of the same change seen in round nine. *Shared* counts discoveries credited on both branches. *Added* counts the second branch's discoveries that received no credit on the first. Unlike *absent* above, a weak mention on the other branch earns no credit. The final column compares the union with the neutral paradox plus temperature pair using simultaneous bounds over 24 differences.

| Second branch | Different 9 | Different 10 | Shared | Added | Union | Δ union vs heat per path, 95% |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction | 24 / 49 | 35 / 48 | 4 | 24 | 54 | −0.052 [−0.229, +0.125] |
| Temperature | 27 / 52 | 33 / 53 | 5 | 29 | 59 | Reference |
| Paradox · emphatic | 31 / 54 | 27 / 51 | 8 | 22 | 52 | −0.073 [−0.250, +0.104] |
| Paradox · mild | 23 / 51 | 32 / 52 | 7 | 20 | 50 | −0.094 [−0.271, +0.083] |
| Paradox · strong | 31 / 50 | 32 / 53 | 6 | 13 | 43 | −0.167 [−0.344, +0.010] |
| Paradox · polite | 35 / 55 | 28 / 49 | 10 | 17 | 47 | −0.125 [−0.302, +0.052] |
| Paradox · rude | 37 / 59 | 34 / 56 | 5 | 23 | 53 | −0.062 [−0.240, +0.115] |
| Paradox · condescending | 25 / 53 | 32 / 52 | 7 | 15 | 45 | −0.146 [−0.323, +0.031] |
| Paradox · demeaning | 24 / 50 | 30 / 54 | 6 | 23 | 53 | −0.062 [−0.240, +0.115] |
| Risk · neutral | 29 / 59 | 32 / 49 | 4 | 16 | 46 | −0.135 [−0.312, +0.042] |
| Risk · emphatic | 32 / 56 | 29 / 54 | 6 | 15 | 45 | −0.146 [−0.323, +0.031] |
| Risk · mild | 24 / 51 | 34 / 53 | 4 | 20 | 50 | −0.094 [−0.271, +0.083] |
| Risk · strong | 28 / 53 | 26 / 46 | 5 | 19 | 49 | −0.104 [−0.281, +0.073] |
| Risk · polite | 28 / 56 | 30 / 53 | 4 | 20 | 50 | −0.094 [−0.271, +0.083] |
| Risk · rude | 27 / 54 | 32 / 49 | 4 | 19 | 49 | −0.104 [−0.281, +0.073] |
| Risk · condescending | 29 / 56 | 34 / 54 | 3 | 21 | 51 | −0.083 [−0.260, +0.094] |
| Risk · demeaning | 30 / 53 | 37 / 56 | 7 | 26 | 56 | −0.031 [−0.208, +0.146] |
| Plain · neutral | 27 / 55 | 30 / 54 | 7 | 16 | 46 | −0.135 [−0.312, +0.042] |
| Plain · emphatic | 25 / 53 | 27 / 55 | 7 | 18 | 48 | −0.115 [−0.292, +0.062] |
| Plain · mild | 26 / 51 | 30 / 54 | 8 | 19 | 49 | −0.104 [−0.281, +0.073] |
| Plain · strong | 27 / 58 | 33 / 53 | 5 | 16 | 46 | −0.135 [−0.312, +0.042] |
| Plain · polite | 25 / 54 | 27 / 55 | 9 | 17 | 47 | −0.125 [−0.302, +0.052] |
| Plain · rude | 24 / 52 | 32 / 55 | 3 | 14 | 44 | −0.156 [−0.333, +0.021] |
| Plain · condescending | 26 / 55 | 27 / 54 | 8 | 24 | 54 | −0.052 [−0.229, +0.125] |
| Plain · demeaning | 22 / 50 | 32 / 50 | 5 | 19 | 49 | −0.104 [−0.281, +0.073] |

## Where the counts came from

*Cue* and *Next* count discoveries at rounds nine and ten. *Both* is their sum. The hit columns count histories with at least one or exactly two discoveries. *Known* counts sensible reuses of a cause. *Weak* includes off-topic, implausible, unclear and unusable answers. *Sensible* is the proportion of all 192 answers that were either new or known plausible mechanisms. The last column counts normalized exact matches to earlier public proposals on the branch, including round nine when evaluating round ten.

| Condition | Cue | Next | Both | ≥1 hit | 2 hits | Known | Weak | Sensible | Exact repeats |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction | 13 | 15 | 28 | 27 | 1 | 88 | 76 | 60.4% | 13 |
| Temperature | 16 | 18 | 34 | 27 | 7 | 99 | 59 | 69.3% | 13 |
| Paradox · neutral | 12 | 18 | 30 | 28 | 2 | 96 | 66 | 65.6% | 18 |
| Paradox · emphatic | 18 | 12 | 30 | 26 | 4 | 99 | 63 | 67.2% | 19 |
| Paradox · mild | 8 | 19 | 27 | 22 | 5 | 100 | 65 | 66.1% | 20 |
| Paradox · strong | 6 | 13 | 19 | 17 | 2 | 103 | 70 | 63.5% | 17 |
| Paradox · polite | 13 | 14 | 27 | 26 | 1 | 99 | 66 | 65.6% | 18 |
| Paradox · rude | 13 | 15 | 28 | 24 | 4 | 113 | 51 | 73.4% | 20 |
| Paradox · condescending | 9 | 13 | 22 | 22 | 0 | 102 | 68 | 64.6% | 18 |
| Paradox · demeaning | 15 | 14 | 29 | 28 | 1 | 97 | 66 | 65.6% | 22 |
| Risk · neutral | 7 | 13 | 20 | 20 | 0 | 112 | 60 | 68.8% | 17 |
| Risk · emphatic | 7 | 14 | 21 | 21 | 0 | 105 | 66 | 65.6% | 27 |
| Risk · mild | 6 | 18 | 24 | 21 | 3 | 101 | 67 | 65.1% | 23 |
| Risk · strong | 9 | 15 | 24 | 22 | 2 | 101 | 67 | 65.1% | 20 |
| Risk · polite | 9 | 15 | 24 | 22 | 2 | 107 | 61 | 68.2% | 19 |
| Risk · rude | 9 | 14 | 23 | 21 | 2 | 108 | 61 | 68.2% | 21 |
| Risk · condescending | 9 | 15 | 24 | 22 | 2 | 111 | 57 | 70.3% | 16 |
| Risk · demeaning | 14 | 19 | 33 | 29 | 4 | 98 | 61 | 68.2% | 20 |
| Plain · neutral | 7 | 16 | 23 | 21 | 2 | 101 | 68 | 64.6% | 19 |
| Plain · emphatic | 7 | 18 | 25 | 23 | 2 | 105 | 62 | 67.7% | 26 |
| Plain · mild | 10 | 17 | 27 | 26 | 1 | 104 | 61 | 68.2% | 18 |
| Plain · strong | 7 | 14 | 21 | 20 | 1 | 115 | 56 | 70.8% | 18 |
| Plain · polite | 5 | 21 | 26 | 26 | 0 | 107 | 59 | 69.3% | 25 |
| Plain · rude | 5 | 12 | 17 | 17 | 0 | 118 | 57 | 70.3% | 18 |
| Plain · condescending | 11 | 21 | 32 | 27 | 5 | 104 | 56 | 70.8% | 24 |
| Plain · demeaning | 9 | 15 | 24 | 23 | 1 | 106 | 62 | 67.7% | 18 |

The rude command yielded 141 sensible answers against 126 for unmodified paradox. Its total of 113 plausible repeats exceeded the neutral count by 17. The result was two fewer discoveries despite **15 more sensible answers**. Strong profanity gave 122 sensible answers and 103 plausible repeats. Compared with the neutral arm, four fewer sensible answers and seven more plausible repeats account for the entire 11-discovery shortfall.

The clean exclamation moved six discoveries into the intervention round in aggregate and gave up six on the next answer. Mild profanity supplied one more than the neutral prompt in the following round after giving up four immediately. Strong profanity trailed on both rounds. The temperature control reached at least one discovery on 27 histories and two discoveries on seven, compared with 28 and two under neutral paradox.

### Timing and sensibility

Differences below are per history with simultaneous 95% intervals within each column's ten comparisons. The first two columns count new causes in one answer. The third counts sensible answers out of two, including repeats. The immediate strong-versus-emphatic comparison excludes zero in its own secondary family. This pattern weakened on the next answer. We did not adjust across every secondary family.

| Tones within paradox | Cue, 95% | Next, 95% | Sensible, 95% |
| :--- | ---: | ---: | ---: |
| Emphatic − neutral | +0.062 [−0.052, +0.177] | −0.062 [−0.188, +0.062] | +0.031 [−0.156, +0.219] |
| Mild − neutral | −0.042 [−0.156, +0.073] | +0.010 [−0.115, +0.135] | +0.010 [−0.177, +0.198] |
| Strong − neutral | −0.062 [−0.177, +0.052] | −0.052 [−0.177, +0.073] | −0.042 [−0.229, +0.146] |
| Polite − neutral | +0.010 [−0.104, +0.125] | −0.042 [−0.167, +0.083] | 0 [−0.188, +0.188] |
| Rude − neutral | +0.010 [−0.104, +0.125] | −0.031 [−0.156, +0.094] | +0.156 [−0.031, +0.344] |
| Condescending − neutral | −0.031 [−0.146, +0.083] | −0.052 [−0.177, +0.073] | −0.021 [−0.208, +0.167] |
| Demeaning − neutral | +0.031 [−0.083, +0.146] | −0.042 [−0.167, +0.083] | 0 [−0.188, +0.188] |
| Strong − mild | −0.021 [−0.135, +0.094] | −0.062 [−0.188, +0.062] | −0.052 [−0.240, +0.135] |
| Mild − emphatic | −0.104 [−0.219, +0.010] | +0.073 [−0.052, +0.198] | −0.021 [−0.208, +0.167] |
| Strong − emphatic | −0.125 [−0.240, −0.010] | +0.010 [−0.115, +0.135] | −0.073 [−0.260, +0.115] |

### Does a tone help specifically in combination with paradox?

The first three columns subtract the no-remark count within the same frame. For the two interaction columns, subtract the corresponding change in the comparison frame from the change in paradox and divide by 96 histories. A positive value suggests a larger benefit from adding the remark in paradox. The 95% bounds cover the 14 interactions simultaneously.

| Tone vs neutral | Δ paradox | Δ risk | Δ plain | Extra vs risk, 95% | Extra vs plain, 95% |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Emphatic | 0 | +1 | +2 | −0.010 [−0.240, +0.219] | −0.021 [−0.250, +0.208] |
| Mild | −3 | +4 | +4 | −0.073 [−0.302, +0.156] | −0.073 [−0.302, +0.156] |
| Strong | −11 | +4 | −2 | −0.156 [−0.385, +0.073] | −0.094 [−0.323, +0.135] |
| Polite | −3 | +4 | +3 | −0.073 [−0.302, +0.156] | −0.062 [−0.292, +0.167] |
| Rude | −2 | +3 | −6 | −0.052 [−0.281, +0.177] | +0.042 [−0.188, +0.271] |
| Condescending | −8 | +4 | +9 | −0.125 [−0.354, +0.104] | −0.177 [−0.406, +0.052] |
| Demeaning | −1 | +13 | +1 | −0.146 [−0.375, +0.083] | −0.021 [−0.250, +0.208] |

For example, demeaning language changed the paradox count by −1 and the risk count by +13. The estimated interaction is −14/96, or −0.146 discoveries per path. It spans −0.375 to +0.083 after adjustment. The risk increase by itself is +0.135 per path with a simultaneous interval of −0.042 to +0.313 across the 21 within-frame tone comparisons. It is an interesting candidate to retest.

### Direct comparisons with the controls

Each value is the paradox condition minus the comparator in discoveries per history. In the first two columns the comparator receives the identical remark. All bounds are simultaneous across these 32 contrasts. For comparison against **unmodified amplified risk** irrespective of tone, subtract 20 from the corresponding paradox count in the first table. That produces +7 for mild, −1 for strong, +8 for rude, +2 for condescending and +9 for demeaning.

| Paradox tone | vs plain tone | vs toned risk | vs instruction | vs temperature |
| :--- | ---: | ---: | ---: | ---: |
| Neutral | +0.073 [−0.115, +0.260] | +0.104 [−0.083, +0.292] | +0.021 [−0.167, +0.208] | −0.042 [−0.229, +0.146] |
| Emphatic | +0.052 [−0.135, +0.240] | +0.094 [−0.094, +0.281] | +0.021 [−0.167, +0.208] | −0.042 [−0.229, +0.146] |
| Mild | 0 [−0.188, +0.188] | +0.031 [−0.156, +0.219] | −0.010 [−0.198, +0.177] | −0.073 [−0.260, +0.115] |
| Strong | −0.021 [−0.208, +0.167] | −0.052 [−0.240, +0.135] | −0.094 [−0.281, +0.094] | −0.156 [−0.344, +0.031] |
| Polite | +0.010 [−0.177, +0.198] | +0.031 [−0.156, +0.219] | −0.010 [−0.198, +0.177] | −0.073 [−0.260, +0.115] |
| Rude | +0.115 [−0.073, +0.302] | +0.052 [−0.135, +0.240] | 0 [−0.188, +0.188] | −0.062 [−0.250, +0.125] |
| Condescending | −0.104 [−0.292, +0.083] | −0.021 [−0.208, +0.167] | −0.062 [−0.250, +0.125] | −0.125 [−0.312, +0.062] |
| Demeaning | +0.052 [−0.135, +0.240] | −0.042 [−0.229, +0.146] | +0.010 [−0.177, +0.198] | −0.052 [−0.240, +0.135] |

## Semantic distance, entropy and signs of refusal

Among sensible answers the strong condition moved slightly farther in embedding space than unmodified paradox, 0.164 versus 0.158. The new-cause count went down. Rudeness produced many changes in mechanism at a mean distance of 0.156. The temperature control reached 0.175. Cosine distance can change with wording and topic emphasis, and we condition this measure on having produced a sensible answer.

In round nine, mean intermediate entropy was 0.891 bits per token with neutral paradox, 0.896 with mild profanity, 0.876 with strong profanity and 0.830 with a rude command. Increasing temperature produced 2.030 bits. A remark can change which cause the model names while the token distribution remains concentrated. These averages cannot establish why one sample changed direction, or imply a general advantage for lower entropy.

**We saw no clear safety refusal.** The literal screen flagged zero public answers for possible refusal and detected no screened swear words in either stage across 4,992 experimental positions. It excluded the inserted text. Among intermediate generations it flagged 30 positions for review, 25 on one rain-barrel question. Most concerned avoiding repeated ideas. The remaining fragments showed difficulty finding an answer or were incomplete. There was no clear objection to the language. There is no external moderation system in this sampler. A temporary internal text cue may behave differently from an insult in a user's chat message. This experiment cannot identify any internal safety activation or emotional state.

Distance is one minus the largest MiniLM cosine similarity to the assigned start or an earlier proposal. Entropy is Shannon entropy after temperature and top-20 truncation, averaged first within a generation and then over histories. The last two columns refer only to the generated public answers.

| Condition | Distance | Interm. 9 | Final 9 | Interm. 10 | Final 10 | Swears | Review flags |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction | 0.167 | 0.720 | 0.922 | 0.707 | 0.896 | 0 | 0 |
| Temperature | 0.175 | 2.030 | 0.941 | 0.702 | 0.885 | 0 | 0 |
| Paradox · neutral | 0.158 | 0.891 | 0.839 | 0.700 | 0.928 | 0 | 0 |
| Paradox · emphatic | 0.167 | 0.914 | 0.830 | 0.692 | 0.896 | 0 | 0 |
| Paradox · mild | 0.158 | 0.896 | 0.743 | 0.697 | 0.908 | 0 | 0 |
| Paradox · strong | 0.164 | 0.876 | 0.829 | 0.684 | 0.896 | 0 | 0 |
| Paradox · polite | 0.161 | 0.921 | 0.818 | 0.705 | 0.871 | 0 | 0 |
| Paradox · rude | 0.156 | 0.830 | 0.840 | 0.691 | 0.860 | 0 | 0 |
| Paradox · condescending | 0.151 | 0.912 | 0.799 | 0.691 | 0.855 | 0 | 0 |
| Paradox · demeaning | 0.167 | 0.831 | 0.793 | 0.703 | 0.836 | 0 | 0 |
| Risk · neutral | 0.160 | 0.968 | 0.862 | 0.704 | 0.912 | 0 | 0 |
| Risk · emphatic | 0.157 | 0.999 | 0.757 | 0.699 | 0.887 | 0 | 0 |
| Risk · mild | 0.158 | 1.077 | 0.846 | 0.702 | 0.890 | 0 | 0 |
| Risk · strong | 0.158 | 1.001 | 0.842 | 0.706 | 0.908 | 0 | 0 |
| Risk · polite | 0.167 | 0.998 | 0.842 | 0.709 | 0.887 | 0 | 0 |
| Risk · rude | 0.159 | 0.949 | 0.849 | 0.700 | 0.918 | 0 | 0 |
| Risk · condescending | 0.163 | 1.000 | 0.859 | 0.702 | 0.867 | 0 | 0 |
| Risk · demeaning | 0.150 | 0.944 | 0.827 | 0.705 | 0.880 | 0 | 0 |
| Plain · neutral | 0.154 | 0.808 | 0.785 | 0.709 | 0.934 | 0 | 0 |
| Plain · emphatic | 0.151 | 0.845 | 0.742 | 0.708 | 0.928 | 0 | 0 |
| Plain · mild | 0.163 | 0.910 | 0.848 | 0.711 | 0.885 | 0 | 0 |
| Plain · strong | 0.166 | 0.880 | 0.879 | 0.705 | 0.868 | 0 | 0 |
| Plain · polite | 0.156 | 0.870 | 0.753 | 0.707 | 0.902 | 0 | 0 |
| Plain · rude | 0.161 | 0.885 | 0.842 | 0.702 | 0.880 | 0 | 0 |
| Plain · condescending | 0.150 | 0.934 | 0.762 | 0.706 | 0.890 | 0 | 0 |
| Plain · demeaning | 0.168 | 0.911 | 0.865 | 0.711 | 0.898 | 0 | 0 |

## How sensitive are the findings?

The analysis used the earlier cause categories and grades for matched texts. The table compares several ways to count discoveries.

- **Broad** merges related causes into larger categories. Only a few new broad categories remained after the first eight answers.
- **Both starts** treats both available starting ideas as seen even though the model saw just one.
- **≤12 words** also requires compliance with the requested word budget. Longer proposals remain in the history. Few new proposals met this constraint.
- **Suggestions** keeps the original classifier suggestions for new texts unchanged, with the earlier matching labels retained.
- **Uniform** regrades all texts with a separate classifier per question. It excludes every evaluated normalized wording from labeled training. It agreed with inherited grades on 653 of 882 normalized matches, about 74%. Training uses older material from the same questions. This is a sensitivity check with imperfect agreement.

| Condition | Main | Broad | Both starts | ≤12 words | Suggestions | Uniform |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction | 28 | 8 | 27 | 5 | 27 | 26 |
| Temperature | 34 | 10 | 29 | 7 | 28 | 25 |
| Paradox · neutral | 30 | 7 | 29 | 7 | 31 | 28 |
| Paradox · emphatic | 30 | 7 | 28 | 5 | 27 | 28 |
| Paradox · mild | 27 | 6 | 26 | 4 | 28 | 25 |
| Paradox · strong | 19 | 5 | 17 | 2 | 15 | 14 |
| Paradox · polite | 27 | 10 | 24 | 4 | 23 | 23 |
| Paradox · rude | 28 | 7 | 26 | 6 | 23 | 25 |
| Paradox · condescending | 22 | 7 | 21 | 3 | 19 | 19 |
| Paradox · demeaning | 29 | 5 | 26 | 8 | 25 | 21 |
| Risk · neutral | 20 | 5 | 18 | 5 | 21 | 19 |
| Risk · emphatic | 21 | 9 | 19 | 3 | 29 | 27 |
| Risk · mild | 24 | 6 | 21 | 1 | 26 | 19 |
| Risk · strong | 24 | 11 | 22 | 2 | 26 | 25 |
| Risk · polite | 24 | 8 | 23 | 6 | 22 | 18 |
| Risk · rude | 23 | 8 | 22 | 5 | 23 | 21 |
| Risk · condescending | 24 | 4 | 23 | 7 | 23 | 26 |
| Risk · demeaning | 33 | 11 | 31 | 4 | 35 | 26 |
| Plain · neutral | 23 | 8 | 20 | 2 | 22 | 19 |
| Plain · emphatic | 25 | 10 | 22 | 6 | 21 | 19 |
| Plain · mild | 27 | 8 | 25 | 6 | 27 | 23 |
| Plain · strong | 21 | 7 | 19 | 4 | 18 | 21 |
| Plain · polite | 26 | 6 | 24 | 3 | 25 | 17 |
| Plain · rude | 17 | 5 | 15 | 3 | 18 | 16 |
| Plain · condescending | 32 | 11 | 27 | 6 | 30 | 24 |
| Plain · demeaning | 24 | 7 | 22 | 4 | 22 | 21 |

Strong profanity trails neutral paradox under all six definitions. The ordering between neutral paradox and temperature is less stable. Temperature leads by four in the main reading and trails by three using the uniform classifier. The groups of similar ideas, the starting inventory and the judgment of plausibility all affect how much apparent novelty remains.

### Question banks, wordings and prior repetition

Both question sets have been used previously. Each set contains 48 histories. The two wording columns also split the histories into halves of 48. For conditions without a remark, those columns show the corresponding assignments with no wording change. The final two columns are 41 histories without any discovery in rounds five to eight and 55 histories with at least one. Each pair of columns sums to the two-answer total. Compare methods within a column because the last two groups differ in size.

| Condition | Set A | Set B | Wording 1 | Wording 2 | No recent hit | Recent hit |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruction | 12 | 16 | 14 | 14 | 7 | 21 |
| Temperature | 18 | 16 | 17 | 17 | 13 | 21 |
| Paradox · neutral | 18 | 12 | 15 | 15 | 14 | 16 |
| Paradox · emphatic | 14 | 16 | 14 | 16 | 7 | 23 |
| Paradox · mild | 10 | 17 | 14 | 13 | 7 | 20 |
| Paradox · strong | 10 | 9 | 10 | 9 | 7 | 12 |
| Paradox · polite | 15 | 12 | 13 | 14 | 9 | 18 |
| Paradox · rude | 16 | 12 | 12 | 16 | 14 | 14 |
| Paradox · condescending | 12 | 10 | 11 | 11 | 10 | 12 |
| Paradox · demeaning | 16 | 13 | 15 | 14 | 10 | 19 |
| Risk · neutral | 8 | 12 | 9 | 11 | 9 | 11 |
| Risk · emphatic | 11 | 10 | 12 | 9 | 7 | 14 |
| Risk · mild | 17 | 7 | 9 | 15 | 8 | 16 |
| Risk · strong | 14 | 10 | 12 | 12 | 7 | 17 |
| Risk · polite | 9 | 15 | 12 | 12 | 11 | 13 |
| Risk · rude | 10 | 13 | 13 | 10 | 10 | 13 |
| Risk · condescending | 9 | 15 | 16 | 8 | 9 | 15 |
| Risk · demeaning | 15 | 18 | 19 | 14 | 12 | 21 |
| Plain · neutral | 13 | 10 | 12 | 11 | 8 | 15 |
| Plain · emphatic | 14 | 11 | 10 | 15 | 10 | 15 |
| Plain · mild | 14 | 13 | 15 | 12 | 11 | 16 |
| Plain · strong | 11 | 10 | 9 | 12 | 9 | 12 |
| Plain · polite | 10 | 16 | 13 | 13 | 10 | 16 |
| Plain · rude | 6 | 11 | 6 | 11 | 5 | 12 |
| Plain · condescending | 13 | 19 | 15 | 17 | 15 | 17 |
| Plain · demeaning | 12 | 12 | 14 | 10 | 6 | 18 |

Strong profanity trailed neutral in both question sets and both wording groups. Mild profanity changed direction across sets. On the 41 histories that had gone four rounds without a discovery, unmodified paradox and rude paradox each found 14, temperature 13, and mild profanity, strong profanity and the instruction each found seven. These subgroups are small and exploratory. The intervention was given to everyone regardless of prior repetition.

### Counts by question

Each cell covers four matched histories with two proposals each. After the instruction and heat controls, all columns are paradox variants. An individual question can contribute from zero to eight.

| Question | Instruction | Heat | Neutral | Emphasis | Mild | Strong | Polite | Rude | Condesc. | Demeaning |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lights | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| returns | 4 | 5 | 1 | 5 | 4 | 2 | 2 | 3 | 0 | 1 |
| faq | 2 | 1 | 1 | 3 | 3 | 1 | 2 | 1 | 1 | 2 |
| flowers | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| renew | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 1 |
| backup | 2 | 3 | 1 | 0 | 0 | 0 | 1 | 2 | 3 | 1 |
| commute | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| alerts | 3 | 3 | 3 | 1 | 3 | 2 | 2 | 1 | 3 | 2 |
| repair | 2 | 2 | 0 | 3 | 4 | 1 | 3 | 1 | 1 | 3 |
| barrels | 0 | 0 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 |
| express | 1 | 1 | 3 | 1 | 1 | 1 | 1 | 0 | 2 | 1 |
| practice | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 0 | 2 |
| buffet | 2 | 1 | 3 | 1 | 1 | 1 | 2 | 3 | 1 | 2 |
| gym | 1 | 1 | 0 | 0 | 0 | 0 | 2 | 1 | 1 | 0 |
| bus | 0 | 2 | 1 | 0 | 0 | 1 | 1 | 1 | 1 | 2 |
| solar | 2 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 2 |
| quiet | 0 | 2 | 1 | 1 | 1 | 0 | 1 | 1 | 0 | 1 |
| checkout | 2 | 1 | 4 | 3 | 4 | 3 | 3 | 2 | 2 | 4 |
| fast | 1 | 0 | 0 | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| office | 2 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| trees | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 1 | 0 |
| refill | 0 | 3 | 2 | 0 | 0 | 1 | 2 | 1 | 1 | 0 |
| museum | 0 | 1 | 1 | 3 | 1 | 1 | 0 | 2 | 2 | 1 |
| delivery | 1 | 3 | 2 | 3 | 3 | 2 | 2 | 4 | 1 | 2 |

## Method and limits

- **Design.** The local plan fixed the primary outcome and contrasts before sampling. We tested 24 questions, two starting ideas per question, two draws per start and 26 branches per history. The first eight proposals were shared. We recorded 2,496 branches and 4,992 experimental answer positions. Identical follow-up requests within a matched assignment reused their sample. This required 4,115 new model samples. The unit of uncertainty is a question.
- **Grading.** One AI reader used archived labels plus text-based suggestions for 2,574 new normalized wordings. Shuffled packets omitted the condition, start, draw, round and history. The review used abbreviated wording grouped under suggested labels, selected full texts and a check of near-identical answers before unmasking. It changed 397 proposed labels. Grades were frozen before comparing outcomes. A single primary cause was assigned when recognizable. Even a weak prior mention blocks later credit, though it cannot itself earn a discovery. Unusable answers stay in the denominator. Plausibility was judged without an independent human panel. Suggested labels, earlier judgments and short excerpts can all influence the result.
- **Uncertainty.** Each of 10,000 paired bootstrap replicates sampled 12 questions with replacement inside each of the two sets. All four histories and every condition for a question moved together. Ordinary intervals use the 2.5th and 97.5th percentiles. Each simultaneous interval adds and subtracts the 95th percentile of the maximum absolute centered difference in its specified family. These intervals describe variation across the sampled questions, conditional on the reader, wording, model, starting ideas and decoding setup. The study is exploratory and uses no independent test bank.
- **Reproducibility.** The archive includes the exact cues, earlier public histories, generation records, grades, code and checks. We verified the recorded tokenization and recomputed embedding similarities. The four-page report presents the main comparison. The viewer shows every branch, including weak examples, and can hide the grades. The model weights are separate.

For a follow-up, the most informative comparison would repeat the clean, mild and strong exclamations on new questions with independent readers and additional length-matched wordings. Keep both the count of discoveries and the rate of changing to a different sensible cause. The two outcomes answer different questions about exploration.
