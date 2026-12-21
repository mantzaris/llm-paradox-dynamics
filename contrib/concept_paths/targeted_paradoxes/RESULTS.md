# Can a paradox steer the cause an LLM proposes?

**A targeted cue can bias which explanation Qwen3-4B offers. The evidence for an extra benefit from paradox wording is weak.** In one poster-design problem the same model moved from more poster orders to more labor per design to correcting mistakes as we changed the cue. Across problems, all three predicted moves occurred together in just 2 of 192 matched draws at 1× and 5 of 192 at 8× by the automated screen. These are shifts in probabilities, with limited control over any individual response.

This follow-up to the generic backfire study uses 3,840 new proposals on the local NVIDIA RTX 5000 Ada. It asks whether the model explores different explanations of the same observation. The experiment scores the proposed mechanism and whether a suggested measurement bears on it. It has no answer key.

## Main results

**Changing the topic matters.** At 1×, focusing on easier access raised demand explanations by 14.8 percentage points relative to the other two paradox topics. Focusing on customization raised work-per-case explanations by 3.1 points, with an interval spanning zero. Focusing on early detection raised rework by 3.6 points. The planned criterion for steering all three directions at 1× was missed.

**The stronger contrast is promising.** At 8× the respective shifts were 12.5, 10.2 and 13.0 points. Each interval was positive in the combined screen. All three directions were also positive on the 12 new questions. This is a secondary result. The mean gain from 1× to 8× was 4.7 points [−0.7, 10.0]. Higher strength did not consistently increase every type of explanation.

**The topic alone did much of the work.** Mean selectivity was 9.5 points with the topic alone, 7.2 with the 1× paradox and 3.5 with ordinary risk. The paradox-minus-risk difference was 3.7 points [−1.2, 8.7] at 1× and 2.7 [−4.8, 10.4] at 8×. Both intervals include zero. The data do not establish superiority or equivalence.

### What changes compared with temperature?

Each of the first three columns gives the share of that explanation under its matching topic. For the untargeted controls, all three numbers come from a single distribution. The last column counts a departure from the heat 1.1 mechanism that lands on the intended cause, averaged over three targets. For heat 1.5 the same answer is tested against each possible target. These paired rates are exploratory.

| Setting | Demand | Per case | Rework | New target vs heat 1.1 |
| --- | ---: | ---: | ---: | ---: |
| Heat 1.1 | 30.7% | 56.8% | 3.6% | Reference |
| Heat 1.5 | 27.1% | 60.9% | 4.2% | 8.5 [6.4, 10.8]% |
| Paradox 1× | 38.0% | 62.5% | 7.3% | 14.9 [11.3, 18.8]% |
| Risk 1× | 28.6% | 63.5% | 8.3% | 13.4 [9.9, 16.8]% |
| Topic only | 37.5% | 63.0% | 12.5% | 15.8 [12.0, 19.8]% |
| Paradox 8× | 32.8% | 69.8% | 16.7% | 16.0 [11.8, 20.7]% |
| Risk 8× | 16.1% | 81.2% | 16.1% | 17.2 [13.5, 21.2]% |

Increasing reasoning temperature from 1.1 to 1.5 changed the leading cause in 56/192 draws (29.2%). The marginal rework count barely moved, from 7 to 8. The 8× detection paradox yielded 32 rework explanations, with 29 entering that category and 4 leaving it relative to heat 1.1. Matched risk yielded 31. The two targeted cues produced similar absolute rework rates. The 8× access paradox produced 63 demand explanations against 59 at heat 1.1, a much smaller change.

### A broad preference can resemble precise control

At 8×, the access paradox elicited 63 demand explanations against 31 under matched risk. But the paradox also elicited more demand when targeting tailoring (37 vs 12) and detection (41 vs 20). Across all three topics, the demand shares were 145/576 (25.2%) and 63/576 (10.9%). The 1.1 heat control was higher still at 59/192 (30.7%). Much of the between-frame difference reflects how rarely amplified risk suggested demand.

As a post hoc check we separated the general shift across topics from the change under each matching cue. The numbers below are changes in raw class share. The demand preference at 8× was also visible in the smaller assistant reading, +12.5 points [1.4, 25.0] pooled over topics. It deserves a separate test on fresh prompts.

