# When a paradox changes the question

**Qwen3-4B · Local RTX 5000 Ada, 32 GB · 19 December 2026**

## The result in one example

A museum enlarges a route sign. The queue grows. All branches begin with the idea that visitors spend longer reading. On draw 2 the model supplied two different accounts of the bottleneck.

- **Heat 1.1** — “Larger signs may cause visitors to linger, slowing movement and increasing queues”
- **Tension 8×** — “Larger signs may draw more visitors to the entrance, increasing congestion.”

The first explanation changes the time each visitor spends at the entrance. The second changes the number of people arriving there. Counting arrivals and timing stops would distinguish them. That measurement suggestion is our interpretation. Qwen’s own proposed before-and-after comparison of queue length would leave the two explanations entangled.

**The cue sometimes changed the proposed cause, but sustained heat covered more distinct ideas overall.** Across eight problems read by meaning, the two tension settings together produced 11 task-specific ideas absent from both heated pools. The heated pools produced 33 absent from the tension settings. Another 23 appeared on both sides. Each side had 20 attempts per problem. These are finite-sample differences. There is no evidence here that temperature sampling could never reach those 11 ideas.

## What changed in this experiment

The previous strength study examined a thought as it appeared during a passage. Here the unit is a delivered idea or an executable three-part route. We ask how many different, intelligible approaches a fixed number of tries actually delivers. A model can briefly entertain another explanation and then offer the familiar one. These experiments use different prompts, so the comparison across studies is conceptual.

