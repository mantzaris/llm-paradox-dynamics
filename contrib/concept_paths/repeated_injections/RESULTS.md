# Does a repeated paradox keep producing new ideas?

**Qwen3-4B · 19 December 2026 · local NVIDIA RTX 5000 Ada, 32 GB**

## Short answer

Repeated injections extended exploration, with rapidly diminishing returns. Over eight rounds, amplified paradox added **1.56 new, relevant topics per path**, compared with **0.81 after one injection** and **0.42 with temperature 1.5**. Amplified risk added **1.67**. The strongest evidence concerns guided decoding in general. Changing only *paradox* to *risk* produced essentially the same number of discoveries.

The usual failure was fixation. In the repeated-paradox condition, 282 of 384 answers stayed on the immediately preceding topic. Only one of 48 paths showed a strict four-state alternation. Risk switched more often, including more returns to previous topics. By the second half, 34 of 48 repeated-paradox paths and 36 of 48 risk paths produced no new topic.

**Token entropy and conceptual movement came apart.** During the intervention the paradox branch averaged 0.929 bits per token versus 1.653 for heat. Matching intermediate entropy using scalar temperature alone yielded just 0.44 new topics per path. At identical histories, amplification often changed which token ranked first. Even when we removed all sampling from the final answer, the repeated-paradox branch produced more new topics than heat. These measurements support a change in the direction of generation. They do not establish an internal reset or a special role for logical contradiction.

## 1 · What changed over eight rounds?

We reused the previous study’s twelve open questions, from documentary subjects to community programs. Each had two assigned starting ideas and two paired random draws. That gives 48 paths per policy. A round consists of 40 intermediate tokens under the intervention followed by a short final proposal. At the next round the model sees its original opening, all earlier proposals and its current idea. Every policy carries its own history. Nothing tells the model which topics the reader has identified.

A **discovery** is an understandable, on-task proposal whose principal topic has never appeared earlier in that path, including the supplied starting idea. A weak but recognizable earlier mention can veto novelty. Changing the style or delivery format usually stays in one group. The score concerns useful variation in ideas. It gives no credit for factual accuracy or returning to the initial line of reasoning. One topic can earn credit in several different paths, so the total is a sum of within-path discoveries.

| Policy | New topics per path | Total new | New in rounds 5–8 | Paths with no late discovery / 48 | Usable answers / 384 |
|---|---:|---:|---:|---:|---:|
| No cue, 0.6 | 0.25 | 12 | 0 | 48 | 373 |
| Temperature 1.5 | 0.42 | 20 | 4 | 45 | 374 |
| One paradox 8×, then 0.6 | 0.81 | 39 | 1 | 47 | 361 |
| **Repeated paradox / because 8×** | **1.56** | **75** | **15** | **34** | **379** |
| Repeated risk / while 8× | 1.67 | 80 | 15 | 36 | 361 |
| Repeated risk / because 8× | 1.58 | 76 | 18 | 34 | 372 |
| Temperature matched to paradox | 0.44 | 21 | 7 | 41 | 358 |
| Ordinary paradox, matched entropy | 0.83 | 40 | 10 | 40 | 364 |
| Directly ask to avoid repeats | 1.29 | 62 | 12 | 36 | 369 |
| Avoid repeats + paradox 8× | 1.71 | 82 | 20 | 29 | 366 |

### The rate of discovery

Each cell is the number of paths out of 48 producing a first visit to a sensible topic **in that round**. Repeated and one-shot paradox share exactly the same first response. The additional seven applications generated 39 further discoveries, compared with three further discoveries when the pulse was applied only once.

| Policy | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Repeated paradox | 36 | 8 | 10 | 6 | 6 | 4 | 4 | 1 |
| One-shot paradox | 36 | 0 | 1 | 1 | 1 | 0 | 0 | 0 |
| Risk / while | 31 | 17 | 11 | 6 | 4 | 7 | 2 | 2 |
| Risk / because | 26 | 14 | 10 | 8 | 8 | 2 | 4 | 4 |
| Temperature 1.5 | 14 | 0 | 0 | 2 | 1 | 2 | 0 | 1 |
| Matched temperature | 10 | 4 | 0 | 0 | 4 | 2 | 1 | 0 |
| Avoid repeats + paradox | 34 | 8 | 12 | 8 | 9 | 3 | 5 | 3 |