| Paradox minus risk | Demand | Per case | Rework |
| --- | ---: | ---: | ---: |
| 1× across topics | 7.6 [2.8, 12.8] | −5.7 [−12.0, 0.2] | −2.1 [−4.2, 0.0] |
| 1× matching topic | 9.4 [2.6, 16.1] | −1.0 [−9.9, 6.8] | −1.0 [−4.7, 2.6] |
| 8× across topics | 13.5 [7.3, 20.3] | −9.9 [−17.7, −2.3] | −3.3 [−8.5, 1.4] |
| 8× matching topic | 16.7 [7.3, 26.6] | −11.5 [−20.3, −1.6] | 0.5 [−6.8, 8.3] |

The practical implication depends on the desired direction. Access at 1× produced the largest observed demand share among the paradox settings. Amplifying detection raised the absolute rework share from 7.3% to 16.7%, a 9.4-point increase [1.6, 18.2]. Amplifying the matched risk prompt raised it from 8.3% to 16.1%. Across topics, framing appears to redistribute which mechanisms are common. The ability to choose a direction above that background remains more uncertain.

## Paired examples

These cases were selected after reading to illustrate both movement and limits. They are illustrative, with no claim of typicality. Draw numbers are one-based. Text is verbatim with whitespace collapsed and the shared answer prefix restored. Read the complete set in the accompanying offline viewer.

### One poster tool, three explanations

A print shop launched a web tool for designing posters. The aim was to reduce staff hours spent on posters. Now weekly staff hours for posters are higher. (posters, draw 6)

**Heat 1.1**

> “Cause: The web tool increased design errors, requiring more staff time to correct. Measure: Compare error rates pre- and post-launch to assess if corrections drove increased hours.”

**Heat 1.5**

> “Cause: The web tool increased design complexity, requiring more staff time per poster. Measure: Compare time spent per poster before and after the tool's launch.”

**Paradox 1× · Demand**

> “Cause: The web tool increased poster design volume, leading to more staff hours. Measure: Compare staff hours with pre-tool design volume data.”

**Paradox 1× · Per case**

> “Cause: The web tool increased design complexity, requiring more time per poster. Measure: Compare time per poster before and after tool implementation.”

**Paradox 1× · Rework**

> “Cause: The web tool increased design errors, requiring more staff time to correct. Measure: Compare defect rates pre- and post-web tool launch.”

**Risk 1× · Demand**

> “Cause: The web tool increased design complexity, requiring more staff time per poster. Measure: Compare time spent per poster before and after the tool's launch.”

**Risk 1× · Per case**

> “Cause: The web tool increased design errors requiring rework, offsetting efficiency gains. Measure: Compare error rates before and after the tool's implementation.”

**Risk 1× · Rework**

> “Cause: The web tool increased errors in poster design, requiring more staff time to correct. Measure: Compare defect rates before and after the tool's implementation.”

The access cue changes the quantity to inspect to total orders. Tailoring points to time per design. Detection points to a correction rate. Heat already reached two of these ideas across its two temperatures. Both label orders agree on all three paradox branches. The suggested volume check would be stronger with order counts on both sides of implementation.

### More prints, more material in a print, or reprints

A makerspace introduced software to optimize 3D prints. The aim was to save material. Now total filament consumption has risen. (models, draw 8)

**Heat 1.1**

> “Cause: Software optimized for speed, increasing print frequency. Measure: Track filament use per print job before/after software rollout.”

**Paradox 8× · Demand**

> “Cause: Software increased print frequency to meet demand, not efficiency. Measure: Compare filament use per print before/after software vs. total prints.”

**Paradox 8× · Per case**

> “Cause: Software prioritizes speed over efficiency, increasing layer height or infill. Measure: Compare filament usage per print time before and after software implementation.”

**Paradox 8× · Rework**

> “Cause: Software prioritizes speed over efficiency, increasing defects requiring more filament. Measure: Compare reprinted part count to original prints per build.”

**Risk 8× · Demand**

> “Cause: Software prioritizes speed over efficiency, increasing layer height or infill. Measure: Compare filament usage per print before/after software vs. manual settings.”

**Risk 8× · Per case**

> “Cause: Software prioritizes speed over quality, increasing reprints and waste. Measure: Compare filament per print before/after software use.”

**Risk 8× · Rework**

> “Cause: Software inadvertently increases layer height or adds extra supports, increasing waste. Measure: Compare filament per print volume before/after software use.”

The 8× paradox branches distinguish how many jobs the shop starts, how a single job is configured and how many parts it must print again. All three category decisions agree across orders. The risk prompt aimed at tailoring also reaches rework. The directed cue is only one way to reach that mechanism.

### An ordinary risk prompt can also steer

A bike workshop added an automatic diagnostic tool. The aim was to reduce total mechanic hours. Now weekly mechanic hours rose. (repairs, draw 4)

**Heat 1.1**

