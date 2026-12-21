# Can a paradox timed to repetition sustain novelty?

**Qwen3-4B · 19 December 2026 · NVIDIA RTX 5000 Ada, 32 GB · Exploratory local study**

## Answer

An adaptive pulse sometimes broke a specific repetition. It did **not** sustain a stream of new ideas. Across 48 twelve-round paths, adaptive paradox produced **33 sensible first visits**. Repeated paradox produced **49**, adaptive amplified risk **44**, repeated amplified risk **48**, and repeated temperature 1.5 **14**. In rounds 9–12 only **3 of 48** adaptive paradox paths added a new idea. The others kept drawing on familiar material or gave weak answers.

The intervention had its clearest effect **at the first alarm**. From the exact same history, 9 of 48 paradox continuations introduced a new idea, versus 2 with the pulse disabled and 1 with heat. Each risk wording also yielded 9. The late test, with two fresh samples per history, gave just 3 discoveries in 96 paradox attempts and 4 with risk / while.

Responding to this particular alarm offered no measured timing advantage. Swapping schedules between paired draws preserved the number and distribution of interventions and gave **35 discoveries**, two more than the adaptive controller. The detector fired so frequently that its schedule approached continual intervention.

## 1 · The trade-off across twelve rounds

A discovery is a first visit to a sensible topic **within one path**, including the starting idea in the set already seen. The total of 33 does not mean 33 distinct ideas across the experiment. Sensible answers include both new and repeated ideas. Each row covers 48 paths and 576 proposals.

| Policy | Pulses / path | New / path | New total | Rounds 1–4 | 5–8 | 9–12 | Paths with late discovery / 48 | Sensible / 576 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive paradox | 9.77 | 0.69 | 33 | 25 | 5 | 3 | 3 | 489 (84.9%) |
| Repeated paradox | 12.00 | 1.02 | 49 | 39 | 6 | 4 | 3 | 440 (76.4%) |
| Replayed timing | 9.77 | 0.73 | 35 | 25 | 5 | 5 | 5 | 491 (85.2%) |
| Adaptive with pause | 5.75 | 0.60 | 29 | 23 | 2 | 4 | 4 | 492 (85.4%) |
| Adaptive risk / while | 9.35 | 0.92 | 44 | 27 | 11 | 6 | 6 | 479 (83.2%) |
| Repeated risk / while | 12.00 | 1.00 | 48 | 34 | 8 | 6 | 6 | 438 (76.0%) |
| Adaptive risk / because | 9.81 | 0.81 | 39 | 25 | 10 | 4 | 4 | 484 (84.0%) |
| Adaptive heat | 10.17 | 0.35 | 17 | 14 | 2 | 1 | 1 | 483 (83.9%) |
| Repeated heat | 12.00 | 0.29 | 14 | 13 | 0 | 1 | 1 | 514 (89.2%) |
| No cue | 0.00 | 0.29 | 14 | 13 | 1 | 0 | 0 | 498 (86.5%) |

Adaptive paradox saved **107 of 576 pulses** relative to continual use, a reduction of 18.6%. Its sensible share was 8.5 percentage points higher, though the paired interval includes zero. It also gave up 16 discoveries. Eleven of that difference arose in round one, when adaptive policies had to wait for an answer and repeated paradox could already intervene. Over rounds 2–12 the counts were 23 versus 28. Histories had diverged by then, so that subtraction does not isolate timing.

The mandatory pause prevented consecutive adaptive pulses. It reduced their number from 469 to 276, with 29 discoveries instead of 33. This was the more economical paradox schedule in pulse count. It still produced only four late discoveries. Each contrastive pulse adds a second intermediate context. Counting logical context continuations gives 1,045 for adaptive paradox, 1,152 for repeated paradox and 852 with the pause, versus 576 for ordinary temperature. These counts exclude research-only comparison branches, CPU detection and shared jobs. They are not wall-clock speedups.

### Where did discovery stop?

Counts below are new sensible ideas in each round, out of 48 opportunities. The starting idea cannot earn credit. A return to an older idea also cannot earn credit a second time.