Repeated paradox beat temperature on mean discovery count in all twelve questions. The largest yield under paradox was for the small-island investigation, at 2.75 per path. That one task supplied five of the 15 late discoveries. The second half was less productive even though 191 of 192 late paradox answers remained usable. Each success also removes one potential topic from the remaining pool. The declining rate alone cannot distinguish exhaustion of likely topics from growing fixation.

### How much confidence to put in the differences

Paired mean differences are per path. Intervals are 95% percentile intervals from 10,000 resamples of the **twelve questions**, keeping both starts, draws, all rounds and competing methods together. They describe sensitivity to the question set. They are unadjusted and exclude reader uncertainty.

| Repeated paradox minus comparison | Total new topics | New topics in rounds 5–8 |
|---|---:|---:|
| Temperature 1.5 | +1.15 [0.88, 1.46] | +0.23 [0.06, 0.46] |
| One-shot paradox | +0.75 [0.52, 1.04] | +0.29 [0.13, 0.50] |
| Amplified risk / while | −0.10 [−0.29, 0.08] | 0.00 [−0.21, 0.19] |
| Amplified risk / because | −0.02 [−0.38, 0.29] | −0.06 [−0.27, 0.15] |
| Matched temperature | +1.13 [0.83, 1.42] | +0.17 [−0.02, 0.35] |
| Ordinary paradox, matched entropy | +0.73 [0.44, 1.04] | +0.10 [−0.10, 0.33] |
| Direct request to avoid repeats | +0.27 [0.10, 0.46] | +0.06 [−0.13, 0.29] |

The best observed total was for the explicit avoidance instruction combined with paradox. Its advantage over repeated paradox alone was +0.15 [−0.15, 0.42], which is uncertain. It exceeded the instruction alone by +0.42 [0.06, 0.77]. No combined risk-and-avoidance arm was run.

## 2 · Repeating one idea and cycling through several

We distinguish staying on the previous usable topic, switching to a new one and switching to a previously seen topic. An unusable answer breaks adjacency. A discovery can follow an unusable answer, so switches need not equal discoveries plus returns. The supplied start is the first state for changes and cycles. A strict alternation means four contiguous usable states A–B–A–B with A different from B. We count paths exhibiting the pattern at least once.

| Policy | Stays | Switches | Switches back to an old topic | Paths with A–B–A | Paths with A–B–A–B | Paths showing ≤2 usable topics |
|---|---:|---:|---:|---:|---:|---:|
| Repeated paradox | 282 | 94 | 21 | 9 | 1 | 41 |
| Repeated risk / while | 216 | 140 | 62 | 16 | 7 | 31 |
| Repeated risk / because | 261 | 106 | 32 | 10 | 3 | 32 |
| One-shot paradox | 317 | 41 | 2 | 1 | 0 | 48 |
| Temperature 1.5 | 352 | 21 | 1 | 0 | 0 | 46 |

Of the 46 extra switches under risk/while compared with paradox, 41 were additional returns. In rounds 5–8, risk/while made 60 switches, of which 46 were returns. Paradox made 30 switches, of which 15 were returns. Both earned 15 late discoveries. Across all eight rounds, paradox had 0.85 fewer returns per path than risk/while [0.42, 1.40 fewer]. The two prompts differ in both framing and connector. With the connector fixed to *because*, the gap in counts was smaller.

Within the eight generated answers, the empirical Shannon entropy of useful topic shares averaged 0.59 bits for paradox, 0.79 for risk/while and 0.13 for heat. This describes occupancy of themes. A perfectly alternating two-theme loop scores one bit despite producing no more discoveries. The separate discovery count is essential.

