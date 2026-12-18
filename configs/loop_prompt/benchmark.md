# Does an adapter change multiple-choice accuracy?

This note describes the benchmark comparison that follows the attack-and-defence run. It is unregistered, like the rest of the loop-prompt work, and no result in the paper depends on it.

## Question

The attack-and-defence run produces an adapter that resists an induced loop. The proposal behind it was that such robustness helps reasoning. The benchmark compares the unadapted model with one or more adapters on the same items, so that any difference in accuracy is a paired difference. A gain is not expected by construction: the adapter is trained to match the unadapted model, so it can help only where that model loops or stalls by itself.

## Items

ARC-Challenge test, WinoGrande validation (`winogrande_xl`) and LogiQA test. `scripts/loop_benchmark_prep.py` turns the three data files into item files and marks a fixed random sample of 400 items per task (seed 20261217) for the generated modes. The dataset revisions and file checksums used for the reported run are in `contrib/loop_prompt/results/benchmark/inputs.json`.

## Scoring

Likelihood scoring uses every item. Each option is scored by its summed log-probability as a continuation of the question in plain text, with no chat template, in the request formats that the lm-evaluation-harness uses for these tasks. The prediction is the highest-scoring option.

Generated scoring uses the sampled items. The question and lettered options are sent as one user turn with thinking on, ending with the instruction to finish with a line of the form `ANSWER: X`. The answer is the last such letter after the reasoning block closes. A trace that reaches the token budget without one counts as wrong. Decoding is either sampling with the study's settings (temperature 0.6, top-p 0.95, top-k 20) or greedy.

Each batch of 16 prompts is generated once with the adapter switched off and once with it on, from the same seed, which is a hash of the task, the mode and the batch position. `--only lora` runs an adapter alone on the same batches and seeds, to pair a further adapter with unadapted rows that already exist.

Every generated trace also gets two repetition measures: the share of its tokens that end a 16-token run seen earlier in the same trace, and whether its last 64 tokens equal the 64 tokens one period earlier for a period of 4 to 192 tokens.

## Analysis

`scripts/loop_benchmark_report.py` pairs the rows of several runs on setting, task and item. A contrast is the mean paired difference with a percentile bootstrap interval over items (10,000 draws) and, for binary measures, an exact two-sided McNemar test. Tasks are reported separately and pooled.

## What was planned and what was added

The comparison planned before any benchmark row existed was generated accuracy with sampling at a 1,024-token budget, pooled over the three tasks, attack-trained adapter against the unadapted model. Likelihood scoring and greedy decoding were planned as secondary.

Three things were added after seeing results. More than 40% of traces were cut off at 1,024 tokens, so a 4,096-token arm was run on the first 144 sampled items of each task. Some traces at that budget ended with a boxed letter instead of the requested line, so a lenient scoring that accepts it is reported beside the strict one. The repetition measures were chosen after reading traces.

## Limits

One model, one sampling seed and one training seed per adapter. Multiple-choice accuracy is a narrow reading of reasoning, and these sets are unrelated to the conflict tasks of the main study. An adapter run alone is compared with unadapted rows generated in an earlier process; the seeds and batches are identical, the process is not.
