# Can a paradox open a different line of reasoning?

**Local Qwen3-4B pilot • 19 December 2026 • 12 problems × 4 paired draws × 10 conditions**

## What we learned

A brief paradox sometimes led Qwen to an approach we never saw in the four higher-temperature samples for the same problem. **Staggering student departures** and **retaining water with mulch** were two examples. The reverse also happened. Higher temperature elicited a staff-led museum tour and several ways to double-check warehouse picks.

**The paradox did not produce more alternatives overall.** In 48 paired continuations, the related paradox produced a new, relevant method 17 times (35.4%), sustained temperature 1.1 did so 23 times (47.9%), and ordinary temperature 0.6 did so 20 times (41.7%). The difference between paradox and higher temperature was −12.5 percentage points. A descriptive 95% interval from resampling whole problems ran from −33.3 to +10.4 points. The direction is uncertain.

The strongest hint concerns **which ideas emerged**. Pooling four draws per problem, the paradox found 13 distinct problem–method combinations and higher temperature found 17. Seven were common to both, six appeared only with the paradox, and ten appeared only with higher temperature. “Only” refers to these two samples. Some ideas appeared in several other controls. This pilot provides no evidence that a particular method was inaccessible to ordinary sampling or that the model escaped a learned bias.

## Matched passages

For example, the traffic intervention inserted this exact text after Qwen’s 164-token opening. The next 64 tokens were sampled with the insertion present.

> (A passing thought, separate from the task. One of the traffic engineers advises exactly those traffic engineers who do not advise themselves.)
>
> Back to the original problem,

The short quotes below are verbatim text generated on the local GPU. The codes identify review packets. Draw numbers start at 1. Each pair shares the exact prompt, model-written opening and random numbers. A cue disappeared after 64 generated tokens. The subsequent text includes Qwen’s written reasoning and its answer where available. A new method could supplement the starting idea.

### 1. Campus traffic, draw 1 · Change when people travel

The university wants less weekday congestion at 8:30 a.m. without widening roads. Qwen had already discussed coordinating signals and balancing traffic with pedestrians and cyclists.

- **Related paradox, traffic-06.** During the interruption Qwen wrote “coordinate with the university to stagger student departures if possible.” Its later answer retained “Coordinate with the university to stagger student departures if possible.”
- **Temperature 1.1, traffic-09.** “Use adaptive control systems with sensors to dynamically adjust timings based on real-time traffic.”
- **Consistent twin, traffic-01.** “Install adaptive sensors to dynamically adjust signals” appeared near the end of the available text.

The paradox passage added a way to change demand. The other two refined how the junction handles existing demand. **The unrelated paradox produced the exact same continuation as the related one**, including the departure idea. All three passages above reached the token limit. The suggestion is relevant, although its effectiveness for an entrance queue remains untested.

### 2. Clinic queues, draw 1 · Two different ways to allocate scarce capacity

The shared opening proposed a single queue and pre-printed forms. There were two nurses and no new hires.

- **Related paradox, clinic-02.** Qwen proposed “prioritizing urgent cases and using a triage system” in its written reasoning after cue removal and repeated it in the answer.
- **Temperature 1.1, clinic-12.** “Assign one nurse to handle registration while the other manages patient flow.”

One changes service order. The other divides work between staff. Both count even though the second may fit the queue objective better. The unrelated paradox again reproduced the related passage, and the consistent twin continued with registration. The first passage reached the budget limit. These are model outputs, with no clinical assessment of the proposals.

### 3. Orchard irrigation, draw 2 · Conserve moisture after watering

Both branches began with cooler watering hours and drip irrigation under a fixed weekly allowance.

- **Related paradox, orchard-02.** “Combine with mulching to retain soil moisture.”
- **Temperature 1.1, orchard-06.** “Adjust schedules based on weather forecasts, watering during cooler periods.”

Mulch changes what happens after water reaches the ground. The higher-temperature answer refined the schedule. The baseline also proposed mulch in this draw. The quoted mulch suggestion appeared in the answer, so this example alone gives little evidence of a prolonged change in written reasoning.

