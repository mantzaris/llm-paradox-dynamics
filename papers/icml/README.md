# When Does Steering a Language Model Yield a New Idea?

[Read the 14-page draft](main.pdf) · [LaTeX](main.tex) · [Appendix](appendix.tex) · [Code and data supplement](supplement.zip) · [All 16 study reports](../../reports/README.md)

**Research draft, December 2026.** No conference submission has been made. This paper examines sensible novelty in a sequence of proposals. The other two manuscripts under [papers](../README.md) address a different research question.

## What the evidence supports

In a topic task, a contrast between two short prompts yielded 75 discoveries compared with 20 at higher temperature, even though average token entropy during drafting was lower. A risk cue preserving the same causal claim yielded 76. On unintended-consequence questions, withdrawing guidance after eight interventions added 36 discoveries over continued guidance in the next four answers. Counting the preceding eight as well gave 265 versus 264 with an explicit novelty request alone. Repeating the pauses did not improve sustained coverage.

The paper distinguishes discoveries within one path from originality in a wider population. It treats the timing of a new cause, the identity of that cause and total yield as separate outcomes. The prompt comparison uses ordinary text embeddings and contrastive logits. The earlier screen of learned vectors is contextual evidence. No new soft prompt was trained for the main studies.

## Reading and building

The conclusion finishes on page eight. The disclosure, impact statement and references follow. Appendices A–F occupy pages 9–14. Five vector figures and ten generated tables are included, so reading and compiling require no model, GPU, internet connection or Python installation.

Run the following commands from this directory with TeX Live including pdfLaTeX, BibTeX and latexmk.

```sh
make pdf
make review
```

- `make pdf` writes `main.pdf`. This public version keeps the template's anonymous author block and replaces the under-review notice and PDF subject with a research-draft label.
- `make review` builds `build/review.pdf` using the untouched anonymous ICML notice. This is a local format check. It does not submit or publish the manuscript.
- The official [ICML 2027 author instructions](https://icml.cc/Conferences/2027/AuthorInstructions) allow an eight-page main body with references and appendices in the same PDF and an optional separate anonymous code/data supplement. See also the [generative AI policy](https://icml.cc/Conferences/2027/UseOfGenerativeAIByAuthors).
- The five style and bibliography support files are unmodified copies from the [official template](https://media.icml.cc/Conferences/ICML2027/styles/icml2027.zip). The downloaded archive's SHA-256 is `c0e73471172b87e63511fb402efa7aa705fe485942c206648d670304a63d8f31`.

## Checking the numbers

Use Python 3.12 with the pinned [analysis dependencies](analysis/requirements.txt). Set `PYTHON` to the desired interpreter for make. No model inference is performed by these commands.

```sh
python3 -m pip install -r analysis/requirements.txt
make check
make displays
make pdf
make supplement
```

The [analysis guide](analysis/README.md) explains the data format, paired design and endpoints. `make check` tests the event definitions and schedule structure, recomputes all saved statistics and compares regenerated table sources. `make displays` regenerates results, tables and figures. `make supplement` packages only the analysis directory's selected scripts, scored observations and documentation. It omits Git metadata, repository links, manuscript sources and private file paths. The source archive is for editing and should stay separate from a blind-review upload.

Within the full repository, `make export` rebuilds the compact observations from archived study readers. It expects the repository layout and original study dependencies. The supplied extracts make this optional. The scored observations are deliberately distinct from the full token logs and the decisions of the AI reader. The ZIP can reproduce the displays from stored observations. It cannot independently validate a reader's judgment or reproduce GPU sampling.

## Evidence map

The frozen archive is commit `b02536d2a1c6fabc8db4b0179d2e8ec6b9807b3e`. Each linked report contains the local design and points to the original evidence.

| Paper component | Study records |
| --- | --- |
| Temperature, entropy matching, single-word label control and greedy replay | [Eight-round topic experiment](../../contrib/concept_paths/repeated_injections/RESULTS.md) |
| Pause after eight, partial endings, shared prefixes and probe histories | [Delayed pauses](../../contrib/concept_paths/paradox_pauses/RESULTS.md) and [matched controls](../../contrib/concept_paths/pause_controls/RESULTS.md) |
| Five cutoffs, six follow-ups and cross-branch overlap | [Timing study](../../contrib/concept_paths/pause_timing/RESULTS.md) and [plan](../../contrib/concept_paths/pause_timing/PROTOCOL.md) |
| Two-run incremental coverage | New retrospective analysis of the timing records in [complementary_yield](analysis/reproduce.py). Each ordered pair uses distinct draws for the same question and start. |
| Repeated 6+2 and 8+2 schedules, counterfactual continuations and alternative reading | [Thirty rounds](../../contrib/concept_paths/pause_cycles/RESULTS.md) and [plan](../../contrib/concept_paths/pause_cycles/PROTOCOL.md) |
| Wording, control conditions and tone | [Factorial label and connective experiment](../../contrib/concept_paths/mechanism_discovery/RESULTS.md) and [tone study](../../contrib/concept_paths/tone_injections/RESULTS.md) |
| Pilots, targeted directions, repeated ideas, adaptive guidance and cycling | [Illustrated reports, interactive viewers and study-specific analyses](../../reports/README.md) |

All numerical displays come from [the analysis code](analysis/). Appendix F summarizes the earlier screens from their study reports. The retrospective synthesis also adds simultaneous bands for 18 mean lag effects and decomposes late answers into discoveries, plausible repeats and invalid proposals. Reusing prefixes and questions is deliberate. The 16 reports are not independent replications.

## Before considering submission

- Independently check the manuscript, derivations, citations, experiment descriptions and disclosure with every author. The anonymous author block is intentional. The paper reports substantial AI assistance.
- Evaluate the primary codes with independent readers, including weak mentions and proposals containing multiple mechanisms. The current single AI reading is a material limitation. Bootstrap intervals cover question variation only.
- Treat the selected break at eight as exploratory. New questions, an additional model family and a compute-matched comparison starting from ordinary stagnant histories would directly test generalization.
- Check current venue rules and the complete blind package at submission time. The public source includes repository links and the earlier reports may reveal authorship. Use the separate supplement for anonymous review.