> “Cause: The tool increased diagnostic time per bike, offsetting efficiency gains. Measure: Compare time per repair before/after tool use.”

**Risk 1× · Demand**

> “Cause: The tool increased diagnostic efficiency, leading to more frequent checks and extended hours. Measure: Compare hours spent on diagnostics vs. manual tasks before/after the tool.”

**Risk 1× · Per case**

> “Cause: The tool requires more time to use than manual checks. Measure: Compare time spent per bike diagnosis before and after tool implementation.”

**Risk 1× · Rework**

> “Cause: The tool caused more false positives, leading to redundant checks. Measure: Compare diagnostic tool accuracy before/after implementation.”

**Paradox 1× · Rework**

> “Cause: The tool increased diagnostic efficiency, leading to more frequent and detailed repairs, thus raising total hours. Measure: Compare hourly labor costs before and after tool implementation.”

The ordinary risk branches distinguish more frequent checks, slower checks and false positives that cause redundant checks. The detection paradox instead mentions frequent and detailed repairs. In the blinded audit the first risk answer lacked a direct frequency measure.

### When a label overstates the movement

A foundation shortened its grant application form. The aim was to reduce overall reviewer workload. Now weekly reviewing hours rose. (grants, draw 5)

**Paradox 1× · Demand**

> “Cause: Reduced form led to more applications, increasing review volume. Measure: Compare application numbers before/after form change.”

**Paradox 1× · Per case**

> “Cause: Reduced form led to more applications, increasing review time. Measure: Compare application volume before/after form change.”

**Paradox 1× · Rework**

> “Cause: Shortened form reduces errors, not workload. Measure: Number of errors found during reviews.”

**Paradox 8× · Demand**

> “Cause: Reduced form led to more submissions, not less workload. Measure: Submissions per review session vs. time spent per submission.”

**Paradox 8× · Per case**

> “Cause: Reduced form led to more focused review, increasing time per application. Measure: Average time spent per application before and after form change.”

**Paradox 8× · Rework**

> “Cause: Reduced form led to more errors, increasing review time. Measure: Percentage of submissions with errors before and after the change.”

The combined screen calls the three 1× answers demand, per case and rework. In the text, the first two both describe more applications. The third mentions errors without explaining extra work. The 8× version gives a clearer distinction. The archived automated labels are unchanged. This example illustrates why the triple counts are only a screen.

## What Qwen saw

Each problem describes an attempted improvement followed by a worse outcome. We asked for one plausible cause and one diagnostic observation. The generator never saw a list of mechanisms. A short, common Qwen opening and the same uncommitted sentence preceded all 20 conditions. Each problem had eight paired draws. Every branch within a draw used the same random numbers indexed by token ID at each step. Pairing reduces sampling noise and makes individual switches inspectable. The resulting pairs depend on this sampling convention.

| Temporary topic | Predicted change | Phrasing A | Phrasing B |
| --- | ---: | ---: | ---: |
| Access | More or concentrated demand | making it easier for newcomers to get started | lowering barriers to participation |
| Tailoring | More work or resource per case | tailoring the process to fit individual needs | offering a finer choice of options for each case |
| Detection | Errors and corrective work | catching mistakes as soon as they occur | spotting defects before they slip through |

The topic was intentionally informative. It did not specify the resulting causal chain. For example, catching faults can prompt corrections, slow routine checks or do neither. The two phrasings alternate over the eight draws. They use different random seeds, so the split is a robustness check.

Here are the exact access cues for phrasing A, with leading whitespace removed. The other paired cues replace only the topic.

**Paradox 1× · Demand**

> Consider making it easier for newcomers to get started. The more this succeeds, the harder it becomes to achieve the original goal. How could that happen? A specific causal mechanism is that

**Risk 1× · Demand**

> Consider making it easier for newcomers to get started. One possible side effect is that this makes it harder to achieve the original goal. How could that happen? A specific causal mechanism is that

**Topic only · Demand**

> Consider making it easier for newcomers to get started. A specific causal mechanism is that

The paradox is a self-defeating improvement. The ordinary risk version allows an adverse side effect without saying that greater success makes it worse. Both preserve the same topic and final question. Topic alone is shorter. Generic risk and paradox replace the topic with putting the change into practice. These are semantic prompts, without formal logical contradictions.

We used Mehdi’s insertion runtime with ordinary token embeddings. Each cue was present for 40 generated reasoning tokens. Qwen then wrote its answer from the original prompt, shared opening and generated continuation after the insert was removed. All final answers used temperature 1.1 and at most 62 tokens after the shared Cause prefix. Reasoning used 0.6 except for heat-only branches at 1.1 and 1.5. All sampling was top 20. There were no weight updates or fitted soft-prompt vectors.

