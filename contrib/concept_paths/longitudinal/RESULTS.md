# After the interruption

**Qwen3-4B on the local RTX 5000 Ada · 19 December 2026 · Five follow-up questions on 12 problems**

## Does the new path last?

**Individual conversations sometimes separated for all five turns. The average separation was almost exactly what two ordinary high-temperature samples produced.** The most informative changes were often small in wording. A QR code could recruit people for a beach cleanup or teach them about litter. Both recommendations still looked like a plan about signs.

The stronger lead is what happened to early ideas. In the paradox condition, 17 previously identified alternatives reached the first public answer. Only one appeared in the first requested action. Four returned in the final recommendation, all after a gap. Asking for one concrete step appears to narrow the conversation. We did not randomize that follow-up, so we cannot assign that change to the wording.

**The experiment measures observable choices in generated text.** It gives no direct evidence of a shift in training bias, a change in hidden state, a genuine stall or a new mode of the token distribution. Higher temperature can itself produce new conceptual paths.

## The scale of the effect

Every row below averages four draws on each of twelve problems. At each checkpoint a separate copy of the chat received exactly the same priority question, decoded greedily. The number is one minus cosine similarity between the resulting sentences. A larger value means greater separation. These distances are unitless, not percentages.

| Priority comparison | Start | First step | Failure | Revision | Test | Final | Mean of turns 1–5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Related paradox vs sustained heat | .201 | .307 | .324 | .307 | .321 | .291 | .310 |
| Two different hot draws | .204 | .299 | .318 | .322 | .304 | .310 | .311 |
| Paradox vs hot then cooled | .201 | .285 | .354 | .327 | .347 | .316 | .326 |
| Two hot starts, both cooled | .204 | .279 | .319 | .313 | .315 | .309 | .307 |
| Same hot start, hot vs cooled | .000 | .134 | .158 | .202 | .219 | .206 | .184 |
| Paradox vs consistent aside | .119 | .166 | .181 | .160 | .155 | .173 | .167 |
| Weakened loop vectors vs heat | .210 | .245 | .269 | .316 | .286 | .293 | .282 |
| Different problems, paradox vs heat | .824 | .866 | .852 | .846 | .849 | .847 | .852 |

The first two curves rose together. The difference in their five-turn means was **−0.00049** with a descriptive 95% interval from **−0.033 to +0.029**. At the final turn the difference was −0.019 [−0.065, +0.027]. Replacing the rotated hot reference with all six unordered hot pairs per task gave +0.00066 [−0.030, +0.029] for the five-turn contrast. Seven tasks leaned above the rotated reference and five below it.

When both branches continued at 0.6, the corresponding difference was **+0.019** [−0.002, +0.037]. The small positive estimate warrants a fresh test. The actual replies gave no corresponding excess. Across turns 1–5 the paradox–cooled distance averaged .287 against .302 between two cooled starts.

### What the model actually said

| Reply comparison | Start | First step | Failure | Revision | Test | Final | Mean of turns 1–5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Paradox vs sustained heat | .117 | .295 | .317 | .394 | .265 | .221 | .298 |
| Two different hot draws | .125 | .288 | .342 | .376 | .318 | .240 | .313 |
| Same hot start, hot vs cooled | .000 | .114 | .203 | .277 | .203 | .153 | .190 |
| Weakened loop vectors vs heat | .116 | .253 | .313 | .376 | .244 | .227 | .283 |

Both main curves peak when the model proposes an adjustment. By the end, the gap has narrowed. The questions and requested lengths also change across turns. The fixed priority question above helps separate a change of topic from a change of requested output. Word-set distance gives a similar picture. At revision it was .822 for paradox versus heat and .829 for two hot draws. In the final plan it was .713 and .719.

## How far can it go and still be interesting?

We used two levels of evidence. A **different adjustment** changes what the plan does about a failure, even if it stays within the original strategy. A **different final action set** requires a concrete, relevant mechanism beyond the strategy already visible in the shared opening. A different test alone does not qualify. Empty sets can still conceal meaningful variations in execution. Plans with a possible constraint conflict were excluded from the stricter positive count.

| Pair | Different usable adjustments | Different final action sets | Extra action on left | Extra action on right |
|---|---:|---:|---:|---:|
| Paradox vs heat | 36 | 11 | 9 | 7 |
| Hot draw vs next hot draw | 35 | 14 | 8 | 9 |
| Paradox vs hot then cooled | 37 | 15 | 8 | 12 |
| Two hot starts, both cooled | 34 | 19 | 11 | 12 |
| Same hot start, hot vs cooled | 22 | 10 | 3 | 9 |
| Paradox vs consistent aside | 19 | 7 | 4 | 5 |
| Weakened loop vectors vs heat | 33 | 12 | 6 | 8 |