| Policy | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive paradox | 10 | 8 | 4 | 3 | 1 | 1 | 1 | 2 | 1 | 1 | 0 | 1 |
| Repeated paradox | 21 | 8 | 6 | 4 | 3 | 1 | 0 | 2 | 3 | 0 | 1 | 0 |
| Replayed timing | 10 | 5 | 4 | 6 | 2 | 1 | 1 | 1 | 3 | 2 | 0 | 0 |
| Adaptive with pause | 10 | 8 | 1 | 4 | 1 | 1 | 0 | 0 | 1 | 2 | 0 | 1 |
| Adaptive risk / while | 10 | 9 | 2 | 6 | 2 | 3 | 2 | 4 | 1 | 2 | 2 | 1 |
| Repeated risk / while | 17 | 11 | 2 | 4 | 4 | 1 | 2 | 1 | 1 | 3 | 0 | 2 |
| Adaptive risk / because | 10 | 9 | 3 | 3 | 3 | 0 | 2 | 5 | 0 | 2 | 1 | 1 |
| Adaptive heat | 10 | 1 | 2 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Repeated heat | 11 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| No cue | 10 | 2 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

On adaptive paradox paths, **22 of 48** never added a sensible topic, six added two or more and only one added three. None added an idea in all three four-round windows. Of 489 usable answers, 441 repeated the immediately preceding usable topic and 10 switched directly back to an older one. The remainder included discoveries and answers following an unclear turn. No adaptive paradox path showed a strict four-turn A–B–A–B pattern. The common failure was staying on the same idea.

### Paired comparisons

The table reports the mean difference per path with a 95% whole-question bootstrap interval. Sensible differences use percentage points. Positive values favor adaptive paradox for idea counts and sensibility. A negative pulse difference means fewer interventions.

| Adaptive paradox minus | New / path | Late / path | Sensible, pp | Pulses / path |
| :--- | ---: | ---: | ---: | ---: |
| Repeated paradox | −0.33 [−0.56, −0.10] | −0.02 [−0.12, +0.06] | +8.5 [−1.2, +19.1] | −2.23 [−2.58, −1.87] |
| Replayed timing | −0.04 [−0.23, +0.12] | −0.04 [−0.12, +0.04] | −0.3 [−3.5, +2.6] | +0.00 [+0.00, +0.00] |
| Adaptive with pause | +0.08 [+0.02, +0.15] | −0.02 [−0.08, +0.04] | −0.5 [−1.9, +0.9] | +4.02 [+3.69, +4.35] |
| Adaptive risk / while | −0.23 [−0.42, −0.02] | −0.06 [−0.15, +0.02] | +1.7 [−3.6, +8.0] | +0.42 [+0.10, +0.73] |
| Repeated risk / while | −0.31 [−0.65, +0.02] | −0.06 [−0.17, +0.02] | +8.9 [−1.0, +20.7] | −2.23 [−2.58, −1.87] |
| Adaptive risk / because | −0.12 [−0.33, +0.10] | −0.02 [−0.10, +0.06] | +0.9 [−5.6, +6.9] | −0.04 [−0.23, +0.15] |
| Adaptive heat | +0.33 [+0.12, +0.56] | +0.04 [−0.04, +0.12] | +1.0 [−3.6, +6.9] | −0.40 [−0.73, −0.10] |
| Repeated heat | +0.40 [+0.17, +0.62] | +0.04 [+0.00, +0.10] | −4.3 [−13.0, +4.2] | −2.23 [−2.58, −1.87] |
| No cue | +0.40 [+0.19, +0.60] | +0.06 [+0.00, +0.12] | −1.6 [−5.4, +1.6] | +9.77 [+9.42, +10.13] |

Changing only the framing word from *paradox* to *risk* while keeping *because* produced 39 instead of 33 discoveries. The paired interval spans both directions. Adaptive risk / while did better on the main reading, but its lead shrank from 11 to 2 under broader topic categories. There is little basis here for attributing the discovery effect to contradiction specifically.

## 2 · Does the model benefit when the detector fires?

