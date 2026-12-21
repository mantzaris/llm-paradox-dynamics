# Matched reasoning paths on Qwen3-4B

This separate exploratory experiment asks whether a brief interruption introduces a different, relevant mechanism while Qwen is already working on a task. See [the pilot results](RESULTS.md), [the reading protocol](protocol.md) and [the row-level audit](pilot/audit.csv). The original study files and results remain unchanged.

## Follow-up reports on sustained novelty

- [Alternating and pausing paradox](paradox_pauses/RESULTS.md) compares continuous guidance, regular breaks and a delayed break after eight rounds. On the added set of 12 questions, regular alternation produced 20 late discoveries and continuous paradox 18. A delayed four-round pause yielded 38.
- [Matched breaks after risk and temperature](pause_controls/RESULTS.md) applies the same schedule to both sets of 12 questions. Late discoveries changed from 40 to 76 after paradox, 51 to 43 after risk and 56 to 58 after elevated temperature. The full-run totals for paused paradox and instruction alone were 265 and 264. Both studies use the same novelty instruction and share the paradox observations.
- [Five pause timings and six rounds of follow-up](pause_timing/RESULTS.md) tests breaks after 2, 4, 6, 8 and 10 interventions. Paradox added 28, 17, 32, 36 and 26 sensible discoveries in the next four answers relative to continuing. The first two answers showed the clearest gain. No timing clearly prolonged it.
- [Repeated two-round breaks over 30 rounds](pause_cycles/RESULTS.md) compares six or eight interventions per cycle with matched risk, temperature and instruction alone. Paradox 8+2 added 18 discoveries over continued guidance across the two later breaks. In the final ten rounds, paradox 6+2 and 8+2 yielded 39 and 34 discoveries versus 57 with the instruction alone.
- [Profanity and interpersonal tone with paradox](tone_injections/RESULTS.md) compares 26 continuations of the same 96 histories. In the next two proposals, unmodified paradox yielded 30 new plausible causes, mild profanity 27 and strong profanity 19. Rude, condescending and demeaning remarks yielded 28, 22 and 29. None showed a clear benefit.

The [report index](../../reports/README.md) links all sixteen illustrated reports, offline viewers and detailed analyses.

## Inspect the completed pilot

Run the following in the repository root. The saved evidence can be checked with Python 3.12 and its standard library alone. Keep Python assertions enabled. The viewer is a standalone local file with no external resources.

```bash
cd contrib/concept_paths
python3 -B evidence.py pilot
python3 -B analyze.py --check
python3 -B viewer.py /tmp/reasoning-paths.html
python3 -B test_concept_paths.py -v
```

The tests automatically skip the four sampling tests when the model libraries are unavailable. The sampler tests run on CPU with a tiny randomly initialized transformer. They exercise context rebuilding, left-padded cached inference, entropy calibration and paired sampling by vocabulary ID.

## Design and relationship to Mehdi’s code

- The 50 prompts in `tasks.txt` each introduce a practical aim, a fixed constraint and an initial suggestion. Four possible alternative categories are withheld from the generator. The prompt asks the model to work through the suggestion first. The 12 pilot problems are the first 12 rows. This selection and the other design settings were chosen for an exploratory run.
- `experiment.py` uses Mehdi’s `loop_prompt.design.cut_points`, `runtime.assemble`, `runtime.embed`, `runtime.random_like` and `train.initial_vectors`, along with the existing reasoning segmenter, token offsets and deterministic seeding. It checks the SHA-256 of the merged 20 × 2,560 fitted prompt before use. Qwen is frozen. A thin local loader accepts a GPU UUID and enforces single-device execution.
- One Qwen thinking-mode reply is generated per task and cut at the first eligible move selected by the existing span rules at or beyond 150 tokens. Each draw is a paired sample across conditions. All arms receive identical per-step exponential noise indexed by vocabulary ID. The new sampler uses top-k 20 with no top-p truncation, which makes temperature matching monotone for fixed logits. This differs from the original loop study’s top-p setting.
- The related and unrelated asides are ordinary text. Both use a barber-style contradiction. The consistent twin swaps “do not” for “in fact” with the same token count. All three use the same interruption and return phrase. The relation is the profession named in the cue. The learned vectors were originally trained to cause copying and carry no explicit paradox label.
- After 64 sampled tokens the cache is rebuilt using only the task, original opening and generated bridge. Every inserted text or vector is dropped. The suffix contains up to 224 additional tokens with the original opening and bridge intact. An end-of-turn token stops scoring that row. The 288-token cap includes the first 64 tokens. The baseline is 0.6. All temporary changes end after 64 tokens except that the hot arm stays at 1.1.

| ID | Condition |
|---|---|
| `base` | No insertion, temperature 0.6 |
| `hot` | No insertion, sustained temperature 1.1 |
| `anneal` | No insertion, linear cooling from 1.1 to 0.6 |
| `related` | Textual paradox using the task profession |
| `unrelated` | Same paradox using a different profession |
| `resolved` | Logically consistent, length-matched textual twin |
| `matched` | No insertion, adaptive temperature matching the related branch’s top-20 entropy at each step |
| `weak_loop` | 60% initialization plus 40% fitted embeddings at the cut |
| `init` | Initial 20 token embeddings from Mehdi’s reconsideration cue |
| `random` | Fixed random directions with per-vector norms matched to the weakened prompt |