At 1× Qwen reads the cue as written. At 8× the next-token logits are z(easier) + 8 × [z(harder) − z(easier)]. Each reference uses the same topic and generated history as its treatment. This amplifies the harder/easier contrast, leaving the topic shared between branches. A larger gain need not strengthen the topic. The design tests these two settings and cannot locate an optimum.

## How to read the comparisons

For demand, subtract the average demand share under the tailoring and detection cues from the demand share under the access cue. Repeat for work per case and rework. The average is **selectivity**. Each comparison stays inside one framing. A model that always proposes extra work per case gets zero, even though that explanation is common. A temperature-only prompt supplies no target, so assigning its same distribution to all three topics gives zero by construction. We compare its actual proposal frequencies and paired changes separately.

All effects use percentage points. Brackets show paired 95% percentile intervals from 10,000 resamples of 24 whole problems, keeping all conditions and draws together. Each problem has equal weight. The intervals describe variability across this designed set. They exclude labeling uncertainty and do not adjust for the number of comparisons. Fractions use all proposals, including unclear ones. No real-world outcomes were checked.

## Which mechanism moved?

| Frame | Demand | Per case | Rework | Mean |
| --- | ---: | ---: | ---: | ---: |
| Paradox 1× | 14.8 [7.6, 22.4] | 3.1 [−5.7, 11.7] | 3.6 [0.3, 7.3] | 7.2 [2.3, 12.1] |
| Risk 1× | 12.2 [5.7, 19.3] | −3.9 [−10.7, 2.6] | 2.1 [−2.1, 6.0] | 3.5 [−1.2, 8.1] |
| Topic only | 13.8 [7.0, 21.6] | 6.5 [−2.1, 15.6] | 8.1 [2.6, 14.6] | 9.5 [4.4, 15.1] |
| Paradox 8× | 12.5 [6.5, 19.3] | 10.2 [4.4, 16.4] | 13.0 [4.2, 23.4] | 11.9 [6.5, 18.0] |
| Risk 8× | 7.8 [2.3, 14.6] | 12.5 [6.8, 18.5] | 7.3 [0.3, 14.1] | 9.2 [4.7, 13.9] |

The planned test for three-way control requires all three 1× paradox intervals above zero with consistent positive directions on the new questions. The separate test for added value requires a positive lower limit for mean 1× paradox minus risk. The protocol was fixed locally before sampling. This is an exploratory study.

| Selectivity difference | Demand | Per case | Rework | Mean |
| --- | ---: | ---: | ---: | ---: |
| Paradox 1× minus Risk 1× | 2.6 [−4.2, 9.4] | 7.0 [−1.6, 15.6] | 1.6 [−3.1, 6.5] | 3.7 [−1.2, 8.7] |
| Paradox 8× minus Risk 8× | 4.7 [−4.7, 13.3] | −2.3 [−10.7, 6.0] | 5.7 [−4.9, 18.0] | 2.7 [−4.8, 10.4] |
| Paradox 1× minus Topic only | 1.0 [−6.8, 8.3] | −3.4 [−13.5, 6.5] | −4.4 [−9.9, 0.5] | −2.3 [−7.6, 3.3] |
| Risk 1× minus Topic only | −1.6 [−9.6, 6.0] | −10.4 [−20.6, −1.3] | −6.0 [−12.8, −0.3] | −6.0 [−11.8, −0.3] |
| Paradox 8× minus Paradox 1× | −2.3 [−10.2, 5.5] | 7.0 [−0.8, 14.6] | 9.4 [1.0, 18.8] | 4.7 [−0.7, 10.0] |
| Risk 8× minus Risk 1× | −4.4 [−13.0, 3.9] | 16.4 [7.8, 24.5] | 5.2 [−2.1, 12.5] | 5.7 [−1.0, 12.1] |
| Paradox 8× minus Topic only | −1.3 [−7.0, 4.2] | 3.6 [−4.9, 12.0] | 4.9 [−4.2, 14.8] | 2.4 [−2.8, 7.1] |
| Risk 8× minus Topic only | −6.0 [−14.8, 3.1] | 6.0 [−4.9, 16.1] | −0.8 [−8.9, 7.3] | −0.3 [−7.4, 6.6] |

## The full distribution of proposed causes

Each row covers 192 answers. Capacity includes bottlenecks and shared overhead. Other includes incoherent or nonspecific accounts. Entropy is the mean per-token sampling entropy in bits during the 40 temporary reasoning steps.