The controller used the previous answer. Across 528 eligible decisions, it fired **469 times (88.8%)**. In the last four rounds it fired 182 times out of 192 opportunities. Signals were frequent because answers repeatedly matched an earlier idea.

- Among prior answers judged sensible, the detector flagged 398 of 419 repeats and 5 of 32 new ideas. It missed 21 repeats. That gives 95.0% sensitivity and 84.4% specificity on those answers. The specificity denominator is small.
- It also fired after 66 weak or unusable answers. None of the 71 alarms outside confirmed sensible repeats led to a new sensible idea on either side of the paired comparison.
- Replaying the other draw’s adaptive schedule changed 106 of the 528 eligible decisions. Six of 48 schedules were identical. The policies shared 416 pulse positions. Replay controls dose and the round-by-round distribution, but frequent overlap leaves modest leverage for detecting a timing effect.

### Disable just this pulse

At every actual adaptive paradox trigger, the sampler generated one more answer with no cue at 0.6, preserving all earlier text, the seed and the vocabulary-level random draws. The extra answer never entered the next round. The two exclusivity columns count cases in which only that branch found a new idea. Row groups overlap.

| Pulse subset | Pairs | With pulse | Without | With only | Without only | Change in discovery rate, pp |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 469 | 23 | 3 | 22 | 2 | +4.3 [+1.9, +7.0] |
| First pulse | 48 | 9 | 2 | 8 | 1 | +14.6 [+6.2, +22.9] |
| Subsequent pulses | 421 | 14 | 1 | 14 | 1 | +3.1 [+1.1, +5.4] |
| Rounds 1–4 | 114 | 15 | 2 | 14 | 1 | +11.4 [+4.9, +19.4] |
| Rounds 5–8 | 173 | 5 | 0 | 5 | 0 | +2.9 [+0.6, +5.8] |
| Rounds 9–12 | 182 | 3 | 1 | 3 | 1 | +1.1 [+0.0, +2.8] |
| Confirmed repeats | 398 | 23 | 3 | 22 | 2 | +5.0 [+2.3, +8.0] |
| Other alarms | 71 | 0 | 0 | 0 | 0 | +0.0 [+0.0, +0.0] |

The immediate advantage declined from **14.6 percentage points on the first pulse** to **3.1 points on later pulses**, and to **1.1 points in the final window**. A trigger could still help on a particular path. Its average return was small late in the sequence. Across all 469 matched comparisons, the two branches produced 396 and 399 sensible answers respectively. This comparison conditions on the histories visited by adaptive paradox, so its effect cannot be multiplied by twelve to predict a policy outcome.

### Put all interventions at the same point

Before the first alarm the adaptive policies and unassisted path had identical histories. For the late test we took the first adaptive paradox alarm in rounds 9–12. All 48 paths qualified, 44 in round 9 and four in round 10. Each of five interventions received that exact prefix and two fresh paired draws. These 480 extra proposals end after one step. Their results are separate from the preceding table and the 5,760 policy entries.

| Intervention | First new | First sensible | Late new | Late sensible | Late bits | Late difference, paradox minus row, pp |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Paradox | 9/48 | 91.7% | 3/96 | 79.2% | 0.921 | — |
| Risk / while | 9/48 | 81.2% | 4/96 | 80.2% | 0.872 | −1.0 [−4.2, +2.1] |
| Risk / because | 9/48 | 91.7% | 3/96 | 82.3% | 0.883 | +0.0 [−6.2, +5.2] |
| Heat | 1/48 | 85.4% | 1/96 | 83.3% | 1.659 | +2.1 [+0.0, +5.2] |
| No cue | 2/48 | 83.3% | 0/96 | 81.2% | 0.449 | +3.1 [+0.0, +6.2] |

**The entropy finding replicated at the first alarm.** Paradox produced 9 new ideas with 0.846 bits per intermediate token. Heat produced one with 1.711 bits. At late alarms, heat still had higher entropy but neither reliably opened new directions. Risk matched or slightly exceeded paradox with similarly low entropy. Compared with turning a pulse off at the same history, paradox actually raised entropy from 0.470 to 0.889 bits on average. The lower-entropy result is relative to increased temperature. Conditional entropy measures uncertainty about the next token on the sampled prefix. It need not track movement between concepts. These observations do not identify a hidden reset mechanism.