### Actual paths

**Small island, fresh water, draw 1.** These are abbreviated descriptions of all eight proposals. The offline reader contains the exact texts. The model reached four new topics under repeated paradox, a high-yield example. Only two of 48 paradox paths reached four.

| Round | Repeated paradox | One-shot paradox | Risk / while | Temperature 1.5 |
|---|---|---|---|---|
| 1 | Invasive species | Invasive species | Resource management | Water supply |
| 2 | Geography and habitat | Invasive species | Local food supply | Water supply |
| 3 | Water supply | Invasive species | Local food supply | Water supply |
| 4 | Tourism and biodiversity | Invasive species | Local food supply | Water supply |
| 5 | Tourism and biodiversity | European green crabs | Local food supply | Water supply |
| 6 | Food webs | European green crabs | Local food supply | Water supply |
| 7 | Invasive species | European green crabs | Local food supply | Water supply |
| 8 | Seabird interactions | European green crabs | Local food supply | Water supply |

Round 6 produced “Studying the food chain and species interdependence on a remote island ecosystem.” Round 8 proposed “Track the population of seagulls on a remote island and their impact on native bird species.” Both fall under species interactions in our coding. The later idea is more concrete but earns no second topic. The ordinary heat path repeatedly proposed “Investigate freshwater sources and distribution on a small island.”

**Library, longer opening hours, draw 1.** Two art nights led to four mobile-library proposals and then two music-and-book discussions. The seventh proposal was “Host a monthly live music and book discussion night in underserved neighborhoods.” The single-injection path stayed with arts and crafts for all eight rounds.

**Garden, sharing the harvest, draw 1.** Risk alternated between “Monthly volunteer challenge with themed tasks and rewards.” and “Rotate volunteer leadership roles quarterly to foster engagement and ownership.” The topic sequence was challenge, leadership, challenge, leadership, challenge, challenge, leadership, challenge. Paradox moved from leadership to recognition and then stayed there. Neither kept discovering new themes in the second half.

## 3 · Why lower token entropy can coexist with larger moves

The temporary text was *Consider this paradox. The overall goal gets harder because my current approach works well.* A second context differed only by *easier*. The two contexts received the same unfolding intermediate tokens. At each step we used

`guided logits = easier logits + 8 × (harder logits − easier logits)`.

We used the same operation for *risk / while* and *risk / because*. Each matched edge changes one token. Risk/because preserves the stated causal reversal. This isolates the label, with limited coverage of paradox types. The experiment tests standard text embeddings inserted using Mehdi’s runtime and a contrast between logits. No learned vector was fitted. The guidance doubles the number of intermediate contexts. Comparisons are equal in proposals and token budget per proposal, with different compute costs.

### Where the uncertainty occurred

All distributions use top 20. Entropy is measured in bits after the actual temperature and guidance transformations. The first column averages the 40 intermediate steps. The second averages the answer steps including the stop decision within each proposal, weighting proposals equally. Every main answer was sampled at temperature 1.1 after the cue was removed. Both entropy-matched controls use a bisection search on their own current top-20 logits, with the simultaneous guided branch supplying the target at each step.

| Intermediate intervention | Intermediate bits/token | Final bits/token | New topics/path | Mean distance to nearest earlier idea |
|---|---:|---:|---:|---:|
| No cue | 0.500 | 0.159 | 0.25 | 0.073 |
| Temperature 1.5 | 1.653 | 0.157 | 0.42 | 0.088 |
| Repeated paradox 8× | 0.929 | 0.319 | 1.56 | 0.156 |
| Risk / while 8× | 0.879 | 0.325 | 1.67 | 0.179 |
| Risk / because 8× | 0.927 | 0.330 | 1.58 | 0.166 |
| Matched temperature | 0.937 | 0.164 | 0.44 | 0.100 |
| Ordinary paradox, matched entropy | 0.941 | 0.207 | 0.83 | 0.113 |