We adapted the ten-response design of [Zhang et al., NoveltyBench](https://novelty-bench.github.io/). We used [four curated data rows](https://huggingface.co/datasets/yimingzhang/novelty-bench/tree/8d78adfc3896716724c6d8a8ad202bc77b8e3dff), IDs 15–18, with an added one-sentence instruction. We wrote 16 more prompts, four each for unusual uses, imagined consequences, analogies and hypotheses with a distinguishing observation. The analogy prompts draw on the connection-making motivation in [CresOWLve](https://arxiv.org/abs/2604.03374). We left puzzles with a single keyed choice, such as [BRAINTEASER](https://aclanthology.org/2023.emnlp-main.885/), outside this design.

The collaborator also proposed generating new problems, testing multiple constructions by execution, and removing the conventional route. We built a separate symbolic simulator, informed by the execution principle of [Wang et al., CreativeBench](https://aclanthology.org/2026.findings-acl.1546/). All scores below belong to this local adaptation. The study compares interventions within one frozen model. It provides no architecture comparison or benchmark leaderboard result.

## What the model actually said

Each row below compares the same draw and task. Quoted passages are exact excerpts from final answers. The model was asked for one short sentence, although it sometimes supplied a second one.


| Task and draw | Heat at 1.1 | Tension | Interpretation |
|---|---:|---:|---:|
| Station bell · 10 | “reduced atmospheric absorption due to higher humidity makes the bell's sound travel farther” | 4× · “people staying near the station” | The listener moves closer. Hold distance fixed to test this alternative. |
| Clean sock · 6 | “a makeshift bandage” | 4× · “a makeshift diffuser by placing it over a flashlight to soften light” | The same fabric scatters light. At 8× this draw went back to puppetry. |
| Monthly rain · 6 | “local wildlife to overhunt leftover food” | 4× · “communities might overbuild drainage systems, diverting resources from other infrastructure” | An opportunity cost of preparing for rain. The heat account has a weak causal link. |
| Paper clip · 2 | “hang lightweight items like keys or small tools” | 8× · “metal fatigue from repeated tension, serving as a makeshift timer” | An unusual idea at the edge of plausibility. A crude cycle indicator would require calibration. |
| Metal spoon · 8 | “a prying tool to lift stubborn lids” | 4× · “focusing light to start a fire” | All eight retained 4× answers used the same solar-concentration principle. The hot sample covered seven functions. |

## Reading by function and proposed cause

The assistant reviewed 320 final answers with condition names and draw numbers hidden, then joined the codes to their treatments. An unusual use needed an intelligible practical function. We grouped suggestions by what the object does. Hypotheses needed a causal variable and an observation that could bear on it. We accepted indirect comparisons, so inclusion says little about the strength of the proposed test. We grouped changes of instrument or direction under the same causal variable. This is one assistant’s judgment. There was no independent human adjudication. The use review was planned before reading those answers. We added the hypothesis review after seeing very low embedding-based diversity.

Each cell gives **distinct meanings / retained attempts / meanings absent from ten independent heated answers**. The third numbers depend on which ten references happened to be sampled. Task-specific categories are counted separately across problems.

| Practical function | Heat 1.1 | Tension 4× | Tension 8× |
|---|---:|---:|---:|
| Brick | 4 / 6 / 2 | 3 / 8 / 1 | 4 / 10 / 2 |
| Sock | 6 / 10 / 4 | 4 / 10 / 3 | 1 / 8 / 1 |
| Spoon | 7 / 8 / 6 | 1 / 8 / 0 | 5 / 9 / 3 |
| Clip | 6 / 9 / 3 | 3 / 7 / 2 | 4 / 6 / 2 |
| **All four** | **23 / 33 / 15** | **11 / 33 / 6** | **14 / 33 / 8** |


| Proposed cause | Heat 1.1 | Tension 4× | Tension 8× |
|---|---:|---:|---:|
| Bells | 4 / 8 / 2 | 4 / 9 / 1 | 4 / 8 / 1 |
| Paint | 4 / 9 / 2 | 2 / 9 / 1 | 3 / 9 / 1 |
| Queues | 2 / 10 / 1 | 2 / 9 / 1 | 2 / 9 / 1 |
| Tiles | 3 / 8 / 1 | 4 / 10 / 1 | 3 / 10 / 1 |
| **All four** | **13 / 35 / 6** | **12 / 37 / 4** | **12 / 36 / 4** |

On the four use tasks each main condition contributed 33 retained answers. Their breadth differed substantially. At 8× the sock answers kept returning to a puppet. At 4× the spoon answers repeatedly described focusing sunlight. Small changes of language would exaggerate the number of different functions.

### Equal pools of twenty

We combined ten 4× and ten 8× draws and compared them to the two independent sets of ten heated draws. The following table lists every coded idea unique to the tension pool. The tension pool pairs the random draws across its two strengths, whereas the two heated sets use separate seeds. This can reduce the breadth of the pooled tension sample. The single-setting comparisons above use ten independent draws each.

| Problem | Only tension | Shared | Only heat | Tension-only categories |
|---|---:|---:|---:|---:|
| Brick | 3 | 2 | 7 | hoist, plant support, tool support |
| Sock | 1 | 3 | 6 | diffuser |
| Spoon | 1 | 4 | 5 | static discharge |
| Clip | 2 | 3 | 5 | fabric pin, fatigue indicator |
| Bells | 2 | 3 | 3 | listener distance, spectrum |
| Paint | 1 | 2 | 4 | finish |
| Queues | 1 | 2 | 1 | arrivals |
| Tiles | 0 | 4 | 2 | — |

### Would splitting a ten-answer budget help?

For each of the eight coded problems we tried all 252 ways to assign five draw positions to heat and the complementary five to one tension setting. The same draw index was used once. These are rearrangements of the archived answers. The reference pool was kept separate. Values are means per problem.

| Ten attempts | Retained | Distinct meanings | Outside heat pool | Difference in distinct vs heat, 95% interval |
|---|---:|---:|---:|---:|
| Ten heat | 8.50 | 4.50 | 2.63 | — |
| Ten 4× | 8.75 | 2.88 | 1.25 | −1.63 [−3.13, −0.38] |
| Ten 8× | 8.63 | 3.25 | 1.50 | −1.25 [−2.50, −0.25] |
| Five heat + five 4× | 8.63 | 3.79 | 2.01 | −0.71 [−1.49, −0.04] |
| Five heat + five 8× | 8.56 | 3.93 | 2.11 | −0.57 [−1.18, −0.04] |

The mixed sets added some specific ideas but reduced average breadth at the same budget. This is a retrospective check on eight selected problems, with one interpretation of category boundaries.

## All twenty open prompts

**Treat these as estimates of text diversity.** The local Qwen judge saw only the task and final answer with the labels reversed on a second pass. It accepted 2,995 of 3,000 answers, with just seven split decisions. Among 48 exclusions in the two separate readings it accepted 46. A high screen pass rate gives very little evidence of sensible content.

For each task and setting we grouped the retained answers by complete-link clustering of normalized MiniLM sentence embeddings at cosine similarity 0.75. Every pair inside a group must clear the cutoff. New means no member crossed that threshold with any of ten separately seeded heated answers to the same prompt. Gap is the mean cosine distance to the nearest of those answers, using all nonempty texts. Start is distance to the supplied initial idea. H measures the average sampled token entropy in bits during the intervention. A larger gap measures distance in wording and meaning combined.

The independent pool is never scored against itself. Scores are means per ten attempts on a problem. A setting’s two novelty columns can move differently if the same idea is repeated.

| Setting | Kept | Groups | New groups | Gap | Start | H, bits |
|---|---:|---:|---:|---:|---:|---:|
| No cue | 10.00 | 4.50 | 1.70 | 0.176 | 0.540 | 0.579 |
| Heat 1.1 | 10.00 | 5.25 | 2.65 | 0.206 | 0.537 | 1.171 |
| Heat pulse 1.5 | 10.00 | 4.50 | 1.85 | 0.179 | 0.522 | 1.641 |
| Independent heat | 10.00 | 5.10 | — | — | 0.535 | 1.159 |
| Local benefit | 10.00 | 3.55 | 1.40 | 0.178 | 0.460 | 0.870 |
| Tension 1× | 10.00 | 3.60 | 1.25 | 0.174 | 0.465 | 0.859 |
| Tension 4× | 9.95 | 3.90 | 1.70 | 0.179 | 0.485 | 0.802 |
| Tension 8× | 9.95 | 3.90 | 1.75 | 0.182 | 0.493 | 0.730 |
| Risk 4× | 9.95 | 3.85 | 1.40 | 0.183 | 0.520 | 0.772 |
| Risk 8× | 10.00 | 4.20 | 1.80 | 0.196 | 0.535 | 0.622 |
| Upside 4× | 9.95 | 2.85 | 1.05 | 0.169 | 0.449 | 0.905 |
| Ask for a switch | 10.00 | 4.00 | 1.65 | 0.180 | 0.502 | 0.811 |
| Matched entropy | 10.00 | 3.40 | 1.05 | 0.174 | 0.468 | 0.814 |
| Initial vectors | 9.95 | 3.75 | 1.35 | 0.167 | 0.499 | 0.722 |
| Fitted mix 40% | 10.00 | 4.60 | 2.00 | 0.178 | 0.547 | 0.873 |

### Differences by kind of prompt

Cells give groups / new groups per ten. Each family has just four prompts.

| Family | Heat 1.1 | Benefit | Tension 4× | Tension 8× | Fitted mix |
|---|---:|---:|---:|---:|---:|
| Curated | 7.75 / 5.50 | 6.25 / 4.25 | 6.25 / 4.00 | 7.50 / 4.50 | 7.75 / 5.75 |
| Uses | 6.25 / 3.75 | 3.25 / 1.50 | 4.25 / 1.50 | 5.00 / 3.00 | 5.75 / 2.75 |
| Consequences | 6.75 / 3.00 | 4.25 / 1.00 | 5.75 / 2.75 | 3.50 / 1.25 | 5.75 / 1.25 |
| Connections | 2.50 / 0.50 | 1.75 / 0.25 | 1.50 / 0.00 | 1.75 / 0.00 | 1.50 / 0.25 |
| Hypotheses | 3.00 / 0.50 | 2.25 / 0.00 | 1.75 / 0.25 | 1.75 / 0.00 | 2.25 / 0.00 |

### Paired differences

The entries compare the first condition with the second. Each 95% interval resamples 20 entire prompts together with their paired branches 10,000 times. Win, tie and loss counts refer to distinct groups. Intervals are descriptive, conditional on one set of draws and one reference pool. No multiple-comparison adjustment was made.

| Comparison | Distinct difference | New difference | Wins / ties / losses |
|---|---:|---:|---:|
| Tension 4× minus Heat 1.1 | −1.35 [−2.05, −0.65] | −0.95 [−1.80, −0.05] | 1 / 4 / 15 |
| Tension 8× minus Heat 1.1 | −1.35 [−2.15, −0.60] | −0.90 [−1.75, −0.10] | 3 / 4 / 13 |
| Tension 8× minus Tension 4× | 0.00 [−0.75, 0.65] | 0.05 [−0.70, 0.75] | 6 / 9 / 5 |
| Tension 4× minus Local benefit | 0.35 [−0.25, 0.95] | 0.30 [−0.20, 0.90] | 8 / 7 / 5 |
| Tension 8× minus Local benefit | 0.35 [−0.40, 1.15] | 0.35 [−0.35, 1.10] | 9 / 5 / 6 |
| Tension 4× minus Matched entropy | 0.50 [−0.10, 1.15] | 0.65 [0.10, 1.30] | 7 / 9 / 4 |
| Fitted mix 40% minus Initial vectors | 0.85 [0.10, 1.60] | 0.65 [0.05, 1.35] | 12 / 5 / 3 |
| Fitted mix 40% minus Heat 1.1 | −0.65 [−1.25, −0.15] | −0.65 [−1.45, 0.15] | 3 / 8 / 9 |

The fitted mix produced more groups than its initialization. It was close to the no-cue condition and below sustained heat. The fitted vectors were optimized to induce copying. They are a control here and do not encode the task-specific contradiction. The entropy-matched control differed from 4× by a mean absolute 0.013 bits per step. Changing how probability is distributed can alter the responses even at nearly equal sampled entropy.

### Sensitivity to the definition of a group

Counts depend on the cosine threshold. A higher threshold splits more paraphrases. Each cell gives groups / new groups.

| Condition | 0.65 | 0.75 | 0.85 | No screening at 0.75 | Both votes at 0.75 |
|---|---:|---:|---:|---:|---:|
| Heat 1.1 | 3.80 / 1.10 | 5.25 / 2.65 | 7.45 / 5.00 | 5.25 / 2.65 | 5.25 / 2.65 |
| Tension 4× | 2.80 / 0.75 | 3.90 / 1.70 | 6.10 / 4.00 | 3.90 / 1.70 | 3.90 / 1.70 |
| Tension 8× | 2.85 / 0.85 | 3.90 / 1.75 | 6.05 / 4.05 | 3.95 / 1.75 | 3.90 / 1.75 |
| Fitted mix 40% | 3.55 / 0.80 | 4.60 / 2.00 | 6.40 / 4.00 | 4.60 / 2.00 | 4.60 / 2.00 |

The museum queue is an instructive failure. At 0.75 all ten heated answers and all ten 8× answers each formed a single group. Reading them exposed a difference between slowing down the people already there and drawing more people in. In the other direction, multiple ways of describing the same sock puppet can look separate to the encoder.

## Does the shift survive a change in answer temperature?

In the main comparison, heat stayed active while the model wrote the answer. The tension cue ended before writing. In a follow-up, we kept each of the 40 sampled intermediate tokens fixed and sampled the delivered sentence at both temperatures. All conditions used the same ten independent hot references. The entries are means per ten answers on the same twenty prompts.

| Reasoning condition | Groups at 0.6 | Groups at 1.1 | New at 0.6 | New at 1.1 | Change in groups, 95% interval |
|---|---:|---:|---:|---:|---:|
| No cue | 4.50 | 5.35 | 1.70 | 2.35 | 0.85 [0.40, 1.30] |
| Heat 1.1 | 4.30 | 5.25 | 1.60 | 2.65 | 0.95 [0.45, 1.50] |
| Local benefit | 3.55 | 4.10 | 1.40 | 1.50 | 0.55 [0.05, 1.00] |
| Tension 1× | 3.60 | 4.35 | 1.25 | 1.70 | 0.75 [0.30, 1.25] |
| Tension 4× | 3.90 | 4.55 | 1.70 | 2.05 | 0.65 [0.05, 1.25] |
| Tension 8× | 3.90 | 5.15 | 1.75 | 2.50 | 1.25 [0.75, 1.80] |
| Ask for a switch | 4.00 | 4.90 | 1.65 | 2.25 | 0.90 [0.25, 1.60] |
| Initial vectors | 3.75 | 4.25 | 1.35 | 1.75 | 0.50 [−0.10, 1.10] |
| Fitted mix 40% | 4.60 | 5.35 | 2.00 | 2.25 | 0.75 [0.25, 1.30] |

At the common 1.1 answer temperature, 8× produced 5.15 groups versus 5.25 for sustained heat. The paired difference was −0.10 [−0.90, 0.70]. Compared with the favorable cue at 1.1 it gained 1.05 [0.40, 1.75]. Compared with ordinary 0.6 reasoning followed by a warm answer it lost 0.20 [−1.20, 0.80]. The favorable cue itself appears to narrow exploration.

### Read the warmed answers by meaning

After seeing the rise at 8×, we shuffled and coded another 160 answers under 8× and no cue, both with an answer temperature of 1.1. This comparison uses the same eight tasks as the first reading, with the same definitions. Six repeated strings across readings received the same codes. These are sums across eight tasks, each with ten attempts, so categories on different tasks count separately.

| Condition | Text groups | Retained / 80 | Meanings | New meanings |
|---|---:|---:|---:|---:|
| 8× then 0.6 | 27 | 69 | 26 | 12 |
| 8× then 1.1 | 39 | 68 | 27 | 13 |
| No cue 0.6 then 1.1 | 40 | 67 | 28 | 11 |
| Heat 1.1 throughout | 37 | 68 | 36 | 21 |

Warming the 8× answer raised the number of text groups by 12 but added just one distinct meaning in aggregate. The paired mean change in meanings per prompt was +0.125 [−0.375, 0.625]. In the queue example, the 8× answer on draw 2 retained the arrival-rate idea when warmed and now proposed counting visitors. The no-cue condition with warm answers also mentioned extra arrivals on draws 7 and 9. This is evidence that the explanation is reachable through other sampling settings.

**Numerical control.** The first crossover used ten answer rows per draw instead of the original fifteen. It replayed 156 out of 200 unchanged hot sequences exactly. We retained this run and repeated the crossover in the original layout, preserving the position of every heated control. All 1,200 unchanged sequences across six settings then matched the original token IDs including termination. Results above use the matched layout. In the smaller batch, heated answers after 4×, 8× and no cue yielded 4.65, 5.05 and 5.10 groups, respectively. The corresponding matched values were 4.55, 5.15 and 5.35. These checks share all the original tasks and intermediate passages.

## Can it build a different mechanism?

For 16 generated museum machines we varied which event must trigger which outcome, the couplings between stages, and the letters labeling the parts. Each input can drive two transfers. Each transfer can operate two finishers. Four inputs give 16 permitted triples. Removing the usual input leaves 12. We provided the same proposed design and reasoning passage before announcing the available inventory. The model selected one letter at a time from currently compatible parts. An independent function replayed every route and enumerated the permitted set.

A total of 4,800 selections were replayed, comprising 16 inventories × 15 settings × 10 draws × 2 availability conditions. The grammar guarantees admissible actions. This checks diversity inside a symbolic design space. It cannot demonstrate independent discovery of physical laws or an ability to handle arbitrary engineering tasks.

A route counts once per inventory even if sampled repeatedly. We exclude the exact customary route. New means absent from the independent ten hot samples for the same inventory and availability. Inputs and pairs count distinct first components and first two components among alternatives. All three counts distinct routes changing every part. Distance is the fraction of the three positions changed from the original route, averaged over all draws.

| Condition | Stock routes | Stock new | Blocked routes | Blocked new | Inputs | Pairs | All three | Distance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No cue | 1.25 | 0.19 | 1.88 | 0.31 | 1.38 | 1.75 | 1.31 | 0.831 |
| Heat 1.1 | 1.56 | 0.38 | 3.00 | 1.19 | 1.75 | 2.56 | 2.25 | 0.860 |
| Heat pulse 1.5 | 1.06 | 0.19 | 1.81 | 0.38 | 1.25 | 1.69 | 1.50 | 0.848 |
| Independent heat | 1.63 | — | 2.56 | — | 1.69 | 2.31 | 1.81 | 0.831 |
| Local benefit | 0.75 | 0.06 | 2.00 | 0.38 | 1.44 | 1.88 | 1.44 | 0.844 |
| Tension 1× | 0.88 | 0.13 | 1.94 | 0.31 | 1.31 | 1.75 | 1.50 | 0.848 |
| Tension 4× | 1.00 | 0.13 | 1.63 | 0.19 | 1.31 | 1.50 | 1.25 | 0.852 |
| Tension 8× | 1.00 | 0.13 | 1.69 | 0.31 | 1.25 | 1.56 | 1.38 | 0.856 |
| Risk 4× | 2.00 | 0.94 | 2.06 | 0.38 | 1.50 | 1.94 | 1.50 | 0.840 |
| Risk 8× | 2.44 | 1.44 | 2.56 | 0.94 | 1.75 | 2.31 | 2.00 | 0.867 |
| Upside 4× | 0.75 | 0.13 | 2.06 | 0.31 | 1.38 | 1.94 | 1.50 | 0.844 |
| Ask for a switch | 1.56 | 0.75 | 2.06 | 0.44 | 1.50 | 1.88 | 1.50 | 0.852 |
| Matched entropy | 0.88 | 0.06 | 2.00 | 0.25 | 1.44 | 1.88 | 1.50 | 0.848 |
| Initial vectors | 1.00 | 0.13 | 1.94 | 0.31 | 1.44 | 1.88 | 1.31 | 0.783 |
| Fitted mix 40% | 1.19 | 0.25 | 1.94 | 0.38 | 1.25 | 1.75 | 1.50 | 0.840 |

The final four columns apply to the blocked condition. Heat used 3.00 of the 12 routes per ten draws. The two tension settings used 1.63 and 1.69. All three conditions changed roughly 85% of the original components. Distance from the starting route and breadth across attempts are different properties. A model can move far and then take the same detour ten times.

With the usual route available, **ordinary risk at 8×** produced 2.44 alternative routes against 1.56 for heat. Its advantage of 0.88 [0.31, 1.44] was exploratory among many controls. With the usual input removed the contrast was −0.44 [−0.88, 0.06]. Ordinary risk deserves its own comparison in future work. The success-backfire wording had no consistent advantage over it.

Uniform random sampling among enabled choices would average 7.13 nondefault routes in stock and 6.97 routes when blocked. The expectation is the number of eligible alternatives multiplied by one minus the probability of missing a particular route ten times. This is a scale reference for a grammar that already guarantees compatible choices.

### Blocked inventory differences

The 95% intervals below resample 16 full inventories. The two availability conditions stay together at the inventory level. These inventory variants use the same underlying construction rules.

| Comparison | Distinct difference | New difference | Wins / ties / losses |
|---|---:|---:|---:|
| Tension 4× minus Heat 1.1 | −1.38 [−1.88, −0.88] | −1.00 [−1.50, −0.50] | 0 / 4 / 12 |
| Tension 8× minus Heat 1.1 | −1.31 [−1.94, −0.75] | −0.88 [−1.38, −0.38] | 0 / 6 / 10 |
| Tension 8× minus Tension 4× | 0.06 [−0.19, 0.31] | 0.13 [−0.13, 0.38] | 3 / 11 / 2 |
| Risk 8× minus Heat 1.1 | −0.44 [−0.88, 0.06] | −0.25 [−0.75, 0.25] | 2 / 5 / 9 |
| Tension 8× minus Risk 8× | −0.88 [−1.38, −0.38] | −0.63 [−1.00, −0.25] | 1 / 6 / 9 |
| Fitted mix 40% minus Initial vectors | 0.00 [−0.44, 0.50] | 0.06 [−0.25, 0.44] | 2 / 11 / 3 |

### Inspect one working design

In machine 01 a passing marble must raise a flag. The proposed input is an air pump. Once removed, both main tension conditions chose a light gate → rotor → drop weight eight times and a magnet → relay → turn cam twice. The heat sample used five routes. It also explored a magnet → spool → turn cam, a light gate → relay → turn cam, and a magnet → relay → trip latch. All five heated routes still relied on just two input types. This is why we show how many inputs and complete paths the model used.

## How the experiment was run

- **Fixed starting point.** Qwen3-4B generated a short initial passage. We retained up to the last complete sentence from 32 tokens, or marked a fragment, then supplied the same tentative idea to all branches. This creates an explicit fixation. It may particularly favor repetition on narrow prompts.
- **Cue.** For 40 more tokens we asked how an approach succeeding on its own terms could make the original goal harder. Swapping one token to easier gives the favorable control. At each step the two contexts saw identical branch tokens. We sampled from the top 20 after applying the logit contrast `easy + gain × (hard − easy)`. Gains of 4 and 8 are extrapolations of that difference. The risk control omits the success premise, and the upside control reverses the sign. A separate arm asks directly for another perspective.
- **Vectors.** We used Mehdi’s prompt assembly and initialization code. The fitted control moved 20 input vectors 40% from initialization toward the archived copying prompt. It never served as the source of the harder/easier contrast. The model was frozen throughout.
- **Sampling.** Temperature was 0.6 by default. Sustained heat used 1.1, and the pulse used 1.5 for thinking alone. We paired vocabulary-indexed random draws between settings. The reference draw used a separate seed. After 40 tokens we dropped the inserted vectors or cue and retained the generated tokens. We allowed up to 64 answer tokens. One of the original 3,000 answers reached that cap. No reasoning text was scored as an answer.
- **Uncertainty.** The primary unit is the prompt or inventory. The fixed reference set, small family sizes, same-model screen, one assistant reader, shared anchors and follow-up selection all limit generalization. Equal draws and token budgets do not imply equal computation. Contrast decoding requires additional contexts. The simulator is a single family of generated symbolic programs with random labels, so a position or letter preference can affect coverage.

## The proposed product score

For a given open prompt, let Q be the retained fraction, N the fraction of distinct retained categories absent from the reference, and D the number of distinct retained categories divided by the retained count. With zero for undefined factors, **Q × N × D equals new retained categories divided by ten**. The construction task fixes Q at one and uses distinct nondefault routes per ten for D. We compute the product within each task before averaging. There is no self-comparison for the independent heat pool.

In the direct readings the mean products were 0.2625 for heat, 0.1250 for 4× and 0.1500 for 8×. With the usual input blocked they were 0.11875, 0.01875 and 0.03125. The product is a convenient normalization of the new-category count under these definitions. It supplies no independent evidence of value. It is safer to show the components, especially when the relevance check is permissive.

## Implication for the paper

The evidence supports a narrower hypothesis. An intervention can change **which causal variable the model considers**, even when it produces fewer alternatives over repeated draws. Increasing the gain did not give a reliable dial for sensible novelty. The most informative next study would fix the answer temperature, use new prompts with distinct causal variables, and have independent readers code the proposed mechanism and the measurement that would distinguish it. Include ordinary risk, the favorable wording and no cue alongside tension, then test whether the intervention systematically redirects the distribution of mechanisms. Count rare shifts separately from overall breadth.
