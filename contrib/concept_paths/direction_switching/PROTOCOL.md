# Switching causal direction at a repeated proposal

Local exploratory design frozen before sampling. No external registration. Use the earlier repetition study’s six causal questions and six new causal questions, with two supplied starts and two fresh draws per question. Follow each path for twelve short answers. Keep the original start and all earlier proposals, including weak ones, visible in the history. Use one common native opening per question. All policies see the same task. Only the final proposals are fed into later rounds. The score concerns sensible exploration, with no answer key.

## Online controller

Use the preceding study’s all-MiniLM-L6-v2 detector on CPU. The first answer triggers the next round at cosine similarity of at least 0.45 to the short anchor. Thereafter compare the latest answer to every earlier one and the anchor, using a maximum cosine of at least 0.85. No adaptive policy fires on round 1. Consecutive pulses are allowed. Frozen sentence vectors measure both repetition and direction coverage. For each of the twelve benefit phrases in design_direction.py take the highest cosine to any answer so far or the starting idea. The smallest such value indicates the least represented direction. This is a proxy for similarity, not a judgment about the best explanation.

Assign the first direction in advance, four times per direction across all 48 paths. Within each assignment create a seeded permutation of the other eleven directions. Dynamic paradox uses the assigned direction on the first alarm and the least represented unused benefit at each subsequent alarm. Break ties by permutation order. The candidate pool suffices for all eleven possible pulses. Directions are abstract potential benefits. They supply semantic content but no task-specific answer.

## Comparisons

1. Switch paradox direction by coverage at each alarm.
2. Keep using the original paradox direction at each alarm.
3. Change paradox direction in the predetermined shuffled order on each alarm, without replacement.
4. Cycle through only the first four directions of that order on alarms.
5. Switch amplified risk direction by the same coverage algorithm on its own path.
6. Keep amplified risk on the original direction at every alarm.
7. Use the previous generic paradox about the current approach on alarms.
8. Apply temperature 1.5 without an insert on alarms.
9. Use the generic amplified paradox every round from the start.
10. Use temperature 1.5 every round from the start.

Use frozen Qwen3-4B with Mehdi’s onset assembly. For 40 intermediate tokens the contrasting contexts contain the same text except harder versus easier. Use easier logits plus eight times the harder-minus-easier difference at 0.6, sharing the sampled tokens across the contexts. The paradox states that the goal gets harder because of the named benefit. Risk uses risk and while. Unassisted rounds use 0.6. Remove the cue, retain the intermediate tokens and sample the final answer at 1.1 for up to 28 tokens. Use top 20 throughout. Pair exponential races by vocabulary ID, problem, start, draw and round. Share identical jobs within a draw. Histories may diverge, so the ten policies need not use equal doses.

## Identical-history comparisons

On the switching paradox path, intervene at its first actual change of direction and its first direction change in rounds 9–12. If they coincide count the event once in the archive. For each such visit branch from the exact same prefix and stream with six alternatives. Hold the preceding direction under amplified paradox, apply risk with while to the new direction, change only paradox to risk keeping because, use heat, supply only the benefit without amplification, or omit intervention. Advance only the actual path. Report eligibility and the first and late contrasts separately. This test directly controls the timing and number of pulses for each local switch. The long-run comparisons measure complete policies.

## Reading and inference

Use the previous experiment's reader judgments for exact shared texts on the old questions. Shuffle and deduplicate other outputs, including matched branches, by question. One AI reader marks the principal mechanism with arm, start, position, history and cue hidden. Require a specific intelligible link to the outcome. Rewording is not a new mechanism. Mark weak recognizable mentions with ? and unusable answers with x. A weak recognizable mention prevents later discovery credit. Freeze broader topic merges before inspecting treatment outcomes.

The primary comparison is switching versus holding the assigned direction. Primary outcome is the count of new sensible mechanisms in rounds 9–12 relative to all earlier answers and the start. Also report total discoveries per path, fraction with late discoveries, paths discovering in all three four-round windows, usable fraction, interventions, stays, returns, and intermediate and answer entropy. Compare with shuffled and four-direction schedules, amplified risk and heat. Separate prior and fresh questions. Check broader coding, removing both starts, accepting weak answers and enforcing the requested twelve-word limit. Report local choice contrasts at matched histories and compare the probability of a discovery and the share usable. Use paired 95% percentile intervals from 10,000 whole-question resamples. Preserve all starts, draws, rounds and controls in each sampled question. Intervals are descriptive and unadjusted. Report the limitations of one reader, one model, a short horizon, a finite cue library, and the detector. A one-time switch cannot establish sustained discovery.