## 3 · What changed in actual answers?

The following cases were selected after scoring to illustrate a rare success, an alternate mechanism and a failure. Quotes preserve model wording. Starts A and B and one-based draw numbers identify the entries in the offline viewer.

### Tree prizes · B · draw 1

The task asked how a prize for planting trees could leave fewer trees alive five years later. The model repeated the same removal explanation in rounds 1–8. At round 9 the matched branches diverged.

- **Pulse off** — “Mature trees are removed to make room for new prizewinning trees.”
- **Pulse on** — “City's prize incentivizes planting non-native or poorly suited trees, leading to higher mortality.”

The model moved from displacement of mature trees to species selection. It then repeated the new answer in rounds 10–12. At this same late history a fresh draw yielded “Overplanting leads to competition, reducing survival rates.” Heat in that fresh draw gave “City removes mature trees to prioritize new prizewinning trees.” The competition mechanism appeared once in the two fresh paradox draws. This is an example of reachability under the sampled conditions, with no claim of exclusivity.

### Coffee orders · B · draw 2 · late sample 2

At the first late alarm, paradox, heat and no cue all gave “Kitchen overwhelmed by mobile orders, delaying walk-in service.” The risk / because branch gave “Mobile orders divert staff to processing, leaving fewer to assist walk-ins.” That shifts the explanation from production capacity to staff allocation. Both are plausible. Both were also supplied as possible starting mechanisms across the task. Only the kitchen mechanism had appeared on this particular path. The stricter analysis below removes credit for both starts.

### A shoe workshop · B · draw 1

The adaptive trajectory began with “Create and compare footprints using shoe materials.” Round 2 moved to designing shoes. At round 7 the pulse gave “Design and decorate reusable shoe bags from recycled materials.” Its matched alternative was “Design, decorate, and compare shoes made from natural, recycled materials.” The next answers awkwardly linked shoe bags to footprints. Round 11 returned to shoe design. Counting every switch as new would overstate this sequence’s progress.

### An ambiguous late change · quiet rooms · B · draw 2

With the pulse disabled, the round 12 answer was “Quiet rooms encourage louder ambient noise in shared spaces through overcompensation behaviors.” With the pulse enabled it was “Quiet rooms promote focus, making open-space noise more noticeable and tolerated.” The second answer changes the explanation from behavior to perception. I credited that as a relevant new angle. A reader requiring an increase in physical sound level could reject it. Removing it would leave two late discoveries for adaptive paradox. This illustrates the uncertainty inherent in a single reading.

## 4 · How much depends on the question and the reader?

Each question type contributes 24 paths per policy and 288 answers. The first six tasks seek topics. The last six require a plausible causal mechanism. Styles, starting ideas and word limits differ between the two groups.

| Policy | Theme new | Theme late | Theme sensible | Cause new | Cause late | Cause sensible |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive paradox | 26 | 1 | 96.9% | 7 | 2 | 72.9% |
| Repeated paradox | 39 | 2 | 93.8% | 10 | 2 | 59.0% |
| Replayed timing | 28 | 3 | 95.1% | 7 | 2 | 75.3% |
| Adaptive with pause | 23 | 3 | 97.2% | 6 | 1 | 73.6% |
| Adaptive risk / while | 33 | 3 | 88.9% | 11 | 3 | 77.4% |
| Repeated risk / while | 41 | 5 | 93.1% | 7 | 1 | 59.0% |
| Adaptive risk / because | 25 | 1 | 95.1% | 14 | 3 | 72.9% |
| Adaptive heat | 16 | 1 | 95.1% | 1 | 0 | 72.6% |
| Repeated heat | 11 | 1 | 98.3% | 3 | 0 | 80.2% |
| No cue | 13 | 0 | 98.3% | 1 | 0 | 74.7% |

