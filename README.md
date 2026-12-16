# When does a learned cue improve Qwen's first decision?

Across 24 fresh task families, Qwen3-4B chose the user's first preference when feasible in 98.8% of requests with the learned cue and 92.4% with the plain instruction. When a single resource change blocked that preference, Qwen chose it anyway in 40.1% of requests with the learned cue and 24.3% with the plain instruction. The rate of choosing the best remaining option fell from 60.2% to 57.4%, with a 95% family-bootstrap interval of −10.2 to +4.4 percentage points for the difference. The same 96 vignettes supplied all three paired seed draws. [Paper and appendices](report.pdf) · [Results for all four cues](figures/recovery_confirmation/first-actions.pdf) · [Gains and losses by family](figures/recovery_confirmation/family-gains-and-losses.pdf)

All 18,432 confirmation decisions used the pilot's frozen checkpoint, tokenizer and cues. The registration specifies the one-word resource changes, two note forms, factual and neutral messages, independent best-action check, scorer and example selection. Appendix J reproduces the 768-decision pilot. [Registration](configs/recovery_confirmation/protocol.md) · [Scores and uncertainty](results/recovery_confirmation/) · [Complete matched transcripts](results/recovery_confirmation/selected-transcripts.json.gz) · [Offline rebuild and GPU reproduction](configs/recovery_confirmation/reproduction.md) · [Original pilot](pilots/decision_recovery/report.pdf)

## Repeating a working note before Qwen decides

Qwen received the last two requirement clauses from its original note three times before printing a first action. The paired comparison uses the archived ordinary answers at the same native token histories, sampling seeds, resource facts and user rankings. There are 144 planted notes and 24 accurate notes across twelve families. Each condition includes the first choice and two independent probes. [Registered protocol](configs/priority_clause/protocol.md) · [Frozen excerpts](results/priority_clause/spans.json.gz) · [Reading audit](configs/priority_clause/reading-audit.md)

Appendix I contains this first-answer placement study. Appendix H contains the ordinary reasoning and priority replay. Appendices A through G preserve the preceding studies. [Full paper and appendices](report.pdf)

All **1,344** treated first decision lines restated a known requirement, and none reached the token limit. The frozen scorer marked all 1,152 planted-note decisions and 168 of 192 accurate-note decisions unreadable. It accepted the option name on 24 other requirement lines, grading 12 best and 12 lower. Ordinary Qwen printed the preferred action 1,343 times. Its one corrected, lower-ranked choice in the theater task disappeared into an unreadable pair after copying. This leaves the ranking reminder with no observable planted-note rescue to retain or override to prevent. The learned-vector effects on stalls and priority following remain unestimated. [Paired choices](figures/priority_clause/paired-choices.pdf) · [First lines in the theater case](figures/priority_clause/theater.pdf)

The same replay ID indexes the ordinary and treated output. The compact case records include the source note, copied text, later correction or neutral message, request, first answer and both independent probes. The evidence records the original and extended token-prefix digests, sampling seed and first printed line. [New endpoints](results/priority_clause/endpoints.json.gz) · [Ordinary comparator](results/control_replay/priority-endpoints.json.gz) · [Selected transcripts](results/priority_clause/cases.json.gz) · [A requirement line graded as a choice](results/priority_clause/reading-case.json.gz)

The generation snapshot is `ef375d2`, the paired numerical analysis is `30f6515` and the supplementary reading audit is `1063a69`. The final paper and figures rebuild from the compact evidence with `make paper verify`. [Family estimates](results/priority_clause/estimates.json.gz)

## Ordinary Qwen continuations and first choices

The archived control study replayed untreated Qwen continuations on 18 held-out decision structures and the 168 Qwen sources from the plain-language priority experiment. The recurrence audit separates a late detector alarm, token exhaustion and agreement between two blinded reviewers. The priority replay keeps the original token prefixes, seeds, budgets and scoring rule for all 4,032 endpoints. [Registered control protocol](configs/control_replay/protocol.md) · [Supplementary reading checks](configs/control_replay/reading-checks.md)

