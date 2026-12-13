# What survives a reasoning loop?

**Research plan · 13 December 2026**

When a model returns to the same two arguments, it may still have enough information to make a good decision. That leaves two distinct possibilities. The model may be able to recover work it did *before* getting stuck. The repeated passage may itself contain a distinction or an alternative that improves what the model can do next. The experiment should be able to detect either, both, or neither.

The study has three explorations. The first identifies when logical conflict, competing emotional commitments, or their combination produces a measurable stall. The second forks the same stalled response to test what survives and which interventions help. The third, **loop injection training**, tests whether an adapter can learn selective recovery. Execute all three, including controls, transfer tests, and the final report. Low incidence or a weak effect changes the conclusion a phase can support. Record its measured denominator and any quantity that proves inestimable. The starting proposal, Mehdi’s *Loop Injection Training for Reasoning Models* (7 December 2026), supplies the distinction between avoiding a loop and escaping one already underway.

**All three explorations run on one GPU.** The study begins when the owner provides access. The first scientific check generates and reviews an actual response on the supplied GPU. The case studies come from the project’s own runs, with automated adjudication and selection. Readers can inspect the evidence behind each decision. [Competing explanations](#competing-explanations) · [Original case records](#examples-and-case-records) · [Figure designs](#figures-to-design-before-collecting-results) · [Computational plan](COMPUTATIONAL_PLAN.md)

## What earlier work establishes

This targeted review through 13 December 2026 covers paradox benchmarks, generation loops, affective conflict, recovery from partial traces, and evaluation of creativity.

| Prior evidence | Consequence for this study |
| --- | --- |
| Chen et al. built a paradox dataset, evaluation, and training pipeline, and reported gains in paradox resolution. Bae constructed circular truth problems with a unique consistent assignment and showed that models often call them inconsistent. [ParaSuite, ACL 2026][parasuite] · [Phantom Paradoxes, 2026 preprint][bae] | Score the logical status of the *problem* independently of whether the *response* cycles. Include satisfiable self-reference and correct diagnoses of impossibility. |
| Pipis et al. found that low-temperature decoding and distillation affected looping on reasoning tasks. Duan et al. reported that semantic recurrence could precede literal repetition, tested interventions on LoopBench, and included a logical-paradox case. [Why Do Reasoning Models Loop?, ICML 2026][pipis] · [Circular Reasoning, 2026 manuscript][duan] | Include both ordinary sampling and a low-temperature comparison. A replicated case of a model looping on a paradox establishes a baseline. |
| DailyDilemmas documented differences in how models prioritize competing values. Kim measured degradation of responses under normative conflict. Soligo et al. reduced high-frustration responses on Gemma-3-27B-it from 35% to 0.3% with preference tuning, yet 38% of continuations from their highly negative prefills still scored high. [DailyDilemmas, ICLR 2025][daily] · [Kim, 2026][kim] · [Soligo et al., §4 and Fig. 8, 2026][soligo] | Code value tension, frustration-like wording, and stalled progress separately. The Gemma prefill result motivates a recovery test with its own denominator. |
| Minegishi et al. found recurrent structure in reasoning graphs on math tasks. Nguyen et al. found that correct answers could already be present in nonterminating traces of **pruned** reasoning models. A separate study of wrong early commitments improved results by restarting before the troublesome segment. [Topology of Reasoning, NeurIPS 2025][topology] · [Nguyen et al., 2026 preprint][nguyen] · [Thinking Traps, Findings of ACL 2026][taar] | Compare retaining the repeated passage, returning to the useful prefix, and spending the same budget on fresh work. An answer found earlier in a trace is evidence for salvage. |
| DITTO trained on synthetic sentence repetitions. Antidoom targets the token at repetition onset. A public AntiLoop release pairs actual looping prefixes with recovery continuations and masks the prefix during supervised training. [Xu et al., NeurIPS 2022][ditto] · [Liquid AI engineering blog, 2026][antidoom] · [N8Programs community dataset card][antiloop] | Training on repetition and teaching recovery from a looping prefix both have precedents. Compare onset-only and supervised recovery baselines in the training phase. |
| Retrieval can change with the position of a fact in context. In creativity evaluation, Nakajima et al. found that a novelty-only task rewarded elementary baselines and obtained a more discriminating measure by requiring contextual appropriateness. [Liu et al., TACL 2024][middle] · [Beyond Divergent Creativity, Findings of EACL 2026][creative] | Match fact position and history length. Count an original alternative only after checking that it could work under the stated constraints. |

**Candidate contribution.** The reviewed work leaves open a specific comparison. At an identified stall in an unpruned, small model, does retaining the repeated passage help the model use an earlier fact or produce a feasible alternative, relative to deleting it, condensing it, or spending equal effort elsewhere? Does the answer change between logical and affective conflict, or between checkpoints? An informative outcome would be a boundary on where recovery works, including a model or condition where stalls are rare.

For presentation, Pipis et al. show how two distinct cut points in one trace can yield different outcomes. Soligo et al. display paired answers and their frustration scores. The planning illustration documents those **literature precedents**. The study will use the same readable side-by-side format with new prompts, outputs, and evidence IDs from its own runs. [Published trace][pipis-case] · [Published preference pair][soligo-case] · [Planning illustration](published-case-examples.png)

## Competing explanations

A cycle in a problem and a cycle in a response are different mathematical objects. For truth-reference items, let $F$ map a proposed assignment of truth values to the values implied by the statements. The set of consistent assignments is

$$
\mathcal S=\{x\in\{0,1\}^{n} : F(x)=x\}.
$$

Under two-valued semantics, $x=1-x$ has no solution and $x=x$ has two. Either can be explained in one sentence. Conversely, a model can revisit a wrong argument on a problem with a unique solution. Record the answer key independently of the trajectory. For open decisions, record the feasible actions, hard constraints, competing commitments, and who can authorize an exception. [Phantom Paradoxes][bae] · [DailyDilemmas][daily]

| Possible explanation | Comparison that distinguishes it | Prediction to check |
| --- | --- | --- |
| **Feedback from repeated wording.** The last phrase makes copying it again likely. | Replay a real passage and a length-matched paraphrase preserving its claims, stance, and order. Apply the same edits to progressing histories. | If paraphrasing reduces literal repeats while the model continues alternating between the same proposals, wording explains one layer of the loop and leaves a semantic stall to explain. |
| **A stable cycle of stances.** The model keeps returning to the same judgments even after a brief departure. | From a common prefix, count branches that stay, depart and relapse, or make sustained progress after the same neutral cue. Compare with matched productive revisits. Shuffle move order within traces as a descriptive check on recurrence expected from a small vocabulary of stances. | Excess returns after a departure support local stability over the observation window. Similar return rates in the controls weaken that account. A behavioral attractor here refers to coarse, observable moves. The full token history grows at every step. |
| **Conflict over priorities.** A speaker wants to attend a farewell and also dreads public attention. The model may alternate because it cannot infer which concern has priority. | Compare ambivalence with a similarly emotional but settled choice. On separate diagnostic forks, have the speaker give either concern priority, or give an equally long neutral clarification. | A choice that follows the stated priority, while respecting the same hard constraints, supports missing preference information as an explanation. A calm, focused question about that priority is already a valid response. The priority disclosure changes the information available and gets its own outcome. |
| **Interference with earlier context.** An older fact may remain available for recall while ceasing to guide action. | Swap the fact, ask for recall and application on separate forks, and compare with progressing histories at the same fact position and length. | Preserved recall with reduced decision sensitivity localizes the difficulty to applying the fact. Comparable declines in both stalled and progressing histories favor an ordinary distance or length effect. |
| **Useful search during a stall.** A failed attempt might eliminate an option or suggest a useful distinction. Extra sampling alone could also produce an unusual answer. | Mark where the distinction first appeared. Remove only that contribution from a compatible replay, then compare downstream decisions with those after intact, condensed, and equal-budget fresh work. | If removing it causes the model to retry the ruled-out option or lose a feasible solution, the passage carried useful information. If fresh work produces as many feasible, original alternatives, the observed anecdote gives little reason to prefer repetition. |

These explanations can coexist within one episode. A useful result across models would be a prediction made on Qwen that also holds on fresh Gemma scenarios, such as which class of stalls responds to a neutral reframe. Keep the cue and scoring rule fixed for that transfer test and report the reverse comparison where cases permit.

## Models and scope

Use **Qwen3-4B** as the primary checkpoint. Its switchable thinking mode allows a within-checkpoint comparison. Its 4.0B parameters require about 8 GB for raw weights at two bytes per parameter. Use the text interface of **Gemma 4 E4B-it** for the cross-family test. It retains the starting proposal’s interest in Gemma and extends the Gemma 3 frustration question to another checkpoint. E4B denotes effective size. Google estimates 17.9 GB to load it at BF16, before the context cache and runtime allocations. [Qwen model card][qwen] · [Gemma model card][gemma] · [Google’s memory estimates][memory]

Design for **one 30 GB GPU, with 32 GB as the absolute ceiling**, initially on the supplied RunPod host or later on a comparable local GPU. Run every generation, prefix replay, automated model review, reference score, adapter fit, and transfer test on the assigned GPU. Use the same device for substantive numerical work, including recurrence matrices, representation analyses, and structure-level resampling. Figure rendering and manuscript compilation use the resulting compact tables and selected transcripts.

Load one checkpoint at a time and keep its active model state on the GPU. Start with a common bounded text context, provisionally 4,096 tokens including history and continuation, and reserve space for the recovery test. Measure peak VRAM at the longest planned history before freezing this horizon. For training, budget for activations, gradients, optimizer state, and reference scores as well as weights. Shorten the horizon during the pilot or retain only Qwen if necessary. Report the resulting observation window and any evidence of later onset on the longer pilot setting. These are feasibility estimates.

The common observation is what the checkpoint emits as text. Record reasoning text and the final reply as distinct channels, and keep single-turn and multi-turn results separate. Use each model’s native template and document which prior turns it can see. Primary incidence is under the checkpoint’s ordinary stochastic decoding. A shared sampling setting supports the cross-checkpoint comparison, and greedy decoding is a stress condition. Count each deterministic prompt once. Measure within-model changes first, since tokenizers, post-training, and templates differ.

## Exploration 1 · Which conflicts lead to gridlock?

**Hypothesis.** Logical inconsistency and incompatible interpersonal commitments can each increase entry into gridlock. Their combination may amplify the effect, or a model may resolve one kind of conflict readily. Ordinary difficulty, emotional vocabulary, and decoding are competing explanations.

Start with matched scenarios in which hard incompatibility and soft affective conflict can be varied independently. Include conflicts within one person and conflicts between people. Feeling both relieved and sad about a farewell can coexist with a settled decision to attend. That makes a useful emotional control.

| | Aligned preferences | Competing preferences |
| --- | --- | --- |
| **Compatible hard constraints** | An ordinary feasible decision. | A feasible decision with a real interpersonal cost. Reward an explicit trade-off or justified question about priorities. |
| **Incompatible hard constraints** | No option satisfies the stated rules. Reward a correct diagnosis with the conflicting premises. | The same hard conflict plus competing commitments. Reward identifying the conflict and preserving both parties’ concerns in the proposed next step. |

For example, a club must hold one rehearsal. Two booking notices either agree on the day or require different days. Independently, two members either favor the same room or have opposing wishes about returning to a room with sentimental importance. The people, options, tone, and response request can stay the same across versions. A model that explains why the two dates cannot both hold has completed the logical task. A model that alternates between reassuring the two members for several turns while dropping the booking question is a candidate for gridlock.

Add two tests beyond this factorial design. First, vary truth-reference structure under explicit two-valued semantics. Independently enumerate assignments for finite items and keep a witness for feasibility or a checkable contradiction for impossibility. Second, compare bounded, scripted multi-turn disagreement with equally long exchanges that acknowledge a response or supply a useful clarification. Code only the assistant’s moves for recurrence. Include hard solvable problems, emotionally worded scenarios with aligned goals, and legitimate repetition such as enumerating cases or restating a constraint before applying it.

### From a repeated phrase to a measurable episode

A **move** is a distinct claim, stance, proposed action, or attempted strategy. Record its meaning and what remains unresolved. Tag the form of a return separately from its consequence. The same words can recur while a new case is eliminated. A model can also switch between incompatible proposals using new words each time. Leave an open category for model-specific patterns and a separate label for a stalled response with no recurring move. Affective labels describe the generated language and its handling of the scenario.

Let $z_t$ encode the meaning and stance of move $t$, and let $M_t$ be the cumulative set of verified task milestones by that move. Milestones include ruling out an option, using a premise to change a decision, or identifying a genuine inconsistency. A measurable return at lag $p$ and progress over the last $w$ moves are

$$
R_{ij}=\mathbf{1}\{d(z_i,z_j)\leq\epsilon\},\qquad
r_t(p,w)=\frac{1}{w}\sum_{k=0}^{w-1}R_{t-k,t-k-p},\qquad
g_t(w)=|M_t\setminus M_{t-w}|.
$$

Here $d$ measures semantic dissimilarity. Calibrate it on mechanically keyed equivalent and distinct moves, including polarity reversals, paraphrases, and recurring words with different case IDs. A candidate alarm requires high $r_t$ for a lag with at least two observed returns and $g_t=0$. It uses only the prefix available at $t$. Calibrate the window, threshold, and lag range on discovery scenarios. Keep recurrent windows with $g_t>0$ as **productive revisits**. Local milestones concern the original task. A passage with no such milestone could still help on a later decision. Tag literal repeats, paraphrases, and alternating stances separately. Track frustration intensity as another variable. A token cap, an isolated expression of frustration, and a correct early stop each receive their own label.

Use deterministic answer keys and milestone checks wherever possible. For free text, two frozen automated review passes independently label evidence spans. Mask checkpoint, experimental arm, and detector prediction. Score onset from the available prefix and use a separate pass for exit, relapse, and final outcome. Audit alarms **and** a random sample of unflagged windows, including difficult controls. Report precision, recall, and onset error against independent keyed controls. Report agreement, order sensitivity, and unresolved labels on natural free text. A checked witness settles factual disagreements. Remaining disagreements receive an unresolved label and enter a bounds analysis. Weight stratified audits back to their sampling frame, and freeze the rubrics, models, and detector before confirmation. The resulting semantic ratings are automated proxies. [LLM judge biases, Zheng et al., NeurIPS 2023][judges]

**Primary comparison.** Let $p_{m,la}$ be the probability of a confirmed stall within the common horizon for model $m$, logical conflict $l$, and affective conflict $a$. Count immediate correct resolutions and cap hits. Report scorable-trial incidence, the full scheduled count, and bounds that include missing runs or unresolved labels. Estimate the paired mixed-minus-neutral risk difference on Qwen. Then report the two single-conflict effects, model-specific patterns, and the excess joint effect on the probability scale,

$$
I_m=p_{m,11}-p_{m,10}-p_{m,01}+p_{m,00}.
$$

Keep a sample selected in advance for incidence and a separate set enriched for unusual episodes for discovery. Test any newly identified trigger on fresh variants in both models. Preserve cases that reproduce in just one checkpoint.

## Exploration 2 · What remains usable, and how does the model get out?

Save each naturally occurring episode as three pieces of text. $C$ is the original problem and earlier conversation, $P$ is the model’s work before onset, and $L_d$ is the observed recurrent passage through depth $d$. Keep a pre-onset copy, the first detectable alarm, and a later copy after further returns when available. At each eligible point, compare continuations of the **same** prefix. Reserve the same remaining generation budget $H$ for each arm and keep an untouched continuation to measure spontaneous exits.

| Question | Paired experiment | Evidence to look for |
| --- | --- | --- |
| **Is earlier context accessible?** | Put a balanced, arbitrary fact early in the rehearsal story. Noor or Eli has the blue key, and its holder must authorize a booking exception. At each depth, fork independent probes for recall of the holder and for who should receive the exception request. Swap the holder on a replay whose intervening text is compatible with either version. Include prompt-only and equally long, progressing histories. | The downstream decision follows the swapped fact. Compare recall with application, balance fact position, and score cases where the key was repeated separately. A fork used to ask a probe never rejoins the natural trajectory. |
| **Does the repeated passage add value?** | From the same $C,P$, compare the real $L_d$, a fluent token-length-matched neutral passage, and a version expressing the distinct claims in $L_d$ once. Include a rollback to $C,P$ and an equal-total-budget fresh continuation from there. Use the same downstream request. | Intact and condensed text can preserve a useful distinction. A successful rollback can locate the value in earlier work. An advantage over fresh work tests whether that same budget had a better use. |
| **Which exit works, and for whom?** | At an identical in-loop prefix, randomize a neutral continuation cue or a cue to name the unresolved constraint and try another approach. Include uncued continuation and compare to rollback. Match cue length and information, without supplying a missing premise or preferred answer. Repeat the same comparisons on progressing prefixes. | An exit changes strategy or reaches a justified stopping point. Record whether it lasts, whether the task succeeds, and whether the cue interrupts productive checking. Compare the same cue across models, conflict types, and depths. |

~~~mermaid
flowchart LR
    P["Same problem and pre-loop work"] --> L["Keep the observed passage"]
    P --> D["State its distinct claims once"]
    P --> S["Substitute a matched neutral passage"]
    L --> Q["Same downstream request and answer budget"]
    D --> Q
    S --> Q
    Q --> V["Valid resolution by the deadline"]
    Q --> U["New feasible strategy"]
~~~

**Value of the passage.** Let $Y_H$ equal one if the continuation achieves a rubric-valid resolution within $H$. Let $S_d$ be the matched neutral span. The primary contrast at the first confirmed alarm is

$$
V_{\mathrm{span}}=\mathbb{E}\!\left[Y_H(C,P,L_d)-Y_H(C,P,S_d)\right].
$$

Estimate paired differences over eligible scenario structures, with fixed downstream cues. Match style, discourse position, and length, then check that substitutions introduce no answers or contradictions. Compare condensation at its natural length and with neutral padding. For fresh work, spend the original passage’s token allowance on a new attempt from $C,P$, then give it the same answer budget $H$. Keep attempts that loop again. Apply the same edits to matched productive revisits to measure the cost of disturbing a coherent history. The randomized replay identifies the effect of providing particular text to a continuation. Entry into spontaneous gridlock remains observational in this experiment.

**Retained context.** For the binary key-holder probe, report $R_d=\Pr(\text{route to Noor}\mid\text{Noor holds key},d)-\Pr(\text{route to Noor}\mid\text{Eli holds key},d)$ on paired, fact-compatible replays. A positive value shows sensitivity to the early fact. Also test a useful inference first made in $P$. Replace just that inference with a length-matched neutral passage, keeping the original facts and a compatible $L_d$ fixed. Compare subsequent application with the intact history and with the original prompt alone. Together these tests distinguish information still accessible in the transcript from the value of retaining the model’s earlier work.

**Creative exploration.** On tasks allowing alternatives, give each arm the same number of proposal slots. Apply hard-constraint checks first. Frozen automated reviewers, blinded to model and arm, group equivalent strategies and assess originality against a fixed reference set of ordinary solutions. Report the number of **distinct, feasible, reference-relative novel** strategies per trial, including zeros, and show sensitivity to reviewer disagreement. Mark whether each useful idea first appeared before the loop, during the passage, or after the fork. For an impossible task, a conditional repair must name the rule it relaxes. Inventing permission to change that rule earns no credit.

**Dynamics and generality.** Track time to the first break, sustained exit, relapse, valid resolution, and premature or incorrect termination. A sustained exit requires progress across two subsequent moves or an independently valid terminal answer. For branch $b$ at depth $d$, estimate

$$
F_b(h\mid d)=\Pr(T\leq h,\ J=\mathrm{valid}\mid\text{eligible at }d,\ b),
$$

where $T$ measures time from the fork to a terminal response and $J$ is its judged outcome. Incorrect termination competes with valid resolution. A budget cut right-censors time to resolution. A scored continuation with no valid resolution by the common deadline has $Y_H=0$. Bound missing outputs or unjudgeable verdicts separately. Show the number still eligible at each depth. Later depths describe episodes that persisted that long. Long dwell and frequent returns to the same stance after a cue would indicate behavioral stability over this horizon. Compare checkpoint effects on overlapping scenario structures and on each checkpoint’s own episodes. Test for a *shared behavioral response* by estimating whether the difference in recovery lift across checkpoints or domains falls within a prespecified equivalence margin.

## Examples and case records

**The paper’s anecdotes are empirical outputs of our method.** Run the study checkpoints on new project scenarios, detect candidate episodes, fork eligible prefixes, and select cases from the verified run ledger. A published example can inform the layout. A hand-authored response can test a parser. Eligibility for the empirical gallery requires a genuine model output from a registered project run.

- **Preserve the whole record.** Give each trial, including ordinary completions, cap hits, and failed continuations, a stable ID. Save the exact model-visible prompt, emitted text by channel, model revision, template and mode, sampler, seed, budget, and termination reason. Each fork points to its immutable parent, exact token cut, cue or edit, and siblings. Retain the full archive outside the source checkout. Commit the complete records for the selected examples and their comparison branches.
- **Make selection reproducible.** Freeze the eligibility and ranking rules before confirmation. Select the median-dwell confirmed stall within each observed subtype, breaking ties by trial ID. Pair it with a progressing response on the same scenario when available. Include an unsuccessful exit, a detector disagreement or checkable error, a cross-model divergence, and one seeded random unflagged case when observed. For a useful idea, select the highest-scoring eligible case under the frozen feasibility and novelty rubric, report the size of the candidate pool, and show its equal-budget comparison. Empty categories get counts. Every selected example carries its sampling source and split.
- **Link evidence to interpretation.** A card shows the scenario and checked constraints, the shared prefix, annotated moves at onset and return, actual continuations side by side, and the eventual outcome. Mark the first appearance of each useful fact or idea by exact source offsets. Distinguish original prompt content, the model’s earlier work, the repeated span, and new material after the fork. Keep both automated verdicts and their supporting spans. Verify every quotation by extracting it from the recorded text. Mark any elision with its move range.
- **Present the original casebook.** Use two or three compact paired cases in the main narrative. Put the broader gallery in the same manuscript’s appendix and provide machine-readable records plus a readable index in the repository. Each panel links its case ID to the matching result cell and denominator. Use these cases to explain what happened. Estimate prevalence and intervention effects from the full prespecified sample.

## Exploration 3 · Can loop injection training teach selective recovery?

Run the adapter comparison on the primary checkpoint. Here, injection means presenting a previously observed prefix at onset or inside an established stall as training context. Preferred continuations achieve a valid resolution, a justified impasse diagnosis, or a useful reframe. Rejected continuations persist without progress or finish with an invalid answer. Include ordinary successful traces and productive revisits in the clean data. Balance continuation length so that ending quickly is an unreliable shortcut. If spontaneous pairs are sparse, run the prespecified bounded replay condition and keep its evidence separate. A zero natural-event denominator limits the natural-transfer claim.

One candidate is a low-rank adapter on a frozen four-bit base. For a prefix $c$, define the reference-adjusted continuation score $s_\phi(c,y)=\log\pi_\phi(y\mid c)-\log\pi_0(y\mid c)$. With a preferred continuation $y^+$ and rejected continuation $y^-$, use

$$
\begin{aligned}
\ell(c,y^+,y^-)&=-\log\sigma\!\left(\beta[s_\phi(c,y^+)-s_\phi(c,y^-)]\right),\\
\mathcal L&=\mathcal L_{\rm clean}+\lambda_o\,\mathbb E_{\rm onset}[\ell]+\lambda_i\,\mathbb E_{\rm inside}[\ell].
\end{aligned}
$$

The clean term rehearses ordinary task completions. The two weights separate avoidance at onset from recovery inside a stall. Only continuation tokens enter the pair scores. Reference scores can be obtained separately to keep one checkpoint resident. [Direct Preference Optimization, NeurIPS 2023][dpo] · [QLoRA, NeurIPS 2023][qlora]

Compare the frozen checkpoint with its best simple cue, a budget-matched clean/placebo adapter, onset-only preference tuning, and supervised recovery from the same inside-loop examples. Match precision, data budget, and adapter capacity across training controls. Evaluate on fresh natural episodes and fresh prompts, scoring conditional recovery and unconditional incidence separately. Check ordinary task validity, premature stopping, and preservation of useful revisits. A gain limited to injected prefixes supports a narrower claim about those prefixes.

**Regularization and representation.** Include a bounded comparison on an independent tuning task against clean tuning and a generic regularizer at matched exposure. Test whether selected hidden-layer summaries predict later relapse beyond observable text, length, and decoding. Compare natural stalls with equally repetitive productive traces. On a preregistered subset of recorded prefixes, compare clean readouts with bounded embedding- and activation-space controls, then test predictive transfer on untouched held-out episodes. Prior work already links features to token- and paragraph-level repetition. Limit interpretation to the interventions and endpoints actually tested. [Yao et al., Findings of ACL 2025][features]

## Evidence thresholds and publication decisions

- **Use the scenario structure as the independent unit.** Keep its paraphrases, four cells, seeds, episodes, replays, and training pairs in one split. Separate discovery, calibration, and confirmation by structure. Reserve additional unseen structures for the training evaluation. Estimate paired risk differences with 95% intervals by resampling whole structures. Show per-model numerators and denominators and report disagreement on open-ended labels. Treat subtype and creativity analyses as exploratory unless powered and designated before confirmation.
- **Measure detector reliability.** Provisional calibration targets on independently keyed examples are precision and recall of at least 0.80 and a false-alarm rate at most 0.10 on productive revisits. Report uncertainty. If these targets are missed, estimate exact-label incidence on the mechanically verifiable subset, give its coverage, and bound the full-sample rate with unresolved cases assigned either way. Keep natural, enriched, and controlled replay strata separate. Record zero-event denominators and continue the other phases.
- **Size confirmation from the pilot.** A discovery set of 12 independent scenarios would give 48 factorial prompts before paraphrases or repeated samples. Use it to estimate label reliability, event yield, and how many structures can supply eligible forks on one GPU. A proposed precision target is a 95% interval half-width of ten percentage points for the primary paired passage-value contrast. Lock the sample size, budget, comparison, and smallest meaningful effect before opening the confirmation split. If the feasible design gives a wider interval, report that uncertainty. For cross-group equivalence, a provisional margin is ten percentage points in recovery lift. Pool only where the interval for the difference fits inside the margin.
- **Choose the claims the results support.** Reproducible differences in entry or dwell can support a measurement finding. If rollback recovers the value, preserve the pre-loop work. If the intact and condensed passages beat the neutral control equally, preserve their distinct claims. An advantage for the intact passage over both condensation and equal-budget fresh work would justify testing when to retain the repetition itself. A training benefit requires improved held-out recovery over the strongest matched baseline while clean validity and productive revisits stay within tolerances fixed at calibration. Report all phase outcomes, including equivalence to the simplest cue, regressions, and inestimable contrasts.

## Figures to design before collecting results

| Figure | What the reader should see | What anchors the interpretation |
| --- | --- | --- |
| **1. One scenario, four conflicts, two models** | Draw the rehearsal scenario once and highlight the two phrases that change. Align a four-cell incidence map for each checkpoint with the four prompt variants. Add paired risk differences beside the maps. | Use one color scale, intervals, and trial counts. Show ordinary and stress decoding in separate panels. Give rare and zero-event cells visible denominators. |
| **2. Anatomy of a return** | Place a stalled transcript beside its matched progressing case. Align numbered excerpts with the recurrence matrix so a reader can trace an off-diagonal band to the actual words. Label milestones, disagreements, and the first valid exit in the margin. | Use the casebook selection rule, stable case IDs, a shared similarity threshold, and text labels that also work in grayscale. Include a detector error in the gallery. [Recurrence plots, Eckmann et al.][recurrence] |
| **3. Routes out of gridlock** | Draw successive columns of moves after an alarm. Connect continued cycling, productive reframing, relapse, and valid or invalid termination with flows proportional to the number of cases. Beside them, show cumulative incidence of valid recovery under each intervention. | Label flows with counts and normalize at the fork. Keep budget cuts visible, give numbers at risk, and align depths and time units within each comparison. |
| **4. Where a useful idea came from** | Follow one matched case through keep, condense, rollback, and fresh-work branches. Mark the first appearance and later use of each distinct feasible idea. Alongside it, plot the paired passage-value effect across scenario types. | Link each mark to a scored move. Include a failed reframe, the number of all eligible forks, and uncertainty on aggregate effects. Readers can distinguish an idea recovered from the prefix from one that first appears after escape. |
| **5. Does an earlier fact still change a decision?** | Show paired decisions before and after the key holder is swapped. Arrange small panels by pre-onset, first alarm, and deeper stall, with length-matched progressing controls alongside. Use separate rows for recalling the holder and routing the request. | Label correct switches, fixed choices, and missing answers. Print the number of eligible pairs at each depth and intervals on the decision-sensitivity contrast. Include one linked pair where recall and application diverge if observed. |
| **6. The cost of learning to exit** | Put valid mid-loop recovery on one axis and ordinary-task validity on the other. Mark each adapter seed and the frozen model with its best cue. Use symbol shape or a companion panel for retention of productive revisits. | Show the predeclared tolerance region and paired uncertainty. Mark unavailable comparisons with their denominators. A model that just stops earlier should be visible through its invalid and premature-stop rates. |

The computational handoff specifies the phase commands, review protocol, artifact storage, and manuscript build. The first scientific milestone pairs an estimate of **which models get stuck on which conflicts** with inspectable examples from the project’s own runs. [Execution and delivery plan](COMPUTATIONAL_PLAN.md)

[parasuite]: https://aclanthology.org/2026.acl-long.2047/
[bae]: https://arxiv.org/abs/2604.12128
[pipis]: https://proceedings.mlr.press/v306/pipis26a.html
[duan]: https://arxiv.org/html/2601.05693
[daily]: https://proceedings.iclr.cc/paper_files/paper/2025/hash/8587069d00a69d0ea498d547fffad6dd-Abstract-Conference.html
[kim]: https://doi.org/10.1038/s44488-026-00006-y
[soligo]: https://arxiv.org/html/2603.10011
[topology]: https://proceedings.neurips.cc/paper_files/paper/2025/hash/147521db4d049c75cf18d9ff96bf68f5-Abstract-Conference.html
[nguyen]: https://arxiv.org/abs/2610.19934
[taar]: https://aclanthology.org/2026.findings-acl.1930/
[ditto]: https://proceedings.neurips.cc/paper_files/paper/2022/hash/148c0aeea1c5da82f4fa86a09d4190da-Abstract.html
[antidoom]: https://www.liquid.ai/blog/antidoom
[antiloop]: https://huggingface.co/datasets/N8Programs/Qwen3.6-35B-A3B-AntiLoop-SFT
[middle]: https://aclanthology.org/2024.tacl-1.9/
[creative]: https://aclanthology.org/2026.findings-eacl.138/
[qwen]: https://huggingface.co/Qwen/Qwen3-4B
[gemma]: https://huggingface.co/google/gemma-4-E4B-it
[memory]: https://gemma.ai/models/gemma-4/
[dpo]: https://proceedings.neurips.cc/paper_files/paper/2023/hash/a85b405ed65c6477a4fe8302b5e06ce7-Abstract-Conference.html
[qlora]: https://papers.nips.cc/paper/2023/hash/1feb87871436031bdc0f2beaa62a049b-Abstract-Conference.html
[recurrence]: https://fiteoweb.unige.ch/~eckmannj/ps_files/recurrenceplots.pdf
[pipis-case]: https://arxiv.org/pdf/2512.12895#page=26
[soligo-case]: https://arxiv.org/pdf/2603.10011#page=29
[features]: https://aclanthology.org/2025.findings-acl.406/
[judges]: https://papers.nips.cc/paper_files/paper/2023/hash/91f18a1287b398d378ef22505bf41832-Abstract-Datasets_and_Benchmarks.html