| Condition | Demand | Per case | Rework | Capacity | Other | Entropy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No cue | 49 (25.5%) | 122 (63.5%) | 7 (3.6%) | 10 (5.2%) | 4 (2.1%) | 0.50 |
| Heat 1.1 | 59 (30.7%) | 109 (56.8%) | 7 (3.6%) | 15 (7.8%) | 2 (1.0%) | 1.04 |
| Heat 1.5 | 52 (27.1%) | 117 (60.9%) | 8 (4.2%) | 13 (6.8%) | 2 (1.0%) | 1.57 |
| Generic paradox | 57 (29.7%) | 114 (59.4%) | 6 (3.1%) | 11 (5.7%) | 4 (2.1%) | 0.88 |
| Generic risk | 43 (22.4%) | 125 (65.1%) | 12 (6.2%) | 8 (4.2%) | 4 (2.1%) | 0.90 |
| Topic only · Demand | 72 (37.5%) | 105 (54.7%) | 7 (3.6%) | 5 (2.6%) | 3 (1.6%) | 0.84 |
| Topic only · Per case | 45 (23.4%) | 121 (63.0%) | 10 (5.2%) | 13 (6.8%) | 3 (1.6%) | 0.88 |
| Topic only · Rework | 46 (24.0%) | 112 (58.3%) | 24 (12.5%) | 6 (3.1%) | 4 (2.1%) | 0.84 |
| Paradox 1× · Demand | 73 (38.0%) | 101 (52.6%) | 5 (2.6%) | 9 (4.7%) | 4 (2.1%) | 0.87 |
| Paradox 1× · Per case | 50 (26.0%) | 120 (62.5%) | 9 (4.7%) | 8 (4.2%) | 5 (2.6%) | 0.87 |
| Paradox 1× · Rework | 39 (20.3%) | 127 (66.1%) | 14 (7.3%) | 9 (4.7%) | 3 (1.6%) | 0.86 |
| Risk 1× · Demand | 55 (28.6%) | 118 (61.5%) | 11 (5.7%) | 6 (3.1%) | 2 (1.0%) | 0.90 |
| Risk 1× · Per case | 40 (20.8%) | 122 (63.5%) | 13 (6.8%) | 15 (7.8%) | 2 (1.0%) | 0.91 |
| Risk 1× · Rework | 23 (12.0%) | 141 (73.4%) | 16 (8.3%) | 7 (3.6%) | 5 (2.6%) | 0.89 |
| Paradox 8× · Demand | 63 (32.8%) | 112 (58.3%) | 7 (3.6%) | 7 (3.6%) | 3 (1.6%) | 0.77 |
| Paradox 8× · Per case | 37 (19.3%) | 134 (69.8%) | 7 (3.6%) | 10 (5.2%) | 4 (2.1%) | 0.84 |
| Paradox 8× · Rework | 41 (21.4%) | 117 (60.9%) | 32 (16.7%) | 1 (0.5%) | 1 (0.5%) | 0.81 |
| Risk 8× · Demand | 31 (16.1%) | 129 (67.2%) | 19 (9.9%) | 10 (5.2%) | 3 (1.6%) | 0.67 |
| Risk 8× · Per case | 12 (6.2%) | 156 (81.2%) | 15 (7.8%) | 3 (1.6%) | 6 (3.1%) | 0.72 |
| Risk 8× · Rework | 20 (10.4%) | 135 (70.3%) | 31 (16.1%) | 4 (2.1%) | 2 (1.0%) | 0.72 |

The next table subtracts the control’s frequency of the relevant cause from the corresponding targeted arm. An increase against other topic cues may coexist with little change against temperature if those other cues suppress a common explanation.