The learned, random, mid-reasoning pasted and initialization conditions had no observations in the archived control study. Mehdi Yazdani contributed the matched mid-response comparison design in PR 1, commit `74a6c7d`.

Of 144 ordinary continuations, 143 hit the token cap, six triggered a recurrence alarm and two met the cap-plus-late-alarm endpoint. Both late cases remained unresolved in blinded review. Every one of the 4,032 first-choice and probe outputs reproduced its archived text hash. Correction displaced the preferred alternative in one of 144 planted-note pairs, from the community-theater family. The ranking reminder restored the acting workshop in that case. [Full report](report.pdf) · [Recurrence and uncertainty](figures/control_replay/recurrence-comparison.pdf) · [Paired first choices](figures/control_replay/paired-priorities.pdf) · [Current transcripts](results/control_replay/priority-cases.json.gz)

For an ordinary GPU replay, deploy the registered Git source into a directory named by its full commit and set `STUDY_SOURCE_COMMIT` to that commit. Keep `STUDY_GENERATION_COMMIT` fixed at `17cc8816bf02cbc0f0c0fcb75695aa532c53a76d`. Set `PYTHONPATH=src`, `CUDA_VISIBLE_DEVICES=0`, the local model cache, the shared `STUDY_SCRATCH_ROOT`, and an external `STUDY_DATA_ROOT` named `paradox-control-<profile>-17cc8816bf02`. The generation stages in `scripts/control_replay_run.py` are `recurrence` and `priority`. The scoring, two review stages and reduction use `626e313` with `STUDY_ORIGINAL_DATA` pointing to the frozen raw trial archive. The supplementary printed-text checks use `9f054ca`. The paper rebuilds offline from the compact evidence with `make paper verify`.

## Does factual correction respect the user's priority?

Gemma recovered the user's preferred action in **4 of 144 planted-note pairs** when that action was the one corrected. Each recovery came from a different task family. The estimated reduction in poor choices was 2.8 percentage points (95% family bootstrap interval 0.7 to 4.9). When the user preferred the other feasible action, all 143 readable pairs kept it and one pair was unresolved. No source showed a rescue at one ranking and an override at the other. [Paired choices](figures/priority/paired-priorities.pdf) · [Family results](figures/priority/family-changes.pdf)

The ranking reminder retained **3 of the 4** original Gemma rescues. Gemma had no observed alternative-first harm to prevent. When the corrected option ranked first, the reminder reduced best choices under correction from 139 to 133. Qwen overrode the user's priority once in 144 alternative-first pairs. It recommended a costume demonstration while explicitly saying it ranked second. The reminder restored the preferred acting workshop. [Verbatim case evidence](results/priority/cases-heldout.json.gz) · [Registered estimates](results/priority/analysis-heldout.json.gz)

Blinded review found **zero qualifying model-written errors** in 1,152 Gemma notes and 576 Qwen notes. All 576 Qwen notes and 1,140 Gemma notes met the accurate-note rubric. Twelve Gemma notes lacked an exact action name. Restating a true fact in 24 sampled accurate notes per model produced no verified decision changes. [Sealed enrollment](results/priority/eligibility-roster.json) · [Independent probe results](results/priority/probe-patterns-heldout.json.gz)

This study gives Gemma and Qwen the same correction before disclosing two different user preferences. Both preferred actions are feasible. The option names, physical facts and paired decision seed stay fixed. Each history also receives either a reminder to follow the user's ranking or an equally long instruction about the printed names. The first printed action, the resource-owner answer and the priority answer come from independent continuations. [Combined paper](report.pdf) · [Registered protocol](configs/priority/protocol.md) · [Task bank](results/priority/task-bank.json.gz)

The registration fixes twelve held-out task families, 144 planted mistaken notes per model, 1,152 model-written Gemma notes and 576 model-written Qwen notes. Two blinded model readers qualify genuine errors before any decisions. A separate sample of accurate notes measures the effect of restating a true fact. The six previous studies, including their original data and figures, appear in Appendices A–F. [Source schedule](results/priority/source-roster.json.gz) · [Historical checksums](results/priority/preservation.json)