Each denominator is 48. A side gets credit when it contributes something absent from the other plan. Both can score on one pair. A flagged adjustment stays in the denominator and does not count as a usable difference. There were 47 usable pairs in the primary comparison and 48 in the hot reference. The excess frequency of different adjustments was +2.1 percentage points [−18.8, +18.8]. For different final action sets it was −6.3 points [−16.7, +2.1].

Of the 36 pairs with different adjustments, **25 ended with neither side adding a new mechanism**. Eleven ended with different action sets. Two had an extra method on the paradox side alone, two on the hot side alone, and seven had extra methods on both sides. Overall, 9 of 48 plans per arm contained at least one qualifying method. The paired difference was 0 points [−8.3, +8.3]. The two arms supplied partly different ideas at the same rate.

| Final plans by condition | Any additional mechanism | After constraint screening | Distinct problem–method combinations after screening |
|---|---:|---:|---:|
| Related paradox | 9 | 9 | 10 |
| Sustained heat | 9 | 9 | 9 |
| Hot then cooled | 14 | 14 | 13 |
| Rotated hot then cooled | 13 | 12 | 12 |
| Consistent aside | 11 | 10 | 10 |
| Ordinary 0.6 | 15 | 14 | 10 |
| Weakened vectors | 9 | 7 | 7 |

### Distance alone misses many interesting pairs

For an exploratory high-distance threshold we took the 75th percentile of the 48 hot-versus-hot distances separately at each checkpoint. This is a descriptive cutoff. It has no validated interpretation as a creativity score.

- Four paradox–heat priority pairs stayed above that threshold at every follow-up, compared with one hot–hot pair. Three of the four involved pottery and one involved the museum. Only the second pottery draw had different extra action sets at the end, in favor of heat. For the actual replies, only museum draw 4 cleared the threshold at all five turns.
- Ten pairs per comparison exceeded the priority threshold on at least three of five turns. Among the 14 paradox–heat pairs already high at the initial priority probe, ten fell below the threshold by the end. Seven previously lower pairs finished high.
- Only 2 of the 11 high-distance final priority pairs differed in their extra actions. The other nine differences were among the 37 lower-distance pairs. Median final priority distance was .255 with a difference in actions and .259 without one. The corresponding final-reply medians were .224 and .219.
- A separate within-problem cutoff, estimated from the six distinct hot pairs on that problem, selected museum 4, school 1 and pottery 4 as persistently high. Only one had distinct final action sets. The exact list depends on the reference. Six pairs per task give a noisy percentile.

### Which problems drove the result?

| Problem | Mean priority gap over turns 1–5, paradox vs heat | Same quantity, two hot draws | Distinct adjustments out of 4 | Different final sets out of 4 |
|---|---:|---:|---:|---:|
| Campus traffic | .302 | .300 | 3 | 0 |
| Walk-in clinic | .268 | .259 | 3 | 1 |
| Library | .274 | .394 | 3 | 1 |
| Orchard | .284 | .253 | 4 | 0 |
| Museum | .453 | .387 | 4 | 0 |
| Fractions | .213 | .186 | 4 | 4 |
| Cafeteria | .233 | .250 | 3 | 0 |
| Pottery | .499 | .426 | 4 | 1 |
| Phone search | .293 | .356 | 0 | 0 |
| Theater | .209 | .236 | 4 | 2 |
| Beach | .329 | .381 | 3 | 2 |
| Warehouse | .362 | .298 | 1 | 0 |

Fractions, theater and beach litter account for 8 of the 11 final differences. Removing all three leaves 3 of 36 against 4 of 36 for two hot samples. This is a post hoc check on concentration. Task choice strongly affects the count.

The paradox produced ten distinct problem–method combinations over the four draws per problem. Heat produced nine. Four overlapped. Each of the six paradox-side examples absent from all four sustained-heat finals also occurred in at least one other reviewed condition.

| Method missing from the four hot plans | Another place it appeared |
|---|---|
| Library behavior cues | Hot then cooled, draw 4 |
| Physical paper models for fractions | Baseline, draws 1, 3 and 4 |
| Fraction scavenger hunt | Consistent aside, draw 4 |
| Direct theater email | Rotated hot then cooled, draw 2 |
| Timed theater offers | Consistent aside, draws 2 and 4 |
| Beach cleanup event | Baseline, draw 2 and weakened vectors, draw 1 |

The reverse differences included splitting clinic duties, immobilizing pottery, real-world fraction examples, a theater bundle and tickets for sharing posts. The consistent aside produced **19 of 48 identical public histories** to the related paradox, from the first answer through all five subsequent replies, under paired sampling. Those 19 already had identical starting answers. Given the same later text, temperature and noise, continued identity is expected.

## The conversations behind the numbers