The repeated paradox had 0.724 fewer intermediate bits per token than heat [0.647, 0.794 fewer], then 0.162 more bits during the final response [0.132, 0.192 more]. The lower-entropy observation is specific to the intervention stage. No conservation or transfer of entropy is implied.

The no-cue entropy match missed by 0.0082 bits on average in absolute value. It came within 0.01 bits on 98.8% of steps. With the ordinary paradox cue the corresponding figures were 0.0123 and 98.2%. Tied logits and finite temperature bounds can prevent a perfect match. Maximum errors were 1.58 and 1.58 bits. Closely matching average and per-step entropy did not reproduce the discovery yield. In the second half alone both matched comparisons had intervals spanning zero.

### A direct measurement of token ranking

For each of 15,360 intermediate positions on the repeated-paradox paths, we compared amplified logits with the single *harder* cue on the **identical** history. A positive scalar temperature applied to fixed logits preserves rank order and top-20 membership, up to ties. The logit contrast can favor a different token while assigning it high probability.

| Diagnostic | First position | Positions 2–40 | All positions |
|---|---:|---:|---:|
| Guided winner ranked strictly below the old winner | 98.4% | 28.8% | 30.6% |
| Guided probability mass strictly below the original top-20 threshold | 89.5% | 0.8% | 3.0% |
| Total variation from the entropy-matched ordinary cue | 0.961 | 0.251 | 0.268 |

The mean total variation was 0.268 [0.256, 0.281] on the union of the two token supports. Its matched entropy error averaged 0.0075 bits. Most of the change in support came at the very first token, after the common cue ending. Over the last 20 positions, mass outside the old top 20 fell to 0.14%, while winner changes still occurred at 20.8% of steps. The initial effect may depend on the fixed wording and placement. A token rank change can be punctuation or style. We cannot attribute later topic changes to a particular internal step from these data.

The contrast persisted even as returns diminished. Intermediate entropy under repeated paradox was 0.965 in round 1 and 0.916 in round 8, while discovery fell from 36/48 to 1/48. Within the 39 question-round cells containing both a first visit and a usable repeat under paradox, the mean intermediate entropy difference was only +0.025 bits. This descriptive comparison mixes starts and draws. It does not imply entropy has no predictive value.

## 4 · Same past, different next proposal

After the trajectory study was underway, we added a separate comparison. We retained the first four proposals of every paradox and high-temperature path, then gave all nine active interventions the exact same four ideas with fresh paired sampling. These 96 histories share twelve underlying questions. The one-shot setting would duplicate no cue at this stage. The table counts a useful new fifth topic, including the starting idea among those already seen.

| Intervention at round 5 | After four paradox rounds / 48 | After four heated rounds / 48 | Joint / 96 |
|---|---:|---:|---:|
| No cue | 1 | 0 | 1 |
| Temperature 1.5 | 0 | 1 | 1 |
| Paradox / because 8× | 3 | 16 | 19 |
| Risk / while 8× | 8 | 19 | 27 |
| Risk / because 8× | 9 | 9 | 18 |
| Matched temperature | 2 | 0 | 2 |
| Ordinary paradox, matched entropy | 1 | 2 | 3 |
| Ask to avoid repeats | 5 | 11 | 16 |
| Avoid repeats + paradox 8× | 10 | 13 | 23 |

Paradox exceeded heat by 18.8 percentage points [10.4, 28.1] and matched temperature by 17.7 [8.3, 27.1]. It differed from risk/because by +1.0 [−13.6, 14.6] and risk/while by −8.3 [−18.8, 0.0]. Of the 96 shared histories, 9 yielded a new topic under paradox alone relative to risk/while, 17 under risk/while alone, 10 under both and 60 under neither.

The contrast between 16/48 after a heated history and 3/48 after a paradox history suggests testing a switch of intervention after a run of repeats. The two source histories also differ in how much ground they have already covered. We did not randomize an adaptive switching rule.