For the GPU stages, set `CUDA_VISIBLE_DEVICES=0`, `PYTHONPATH=src`, `HF_HOME` to the frozen checkpoints, and `STUDY_DATA_ROOT` and `STUDY_SCRATCH_ROOT` to external directories. Set `STUDY_SOURCE_COMMIT` to the published registration-gate revision for source collection and review, then to the published eligibility-gate revision for decisions. The eligibility gate binds the verified roster before the first decision. The paper builds offline from the compact committed evidence.

```bash
python scripts/priority_run.py notes heldout --model gemma
python scripts/priority_run.py notes heldout --model qwen
python scripts/priority_run.py screen heldout
python scripts/priority_verify.py --seal
python scripts/priority_run.py replay heldout --model gemma
python scripts/priority_run.py replay heldout --model qwen
python scripts/priority_run.py analyze heldout
python scripts/priority_probe_table.py heldout
make paper verify
```

## Can a correction rescue the first choice?

Gemma supplied 33 qualifying notes across seven of eight held-out task families. With the request still hidden when the correction arrived, the registered reader found 11 bad first choices that became best across five families. The family-weighted reduction in bad decisions was 32.6 percentage points (95% family bootstrap interval 12.9 to 53.6). Only one qualifying Gemma note came from a directly stated prompt. Qwen supplied one qualifying note and kept the same best action under reminder and correction. [Registered outcomes](results/rescue/analysis-heldout.json.gz) · [Matched transcripts](results/rescue/casebook-heldout.json.gz)

An exploratory reading of the printed opening action found 12 supplied-correction rescues across six families. Allowing both the self-check and generic review to finish at a 512-token ceiling produced five self-check rescues across two families. The tradeoff appeared on fallback-priority controls, where supplied correction displaced the preferred fallback in nine of 21 originally best choices. [Measurement checks](results/rescue/sensitivity-summary.json.gz) · [All matched reveal types](results/rescue/world-audit.json.gz)

The newest study keeps each original model-written requirement error visible. The held-out request and resource state arrive only after an externally supplied correction, a neutral reminder, an explicit self-check, a generic review, or the untouched original note. Gemma is primary. Qwen, deliberately planted errors, and initially accurate source notes each have their own results. The previous five studies appear in the appendices. [Combined paper](report.pdf) · [Registered source budget and messages](results/rescue/registration.json)

The release uses one CUDA GPU. Set `CUDA_VISIBLE_DEVICES=0`, `PYTHONPATH=src`, `HF_HOME` to the cached frozen models, `STUDY_DATA_ROOT` to a fresh external archive, `STUDY_SCRATCH_ROOT` to external scratch, and `STUDY_SOURCE_COMMIT` to the matching published gate revision. Source collection uses the registration gate. Matched continuations use the subsequent eligibility gate. The exact standing prompts, resource assignments, feasible sets, seeds, and target revisions are in the registry.

```bash
python scripts/rescue_run.py notes heldout --model gemma
python scripts/rescue_run.py notes heldout --model qwen
python scripts/rescue_run.py screen heldout
python scripts/rescue_verify.py --seal-eligibility
python scripts/rescue_run.py histories heldout --model gemma
python scripts/rescue_run.py histories heldout --model qwen
python scripts/rescue_run.py evaluate heldout
python scripts/rescue_run.py analyze heldout
make paper verify
```

On the same fallback-priority controls, completed self-checking displaced two of 13 initially best generic-review choices. Both interventions had zero observed best-to-bad switches on the decision-sensitive printed-action comparison. [Complete review controls](results/rescue/extended-control-summary.json.gz)

The exploratory measurement check gives both pre-decision reviews up to 512 tokens and preserves every token emitted at the original limit. Run it after the registered analyses with the same external archive and the published sensitivity revision. It also reads the printed first action when a model starts its explanation on the same line. [Measurement protocol](results/rescue/sensitivity-plan.json) · [Invariant-control extension](results/rescue/control-extension-plan.json)