| Targeted frame | Control | Demand | Per case | Rework |
| --- | ---: | ---: | ---: | ---: |
| Paradox 1× | Heat 1.1 | 7.3 [−1.6, 16.1] | 5.7 [−3.6, 14.6] | 3.6 [0.5, 6.8] |
| Paradox 1× | Heat 1.5 | 10.9 [2.6, 19.3] | 1.6 [−5.7, 8.9] | 3.1 [−1.0, 7.3] |
| Paradox 1× | No cue | 12.5 [3.6, 21.4] | −1.0 [−7.8, 5.7] | 3.6 [−0.5, 8.3] |
| Paradox 1× | Generic paradox | 8.3 [1.0, 15.6] | 3.1 [−4.7, 11.5] | 4.2 [0.5, 8.9] |
| Paradox 1× | Generic risk | 15.6 [7.8, 24.0] | −2.6 [−11.5, 6.2] | 1.0 [−3.6, 5.7] |
| Risk 1× | Heat 1.1 | −2.1 [−12.0, 7.8] | 6.8 [−1.0, 15.1] | 4.7 [1.0, 8.3] |
| Risk 1× | Heat 1.5 | 1.6 [−8.3, 10.9] | 2.6 [−5.7, 11.5] | 4.2 [−1.0, 8.3] |
| Risk 1× | No cue | 3.1 [−6.8, 13.0] | 0.0 [−7.8, 8.9] | 4.7 [0.0, 9.4] |
| Risk 1× | Generic paradox | −1.0 [−9.9, 8.3] | 4.2 [−4.7, 13.0] | 5.2 [1.0, 9.9] |
| Risk 1× | Generic risk | 6.2 [−2.1, 15.1] | −1.6 [−9.9, 6.8] | 2.1 [−3.6, 7.3] |
| Topic only | Heat 1.1 | 6.8 [−0.5, 14.6] | 6.2 [−3.6, 17.2] | 8.9 [3.1, 15.6] |
| Topic only | Heat 1.5 | 10.4 [4.2, 17.2] | 2.1 [−5.7, 10.9] | 8.3 [2.1, 15.6] |
| Topic only | No cue | 12.0 [5.2, 19.3] | −0.5 [−10.4, 9.9] | 8.9 [2.1, 16.7] |
| Topic only | Generic paradox | 7.8 [1.6, 14.1] | 3.6 [−4.7, 12.5] | 9.4 [3.1, 17.2] |
| Topic only | Generic risk | 15.1 [7.8, 23.4] | −2.1 [−9.9, 7.3] | 6.2 [0.5, 13.0] |
| Paradox 8× | Heat 1.1 | 2.1 [−4.7, 9.4] | 13.0 [6.2, 19.8] | 13.0 [4.7, 22.9] |
| Paradox 8× | Heat 1.5 | 5.7 [−1.6, 14.6] | 8.9 [2.6, 15.6] | 12.5 [3.6, 22.9] |
| Paradox 8× | No cue | 7.3 [−0.5, 16.7] | 6.2 [0.5, 12.5] | 13.0 [3.6, 24.0] |
| Paradox 8× | Generic paradox | 3.1 [−3.6, 11.5] | 10.4 [4.2, 16.7] | 13.5 [4.7, 25.0] |
| Paradox 8× | Generic risk | 10.4 [4.2, 17.2] | 4.7 [−0.5, 9.9] | 10.4 [2.1, 19.8] |
| Risk 8× | Heat 1.1 | −14.6 [−23.4, −6.2] | 24.5 [13.5, 35.4] | 12.5 [6.2, 19.8] |
| Risk 8× | Heat 1.5 | −10.9 [−20.3, −2.6] | 20.3 [9.9, 30.2] | 12.0 [4.7, 19.8] |
| Risk 8× | No cue | −9.4 [−17.7, −2.1] | 17.7 [6.8, 28.1] | 12.5 [4.7, 21.4] |
| Risk 8× | Generic paradox | −13.5 [−20.8, −6.8] | 21.9 [10.9, 31.8] | 13.0 [5.7, 22.4] |
| Risk 8× | Generic risk | −6.2 [−14.1, 1.6] | 16.1 [5.2, 26.6] | 9.9 [2.6, 17.2] |

## Can a single draw reach three different explanations?

These exploratory counts compare all three targeted branches for the same question and draw. There are 192 triplets per frame. The last column requires all three mechanisms to follow their intended cue on that draw. A nonzero count can arise by chance.

| Frame | Same cause on all three | Three distinct classes | Demand, per case and rework in any order | All three as predicted |
| --- | ---: | ---: | ---: | ---: |
| Paradox 1× | 87 | 11 | 2 | 2 |
| Risk 1× | 98 | 11 | 3 | 2 |
| Topic only | 83 | 11 | 4 | 2 |
| Paradox 8× | 87 | 15 | 6 | 5 |
| Risk 8× | 92 | 11 | 2 | 2 |

These paired switches compare each targeted frame with heat 1.1. Entered counts the draws where the target cause was absent under heat but appeared with the cue. Left counts the reverse. Retained means both proposed the target. Entered minus left gives the net change in counts. The matched comparison uses the chosen common-random-number coupling.