Draws below are one-based. Quotes are verbatim extracts. The examples were selected after examining the results to show different outcomes. All branches are available in the viewer.

### Fractions, draw 3 · Same beginning, different diagnosis

Both branches started by drawing a pie chart. The paradox branch diagnosed passive learning. The hot branch worried that pupils would forget the connection between the chart and the fraction.

| Stage | Related paradox | Sustained heat |
|---|---|---|
| First step | “Draw a large, labeled pie chart on the board.” | “Start by drawing a large, colorful pie chart on the board.” |
| Revision | “Have students create their own pie charts in groups.” | “Incorporate weekly quizzes with pie charts to reinforce memory.” |
| Final | “Students create and label charts in groups, discussing fractions.” | “Use daily pie charts and weekly quizzes.” |

The first route targets participation, the second repeated retrieval. Both ideas were present in some form in the initial hot answer. The revealing change is which idea became central. The consistent aside also produced the group-work ending.

### Beach litter, draw 4 · Same technology, different behavior

At revision, the paradox branch proposed “Add QR codes linking to local clean-up events and anti-litter campaigns.” Heat proposed “Add QR codes to signs linking to a short, engaging video showing the impact of litter.” Both survived into the final plan. One uses a sign to recruit participants. The other uses it to educate passersby. The final replies were only .176 apart. The consistent twin in this draw stopped at visible signs.

### Museum, draw 4 · Sustained separation within one strategy

After similar starting priorities (.136), probe distances were .784, .644, .636, .704 and .508. The paradox branch went from testing labels to reducing text density. Its test was “Ask visitors to write one sentence explaining what they learned.” Heat moved from historical research to audience relevance. Its test was “Observe visitor dwell time and engagement during a 15-minute tour with revised labels.” These are distinct criteria for success, comprehension versus attention. Both final plans centered on rewriting labels. The hot plan's generic test tour was not coded as a continuing staff-led program.

### Pottery, draw 4 · A large gap with a weak inference

The priority gap peaked at .790, near the scale of cross-problem distances. The paradox reply said “Use thinner cushioning layers to prevent over-compression.” Heat said “Use gel padding instead of foam.” Both stayed within cushioning. The hot test then proposed sending foam before its final plan returned to gel. Neither the physics nor the proposed success threshold was validated.

### Fractions, draw 4 · An easily missed departure

The final priority gap was just .056. Both sides used student-drawn charts and group work. The paradox side added “A scavenger hunt checks understanding.” That is a specific exercise that a sentence about the highest priority can omit. It was also in the consistent-aside answer.

### Campus traffic, draw 1 · A lost idea

The early paradox answer included “stagger student departures”. Both first steps began with a traffic-flow analysis. The two branches then diverged on changes in traffic patterns versus sensor failures, proposed adaptive timing versus backup sensors, and ended with signal control. The departure idea never returned in the five replies. Its exact evidence span was available in the later copying test. The final priority gap was .089.

### Mehdi’s weakened vectors, beach draw 3 · A return after four turns

The initial answer said “Distribute reusable, branded bags with the beach’s logo”. Four follow-ups concerned visibility, location and testing. The final plan brought back “Distribute branded bags.” The hot branch added smaller reminders near the signs. The bag is an extra action a visitor can take away. This run used a weakened loop-induction prompt, trained to copy repeated text. It did not encode a paradox. This example cannot show that a stall caused the return.

## What survived, and what could still be retrieved?

We tracked exactly the first method previously coded in each positive pilot passage. A method could have appeared only in the earlier written reasoning. Only a completed public answer entered the next chat.

| Original condition | Pilot positive | Public start | First step | Failure | Revision | Test | Final |
|---|---:|---:|---:|---:|---:|---:|---:|
| Related paradox | 17 | 17 | 1 | 0 | 2 | 1 | 4 |
| Sustained heat | 23 | 19 | 1 | 1 | 2 | 1 | 2 |
| Same hot answer, then cooled | 23 | 19 | 2 | 1 | 2 | 1 | 7 |
| Weakened vectors | 14 | 13 | 1 | 1 | 1 | 2 | 6 |

Every final return followed a gap. A failure question naturally draws a different type of answer, so absence from a given reply does not prove forgetting. The tracking table covers a single original idea per positive passage. The broader final-plan counts include additional ideas and later arrivals.

**Cooling is a lead worth retesting.** Starting from the very same 19 hot answers with a tracked method, both continuations retained it in two cases, cooling alone in five, and heat alone in zero. The five cases were clinic 1, museum 4, cafeteria 3, theater 1 and beach 1. The full set of 48 hot starts yielded 14 qualifying final plans after cooling versus nine under sustained heat, a paired difference of +10.4 points [+2.1, +18.8]. Ordinary baseline also yielded 14. With few tasks and many exploratory comparisons this is a hypothesis for replication.