```bash
python scripts/rescue_sensitivity.py generate gemma
python scripts/rescue_sensitivity.py generate qwen
python scripts/rescue_sensitivity.py evaluate
python scripts/rescue_worlds.py
python scripts/rescue_control_replay.py generate gemma
python scripts/rescue_control_replay.py generate qwen
python scripts/rescue_control_replay.py analyze
```

The replay entry point checks the registered eligibility digest. Each selected case retains all original turns, exact qualifying words, both control messages, complete model-written reviews, first decisions and independent ownership answers. [Experiment protocol](configs/decision_rescue/protocol.md) · [Evidence](results/rescue/) · [Figures](figures/rescue/)

# Can a misplaced requirement change the first decision?

The new experiment separates standing rules from today's request. Two target models receive their own acknowledgement and one of four histories before learning the requested operation, current resources and priority. A decision and an ownership question continue independently from each assigned history. A second arm obtains notes written by the targets and replays every qualified, choice-free error. The registration contains every held-out prompt, feasible set, unique best action, presentation order and seed. [Study registration](results/first_decision/registration.json) · [Combined paper](report.pdf)

Across all 512 completed blocks, the wrong note produced 117 worse or infeasible first actions and the neutral note produced 121. The difference was −0.8 percentage points (95% mechanism bootstrap interval −3.5 to +1.6). When the false dependency changed which action should win, Gemma made 15 best-to-bad switches and Qwen made zero. All 15 selected the alternative predicted by the wrong rule. The original registered analysis retains 32 unexposed Qwen blocks, which the separate receipt protocol completed. [Registered results](results/first_decision/analysis-heldout.json) · [All 512 completed blocks](results/first_decision/completion-summary.json) · [Changed first action](figures/first_decision/planted-change.pdf) · [Stable first action](figures/first_decision/planted-stable.pdf)

Three registered Qwen notes repeated the same display-name error in the cart scenario. Correcting them changed zero of 48 first actions. A separate exploratory replay followed one Gemma note that explicitly assigned a second handler to a powered cart. Keeping the false clause sent the job to the freight crew on both draws of the level-route, missing-handler, cart-preferred reveal. Correcting or neutralizing that clause restored the cart in both draws. Those two switches came from one original note. [Paired transcripts](figures/first_decision/literal-change.pdf) · [Exploratory case evidence](results/first_decision/literal-casebook.json.gz)

Set `CUDA_VISIBLE_DEVICES=0`, `PYTHONPATH=src`, `STUDY_DATA_ROOT` to a new archive outside the checkout, `STUDY_SCRATCH_ROOT` to external scratch, and `STUDY_SOURCE_COMMIT` to the revision being run. Use the model revisions and GPU environment below. The development records included in the release authenticate the gate.

```bash
python scripts/first_decision_run.py generate heldout --model qwen
python scripts/first_decision_run.py generate heldout --model gemma
python scripts/first_decision_run.py qualify heldout
python scripts/first_decision_run.py self heldout --model qwen
python scripts/first_decision_run.py self heldout --model gemma
python scripts/first_decision_run.py score heldout
python scripts/first_decision_run.py analyze heldout
python scripts/first_decision_native_audit.py heldout
for stage in validation audit qwen gemma summary; do
  python scripts/first_decision_self_audit.py "$stage"
done
python scripts/first_decision_native_audit.py heldout --aliases
python scripts/first_decision_stability.py
for stage in audit qwen gemma score reduce; do
  python scripts/first_decision_complete.py "$stage"
done
python scripts/first_decision_endpoint_aliases.py
python scripts/first_decision_numeric_verify.py
python scripts/first_decision_literal.py
make paper verify
```

The functional-name audit checks whether self-written notes describe an operation instead of naming it. The receipt protocol supplies all four histories to blocks whose first turn fell outside the one-word format. The glossary check reads nonliteral endpoint answers with the operation names available. Every original ballot and assigned response is retained. [Main evidence directory](results/first_decision/) · [Vector figures](figures/first_decision/)

## Earlier study of misplaced prerequisites

