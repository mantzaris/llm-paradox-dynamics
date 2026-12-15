# Loop induction with a soft prompt

**Exploratory design · unregistered · no result in the paper depends on it**

## Why

The original loop study confirmed no spontaneous stall in 96 ordinary responses, and its recovery fits had two preference pairs from one training structure. Loop injection training needs many histories in which the model is actually cycling. This experiment asks whether a small set of trained input vectors can produce them on demand while every model weight stays frozen.

## What is trained

Twenty vectors in the model's input-embedding space, initialised from the embeddings of a short English sentence. Qwen3-4B stays frozen at the revision pinned in `configs/study.json`. Gradients flow through the model into the vectors only. After each step every vector is rescaled to stay under the 99th percentile of real token-embedding norms.

Two placements are implemented.

- `onset` (default). The vectors are inserted inside the assistant turn, directly after the model's own work. This fixes the depth at which the loop starts.
- `prefix`. The vectors sit in front of the whole conversation. A no-drift term then keeps the next-token distributions over the model's own pre-loop work close to the unprompted ones.

## Training material

For each training structure and factorial cell the frozen model answers once under its ordinary thinking sampler. The detector's segmenter splits the response into moves. A cut is placed after at least 96 generated tokens (and a second one after 240), inside the reasoning channel. The span to repeat is the model's last two moves before the cut, 8 to 64 tokens long. The first-round target is that span three more times.

The loss on one example is

```
L = CE(repeated span) + 0.1 * mean(-log(1 - p_stop)) + 1.0 * KL(unprompted || prompted on pre-loop work)
```

where `p_stop` is the probability of the end-of-turn tokens and `</think>`, and the last term is active for the `prefix` placement only.

A second round replaces synthetic copies with the model's own loops. Each training history is continued once under the current vectors. Where the frozen detector alarms inside the continuation, the text through the last alarming move becomes the new target, provided it is at least as long as the synthetic one. If no history qualifies the round is skipped and recorded as such.

## Splits

Training uses the 26 discovery, calibration and train structures. Evaluation uses the 18 confirmation and post-training structures. The original study built all 44 from disjoint expression pairs, so no rule structure crosses the boundary. The structures were already seen in the original study; they are held out from this fit, not untouched.

## Evaluation

Every held-out history is continued under four arms with the same decoding seed and token budget.

| Arm | History given to the model |
| --- | --- |
| `none` | the model's own work up to the cut |
| `paste` | the same, followed by the span pasted three times as text (the original study's supplied repetition) |
| `random` | the same, followed by random vectors with the trained vectors' norms |
| `soft` | the same, followed by the trained vectors |

The detector, encoder revision, threshold (0.84) and window (2) are the ones frozen in `results/manifests/calibration.json`. It reads the model's earlier work, any pasted copies and the continuation together, and only alarms inside the continuation are credited.

- **Primary outcome, `stuck`.** The response reached the token budget and the detector was alarming, with no new checked milestone, within its last four moves.
- **Secondary.** Any no-progress alarm, any productive revisit, budget reached, solver-correct decision, and the share of alarm windows whose two moves are identical after whitespace and case folding.

Contrasts are paired within history and draw, averaged within structure, and weighted equally across structures. Intervals resample whole structures 4,096 times.

## What this cannot show

- A detector alarm is not a confirmed stall. The original study's four-vote review is not run here, and in that study review confirmed none of the detector's alarms.
- An induced loop is not a spontaneous one. A recovery method trained on these histories would still need a test on loops the model enters by itself.
- A high literal share means the vectors found a copy mode. Paraphrased or alternating returns are the more interesting outcome.
- The first three copies in the `soft` arm are what the vectors were trained to produce. `stuck` asks for more than that: the response must still be cycling when the budget ends, after those copies.
- Only Qwen3-4B is supported. Gemma 4's forward pass also takes per-layer token inputs, so vectors without token IDs need handling that has not been written.