The entropy controller uses 17 bisection iterations on [0.005, 64] independently per draw. It runs on the no-insertion branch’s own current logits. Matching one scalar cannot reproduce a change in token rankings. The diagnostic at the first step is measured just once per problem, before any different continuations have been sampled. A return phrase changes syntax, so compare the two textual twins before interpreting first-step divergence.

## Rerun on a single GPU

Use a separate Python 3.12 environment. This pilot used the local CUDA 12.8 stack in `requirements-pilot.txt`. The paper environment has different package versions. The commands below assume that you are in this experiment directory. If you already have a compatible environment, skip installation. The explicit download step needs about 8.3 GB of cache space and network access on a cache miss. All actual inference runs offline.

```bash
python3.12 -m venv /tmp/concept-paths-env
source /tmp/concept-paths-env/bin/activate
python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements-pilot.txt
python -B checkpoints.py --download
nvidia-smi --query-gpu=index,name,uuid --format=csv
```

Expose exactly one BF16 GPU. The example selects the RTX 5000 Ada by name on a host with one such card. For multiple identical cards set `CUDA_VISIBLE_DEVICES` to one specific UUID. The pilot took about 187 seconds for generation, reserving at most 13.94 GB in PyTorch. The optional automated check used up to 29.93 GB with batch 24. Reduce the rating batch on a busy GPU. GPU jobs share the existing research lock under `STUDY_SCRATCH_ROOT`, defaulting to `/tmp`.

```bash
export CUDA_VISIBLE_DEVICES="$(nvidia-smi --query-gpu=name,uuid --format=csv,noheader | awk -F ', ' '/RTX 5000 Ada/ {print $2; exit}')"
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
out="$(mktemp -d /tmp/concept-paths.XXXXXX)"
python -B experiment.py --profile pilot --out "$out"
python -B evidence.py "$out"
python -B rate.py "$out" --batch 24 --out "$out/ratings.json"
gzip -n "$out/ratings.json"
```

`checkpoints.py` also accepts `--model-dir` and `--encoder-dir` to verify existing snapshots. Omit `--download` for a strictly offline check. Generation and rating accept the same model path. The Qwen folder must be the pinned snapshot named by its revision or contain a matching download receipt. Rating can use a local encoder directory. The original run used a temporary Qwen snapshot and an existing MiniLM copy whose six relevant files were byte-verified. See `pilot/provenance.json` for the exact hashes. The large base model and encoder are excluded from the evidence bundle.

Use `--profile smoke` for 1 problem × 2 draws × 10 conditions. The prospective `full` profile is 50 × 10 × 10 and includes the pilot tasks. It has not been run. It batches more rows, may need more memory and stops if any problem lacks a suitable cut. Do not treat it as independent confirmation. Use a new output directory per profile. Identical manifests can resume completed shards. Floating-point and batch effects can alter generated text between environments.

## Review and raw records

```bash
python -B evidence.py "$out" --packets > "$out/main.txt"
python -B evidence.py "$out" --packets --extra > "$out/additional.txt"
python -B evidence.py "$out" --packets --controls > "$out/controls.txt"
```

The separator ` // ` marks the intervention boundary. Packet IDs are shuffled within task. The main set contains the related paradox, sustained heat and the consistent twin. The second set contains baseline, entropy matching and weakened vectors. The remaining four conditions form the third set. Textual clues can make masking imperfect.

For a new run, score the new passages before unmasking. Create `reading.json`, `extra.json` and `controls.json` in its output folder using the pilot files as schemas. Each ID needs a category (1–4 as a string, a specific additional label, or empty), an exact suffix excerpt for positives, optional exact bridge evidence for the same mechanism, a note and any exact phrase in tension with the constraint. Include “Borderline” in the note to flag ambiguous positives. Keep internal newlines in quoted evidence. Never transfer scores from a previous run. With the automated scores and all three sets present, run `python -B analyze.py "$out"` to recompute both tables.

- Each compressed task JSON includes the common history, cue text or embedding length, first-token diagnostics and paired records. Each record contains sampled IDs, bridge, suffix, full continuation, seed, temperatures, entropy in bits, stopping reason and copy diagnostics. Raw draws start at 0. The audit, viewer and report use 1–4.
- `pilot/manifest.json` records the environment, settings and source hashes. Each task has a SHA-256 sidecar. The tests also verify the original prompt weights and configuration files.
- `pilot/ratings.json.gz` stores arm-masked Qwen votes, logits and MiniLM similarities. For the method question, options 1–4 are the task-specific categories, 5 is another new method, 6 is no new method and 7 is unrelated or incoherent. For constraints, 1 indicates explicit observance, 2 a conflict and 3 silence. Each is rated twice with reversed option ordering. An automatic positive requires the same label 1–5 in both orders. These are secondary diagnostics.
- `pilot/summary.json` includes per-task totals, paired differences, task-level bootstrap intervals, first-prediction distribution comparisons, entropy-match errors and a post hoc equal-budget comparison. `pilot/audit.csv` contains every decoded packet ID and evidence phrase. Distinct counts use the first new category per passage and count it once within each task and condition. MiniLM diversity averages pairwise cosine distance between later passages within the task and arm. The data support inspecting observable text, with no independent ground truth for hidden reasoning or correctness.