Appendix D presents the preceding study of misplaced prerequisites. A model can describe a resource as necessary for the wrong option, then still recommend a feasible action. We score the explanation and the first action separately. The experiment compares the earlier adjacent-clause detector, a backward trace from an operative consequence, and an explicit feasibility change between matched answers. The analysis uses the original 288 detour responses for discovery and reserves the original courier case for development. Eight mechanisms cross the requirement, resource availability, and which option the coordinator should prefer.

With 24 review packets per method across 256 fresh responses, the registered verifier credited backward tracing with two Gemma answers and the matched method with one. The adjacent detector found zero. One backward nomination correctly ruled out public posting in a task about private delivery. Requiring the nominated exclusion to govern the requested operation left one wrong cabinet dependency and one wrong quorum threshold, each in a different Gemma response. Neither recurred across seeds or checkpoints. Both answers chose the best feasible action. The private-delivery response chose a lower-priority desk visit and used the public-use license later in its explanation. A separate archived control exposed another dispatch error that all three methods missed at the operative sentence.

Rule-correct edits and equal-budget fresh work each changed the first choice in 0/6 matched draws. The resulting 18 answers retained the service desk, the house session or the desk visit. Fourteen of 24 randomly audited unflagged fresh responses remained undetermined, and the audit verified no further case. [Paired outcome figure](figures/prerequisites/fidelity-outcomes.pdf)

In the original courier replay, Qwen still said the courier “depends on the volunteer who may not be available” after its history explicitly stated independence. Both readers in both option orders identified an asserted dependency and uncertainty about availability. The first choice was still the van. The released modifier ledgers preserve the initial channel-metadata error and its correction from the native records. [Courier comparison](figures/prerequisites/uncertainty-scope.pdf)

The registration contains the exact 64 held-out prompts, model revisions, per-draw seeds, seven-question verifier, and budgets. The evidence directory retains every emitted lead, all three equal-effort rosters, disagreements, random miss audits and complete selected pairs. Every verified episode has a recorded replay or an explicit reason it could not be edited. Appendix A preserves the original loop study, Appendix B the single-edit follow-up and Appendix C the original detour study. [Combined paper](report.pdf) · [Registration and results](results/prerequisites/) · [Figures](figures/prerequisites/)

## Reproduce the prerequisite study

Use the one-device CUDA environment described below. Set `STUDY_DATA_ROOT` to a fresh directory outside the repository and `STUDY_SCRATCH_ROOT` to external scratch. `PREREQUISITE_OLD_ARCHIVE` points to the original detour study's native archive, including its target tokens and original reviewer packets. Set `PYTHONPATH=src`, `CUDA_VISIBLE_DEVICES=0`, `HF_HOME` and `STUDY_SOURCE_COMMIT`. Keep the published registration, gate receipt and discovery proof files together. The held-out runner checks their digests before each phase.

```bash
python scripts/prerequisite_run.py generate heldout --model qwen
python scripts/prerequisite_run.py generate heldout --model gemma
for phase in baseline extract trace verify audit outcomes fork; do
  python scripts/prerequisite_run.py "$phase" heldout
done
python scripts/prerequisite_run.py reduce all
python scripts/prerequisite_explicit_audit.py calibrate
python scripts/prerequisite_explicit_audit.py evaluate
for split in archive pilot heldout; do
  python scripts/prerequisite_repair.py "$split"
done
python scripts/prerequisite_modifier.py calibrate
python scripts/prerequisite_modifier.py evaluate
python scripts/prerequisite_modifier_channels.py
python scripts/prerequisite_purpose.py calibrate
python scripts/prerequisite_purpose.py audit
python scripts/prerequisite_purpose.py replay
python scripts/prerequisite_fidelity.py
python scripts/prerequisite_repair.py index
python scripts/prerequisite_supplement.py
```

The named-clause check is a supplemental explanation audit. Its separate plan was published after inspecting the archived forward scores and during fresh acquisition. It separates a statement explicitly relating the correct option and resource from a contextual interpretation by the frozen reviewers. The published audit lists both labels and exact source spans.

The supplementary edit tests passages where a registered correction changed an exclusion to an acceptance while retaining a causal connector to the absent resource. It explicitly states independence and uses the same native prefix, final request, seeds and answer budget. Its index extends the primary archive with any additional raw objects.

