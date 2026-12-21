# After the interruption

A five-turn follow-up on all 480 samples in the [mid-reasoning pilot](../README.md). Read the [findings](RESULTS.md) and the [design and reading rules](PROTOCOL.md). All recorded conversations are model generations for constructed problems.

## What the files contain

- `plan.py` fixes the conditions, shared questions, source mapping, and conversation construction. `continue_paths.py` resumes capped responses and runs the conversations. `recover.py` runs an additional test with full and shortened history. These use the same Qwen loader, chat model, sampling parameters, and pilot inputs as the original study. The vector intervention happened in that pilot and is never applied again.
- Each task in `data/` has a compressed JSON file and SHA-256 digest. The 40 initial rows extend the frozen pilot where needed. The 48 paths contain the initial public answer, five replies, and six greedy probes. Every newly sampled sequence has token IDs and a stop reason. Separate files hold paired recovery responses and the post hoc copying control. Draw indices inside the data start at zero. The report and viewer count from one.
- `records.py` checks the pilot links, sources, and sampling design. `verify_tokens.py` independently decodes all the new tokens. `reading.py` creates masked review sets and checks quoted evidence. The four reading JSON files are saved judgments by one AI reviewer, not outputs of a scoring model. The analysis is reproducible conditional on those labels. A new human reading can replace them using the same packet IDs.
- `measure.py` computes the MiniLM vectors on CPU and verifies the six encoder files against the pilot provenance. `patterns.py` relates high distances to the coded actions and tests the dependence on selected tasks. The array in `embedding.npy` is ordered by text type (reply then probe), task, draw, condition, time, dimension. `analysis.py` derives the numerical tables in `summary.json` and the uncertainty intervals. `explorer.py` embeds the complete public transcripts and pairwise distances in one offline HTML file.
- The `!` prefix in adjustment codes flags a possible conflict with the stated conditions or failure. A final plan flagged `tension` or `off` gets an empty action set in strict comparisons. `risk` records a separate feasibility concern. A missing trace key means there was no explicit evidence at that turn. The recovery file uses null for a negative judgment.

## Verify the saved experiment

Run these commands from this directory with Python 3.12 and NumPy. No GPU, network, model weights or external service is needed for the offline checks or viewer.

```bash
python -B records.py
python -B reading.py
python -B analysis.py --check
python -B patterns.py --check
python -B test_longitudinal.py -v
python -B explorer.py trajectories.html
```

To inspect the reading packets without the arm names, use the following commands. Omit `--task` to read all problems. Each adjustment code refers to the displayed failure and proposed correction. The last command shuffles the two transcript versions together.

```bash
python -B records.py --packets final --task clinic
python -B records.py --packets tracking --task clinic
python -B reading.py --show fix --task clinic
python -B reading.py --show recall
```

## Regenerate separately

Use the [pilot environment](../requirements-pilot.txt) and the two pinned model snapshots recorded in the pilot provenance. The saved GPU run used the original 4B checkpoint in BF16, an RTX 5000 Ada and a batch of 48. Set `CUDA_VISIBLE_DEVICES` to a single GPU and point `QWEN` and `ENCODER` at local snapshot directories. The first command also works without `--model-dir` if the pinned snapshot is in the Hugging Face cache.

```bash
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
python -B continue_paths.py --out run --model-dir "$QWEN" --batch 48
python -B recover.py run --model-dir "$QWEN"
python -B measure.py run --encoder "$ENCODER"
```

Use a fresh `run` directory. The first command can resume completed tasks with verified digests. The second and fourth commands replace their own derived files. Minor hardware, batching, or numerical changes can alter subsequent sampled text. Use the saved ratings only if the texts match. For a new corpus, read its final, tracking and adjustment packets first, save the three corresponding JSON maps, then read the recovery packets and save their map. Once labels are ready, run `python -B copy_control.py run --generate --model-dir "$QWEN"` for the transcript-copy control, then `python -B verify_tokens.py run --model-dir "$QWEN"`. Run `python -B analysis.py run`, `python -B patterns.py run` and `python -B explorer.py trajectories.html --folder run`. The checks use Python assertions, so keep optimization disabled.

## Reading conventions

The initial audit followed the first qualifying intervention in the pilot suffix. This analysis follows that particular mechanism, even when a later reply offers a different one. For example, a price discount on entry differs from a discount on concessions. Explicit division of two nurses’ roles requires evidence of both jobs. A tour for testing counts as live interpretation only if explicitly guided. Deliberate immobilization counts when movement or securing the item is explicit. A generic improvement in padding alone does not suffice. The related measure for final plans records all concrete additional mechanisms the reviewer identified, including later arrivals. In-school practice across days, physical models and peer instruction are separate mechanisms. The coding allows timed offers, contests and ticket giveaways but flags discounts when the posted price is fixed. These judgments are contestable. The results include sensitivity checks.

The distance reference rotates hot draws 1 → 2 → 3 → 4 → 1 within each problem. No rotation adds an independent task. The final and adjustment comparisons use the same indexing. Pair keys in the summary are ordered left then right. A paired extra counts if one side contributes at least one action absent on the other side. Each side can contribute. The per-task count vector is ordered as left positive, right positive, left extra, right extra, different sets, different usable adjustments, usable pairs, different adjustment with equal final sets, different adjustment with two empty final sets, left positive alone, right positive alone. Three-number intervals are the observed mean and 2.5th and 97.5th percentiles of 10,000 whole-problem draws. The twelve problems were hand constructed. These intervals describe variation across these cases.