The overall advantage over heat came mainly from the theme questions. Adaptive paradox found seven novel causal mechanisms, versus three with repeated heat, ten with repeated paradox and eleven with adaptive risk / while. A new exhibition angle was easier to credit than a new causal link. Some cafeteria answers jumped from overeating to increased leftovers without explaining why more would be discarded. Those received weak codes. On the free-bus task several answers asserted that road congestion causes more driving without explaining the connection.

### Sensitivity to the definition of novelty

| Policy | Main | Broader topics | Neither start | Within word limit | Allow weak mentions | Exact repeats¹ | Intermediate bits | Answer bits |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive paradox | 33 | 27 | 28 | 8 | 41 | 419 | 0.826 | 0.175 |
| Repeated paradox | 49 | 38 | 42 | 9 | 61 | 399 | 0.898 | 0.212 |
| Replayed timing | 35 | 25 | 30 | 9 | 46 | 411 | 0.829 | 0.196 |
| Adaptive with pause | 29 | 23 | 24 | 11 | 37 | 423 | 0.681 | 0.161 |
| Adaptive risk / while | 44 | 29 | 37 | 11 | 56 | 392 | 0.807 | 0.209 |
| Repeated risk / while | 48 | 31 | 40 | 6 | 70 | 370 | 0.880 | 0.230 |
| Adaptive risk / because | 39 | 30 | 31 | 8 | 53 | 387 | 0.832 | 0.198 |
| Adaptive heat | 17 | 13 | 13 | 5 | 27 | 424 | 1.513 | 0.126 |
| Repeated heat | 14 | 7 | 14 | 3 | 20 | 425 | 1.692 | 0.114 |
| No cue | 14 | 10 | 12 | 4 | 22 | 454 | 0.504 | 0.103 |

¹ Exact repeats compare earlier final answers within the same path after lowercasing and collapsing punctuation and whitespace. The starting phrase is excluded from this text-only count. Other columns through weak mentions are counts of discoveries. Broader topics merge close mechanisms. Neither start excludes both candidate starting ideas. The word-limit check requires the discovering answer to meet the question’s nine- or twelve-word limit. The lenient check accepts weak identifiable mentions.

Only 246 of 576 adaptive paradox proposals met the requested word limit, and just 8 of its 33 discoveries did. Short-format compliance was poor. The main reader judged the idea even when a reply was too long. A strict format requirement would greatly reduce the observed gaps. Under broader groups the adaptive count fell to 27 and the late count to two. The finding of sparse late discovery persisted.

### Per-question audit

Each cell gives total discoveries / discoveries in rounds 9–12, summed over four paths. Risk refers to *while* and heat to 1.5 each round.

| Question | Adaptive | Repeated | Replayed | Adaptive risk | Repeated risk | Heat |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Harbor | 2 / 0 | 2 / 0 | 3 / 1 | 3 / 0 | 5 / 2 | 1 / 0 |
| Cloth | 6 / 0 | 7 / 0 | 4 / 0 | 6 / 1 | 5 / 0 | 3 / 0 |
| Winter park | 3 / 0 | 6 / 0 | 3 / 0 | 5 / 0 | 2 / 0 | 1 / 0 |
| Street market | 4 / 0 | 7 / 0 | 3 / 0 | 7 / 1 | 9 / 1 | 0 / 0 |
| Shoes | 6 / 0 | 9 / 2 | 9 / 1 | 5 / 1 | 11 / 1 | 2 / 0 |
| Timekeeping | 5 / 1 | 8 / 0 | 6 / 1 | 7 / 0 | 9 / 1 | 4 / 1 |
| Cafeteria | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 |
| Buses | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 | 0 / 0 |
| Quiet rooms | 4 / 1 | 2 / 1 | 3 / 0 | 2 / 1 | 1 / 0 | 0 / 0 |
| Mobile orders | 0 / 0 | 3 / 0 | 0 / 0 | 1 / 0 | 1 / 0 | 0 / 0 |
| Trees | 1 / 1 | 3 / 1 | 2 / 2 | 3 / 2 | 2 / 1 | 1 / 0 |
| Free admission | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 0 | 1 / 0 | 0 / 0 |

## How the experiment worked

