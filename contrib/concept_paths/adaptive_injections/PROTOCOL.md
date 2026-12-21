# Adaptive injection at a repeated idea

Local prospective pilot, 19 December 2026. Frozen with the generation code before the first answer. This is an internal design record without external registration.

## Design and decision

Use twelve fresh questions, six about topics and six about plausible unintended effects. For each, cross two specified starting ideas and two draws. Run ten policies for twelve rounds. At each round reconstruct the same native opening, assigned idea, and all of that path's final answers, including failures. Mark the most recent one as current. No policy sees annotations or instructions to avoid repetition.

Embed the latest answer with frozen all-MiniLM-L6-v2, mean-pool nonpadding states and normalize. Flag it as a repeat if the largest cosine against any earlier answer or the starting idea meets the cutoff. Round one is unassisted on all responsive policies. Use the alarm only in the next round. Compute it for every answer even if incoherent. No future answers, reference solution or reader categories enter the decision.

Use the earlier eight-round archive for calibration only. For the first answer versus a short anchor and for all later answers separately, classify a usable answer as repeated if its reader topic has appeared, including recognizable weak mentions and the anchor. Search 0.40 to 0.95 in 0.05 steps for the best mean of sensitivity and specificity, ties to the higher cutoff. This sets 0.45 for the first answer and 0.85 thereafter. Keep these values even if the detector transfers poorly.

## Policies

1. Adaptive paradox at each signal, allowing consecutive pulses.
2. Repeated paradox every round from round one.
3. Replay the other adaptive paradox draw's schedule on the same question and start, swapping both ways. Counts and timing match in aggregate by question and start. This controls dose with imperfect separation if both draws trigger together.
4. Adaptive paradox with a mandatory single off-round after each pulse. Still require a fresh signal to fire again.
5. Adaptive amplified risk with the same detector.
6. Amplified risk every round.
7. Adaptive risk with *because*, changing one framing word relative to paradox.
8. Heat only on an alarm.
9. Heat every round.
10. Unassisted throughout.

At each real adaptive paradox pulse generate a second continuation with the cue disabled at the same history, same vocabulary races and ordinary temperature. Keep this branch out of subsequent history. Compare immediate discoveries, including at later pulses. This is a local contrast conditional on the policy's visits. The two complete adaptive and unassisted paths give the longer-run contrast.

Use the previous Qwen3-4B setup and Mehdi's onset assembly. Ordinary temperature 0.6 or heat 1.5 for 40 intermediate tokens. The contrastive contexts say the goal gets harder versus easier because (risk control uses while) the current approach works well. Use easier logits plus eight times the difference at 0.6. Remove the insert, retain the 40 tokens and sample a short answer at 1.1 up to 28 tokens. Use top 20 throughout. Pair exponential races by token ID for each question, start, draw and round. Share identical inputs and actions within a draw directly. Each round has the same answer budget. Count extra contrast branches separately.

## Scoring and comparisons

Shuffle and deduplicate final answers per question, including immediate controls. Hide policy, start, history, time and detector state from one AI reader. Assign one primary idea or mechanism per answer, grouping paraphrases and minor variants. Require an intelligible, relevant, specific proposal or plausible causal connection. Mark weak identifiable answers with ? and unusable answers x. No accuracy score. An earlier recognizable mention blocks later novelty even if weak. The supplied start counts as already seen. Mark the other possible start as ordinary unless doing the sensitivity check. Fix broader groupings before reading results.

Primary outcomes are sensible first visits per path over twelve rounds and first visits in rounds 9–12. Report paths with any late addition, intermediate rounds 5–8, the discovery curve, repeat versus return, usable share, dose, and token entropy in bits. Check with coarser topics, excluding either supplied idea, and by question type. Compare adaptive paradox to every-round paradox, yoked timing, risk and heat. Also show its first pulse and later pulses versus their own no-cue forks. Audit agreement of signals and reader-defined repetition. Report paired unadjusted percentile intervals by resampling the twelve whole questions 10,000 times, preserving all starts, draws, policy pairings and time. Treat all results as exploratory. A high immediate switch rate alone cannot establish sustained discovery or a paradox-specific effect.