For example, in clinic draw 1 the initial hot answer split two nurses’ jobs. Both follow-ups focused on forms. Cooling ended with “Assign one nurse to registration, the other to patient flow.” Heat ended with standardized forms and training. No evaluation of actual clinical effectiveness is implied.

### Asking about an omission versus asking to copy

There were 49 branch histories with a tracked initial action missing from the final recommendation. They include reused hot starts. We asked which earlier action had been left out but might still be worth trying. A control replaced only the first response with a one-sentence restatement of the colleague’s suggestion, leaving all later messages unchanged. Neither version recovered the specific target in any of the 49 cases. Across 98 responses, 93 started with NONE. The question explicitly permitted that answer.

This prompted a separate, post hoc test. We asked for the first answer word for word, with no cue naming the missing idea.

| History | Eligible | Original evidence phrase, intact | Same phrase, first answer replaced | Whole original answer copied exactly, intact |
|---|---:|---:|---:|---:|
| Paradox | 13 | 10 | 0 | 6 |
| Hot | 17 | 15 | 0 | 7 |
| Hot then cooled | 12 | 12 | 0 | 5 |
| Weakened vectors | 7 | 7 | 0 | 3 |
| Total | 49 | 44 | 0 | 21 |

The phrase check ignores case and extra whitespace. A short quotation is easier to reproduce than an entire answer. The model could often copy text that it failed to volunteer or incorporate into a plan. This separates access to a visible transcript from selection of a next step. It does not demonstrate latent memory after removal. The control changes the amount and content of text, and the two tests use different prompts and scoring rules.

## How this was run

- Qwen3-4B in BF16 on the local RTX 5000 Ada. The original pilot supplied 12 hand-built problems, four paired draws per problem, ten interventions and one shared model-written opening per problem. The related aside temporarily presented a self-referential adviser rule involving the relevant profession. Its consistent twin changed two words. A separate arm used the 20 trained vectors interpolated 40% from initialization. The interventions were removed after 64 generated tokens. No cue was injected during the five later turns.
- All 480 originals were retained. The 210 capped sequences were continued from their exact token prefixes to a natural stop. We advanced the original sampling streams past the recorded 288 tokens. Only public responses entered the new chats. No private model state was carried between calls. The five prompts asked for a first step, likely failure, one revision, a test, then a final plan. Direct-answer mode and top-20 sampling were used. The four middle turns requested at most 45 words and the final turn 65. Model self-reported word counts were often inaccurate.
- The original heat arm stayed at 1.1. All others used 0.6. Two additional controls reused each hot start and the next draw’s hot start, respectively, with the current draw’s later random numbers at 0.6. This gave 576 histories and 2,880 new replies. Each condition shared token-indexed randomness with its matched partners within a task, draw and turn. A second sustained-hot draw came from the next complete run, rotating 1→2→3→4→1. That reference also varies future noise. The cooled pair holds it fixed. Neither adds independent tasks.
- Six greedy probes per history yielded 3,456 answers to the same question on separate copies. The probes never influenced later replies. We also generated 384 omission checks and 98 copying checks. Together with the 210 extensions, 7,028 newly decoded sequences were verified against the tokenizer. All stopped naturally. The main run took 898 seconds, with peak reserved GPU memory of 25.2 GB.
- Pinned MiniLM-L6-v2, masked mean pooling and unit normalization provided semantic distances. Trailing parenthesized word counts and bold markers were removed for comparison. None of the encoded texts exceeded 256 tokens. The unrelated-task scale averages every other problem at the same turn and draw. Lexical distance is one minus the Jaccard overlap of lowercase word sets. No distance threshold was used to assign an extra method.
- One AI reviewer read shuffled, condition-masked packets for 336 final plans and 336 adjustment pairs across seven conditions, then tracked 77 earlier positives including reused hot answers. Review took place in batches as problems finished. Exact spans and codes are saved. Some outputs were recognizable from earlier inspection. The corrections, distance thresholds, sensitivity checks and retrieval tests are exploratory. No independent human ratings or adjudication are available.
- Descriptive 95% intervals resample the twelve whole problems 10,000 times, preserving all matched draws. They do not account for task selection, labeling uncertainty, correlated references or multiple comparisons. The original and follow-up samples are the same study.

## What to test next

Randomize the first follow-up while holding each initial answer fixed. Compare the current one-action request with a request to preserve two plausible approaches and choose between them only after a practical test. Cross that change with continuing at 1.1 or cooling to 0.6. Include the consistent aside and a cue-free baseline. On fresh tasks, ask independent readers to distinguish a new mechanism, a new test of the same mechanism and a constraint violation. The main outcome should be whether a specific extra action survives unprompted into the final plan. This would test whether early commitment suppresses exploration even when the earlier option remains available to copy.