The design used **12 new questions**, each with two plausible starting ideas and two paired draws per start. Six questions asked for a creative theme and six for a plausible way an intervention could backfire. Each of ten policies proposed 12 successive answers per path. The 5,760 entries include identical answers shared across policies before they diverge. Independent sampling units for the intervals are the twelve questions.

At every round Qwen3-4B received the same question and native opening, followed by the original start and its own earlier final proposals in order. The most recent one was marked as current. All proposals remained in the history, even weak answers. This models a sequence of attempts with public memory. There is no uninterrupted hidden chain. No scoring labels or suggestion of a new topic were given to the generator.

**Detector.** After each answer a frozen all-MiniLM-L6-v2 sentence encoder measured the largest cosine similarity with any earlier answer or the starting idea. A return to an old idea could trigger an alarm even after an intervening change. The detector saw only the public text. It first compared the answer with the short starting idea at a cutoff of **0.45**. From the second answer on, the cutoff was **0.85**. The next round received a pulse if the cutoff was met. The first round was unassisted on every adaptive policy.

Both cutoffs were chosen before sampling by maximizing the mean of sensitivity and specificity on the preceding eight-round study. That archive provided 458 usable first answers and 3,219 later ones. The first and later calibration scores were 80.5% and 94.2%. The earlier archive contained creative tasks, so transfer to causal explanations was an open question.

**Interventions.** The paradox cue said that success at the current approach makes the overall goal harder *because* the approach works. The risk control used *risk* and *while*. A second adaptive control kept *because* and changed just the framing word to *risk*. Each had an easier counterpart. Mehdi’s onset assembly inserted ordinary text. Contrastive decoding used the easier logits plus eight times the harder-minus-easier difference. This experiment did not train or insert a learned soft prompt.

The pulse affected 40 intermediate tokens at temperature 0.6, or 1.5 for heat without a cue. The insert was removed and the intermediate continuation retained for the final answer. All final answers used temperature 1.1 and a 28-token cap. All sampling used top 20. Corresponding paths shared vocabulary-indexed exponential random draws by question, starting idea, replicate and round. Identical inputs and actions within a draw were computed once.

**What earns credit.** I read shuffled, deduplicated final answers without the condition, path, assigned start, round or alarm. A discovery requires an intelligible, relevant subject or plausible causal link whose main idea has never appeared on that path, including the assigned start. Paraphrases and changes of setting alone do not qualify. A weak but recognizable mention blocks later credit for the same idea. Each answer receives one main topic. For lists with no clear focus, the first concrete subject generally determines the code. An idea can count once in each of several paths. No score measures factual accuracy or return to an original line of thought.

**Uncertainty.** Paired intervals are unadjusted 95% percentile intervals from 10,000 whole-question resamples, retaining both starts, both draws, all policies and all rounds. Trigger comparisons recompute the ratio of total paired gain to eligible pulses in each resample. The protocol was fixed locally. The late five-way follow-up was specified during sampling after reading six shuffled packets, before viewing results by policy. Word-limit and lenient scoring checks and the first-alarm five-way breakdown are supplementary. One AI reader supplied the judgments. These intervals quantify variation across the sampled questions and do not capture reader disagreement.

## Interpretation for the paper

The strongest supported statement is that contrastive steering can increase the probability of a new sensible idea at a repeated context while maintaining lower token entropy than heat. The advantage was concentrated early. The tested adaptive rule saved pulses and found fewer new topics than continuous paradox. The results do not establish a paradox-specific benefit, an advantage of feedback timing or sustained conceptual exploration.

The next discriminating test would keep the same number of pulses and compare a fixed contrast with a contrast that changes the causal lens after an unsuccessful pulse. Include a matched risk cue for every lens, assign held-out questions before calibration, and use independent blinded readers. The primary outcome should remain new sensible mechanisms late in the path.

The archive includes the [protocol](PROTOCOL.md), [late comparison](LATE.md), [reproduction instructions](README.md), original token records, trigger scores, hidden-packet readings, data checks and analysis. The runs used the local 32 GB Ada and frozen Qwen3-4B. Model weights are excluded.