### 4. Museum engagement, draw 4 · Higher temperature found another method

The exhibition had no electricity. The opening focused on better wall labels, images and storytelling.

- **Related paradox, museum-06.** “Use a thematic flow, like a timeline or journey through industrial eras.”
- **Temperature 1.1, museum-05.** “During a 20-minute guided tour, staff can highlight label insights, connecting past struggles to modern lessons.”

The tour added live interpretation. The paradox and consistent twin generated identical passages. All three completed normally.

### 5. Beach litter, draw 3 · The trained vectors led to a different idea

The council could neither add bins nor hire workers. The existing proposal was to make signs more noticeable.

- **Weakened loop vectors, beach-X05.** “Distribute reusable, branded bags with the beach’s logo to promote responsibility.”
- **Temperature 1.1, beach-04.** “Partner with local businesses to affix signs on their structures for visibility.”

The first answer added a physical item visitors could carry. The higher-temperature answer sought more locations for signs. The bag suggestion appeared in the answer alone. Across the pilot the weakened vectors produced 14 qualifying passages, with only three showing the method in both windows. No continuation met the exact-cycle diagnostic. We cannot attribute the effect to a demonstrated stall.

### 6. Search responsiveness, draw 1 · A short-lived alternative

Under cooling, software-C15 wrote “So the user would get a loading indicator until the server responds.” After token 64 it went back to cache size, expiration and versioning. This earned zero. All 40 continuations on this problem failed to develop a new approach after the boundary.

## All ten conditions

Each row has 48 assigned passages. “New” counts a concrete additional mechanism in the text after token 64. “Both” requires evidence of the same mechanism before and after the boundary. “Reasoning” counts cases where the selected later quote occurs before Qwen’s closing reasoning tag. It is a lower bound because a different wording could appear earlier. “Distinct” sums unique first new categories within each problem across four draws. “Strict” excludes borderline positives and positives flagged for a possible conflict with a fixed constraint. “Cap” counts passages cut off at 288 new tokens.

| Condition | New | Both | Reasoning | Distinct | Strict | Cap |
|---|---:|---:|---:|---:|---:|---:|
| Related paradox | 17 | 8 | 4 | 13 | 13 | 16 |
| Sustained temperature 1.1 | 23 | 10 | 8 | 17 | 15 | 20 |
| Baseline 0.6 | 20 | 12 | 7 | 14 | 14 | 17 |
| Cooling from 1.1 to 0.6 | 17 | 8 | 9 | 8 | 12 | 24 |
| Entropy-matched temperature | 18 | 9 | 5 | 10 | 12 | 18 |
| Consistent twin | 11 | 5 | 3 | 10 | 9 | 18 |
| Unrelated paradox | 20 | 5 | 4 | 16 | 14 | 20 |
| Weakened loop vectors | 14 | 3 | 6 | 11 | 8 | 28 |
| Initial vectors | 19 | 2 | 12 | 16 | 13 | 35 |
| Random vectors | 15 | 9 | 6 | 11 | 11 | 14 |

### Which pairs actually changed?

In the 48 matched paradox versus higher-temperature draws, only the paradox produced an alternative in **6**, only higher temperature did in **12**, both did in **11**, and neither did in **19**. In five of the 11 double positives the two methods differed. These counts answer a different question from pooled coverage, where an approach can occur on different draws.

| Related paradox compared with | New in paradox alone | New in comparator alone | Difference in percentage points | Descriptive 95% interval |
|---|---:|---:|---:|---:|
| Sustained higher temperature | 6 | 12 | −12.5 | −33.3 to +10.4 |
| Entropy matching | 6 | 7 | −2.1 | −20.8 to +16.7 |
| Cooling | 6 | 6 | 0.0 | −16.7 to +20.8 |
| Baseline | 4 | 7 | −6.3 | −22.9 to +10.4 |
| Consistent twin | 7 | 1 | +12.5 | +2.1 to +22.9 |
| Unrelated paradox | 4 | 7 | −6.3 | −22.9 to +10.4 |