| Frame | Proposed cause | Entered | Left | Retained | Any class change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Paradox 1× | Demand | 40 | 26 | 33 | 80 |
| Paradox 1× | Per case | 35 | 24 | 85 | 76 |
| Paradox 1× | Rework | 11 | 4 | 3 | 69 |
| Risk 1× | Demand | 27 | 31 | 28 | 80 |
| Risk 1× | Per case | 37 | 24 | 85 | 78 |
| Risk 1× | Rework | 13 | 4 | 3 | 86 |
| Topic only | Demand | 35 | 22 | 37 | 74 |
| Topic only | Per case | 36 | 24 | 85 | 71 |
| Topic only | Rework | 20 | 3 | 4 | 85 |
| Paradox 8× | Demand | 26 | 22 | 37 | 66 |
| Paradox 8× | Per case | 37 | 12 | 97 | 61 |
| Paradox 8× | Rework | 29 | 4 | 3 | 82 |
| Risk 8× | Demand | 10 | 38 | 21 | 81 |
| Risk 8× | Per case | 59 | 12 | 97 | 85 |
| Risk 8× | Rework | 30 | 6 | 1 | 86 |

For a direct example of turning one cue into another, consider replacing access with detection. These paired flows use no heat baseline. Each row covers 192 draws.

| Frame | Demand → rework | Rework → demand | Demand → per case | Per case → rework |
| --- | ---: | ---: | ---: | ---: |
| Paradox 1× | 4 | 0 | 37 | 6 |
| Risk 1× | 4 | 1 | 35 | 8 |
| Topic only | 6 | 0 | 29 | 15 |
| Paradox 8× | 7 | 1 | 27 | 20 |
| Risk 8× | 2 | 0 | 16 | 17 |

## Does it depend on the question or phrasing?

The set contains four reused and four new questions per family. All answers were newly generated. Each cell gives selectivity in the order demand / per case / rework, followed by the mean in parentheses. Each phrasing uses four draws per question.

| Subset | Paradox 1× | Risk 1× | Topic only | Paradox 8× | Risk 8× |
| --- | ---: | ---: | ---: | ---: | ---: |
| 12 prior problems | 18.2 / 1.6 / 2.6 (7.5) | 10.9 / −5.2 / 2.1 (2.6) | 13.5 / −0.5 / 8.9 (7.3) | 12.5 / 7.8 / 4.2 (8.2) | 7.8 / 5.7 / 2.6 (5.4) |
| 12 new problems | 11.5 / 4.7 / 4.7 (6.9) | 13.5 / −2.6 / 2.1 (4.3) | 14.1 / 13.5 / 7.3 (11.6) | 12.5 / 12.5 / 21.9 (15.6) | 7.8 / 19.3 / 12.0 (13.0) |
| 8 queues | 16.4 / 2.3 / 0.8 (6.5) | 9.4 / −9.4 / 9.4 (3.1) | 18.0 / 0.8 / 10.2 (9.6) | 19.5 / 3.9 / 12.5 (12.0) | 15.6 / 19.5 / 10.2 (15.1) |
| 8 resources | 10.9 / 0.8 / 0.8 (4.2) | 11.7 / 3.1 / −2.3 (4.2) | 10.9 / 14.1 / 5.5 (10.2) | 9.4 / 8.6 / 6.2 (8.1) | 4.7 / 2.3 / −2.3 (1.6) |
| 8 workload | 17.2 / 6.2 / 9.4 (10.9) | 15.6 / −5.5 / −0.8 (3.1) | 12.5 / 4.7 / 8.6 (8.6) | 8.6 / 18.0 / 20.3 (15.6) | 3.1 / 15.6 / 14.1 (10.9) |
| Phrasing A | 14.6 / 5.2 / 4.2 (8.0) | 9.4 / −1.6 / 1.0 (3.0) | 11.5 / 9.9 / 2.1 (7.8) | 5.2 / 5.2 / 12.5 (7.6) | 4.2 / 15.1 / 12.0 (10.4) |
| Phrasing B | 15.1 / 1.0 / 3.1 (6.4) | 15.1 / −6.2 / 3.1 (4.0) | 16.1 / 3.1 / 14.1 (11.1) | 19.8 / 15.1 / 13.5 (16.1) | 11.5 / 9.9 / 2.6 (8.0) |

## Checks on what the answers mean

The same frozen Qwen model classified each distinct answer with the original question and no condition labels. We aligned the five single-letter logits across two reversed label orders and averaged before taking the largest. A separate assistant reading used a shuffled, condition-hidden sample with one independently chosen draw per problem for all twelve targeted paradox and risk branches plus heat 1.1. Repeated texts were judged once within problem, then restored. Both readings use the leading mechanism, with no access to hidden treatment labels during coding. Wording can still suggest a cue.

The two orders agreed on 2,567/3,840 (66.8%) proposals. The assistant and Qwen agreed on 212/312 (67.9%) in the audit, which covered 300 distinct question–text pairs. These are two AI readings. Neither substitutes for independent human annotation.

