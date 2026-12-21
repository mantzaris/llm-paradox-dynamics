# Novelty instructions and four recurring paradoxes

Local exploratory protocol fixed before this run on 20 December 2026. The earlier study suggested cycling on the same questions, so this is an independent set of generation draws on familiar tasks. It is not an independent task replication.

## Question and design

Does the combination add sensible, previously unseen causal mechanisms in rounds 9–12 and on paths that have already made discoveries? Use the twelve causal questions in the direction-switching study, the two supplied starts and two new draws per start (stream indices 2 and 3). Keep each question's common pre-existing opening fixed across conditions. Preserve the entire answer history, including weak answers, and regenerate the next 40 intermediate tokens on each turn. The observed unit is a short, public proposal. Nothing is scored for accuracy or return to a reference solution.

Keep the original request for one plausible mechanism in at most twelve words. From the first round, append the same sentence to the user prompt in all instructed conditions.

> Use a different causal mechanism from every idea listed so far, including the current idea.

The four directions are the first four entries of the previous study's seeded order for this task, starting idea and draw. The first direction is balanced over the 48 assignments. Cycle 1, 2, 3, 4, 1 and so forth. For the primary policy advance only on repetition alarms. The first alarm can occur after the first proposed answer, when similarity to the short starting idea is at least 0.45. From the second answer on, trigger at a maximum cosine of 0.85 to the start or any earlier answer using the frozen all-MiniLM-L6-v2 encoder. Every policy uses its own history. Disallow any influence from the reader's labels on generation.

## Ten policies

1. Instruction plus four paradoxes advancing on alarms. This is the primary policy.
2. Instruction alone at ordinary sampling settings. This is the primary comparator.
3. Instruction plus amplified risk, cycling the same four benefits on alarms.
4. Instruction plus temperature 1.5 on alarms.
5. Instruction plus one fixed paradox on alarms. Use the initial benefit throughout.
6. Instruction plus four paradoxes on every round, for three complete passes.
7. Instruction plus the same four risks on every round.
8. Instruction plus temperature 1.5 on every round.
9. Four paradoxes on alarms without the novelty instruction.
10. Ordinary sampling without the novelty instruction.

Guidance uses Mehdi's onset insertion with ordinary text. Contrast harder and easier inside the same context using easier logits plus eight times the harder-minus-easier difference. Use risk with while in place of paradox with because as in the earlier study. Keep the named benefit unchanged between frames. Guided and ordinary intermediate temperature is 0.6. The inserted text is absent when generating the final answer at 1.1 for up to 28 tokens. Use top 20 and common exponential races indexed by vocabulary ID, question, start, draw, round and position. Share identical jobs on the same sampling stream. Record the model revision, cues, seeds, scores, raw token IDs, chosen actions and token entropies.

## Matched visits

On the adaptive paradox path compare the first alarm in rounds 9–12 if one occurs. On the every-round paradox path compare round 9, the beginning of the third pass. At each visit, use exactly the original prefix and draws to try four alternatives. These are instruction alone, the corresponding amplified risk with while, a one-word label change to risk keeping because, and temperature 1.5. Only the original answer enters later context. The first adaptive alarm across instructed policies is already common and can be compared without a fork. Distinguish these local comparisons from full-policy contrasts after paths diverge.

## Reading and analysis

Carry forward the earlier codes for matching texts on the same question. Shuffle and deduplicate all remaining proposals, including alternatives, by question. An AI reader codes one principal mechanism with arm, round, history, start assignment and cue hidden. Credit an intelligible, task-relevant causal link. Neither a paraphrase nor a return after another idea earns a second discovery. A recognizable weak idea earns no discovery and blocks later discovery credit. An unclassifiable answer receives x. The assigned starting idea is already known. Freeze ratings before inspecting treatment results.

Primary endpoint is sensible first visits per path in rounds 9–12. Report overall and late sensible shares and counts in rounds 1–4, 5–8 and 9–12. Measure paths with discoveries in all three windows, discoveries before and during the last window, and paths with a late discovery and at least three sensible final-window answers. Also report cumulative coverage, returns, text repeats, numbers of pulses, paths reaching a fifth pulse, intermediate and final token entropy and matched late visits. Check broader mechanism groups, excluding both starts, the twelve-word budget, three-word cue overlap and accepting weak mentions. Estimate variation with paired 95% percentile intervals from 10,000 resamples of entire questions, retaining starts and draws. The primary contrast is adaptive cycling with the instruction minus instruction alone. Compare that difference with its counterpart without the instruction. The other conditions and identical-history comparisons are secondary and intervals are unadjusted. Report examples of successful and unsuccessful exploration and limitations of one model, reader and task set.
