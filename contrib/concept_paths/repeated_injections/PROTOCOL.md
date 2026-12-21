# Repeated interruptions and the supply of new ideas

This local exploratory protocol is fixed before generation. The previous one-step study motivated the test. This is a new run on its twelve open questions with a shorter response format, no external registration and no new held-out questions.

## Unit and intervention

For each question cross two supplied starting themes with two random streams. Follow each of the four paths through eight successive proposals under ten policies. Each new step reconstructs the task, the same native opening, the original starting idea and all previous final proposals in order, with the most recent one marked as current. The generator sees its own history, including any failures. It never sees reader judgments. This tests repeated mid-generation interventions with persistent public ideas, distinct from a continuous hidden reasoning trace. Every policy uses the same question and reply format. No policy receives a destination.

Use the earlier Qwen3-4B runtime with Mehdi’s assembly, top 20, a 40-token intermediate phase and a final answer sampled at 1.1 up to 28 tokens. Inserts are ordinary text removed before the answer. Only the intermediate logits receive guidance or a temperature pulse. Pair independent exponential races by vocabulary index within problem, start, replicate and round across conditions. The different histories are part of the repeated policy effect. Use the exact same first sample for repeated and one-shot paradox.

1. No injection at 0.6.
2. No injection at temperature 1.5.
3. Paradox/because at 8× in every round.
4. Risk/while at 8× in every round.
5. Risk/because at 8× to isolate the framing word at fixed meaning.
6. Paradox/because at 8× once, then no injection at 0.6.
7. No injection with temperature fitted at every step to the paired repeated paradox entropy.
8. Same paradox sentence at ordinary gain, temperature fitted to the same target.
9. Direct instruction to explore a relevant idea outside all previous themes.
10. The same instruction and the amplified paradox together.

Amplification uses easier plus eight times the harder-minus-easier logit difference at temperature 0.6. The two contexts share the evolving token sequence. Adjust scalar temperature by bisection on each matched branch’s own top-20 logits. Allow residuals from ties and finite bounds. Report actual entropy mismatch. Measure intermediate and final conditional token entropy separately. At each step of the amplified trajectory, also compare the guided distribution to the single harder cue at the exact same history. Record a strict change of winning token (exclude tied alternatives), mass on tokens strictly below the ordinary 20th logit, and total variation from the entropy-matched ordinary cue. Positive scalar temperature preserves the order of the fixed logits. These diagnostics show distribution changes, without proving which internal process causes a topic change.

## How to score exploration

Read the final proposals by question with the arm, assigned start, round and path hidden. Shuffle and deduplicate. Code the primary substantive topic. Rewording, superficial format and minor variation stay in the same topic. Require a specific understandable idea fitting the task. No correctness criterion. Mark weak identifiable topics with ? and unusable text with x. Repeated occurrences of the same answer get the same code. Group close topics into families as a conservative check. Record judgments and exact packet hashes. One AI reader is a limitation. Also use a frozen external sentence encoder as a continuous cross-check on wording and semantic distance.

Count a useful discovery once per chain when a sensible topic was never previously proposed, including the assigned starting idea. Recognizable weak mentions also prevent later discovery credit. Count the other possible start as an ordinary topic and repeat the analysis excluding both starts. A step can change topic while revisiting an old one. Separate immediate stays from nonadjacent returns and first visits. Track invalid responses, A–B–A reversals and A–B–A–B alternation on contiguous useful states. Use a strict adjacent switch only when the preceding proposal is usable. Show pooled coverage, the running discovery curve, the first step, early and late additions and the share with no new idea in rounds 5–8. Estimate trajectory topic entropy from the empirical shares of usable proposals, omitting the supplied start. This finite-sample summary has a three-bit ceiling and does not estimate the full language model distribution.

The primary outcome is mean new sensible topics per eight-step chain. The second is additions in rounds 5–8. Compare repeated paradox to one-shot, high temperature, amplified risk and matched temperature. Test the matched word control and whether explicit avoidance adds value. For a persistent advantage look for additional late discoveries and cumulative gains. A large first jump alone is insufficient. Report paired 95% percentile intervals from 10,000 whole-question bootstrap resamples, retaining starts, repeats, time and conditions together. All intervals are descriptive and unadjusted. Compare intermediate entropy, answer entropy, switching and discovery by round. Keep interpretation within these questions and the observed horizon. No global novelty or lasting reset is inferred.