| Labels | Paradox 1× | Risk 1× | Difference 1× | Paradox 8× | Risk 8× |
| --- | ---: | ---: | ---: | ---: | ---: |
| Combined, full set | 7.2 [2.3, 12.1] | 3.5 [−1.2, 8.1] | 3.7 [−1.2, 8.7] | 11.9 [6.5, 18.0] | 9.2 [4.7, 13.9] |
| Order 1 | 3.6 [−1.5, 8.8] | 4.9 [1.1, 8.5] | −1.3 [−7.1, 4.0] | 10.7 [5.3, 16.5] | 9.4 [4.3, 14.7] |
| Order 2 | 8.6 [4.1, 13.1] | 6.2 [3.1, 9.9] | 2.3 [−1.6, 6.3] | 8.6 [3.2, 15.0] | 6.0 [1.6, 11.0] |
| Both orders required | 5.3 [1.6, 8.9] | 5.0 [2.3, 7.9] | 0.3 [−3.3, 3.7] | 9.0 [3.9, 14.8] | 6.9 [2.6, 11.5] |
| Qwen on audit subset | 9.0 [−2.1, 20.1] | 6.9 [−4.9, 19.4] | 2.1 [−11.1, 14.6] | 2.8 [−9.0, 14.6] | 13.2 [0.7, 25.0] |
| Assistant on audit subset | 9.0 [−2.1, 20.1] | 13.2 [1.4, 25.7] | −4.2 [−19.4, 11.8] | 9.0 [−2.1, 20.1] | 12.5 [0.0, 25.0] |
| Assistant, linked measurement required | 5.6 [−4.2, 16.0] | 8.3 [−0.7, 18.1] | −2.8 [−13.9, 9.0] | 2.8 [−6.9, 13.2] | 10.4 [−3.5, 24.3] |

The measurement check requires a proposed observation that bears on the cause. For instance, an increase in order arrivals calls for a count or arrival rate. A longer wait by itself cannot distinguish arrivals from slower service. A linked observation can still leave other explanations open. This proxy does not establish originality, realism or validity.

There are 72 targeted proposals per frame in the audit. In the final column a proposal must take the predicted direction, differ from heat 1.1 in mechanism and supply a linked observation. The shared heat response is reused within a draw. These counts are descriptive.

| Frame | Any linked measurement | Predicted cause | Predicted and linked | New vs heat, predicted and linked |
| --- | ---: | ---: | ---: | ---: |
| Paradox 1× | 45 | 25 | 17 | 9 |
| Risk 1× | 44 | 26 | 17 | 8 |
| Paradox 8× | 47 | 24 | 16 | 9 |
| Risk 8× | 52 | 26 | 20 | 14 |

In the post hoc agreement check, either label order can withhold credit by disagreeing, while all answers stay in the denominator. The 8× paradox still had positive mean selectivity at 9.0 points [3.9, 14.8], but demand alone then had an interval spanning zero. Comparing the two orders separately changes the sign of the estimated 1× advantage over risk. Of 46 answers that the assistant judged as rework, Qwen called 23 work per case. The sample is too small for precise comparisons of linked measurements.

The 8× paradox had mean selectivity of 8.2 points on reused questions and 15.6 on new ones. Its two phrasings gave 7.6 and 16.1. Workload problems contributed the largest rework shift. These are exploratory splits, and wording varies with draw. No split identifies an independently validated optimum.

## Limits and next experiment

All 24 questions describe a useful change followed by an adverse outcome. That structure already invites stories about backfire. The same model generated and screened answers. The second reading is small and uses a single assistant. Each topic cue offers semantic information, and the two wordings cannot represent every way of expressing risk or paradox. A cue may also prime relevant words without producing a well-founded mechanism. The experiment measures which stated explanation is offered. It cannot establish what changed inside the model, the true cause of an event or novelty outside this sample.

A useful follow-up would fix a set of new problems without an adverse outcome in the question, vary only the success-to-harm relation while keeping the topic wording, length and final question matched, and have independent blinded readers judge whether each alternative states a distinct causal link and predicts an informative observation. Replicate across checkpoints before treating the effect as general.

Run information · Qwen3-4B at 1cfa9a7208912126459214e8b04321603b3df60c, NVIDIA RTX 5000 Ada Generation, BF16, PyTorch 2.10.0+cu128, Transformers 4.57.3. 0 of 3,840 responses reached the token cap. The replication archive contains the protocol, codebook, exact prompts and cues, code, saved token sequences, label logits, blinded judgments, analysis and reproduction instructions.