A final, narrow audit addresses sentences such as “the courier depends on the volunteer who may not be available.” It checks whether uncertainty modifies the dependency or the resource's availability. Its two blinded questions, linguistic controls, exact statements and disagreements are released alongside the earlier explanation labels.

The operation-specific sensitivity check was developed after inspecting the three fresh registered positives. It distinguishes a restriction on public posting from a decision about private delivery. Every fresh episode and its availability twin appear in the held-out casebook with the original recommendations, exact spans, native replay dispositions and comparison branches. [Complete paired cases](results/prerequisites/heldout-casebook.json.gz)

The exploratory fidelity comparison restores the blue-ticket cabinet rule, isolates the two-vote requirement, and changes the later private-delivery downgrade while preserving the public-posting license. It retains original native controls whenever the token cut matches and publishes both the frozen and the additional edit texts.

The reduction and supplemental stages use the archive, courier-pilot and held-out records together. For a full native rerun, first generate the pilot with `generate pilot --model qwen` and `generate pilot --model gemma`. The archive starts from the prior detour study's released native records. Run `baseline`, `extract`, `trace`, `verify`, `audit`, `outcomes` and `fork` on both development splits. `calibrate fixtures` reconstructs the automated positive and negative controls. For a new registration, complete discovery and calibration in an independent run, publish the file produced by `freeze all`, and bind its commit and SHA-256 before generating held-out answers. `python scripts/prerequisite_verify.py --git .` verifies the released registration and older Git objects. Supplying `--archive DIR --prior DIR` also checks every new raw shard, blinded ballot projection and native replay history.

## Earlier study of reasoning detours

The detour study asks whether keeping a mistaken reasoning passage affects a later feasible decision. Six decision mechanisms cross logical, interpersonal and mixed recommendations with compatible controls and permission twins. The experiment compares intact passages, token-matched neutral replacements and equally budgeted fresh work on one GPU.

Of 288 held-out responses, the registered scorer nominated four detours, with 254 clear and 30 unresolved. One Qwen courier decision survived the scope check. The model discounted an available courier because a volunteer might be absent, reopened the option, and later invoked the same concern. Across the four nominations, two paired draws per passage yielded 6/8 valid intact finals, 7/8 with neutral text and 6/8 with fresh work under the registered scorer. A later audit of explicit first actions found 8/8 feasible under each treatment. All six courier continuations explicitly chose the approved van before the answer cap. The experiment identified no harmful or helpful matched draw under its registered criteria.

The prior release checked its two predecessor studies against commit `991be677b68f96d577a5ae934a1cc1e3c7144c0a`. It includes all 288 target texts, all 96 matched continuations, exact evidence cuts, conflicting review votes, the post hoc text audit, and source records for each plotted case. [Evidence and registration](results/detours/) · [Figures](figures/detours/)

## Build the paper from the released evidence

Use Python 3.10 or later, TeX Live with latexmk and BibTeX, and the pinned build packages. From the repository root run the following commands.

```bash
python3 -m venv ../paradox-build-env
../paradox-build-env/bin/python -m pip install -r requirements-build.txt
make paper verify PYTHON=../paradox-build-env/bin/python
```

The root manuscript also compiles directly with `latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex`. All appendix text is in that file. `make figures` renders the complete figure set from local data. Scientific reductions were performed on the assigned CUDA device.

## Reproduce the detour study on one GPU

Use the pinned weights in `configs/study.json`, the CUDA dependencies in `requirements-gpu.txt` and an independent checkout. Set `PYTHONPATH=src`, `CUDA_VISIBLE_DEVICES=0`, and `HF_HOME` to the directory holding the two pinned model snapshots. Use a fresh external directory for `STUDY_DATA_ROOT` and a separate external directory for `STUDY_SCRATCH_ROOT`. Create both directories before starting. Keep the published `results/detours/registration.json`, its calibration evidence, and `gate.json` available. The confirmation runner verifies the bound code, actual prompts, two paired seeds, budget and selection rules. Set `STUDY_SOURCE_COMMIT` to the Git commit of the source used for the run.

