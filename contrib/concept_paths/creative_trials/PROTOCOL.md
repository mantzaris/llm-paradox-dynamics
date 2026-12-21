# Comparing new ideas at a fixed sampling budget

This is a local exploratory experiment on one frozen Qwen3-4B checkpoint. The aim is to find different approaches that retain an intelligible link to the same task. Track relevance and novelty separately. No answer key or comparison to a single preferred solution enters the study.

## Free responses

Use NoveltyBench curated rows 15 to 18, then four new prompts per group for alternative uses, consequences, connections and testable hypotheses. Append a common request for one short idea. Do not compare with published leaderboard scores. The four source prompts, inclusion choices and the initial idea for each prompt are fixed before generating the branches. Use a short sample of Qwen’s own thinking and supply the same explicit starting idea to all conditions for that task. This controlled fixation is deliberately visible to the model.

Draw ten answers per problem per setting, including an independently seeded 1.1 pool for novelty comparisons. Pair vocabulary-indexed random draws across the other settings. For 40 additional thinking tokens intervene with the specified cue, then drop all inserts, keep those tokens and close thinking. Generate at most 64 answer tokens. Heat at 1.1 stays in effect through the answer. The 1.5 pulse ends with the cue. Include the comparison whose top-20 token entropy tracks tension 4× on the favorable cue’s own evolving history, and a positive-direction contrast at 4×. The injected text and thinking are never scored as answers.

For each prompt report how many distinct relevant ideas ten attempts contain and how many also differ from all ten independent heat references. Use normalized MiniLM sentence vectors and deterministic complete-link clusters at cosine similarity 0.75 with sensitivity at 0.65 and 0.85. Count a cluster as new only if no member matches a reference at that cutoff. Also report unfiltered diversity and distance, plus a blinded relevance check on the proposed idea. These proxies can mistake paraphrase for a change of mechanism. Inspect matched examples. The independent reference has no novelty score against itself.

## Executable comparison

Generate fresh construction problems with an explicit inventory, multiple possible causal chains and a mechanism that can be removed. Keep the answer format and simulator shared across arms. Distinguish unique mechanisms from unique textual descriptions. Use a separate heated reference pool for each inventory. Count and compare structurally distinct mechanisms after excluding the default path. Report structural coverage and distance directly. The simulator checks the declared connections, without evaluating real engineering designs. Freeze the inventory generator and analysis choices before that batch.

## Inference

Report paired differences with 95% descriptive percentile intervals from 10,000 resamples of whole problems. The task is the sampling unit. Keep blocked and unblocked versions together. Report all conditions, including the risk wording, explicit switch instruction and the 40% interpolation of Mehdi’s fitted vectors. Main comparisons are task-linked amplification at 4× and 8× versus sustained heat and the favorable cue. The same number of samples and generated steps does not imply the same computation. Guided decoding requires an additional reference context.