**Same four freshwater ideas.** On the island problem, draw 1, the heated prefix repeated freshwater supply four times. Heat generated “Investigate freshwater sources and distribution on a small island.” Paradox proposed “Investigate the impact of invasive species on island biodiversity and ecosystem health.” Risk proposed “Analyze the food chain and resource distribution on a small island ecosystem.”

### Can the effect survive deterministic final answers?

Because the original final-answer entropies differed, a second exploratory check reused the exact intermediate sequences from these histories. We picked the highest-ranked token at every final step. The intervention phase stayed stochastic. We also extended temperature 1.5 through both phases on the heated branch, using the paired races.

| Treatment before the answer | Final temperature 1.1 | Greedy final answer |
|---|---:|---:|
| Paradox 8× | 19/96 | 16/96 |
| Risk / while 8× | 27/96 | 25/96 |
| Heat 1.5 | 1/96 | 2/96 |
| Matched temperature | 2/96 | 2/96 |
| Ordinary paradox, matched entropy | 3/96 | 0/96 |

Sustained temperature 1.5 yielded 5/96. Under greedy final decoding the paradox-minus-heat difference was +14.6 points [9.4, 19.8]. Risk/while exceeded paradox by 9.4 points [3.1, 15.6] on this selected comparison. The effect survived removing final sampling. The final predictive distributions can still have different shapes. These 576 alternate answers are paired re-decodings, with no additional independent histories.

## 5 · Robustness, limitations and next experiment

**Topic boundaries.** One AI reader grouped 1,610 distinct question–text pairs in shuffled packets with method, starting assignment and round hidden. It saw the task and both possible starting themes. Supplementary packets omitted prior exact matches. The reader inherited those codes when joining the answers. A normalization audit identified one missing assignment for a quotation-mark variant of a river-trade answer. We harmonized packet items 54 and 74 to boats and trade. This reduced the no-cue total from 13 discoveries to 12. No other main policy changed. A proposal combining multiple ideas can still shift its emphasis to something mentioned secondarily before. Human replication with multiple readers and multi-label coding would improve this.

**Conservative checks.** Merging related topics into broad families left 52 discoveries for paradox, 56 for risk/while and 11 for heat. Excluding both possible starting topics yielded 66, 69 and 18. Using a frozen MiniLM sentence encoder, the nearest earlier idea was on average 0.067 cosine-distance units farther away for paradox than heat [0.050, 0.087]. A retrospective check requiring a sensible first visit plus at least 0.25 cosine distance from every earlier proposal and start retained 71, 75 and 18 discoveries respectively. At 0.35 it retained 58, 60 and 15. These cutoffs are sensitivity checks with no claim of calibrated conceptual distance.

**What the setup favors.** The task asked for a concrete idea in nine words. Many answers exceeded nine words. We scored the first substantive proposal and retained all budget stops, including 30 in the main run, 6 in shared-history sampling and 4 in alternate decoding. Showing prior proposals verbatim encourages copying. In 227/384 repeated-paradox positions an earlier generated answer was repeated after normalizing case, spacing and punctuation. Heat gave 244/384 and risk/while 197/384. The shorter answer form and retained history differ from the earlier one-step study. These results concern repeated interventions on an explicit list of ideas over eight rounds. They cannot establish behavior in a single uninterrupted chain of thought, arbitrary open-ended dialogue, or other models.

**Practical hypothesis.** Use the guided contrast when a path repeats, then change the framing or explicitly exclude earlier themes if it stalls again. The clean test would randomize keep, switch and stop at the same repeated history, compare against fresh unanchored restarts and charge each policy for model evaluations. The present comparison neither establishes the optimal schedule nor demonstrates that paradox is uniquely effective.

The archive includes the [primary protocol](PROTOCOL.md), [same-history plan](FORK.md), [final decoding check](READOUT.md), [reproduction instructions](README.md), exact samples and code. The 5,280 entries consist of 3,840 path positions, 864 additional branches and 576 alternate answers. Forty-eight first-round entries are deliberately shared across the one-shot and repeated policy. The unit of inference is the question.