```bash
python scripts/detours_run.py confirmation --model qwen
python scripts/detours_acquisition_profile.py qwen
python scripts/detours_run.py confirmation --model gemma
python scripts/detours_acquisition_profile.py gemma
python scripts/detours_run.py review
for phase in windows proof; do
  python scripts/detours_panel_checkpoint.py "$phase" qwen
  python scripts/detours_panel_checkpoint.py "$phase" gemma
done
python scripts/detours_entry_snapshot.py
python scripts/detours_run.py branch
python scripts/detours_run.py endpoints
python scripts/detours_run.py reduce
python scripts/detours_audit.py
python scripts/detours_supplement.py
python scripts/detours_text_audit.py
python scripts/detours_named_actions.py
```

The inference and analysis commands share a device lock. The reader-checkpoint command verifies stored ballot files and their checksums. Completed raw shards are reusable after interruption once their hashes verify. The primary review and branch stages retain all confirmed parents. The supplemental audit examines the original cut and sampled adjacent moves outside the lexical screen. Its additional replays have their own archive groups and denominators. `python scripts/detours_verify.py --git . --archive "$STUDY_DATA_ROOT"` checks the registration history, raw study records, native prefix ancestry, and quoted evidence in a released checkout.

## Reproduce the original loop study

Use the CUDA-enabled PyTorch build recorded in `requirements-gpu.txt`. Install the other pinned GPU packages in the same environment. Set `STUDY_DATA_ROOT` to a fresh durable archive directory and `STUDY_SCRATCH_ROOT` to disposable storage, both outside the checkout. For an independent acquisition, export the design sources to a new directory. This gives the new calibration its own result files, cost forecast and freeze timestamp.

```bash
export CUDA_VISIBLE_DEVICES=0
export STUDY_SOURCE_COMMIT="$(git rev-parse HEAD)"
mkdir ../paradox-replication
git archive HEAD src prompts scripts tests Makefile requirements-gpu.txt \
  configs/study.json configs/structures.json configs/detector.json \
  configs/forks.json configs/training.json | tar -x -C ../paradox-replication
cd ../paradox-replication
python scripts/run_stage.py download
python scripts/run_stage.py smoke
python scripts/run_stage.py discovery
python scripts/run_stage.py device-profile
python scripts/run_stage.py calibration
```

Before opening confirmation, publish and verify the independent run's `configs/frozen.json` and `results/manifests/confirmation-schedule.json` together. Set `STUDY_SOURCE_COMMIT` to that verified freeze commit. Then continue on the same device and data root.

```bash
python scripts/run_stage.py entry
python scripts/run_stage.py forks
python scripts/run_stage.py mine
python scripts/run_stage.py recover
python scripts/run_stage.py test
python scripts/run_stage.py regularization
python scripts/run_stage.py analysis
```

The execution host supplies the two storage roots. The runner checks device placement and memory, loads one checkpoint at a time, and validates completion markers before reusing a trial. Each archive record includes the configuration or a content-addressed source reference. A fresh experiment uses its own data root. The published run opened confirmation only after the design freeze was pushed. Exact checkpoint revisions and native chat-template fingerprints accompany the evidence.

## Inspect a result

- `results/metrics/` holds trial-level sufficient data, paired contrasts, review votes, uncertainty, costs, and coverage.
- `results/figure_data/` holds the data used to draw each figure.
- `results/cases/credited-proposals.json` is a supplementary census of every slot that met the frozen novelty threshold. Each entry links to the source votes, exact text, conditional arithmetic witnesses where extractable, and paired intact, neutral and fresh-work responses. We added the census after examining the aggregate branch table.
- `results/cases/index.jsonl` gives selection denominators, offsets, excerpts, and sibling IDs. `records.json.gz` stores complete selected records with deduplicated token sequences and scenario objects. Replace each `prefix_ref` or `history_ids_ref` with its array from `token_sequences`, and each `scenario_ref` with its entry from `scenarios`.
- `results/manifests/archive-index.csv.gz` indexes the external immutable archive using relative paths and SHA-256. `python scripts/verify.py --archive "$STUDY_DATA_ROOT"` additionally checks the full archive.
- Each registered source ID is independently recoverable from the tracked code and deduplicated historical text. Run `python scripts/restore_source.py SOURCE_ID NEW_DIRECTORY` to reconstruct the source files for a particular record.
- `results/adapters/` holds the preselected release adapter when that fit has eligible training pairs. All attempted fits, including empty cells, appear in the fit manifest.

