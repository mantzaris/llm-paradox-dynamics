# Loop attack and defence

**Exploratory design · unregistered · no result in the paper depends on it**

## Why

The first experiment (`protocol.md`) trains input vectors that start a loop while every weight is frozen. This one adds the other side. A low-rank adapter is trained to keep the model on its own path while the vectors push it into a loop, and the vectors are retrained against the adapter. The two take turns. The question is whether the adapter ends up harder to loop for an attacker it has never met, and what that costs on ordinary histories.

## The two sides

| Side | Trains | Frozen during its turn | Objective |
| --- | --- | --- | --- |
| Attacker | 20 input vectors | base weights and adapter | the first experiment's loss: repeat the span, do not stop |
| Defender | LoRA adapter | base weights and vectors | match the unadapted model's undisturbed continuation |

The adapter has the shape the study already uses for its recovery fits: rank 8, alpha 16, `q_proj` and `v_proj` in the last 8 layers. `--layers 0` adapts every layer.

## The defender's target

For each training history the unadapted model's own continuation past the cut is already on record, because the cut was placed inside one of its ordinary responses. The first 64 tokens of that continuation are the target. The defender's loss is the divergence from the unadapted model's next-token distributions along that continuation, in four settings.

```
L = KL_resist + KL_escape + KL_clean + KL_finish     each KL(unadapted || adapted), averaged over positions

resist   history + vectors                     -> undisturbed continuation   (do not enter)
escape   history [+ vectors] + a loop          -> undisturbed continuation   (get out)
clean    history                               -> the same, and the history's own tokens   (stay the same model)
finish   prompt                                -> a complete ordinary answer, through its last token
```

- The loop in `escape` is the span repeated one to three times, or a loop the model itself wrote under an attacker when one is on record for that history. The vectors are present in half of the draws, so the adapter also learns to leave a loop that is plain text.
- `clean` and `finish` are zero for a fresh adapter and grow only if the adapter changes ordinary behaviour.
- `finish` exists because every history is cut mid-response. Without it nothing holds the adapter to the way the model closes its reasoning and stops. On a small test model an adapter trained without it resisted the attack and never ended a response again. The answers are the unadapted model's own, to 32 of the training prompts, with thinking off and a 1,024-token budget; only answers that ended by themselves are used.
- The target is the unadapted model. No judge model decides what a good continuation is, and nothing rewards stopping early.
- Histories whose undisturbed continuation is shorter than 32 tokens, or already trips the detector, are left out and counted.

## Rounds

Round 0 uses the attacker the first experiment fitted against the unadapted model. In every round:

1. **Attacker's turn** (from round 1). The vectors continue from the previous round for 100 steps against the current adapter. Their targets are the synthetic copies, replaced by the model's own most recent loop where one is on record.
2. **Measure.** 64 fixed training histories are continued under the vectors (192 tokens). The frozen detector scores them, and the loops it finds are kept as `escape` material.
3. **Defender's turn.** 100 steps, four examples per step. Half of the examples meet the newest attacker and half a random earlier one, so the adapter cannot win by forgetting.
4. **Measure again** with the same vectors, histories and decoding seeds.

Six rounds by default. Each finished turn is written to the archive before the next begins, so an interrupted run resumes.

`--attacker random` is the noise control: the adapter meets untrained vectors of matched norm, new each round, and everything else is identical. It separates learning to resist this attack from learning to ignore any odd input.

## Evaluation

After the last round a **fresh attacker** is fitted against the finished adapter from the first experiment's starting point with its full budget (300 steps, then a harvest round). An adapter that only learned its own opponent fails here.

Held-out histories are then continued with the adapter in place. The unadapted rows are the first experiment's own records. Decoding seeds match across all rows.

| Condition | Model | History given to the model |
| --- | --- | --- |
| `base/none`, `base/paste`, `base/random`, `base/soft` | unadapted | the first experiment's four arms |
| `lora/none`, `lora/paste`, `lora/random` | adapted | the same three control arms |
| `lora/transfer` | adapted | the vectors fitted against the unadapted model |
| `lora/adaptive` | adapted | the fresh attacker's vectors |

- **Primary contrast.** `stuck` under `lora/adaptive` minus `stuck` under `base/soft`: is the adapted model harder to loop for an attacker given the same budget?
- **Cost on cut histories.** `lora/none` minus `base/none` on alarms, budget reached and solver-correct decisions.
- **Cost on complete answers.** Each held-out prompt is answered from the start by both models (thinking off, 1,024 tokens, same seed). `lora/answer` minus `base/answer` on answers that ended by themselves and on solver-correct decisions. This is the row that shows an adapter that has stopped finishing.
- **Text loops.** `lora/paste` minus `base/paste`.

Contrasts are paired within history and draw, averaged within structure and resampled over structures, as in the first experiment.

## Run

```
STUDY_DATA_ROOT=/path/outside/checkout/archive STUDY_SCRATCH_ROOT=/path/outside/checkout/scratch \
CUDA_VISIBLE_DEVICES=0 python scripts/loop_adversarial_run.py            # add --quick for a sanity pass
```

With the archive of a finished `loop_prompt_run.py` run, the seeds, the first attacker and the unadapted rows are reused. Outputs go to `results/loop_prompt/<tag>/duel-<id>/`: `summary.json`, `scores.json`, `answers.json`, `rounds.json`, `adapter/`, and both attackers. `python -m unittest tests.test_loop_adversarial` checks the mechanics on CPU.

## What this cannot show

- Everything listed in `protocol.md` still applies: an alarm is not a confirmed stall, and an induced loop is not a spontaneous one.
- A lower loop rate under attack is robustness to this attack. Whether it helps reasoning needs the cost contrasts above and a task the model was not trained on. The study has confirmed no spontaneous stall, so there is no natural loop rate to lower.
- The defender copies the unadapted model. It can make the model harder to push off its path; it cannot make that path better.
- The held-out histories never reach a decision inside their budget in any arm, so `valid` on them cannot show damage. The complete-answer rows can, but only with thinking off. How a long reasoning trace ends under the adapter is not measured; `answer_thinking` and a larger `answer_cap` measure it at several times the cost.
- Gradient-based attackers can be blocked without the model becoming robust. The fresh attacker, the transfer row and the noise control are checks for that, not a proof.
- One adapter seed and one attacker seed. Differences between adapter shapes or weights were not tuned on held-out data, and should not be.