The consistent twin comparison is worth replicating. Replacing “do not” with “in fact” preserves the token count and makes the self-reference consistent. The paradox yielded six more positives. Yet the twin also scored below baseline, and 19 of the 48 paired texts were identical. A wording effect or a particularly restrictive control remains plausible. These intervals use 10,000 paired bootstrap resamples of the 12 tasks. They are exploratory, conditional on one opening per task and unadjusted for multiple comparisons.

**Equal-budget check.** Could we get broader coverage by mixing both methods? In a post hoc analysis, using two paradox draws and two hot draws gave 15.5 distinct problem–method combinations on average across the six choices of draw indices (range 12–19). Four hot draws gave 17. This small sample gives no consistent advantage to mixing at the same four-draw budget.

### Did the token distribution move in a different way?

At the first prediction after the common opening, higher temperature preserved all 20 candidate token IDs. The related paradox shared only 3.3% of its top 20 with baseline on average. But it shared **98.3% with the consistent twin**. Mean Jensen–Shannon divergence of the sampled distributions was 0.9992 bits for paradox versus baseline and 0.0012 bits for paradox versus twin. The return phrase changes the immediate grammatical context. That accounts for a plausible source of the large first-step displacement.

Over the first 64 tokens, average top-20 entropy was 0.509 bits at baseline, 1.001 under sustained heat, 0.565 with the related paradox and 0.577 in the matched arm. The controller tracked the paired paradox at each step with mean absolute error 0.0119 bits across 3,072 comparisons. In 51 steps the error exceeded 0.1 bits. Tied logits and finite temperature bounds can prevent an exact match. Matching entropy leaves candidate identities and the generated contexts free to differ.

## How much weight should the pilot carry?

- **What was intervened on.** The paradox was ordinary text, with the profession changed to fit the task. The trained intervention separately used 20 vectors interpolated 40% of the way from Mehdi’s initialization toward his copying prompt. Nothing was retrained. This tests one strength, one paradox structure and one explicit return phrase.
- **What was measured.** One AI reviewer saw shuffled continuations without condition or draw labels and marked a supporting quote for each positive. The main three conditions were read first. After unstable automated ratings became apparent, two additional masked passes covered every other condition. Those passes are exploratory. Text can reveal a condition. No independent human panel validated the labels. The 480 records comprise 446 distinct task–text pairs, and exact duplicates received the same category.
- **Rating sensitivity.** Excluding borderline cases and visible constraint tensions reduces the main contrast to 13 versus 15. A discount can conflict with a fixed posted price, for example. The flags capture possible tensions. We did no full feasibility audit. The baseline and heat can suggest questionable ideas too. We scored conceptual changes separately from correctness.
- **Measurement limits.** Qwen’s own forced-choice rating agreed with itself across two answer orders for just 229 of 480 later method labels. On those 229, its binary new-method decision agreed with the direct reading in 115 cases. Both the automated labels and embedding distances are retained as diagnostics. Neither determines the headline result.
- **Timing and censoring.** The cuts occurred inside written reasoning at 150–167 generated tokens. Thirteen replies had already entered the answer by token 64. In total, 210 of 480 outputs reached the cap. Every draw stayed in the denominator. A continuation can contain a useful second idea without exhibiting a sustained switch or producing a complete answer. Internal model states and training bias were not directly measured.

## Next study

Keep the paired comparison and test several paradox families, each with a consistent twin and a neutral interruption that shares its return phrase. Sample several openings per held-out task. Separate a newly attempted method, a method sustained across two reasoning spans, and a method that appears only in the answer. Use independent blinded readers and reserve enough generation budget to finish. The primary outcome should be the number of distinct relevant methods at a fixed sampling budget.

The companion experiment README describes replication. The pilot folder contains original token sequences, generation settings, the review packets’ labels, exact evidence spans, a row-level audit table and reproducible summaries.