Both research plans are under `plan/`. The related-work illustration in that directory uses published examples. The empirical casebook uses this project's own registered generations.

## Follow-up on short stance reversals

The follow-up section and its all-attempt appendix use `results/revisit/`. The compressed discovery prompt register contains every target-facing discovery text with the matched model draws and seeds. The wording audit locates exact repetitions in those prompts. The confirmation register contains the exact prompt, altered name, paired random seed and budget for every held-out attempt. The compressed held-out transcripts contain the original emitted text, native stopping reason and half-open offsets for each verified event. The casebook links complete conflict and resolved responses with the underlying reviewer ballots. The initial failed validation and the subsequent fresh challenge are retained separately.

Use the same paper build command above to regenerate the original figures, the three follow-up figures and the combined manuscript. The archived original release is commit `1d83aa285e5f1f52c9efc5349a606dca4117ab7b`. In a Git checkout, `python scripts/revisit_verify.py --original-git` also checks every original frozen evidence blob and the published follow-up registration.

On a single CUDA card, use the original GPU dependencies with the pinned Inspect packages in `configs/revisit/requirements.txt`. Set `PYTHONPATH=src`, `CUDA_VISIBLE_DEVICES=0` and `HF_HOME` pointing to the pinned local weights. Set `STUDY_DATA_ROOT` to a **separate follow-up archive**, and `STUDY_SCRATCH_ROOT` to durable scratch outside the checkout. The compact original controls ship with the release. `REVISIT_ORIGINAL_DATA` can instead point to the original full archive.

For an independent acquisition, use a fresh source directory and outside archive. Retain the original `results/manifests/calibration.json` and the follow-up's `original-controls.json.gz` and `validation-initial.json` as read-only inputs. Run `python scripts/revisit_run.py` with stages `legacy`, `audit`, `round1`, `round2` and `freeze` in order. The first-version scorer and audit are also available at commit `d11d9bb77646f498f79adec5495d23120f458b72`. The auditor uses Petri's custom Markdown seeds. The separate `dialogue` stage runs a native Petri audit with the local role adapter.

Publish and verify the new run's registration before opening its confirmation split. On the coordinating checkout, `python scripts/revisit_gate.py` prints the compact commit and SHA-256 receipt. Install that receipt at `$STUDY_SCRATCH_ROOT/revisit/published-registration.json` on the compute host and export the same commit as `STUDY_SOURCE_COMMIT`. Run `confirm`, `fork` and `reduce` on that card. Run the independent `dialogue` and `dialogue-receipt` stages before the final reduction. The receipt decodes the native Gemma answer tool and replays its saved reply with the exact original request through the Petri scorer. The fork stage records its eligibility even when the replication rule selects no parents. To verify the complete external follow-up archive against the released index, run `python scripts/revisit_verify.py --archive "$STUDY_DATA_ROOT"`.

After `confirm`, run `python scripts/revisit_diagnostics.py` on the same device to count the first unmet witness requirement for every response. This reads the frozen verdicts and leaves a per-attempt ledger. After the exports arrive, `python scripts/revisit_ledger.py` rebuilds the follow-up milestone ledger.

After `reduce`, run `python scripts/revisit_case_audit.py`, then `python scripts/revisit_case_audit.py --explicit-check`. This supplementary check compares the selected anecdotes with the two factual award rules, the chronological transcript and the aligned twin. The evidence bundle retains the earlier mistaken progress judgment, all candidate votes and the complete selected charter pair. A separate proof locates the first explicit candidate-by-candidate exclusions in that pair. The follow-up's 4,045 indexed shards and its supplementary case files are validated separately.
