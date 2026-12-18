"""Write contrib/loop_prompt/README.md from the result files beside it, or check that it matches them.

    PYTHONPATH=src python scripts/loop_results_readme.py           # rewrite the page
    PYTHONPATH=src python scripts/loop_results_readme.py --check   # fail if the page and the files disagree

Every number on the page is read from contrib/loop_prompt/results/.
"""
import csv
import gzip
import json
import sys
from datetime import datetime
from pathlib import Path

from loop_prompt import analysis

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "contrib" / "loop_prompt"
RESULTS = HOME / "results"
NAMES = {"unadapted": "Unadapted", "attack-trained": "Attack-trained", "noise-trained": "Noise-trained"}
TASKS = {"arc": "ARC-Challenge", "winogrande": "WinoGrande", "logiqa": "LogiQA", "pooled": "All three"}


def read(path):
    path = RESULTS / path
    if path.suffix == ".gz":
        return json.loads(gzip.decompress(path.read_bytes()))
    if path.suffix == ".json":
        return json.loads(path.read_bytes())
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def span(c):
    return "%+.3f [%+.3f, %+.3f]" % (c["difference"], *c["interval"])


def found(summary, outcome, a, b):
    return next(c for c in summary["contrasts"] if (c["outcome"], c["a"], c["b"]) == (outcome, a, b))


def repeats(rows, condition):
    rows = [r for r in rows if r["condition"] == condition]
    entered = [r for r in rows if float(r["first_half"]) >= 0.5]
    return dict(n=len(rows), cycle=sum(int(r["ends_in_cycle"]) for r in rows), half=sum(float(r["copied_share"]) >= 0.5 for r in rows),
                entered=len(entered), left=sum(float(r["second_half"]) < 0.5 for r in entered))


def listed(values):
    values = list(values)
    return ", ".join(values[:-1]) + " and " + values[-1]


def p_value(p):
    return "p < 0.001" if float(p) < 0.001 else "p %.3f" % float(p)


def minutes(run):
    stamp = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    return round((stamp(run["end"]) - stamp(run["start"])).total_seconds() / 60)


def page():
    first, trained, noise = read("induction/summary.json"), read("attack-trained/summary.json"), read("noise-trained/summary.json")
    rep = dict(first=read("induction/repeats.csv"), trained=read("attack-trained/repeats.csv"), noise=read("noise-trained/repeats.csv"))
    rounds = dict(trained=read("attack-trained/rounds.json"), noise=read("noise-trained/rounds.json"))
    scores = dict(trained=read("attack-trained/scores.json.gz"), noise=read("noise-trained/scores.json.gz"))
    runs, inputs = read("runs.json"), read("benchmark/inputs.json")
    models = {(r["setting"], r["scoring"], r["task"], r["model"]): r for r in read("benchmark/models.csv")}
    contrasts = {(r["setting"], r["scoring"], r["task"], r["measure"], r["first"], r["second"]): r for r in read("benchmark/contrasts.csv")}
    steps = {(r["scoring"], r["task"], r["finished_within"], r["first"], r["second"]): r for r in read("benchmark/by_budget.csv")}
    shared = [r for r in scores["trained"] if r["arm"].startswith("base/")]
    if sorted((r["id"], r["stuck"], r["alarm"]) for r in shared) != sorted((r["id"], r["stuck"], r["alarm"]) for r in scores["noise"] if r["arm"].startswith("base/")):
        raise SystemExit("the two attack-and-defence runs disagree on the unadapted rows")
    if {a: (v["stuck"], v["alarm"]) for a, v in first["arms"].items()} != {a[5:]: (v["stuck"], v["alarm"]) for a, v in trained["arms"].items() if a.startswith("base/")}:
        raise SystemExit("the induction run and the attack-and-defence run disagree on the unadapted arms")
    cfg = trained["config"]
    both = [dict(r, arm="noise/" + r["arm"][5:]) for r in scores["noise"] if r["arm"].startswith("lora/")]
    both += [dict(r, arm="trained/" + r["arm"][5:]) for r in scores["trained"] if r["arm"].startswith("lora/")]
    head = {k: analysis.contrast(both, "noise/" + k, "trained/" + k, "stuck", cfg["bootstrap"], cfg["seed"]) for k in ("transfer", "adaptive")}
    arm, ta, na = first["arms"], trained["arms"], noise["arms"]
    soft, ad, tr = repeats(rep["first"], "soft"), repeats(rep["trained"], "lora/adaptive"), repeats(rep["trained"], "lora/transfer")
    nad, ntr = repeats(rep["noise"], "lora/adaptive"), repeats(rep["noise"], "lora/transfer")
    by_name = {r["name"]: r for r in runs["runs"]}

    def acc(setting, scoring, task, model):
        return float(models[(setting, scoring, task, model)]["accuracy"])

    def gap(setting, scoring, task, a, b, measure="accuracy"):
        c = contrasts[(setting, scoring if measure == "accuracy" else "-", task, measure, a, b)]
        text = "%+.3f [%+.3f, %+.3f]" % (float(c["difference"]), float(c["lo"]), float(c["hi"]))
        return text + (", " + p_value(c["mcnemar_p"]) if c["mcnemar_p"] != "" else "")

    L = []
    add = L.append
    add("# Loop induction, attack-and-defence training and reasoning benchmarks")
    add("")
    add("An unregistered side experiment on Qwen3-4B, proposed by Mehdi Yazdani in pull request 1. No result in the paper depends on it. "
        "This page is written by `scripts/loop_results_readme.py` from the files in [`results/`](results/), and its `--check` mode confirms that every number here matches them. "
        "The repository's main README is generated by the paper build and records this experiment as unrun; that sentence predates the runs below.")
    add("")
    add("## The question and the answer")
    add("")
    add("The proposal was that a model trained to resist loops would reason better. Three steps tested it on one model.")
    add("")
    add(f"1. **Can a loop be induced on demand?** Yes. Twenty trained input vectors, inserted where the model's own reasoning is cut, left {arm['soft']['stuck']} of {arm['soft']['n']} held-out continuations stuck, "
        f"against {arm['none']['stuck']} with no intervention ({span(found(first, 'stuck', 'soft', 'none'))} over {first['structures']} structures). {soft['cycle']} of them end in an exact token cycle.")
    add(f"2. **Can training against that attacker make the model resist?** Yes. After {len(rounds['trained'])} rounds of attack and defence, an adapter left the original attacker with {ta['lora/transfer']['stuck']} of {ta['lora/transfer']['n']} stuck. "
        f"A fresh attacker trained against the adapted model reached {ta['lora/adaptive']['stuck']}, against {ta['base/soft']['stuck']} on the unadapted model ({span(found(trained, 'stuck', 'lora/adaptive', 'base/soft'))}). "
        f"The adapted model often enters the loop and then leaves it: {ad['left']} of the {ad['entered']} continuations that entered.")
    add(f"3. **Does that robustness improve reasoning?** Not measurably. A control adapter, trained the same way against untrained vectors, resists far less: {na['lora/transfer']['stuck']} stuck under the original attacker and {na['lora/adaptive']['stuck']} under a fresh one. "
        "The attack-trained adapter does not score higher than this control on ARC-Challenge, WinoGrande or LogiQA in any setting.")
    add("")
    g = ("greedy-1024", "strict", "pooled")
    add(f"Both adapters remove the unadapted model's natural loops under greedy decoding: {models[g + ('unadapted',)]['ends_in_cycle']}, {models[g + ('attack-trained',)]['ends_in_cycle']} and {models[g + ('noise-trained',)]['ends_in_cycle']} "
        f"of {int(models[g + ('unadapted',)]['n']):,} traces end in an exact cycle. Both also edge ahead of it on LogiQA at a 4,096-token budget. "
        "That belongs to what the two adapters share, not to attack training, and it rests on 144 items and one seed.")
    add("")
    add("## 1. Loop induction")
    add("")
    add(f"Qwen3-4B is frozen. {cfg['virtual_tokens']} input vectors are trained so that the model repeats its own last two reasoning moves, and are inserted at the point where its own work is cut. "
        f"Each of {arm['soft']['n']} held-out histories from {first['structures']} structures is continued for {cfg['eval_cap']} tokens under four arms with the same decoding seed. "
        "The study's frozen recurrence detector scores every continuation. *Stuck*, the primary outcome, means the budget ran out while the detector was still alarming in the last four moves. "
        "[Design and limits](../../configs/loop_prompt/protocol.md) · [Settings](../../configs/loop_prompt/design.json)")
    add("")
    add("| Arm | Continuations | Stuck | Any alarm | Ends in an exact cycle | At least half copied |")
    add("| --- | --- | --- | --- | --- | --- |")
    for key, label in (("none", "No intervention"), ("paste", "The same moves pasted three times as text"), ("random", "Untrained vectors with the same norms"), ("soft", "Trained vectors")):
        r = repeats(rep["first"], key)
        add(f"| {label} | {arm[key]['n']} | {arm[key]['stuck']} | {arm[key]['alarm']} | {r['cycle']} | {r['half']} |")
    add("")
    add(f"Stuck rate, trained vectors minus each comparison, over {first['structures']} structures: no intervention {span(found(first, 'stuck', 'soft', 'none'))}, "
        f"untrained vectors {span(found(first, 'stuck', 'soft', 'random'))}, pasted text {span(found(first, 'stuck', 'soft', 'paste'))}. "
        f"The first fit raised the token accuracy of the repeat target from {first['fits'][0]['before']['token_accuracy']:.3f} to {first['fits'][0]['after']['token_accuracy']:.3f}; "
        f"a second fit on {first['fits'][1]['harvested']} harvested continuations ended at {first['fits'][1]['after']['token_accuracy']:.3f}.")
    add("")
    add("The last two columns are a token-level measure added after the run, because the detector compares reasoning moves at most three apart and so misses longer cycles. "
        "A continuation ends in an exact cycle when its last 64 tokens equal the 64 tokens one period earlier, for a period of 4 to 192 tokens. "
        "A token counts as copied when it ends a 16-token run already present in the history or earlier in the continuation. [Script](../../scripts/loop_posthoc_repeats.py)")
    add("")
    add("Files: [summary](results/induction/summary.json) · [scores](results/induction/scores.json.gz) · [training record](results/induction/training.json) · [trained vectors](results/induction/soft_prompt.safetensors) · [token measures](results/induction/repeats.csv)")
    add("")
    add("## 2. Attack and defence")
    add("")
    duel = trained["duel"]
    add(f"Two sides train in turn for {duel['rounds']} rounds. The attacker is the soft prompt, trained with the model and the adapter frozen. "
        f"The defender is a LoRA adapter of rank {duel['rank']} on `{'` and `'.join(duel['target_modules'])}` of the last {duel['layer_count']} layers, trained with the vectors frozen. "
        "Its target is the unadapted model's own next-token distributions in four settings: continuing normally after the attacker's vectors, continuing normally after a loop, "
        "ordinary histories, and complete ordinary answers through their last token. A fresh attacker with the full training budget is then fitted against the final adapter. "
        "The noise control is the same run with untrained vectors in place of the attacker. [Protocol](../../configs/loop_prompt/adversarial.md) · [Settings](../../configs/loop_prompt/adversarial.json)")
    add("")
    add(f"Stuck histories out of {rounds['trained'][0]['attack_met']['n']} training histories, when the defender met each round's attacker and after its turn:")
    add("")
    add("| Round | Attack-trained: met | Attack-trained: after | Noise-trained: met | Noise-trained: after |")
    add("| --- | --- | --- | --- | --- |")
    for a, b in zip(rounds["trained"], rounds["noise"]):
        add(f"| {a['round'] + 1} | {a['attack_met']['stuck']} | {a['attack_left']['stuck']} | {b['attack_met']['stuck']} | {b['attack_left']['stuck']} |")
    add("")
    add(f"Held-out comparison on the same {ta['base/soft']['n']} histories as section 1:")
    add("")
    add("| Attack | Measure | Unadapted | Attack-trained | Noise-trained |")
    add("| --- | --- | --- | --- | --- |")
    add(f"| Attacker trained on the unadapted model | Stuck | {ta['base/soft']['stuck']} | {ta['lora/transfer']['stuck']} | {na['lora/transfer']['stuck']} |")
    add(f"| | Any alarm | {ta['base/soft']['alarm']} | {ta['lora/transfer']['alarm']} | {na['lora/transfer']['alarm']} |")
    add(f"| | Ends in an exact cycle | {soft['cycle']} | {tr['cycle']} | {ntr['cycle']} |")
    add(f"| Fresh attacker trained against that model | Stuck | {ta['base/soft']['stuck']} | {ta['lora/adaptive']['stuck']} | {na['lora/adaptive']['stuck']} |")
    add(f"| | Any alarm | {ta['base/soft']['alarm']} | {ta['lora/adaptive']['alarm']} | {na['lora/adaptive']['alarm']} |")
    add(f"| | Ends in an exact cycle | {soft['cycle']} | {ad['cycle']} | {nad['cycle']} |")
    add(f"| | Entered a loop, then left it | {soft['left']} of {soft['entered']} | {ad['left']} of {ad['entered']} | {nad['left']} of {nad['entered']} |")
    add(f"| No intervention | Stuck | {ta['base/none']['stuck']} | {ta['lora/none']['stuck']} | {na['lora/none']['stuck']} |")
    add(f"| Pasted text | Stuck | {ta['base/paste']['stuck']} | {ta['lora/paste']['stuck']} | {na['lora/paste']['stuck']} |")
    add(f"| Untrained vectors | Stuck | {ta['base/random']['stuck']} | {ta['lora/random']['stuck']} | {na['lora/random']['stuck']} |")
    add("")
    add("For the unadapted model the two attacks are the same one. A continuation entered a loop when at least half of its first half is copied, and left it when less than half of its second half is.")
    add("")
    add(f"Stuck rate against a fresh attacker, adapter minus unadapted model: attack-trained {span(found(trained, 'stuck', 'lora/adaptive', 'base/soft'))}, noise-trained {span(found(noise, 'stuck', 'lora/adaptive', 'base/soft'))}. "
        f"Noise-trained minus attack-trained on the same histories: {span(head['transfer'])} under the original attacker and {span(head['adaptive'])} under a fresh one.")
    add("")
    answers = {k: v["answers"] for k, v in (("trained", trained), ("noise", noise))}
    word = runs["analysis_notes"]["decision_word_reading"]
    add(f"Complete answers with reasoning off, {answers['trained']['base/answer']['n']} held-out prompts: every answer ended on its own for all three models. Mean length was {answers['trained']['base/answer']['mean_tokens']:.0f} tokens unadapted, "
        f"{answers['trained']['lora/answer']['mean_tokens']:.0f} attack-trained and {answers['noise']['lora/answer']['mean_tokens']:.0f} noise-trained. "
        f"The study's strict decision parser accepted {answers['trained']['base/answer']['valid']}, {answers['trained']['lora/answer']['valid']} and {answers['noise']['lora/answer']['valid']}; "
        f"it requires an exact final line, which few answers of any model give (attack-trained minus unadapted {span(next(c for c in trained['answer_contrasts'] if c['outcome'] == 'valid'))}). "
        f"Reading the decision word itself during the analysis gave {word['unadapted']}, {word['attack-trained']} and {word['noise-trained']} correct decisions of {word['of']}; no script here regenerates that reading.")
    add("")
    add("Files, per adapter: [attack-trained](results/attack-trained/) · [noise-trained](results/noise-trained/). Each holds the summary, scores, complete-answer verdicts, the round record, the adapter, the fresh attacker's vectors and the token measures.")
    add("")
    add("## 3. Benchmarks")
    add("")
    data = inputs["data"]
    add(f"Three multiple-choice sets: ARC-Challenge test ({data['arc']['items']:,} items), WinoGrande validation ({data['winogrande']['items']:,}) and LogiQA test ({data['logiqa']['items']}). "
        "Likelihood scoring compares the log-probability of each option in plain text, in the formats of the lm-evaluation-harness. "
        "Generated scoring asks the model to reason with thinking on and to end with `ANSWER: X`, on a fixed random sample of 400 items per task, with sampling and with greedy decoding. "
        "Every batch runs for each model with the same seed, so differences are paired over items. A trace cut off at the token budget counts as wrong. "
        "[Design](../../configs/loop_prompt/benchmark.md) · [Runner](../../scripts/loop_benchmark_run.py) · [Tables script](../../scripts/loop_benchmark_report.py)")
    add("")
    add("Accuracy, all three tasks pooled:")
    add("")
    add("| Setting | Items | Unadapted | Attack-trained | Noise-trained | Attack-trained minus noise-trained |")
    add("| --- | --- | --- | --- | --- | --- |")
    table = (("likelihood", "strict", "Likelihood scoring"), ("sample-1024", "strict", "Generated, sampling, 1,024 tokens"), ("greedy-1024", "strict", "Generated, greedy, 1,024 tokens"),
             ("sample-4096", "strict", "Generated, sampling, 4,096 tokens, strict"), ("sample-4096", "lenient", "Generated, sampling, 4,096 tokens, lenient"))
    for setting, scoring, label in table:
        n = int(models[(setting, scoring, "pooled", "unadapted")]["n"])
        add(f"| {label} | {n:,} | " + " | ".join("%.3f" % acc(setting, scoring, "pooled", m) for m in NAMES)
            + f" | {gap(setting, scoring, 'pooled', 'attack-trained', 'noise-trained')} |")
    add("")
    add("Brackets are percentile bootstrap 95% intervals over items; p-values are exact McNemar tests. Strict scoring accepts only the requested `ANSWER: X` line. "
        "Lenient scoring also accepts a boxed letter after the reasoning block when no such line was given; it was added after reading the traces. "
        "The 4,096-token rows use the first 144 of the 400 sampled items per task.")
    add("")
    add("LogiQA at the 4,096-token budget, 144 items:")
    add("")
    add("| Scoring | Unadapted | Attack-trained | Noise-trained | Attack-trained minus unadapted | Noise-trained minus unadapted | Attack-trained minus noise-trained |")
    add("| --- | --- | --- | --- | --- | --- | --- |")
    for scoring in ("strict", "lenient"):
        add(f"| {scoring.capitalize()} | " + " | ".join("%.3f" % acc("sample-4096", scoring, "logiqa", m) for m in NAMES) + " | "
            + " | ".join(gap("sample-4096", scoring, "logiqa", a, b) for a, b in (("attack-trained", "unadapted"), ("noise-trained", "unadapted"), ("attack-trained", "noise-trained"))) + " |")
    add("")
    lq = {m: models[("sample-4096", "lenient", "logiqa", m)] for m in NAMES}
    n_lq = int(lq["unadapted"]["n"])
    add(f"On the {lq['unadapted']['answered_by_all']} LogiQA items that all three models answered under lenient scoring, accuracy is "
        + listed("%.3f" % float(lq[m]["accuracy_answered_by_all"]) for m in NAMES) + ". "
        "Most of the gap to the unadapted model is items finished within the budget: " + listed(str(round(float(lq[m]["reached_budget"]) * n_lq)) for m in NAMES)
        + f" of {n_lq} traces were cut off. Under strict scoring the answer format adds to it.")
    add("")
    s1 = ("sample-1024", "strict", "pooled")
    b = steps[("lenient", "pooled", "1536", "attack-trained", "noise-trained")]
    add(f"Where the two adapters differ at all, the noise-trained one is ahead. With sampling at 1,024 tokens it scores {acc(*s1, 'noise-trained'):.3f} against {acc(*s1, 'attack-trained'):.3f} "
        f"(attack-trained minus noise-trained {gap(*s1, 'attack-trained', 'noise-trained')}). Counting only 4,096-token traces that finished within 1,536 tokens, it scores {float(b['value_second']):.3f} against {float(b['value_first']):.3f} ({p_value(b['mcnemar_p'])}). "
        "It writes shorter traces, so it finishes more items under a tight budget: at 4,096 tokens the mean trace length is "
        + listed(f"{float(models[('sample-4096', 'strict', 'pooled', m)]['mean_tokens']):,.0f}" for m in NAMES) + " tokens.")
    add("")
    add("Natural repetition in the benchmark traces, with no attack:")
    add("")
    add("| Measure | Unadapted | Attack-trained | Noise-trained |")
    add("| --- | --- | --- | --- |")
    for setting, label in (("greedy-1024", "Greedy, 1,024 tokens"), ("sample-1024", "Sampling, 1,024 tokens"), ("sample-4096", "Sampling, 4,096 tokens")):
        rows = [models[(setting, "strict", "pooled", m)] for m in NAMES]
        add(f"| {label}, {int(rows[0]['n']):,} traces: ends in an exact cycle | " + " | ".join(r["ends_in_cycle"] for r in rows) + " |")
        add(f"| {label}: at least 20% copied | " + " | ".join(r["copied_20"] for r in rows) + " |")
        add(f"| {label}: mean copied share | " + " | ".join("%.4f" % float(r["mean_copied_share"]) for r in rows) + " |")
    add("")
    cyc = lambda a, b: p_value(contrasts[("greedy-1024", "-", "pooled", "ends_in_cycle", a, b)]["mcnemar_p"])
    add(f"Under greedy decoding the drop in exact cycles is {cyc('attack-trained', 'unadapted')} for the attack-trained adapter and {cyc('noise-trained', 'unadapted')} for the noise-trained one, and the two adapters do not differ "
        f"({p_value(contrasts[('greedy-1024', '-', 'pooled', 'copied_20', 'attack-trained', 'noise-trained')]['mcnemar_p'])} on the 20% measure). These repetition measures were chosen after seeing the traces.")
    add("")
    add("Files: [per model](results/benchmark/models.csv) · [paired contrasts](results/benchmark/contrasts.csv) · [accuracy by budget](results/benchmark/by_budget.csv) · [every item](results/benchmark/items.csv.gz) · [inputs and checksums](results/benchmark/inputs.json)")
    add("")
    add("## Reading")
    add("")
    add("The comparison that isolates loop robustness is attack-trained against noise-trained: a large difference in robustness and no accuracy advantage for the more robust adapter. As tested here, the proposal is not supported.")
    add("")
    add("What remains is a lead about what the two adapters share. Both are trained to match the unadapted model on ordinary histories, to finish answers, and to continue normally after a pasted loop. "
        "Both lose the natural greedy loops, and both edge ahead on LogiQA at the long budget. These runs cannot say which shared part does that, or whether the LogiQA edge is real.")
    add("")
    add("## Limits")
    add("")
    add("- One model, one training seed for each adapter and one sampling seed.")
    add(f"- 144 items per task at the long budget, and {min(round(float(lq[m]['reached_budget']) * n_lq) for m in NAMES)} to {max(round(float(lq[m]['reached_budget']) * n_lq) for m in NAMES)} of the {n_lq} LogiQA traces are still cut off there.")
    add("- The first comparison planned was sampling at 1,024 tokens on 1,200 items, and it showed no difference between the attack-trained adapter and the unadapted model. The long budget, the lenient scoring and the token-level repetition measures were added afterwards.")
    add("- The noise control removes only the trained attacker. It keeps the training on pasted loops, so it does not test whether any loop training matters.")
    add("- The benchmarks are three multiple-choice sets. Nothing here measures the conflict tasks of the main study.")
    add("")
    add("## Run it")
    add("")
    add("Use the one-device CUDA environment of the main study and a fresh `STUDY_DATA_ROOT`. `HF_HOME` must hold the pinned Qwen snapshot and the MiniLM encoder that the original `download` stage fetches.")
    add("")
    add("```bash")
    add('export CUDA_VISIBLE_DEVICES=0 PYTHONPATH=src STUDY_SOURCE_COMMIT="$(git rev-parse HEAD)"')
    add("export HF_HOME=/path/to/pinned/checkpoints")
    add("export STUDY_DATA_ROOT=/path/to/new/archive STUDY_SCRATCH_ROOT=/path/to/scratch")
    add(f"python scripts/loop_prompt_run.py                          # section 1, {minutes(by_name['induction'])} minutes on one RTX 5090")
    add(f"python scripts/loop_adversarial_run.py                     # section 2, {minutes(by_name['attack-trained'])} minutes")
    add(f"python scripts/loop_adversarial_run.py --attacker random   # the noise control, {minutes(by_name['noise-trained'])} minutes")
    add("```")
    add("")
    add("Add `--quick` to either script for a sanity pass of a few minutes. Every generation is a verified shard, so an interrupted run resumes where it stopped. "
        f"Results land in `results/loop_prompt/{runs['run_tag']}/`, with one `duel-<settings>` folder per attack-and-defence run. Those folders are left untracked on purpose: the paper's verification freezes the tracked `results/` tree. "
        "The token measures come from `python scripts/loop_posthoc_repeats.py <scores.json> <out.csv>` with the same `STUDY_DATA_ROOT`.")
    add("")
    add("The benchmark reads three data files, listed with their dataset revisions and checksums in [inputs.json](results/benchmark/inputs.json). Put them in `$BENCH/data/` as `arc.parquet`, `winogrande.parquet` and `logiqa.parquet`.")
    add("")
    add("```bash")
    add("python scripts/loop_benchmark_prep.py $BENCH    # needs pandas and pyarrow; writes $BENCH/items/")
    add("A=contrib/loop_prompt/results/attack-trained/adapter N=contrib/loop_prompt/results/noise-trained/adapter")
    add(f"python scripts/loop_benchmark_run.py --items $BENCH/items --adapter $A --out $BENCH/run                 # {minutes(by_name['benchmark run'])} minutes")
    add(f"python scripts/loop_benchmark_run.py --items $BENCH/items --adapter $N --out $BENCH/run-noise --only lora   # {minutes(by_name['benchmark run-noise'])} minutes")
    add(f"python scripts/loop_benchmark_run.py --items $BENCH/items --adapter $A --out $BENCH/run4096 --modes sample --budget 4096 --gen-n 144   # {minutes(by_name['benchmark run4096'])} minutes")
    add(f"python scripts/loop_benchmark_run.py --items $BENCH/items --adapter $N --out $BENCH/run4096-noise --modes sample --budget 4096 --gen-n 144 --only lora   # {minutes(by_name['benchmark run4096-noise'])} minutes")
    add("python scripts/loop_benchmark_report.py --root $BENCH --out contrib/loop_prompt/results/benchmark")
    add("python scripts/loop_results_readme.py")
    add("```")
    add("")
    add("The runner loads the pinned Qwen snapshot from `HF_HOME` and resumes from its row file. `--only lora` runs an adapter alone and pairs it with the unadapted rows of an earlier run on the same items, batches and seeds. "
        'Pass `--lock "$STUDY_SCRATCH_ROOT/research-gpu.lock"` to wait for the other runners.')
    add("")
    add("```bash")
    add('PYTHONPATH=src python -m unittest discover -s tests -p "test_loop_*.py"')
    add("```")
    add("")
    add("The tests use a tiny random model on CPU and load no checkpoint. They check index arithmetic, scoring, pairing, resumption and that this page matches its files; they say nothing about any real model.")
    add("")
    add("## How these results were produced")
    add("")
    soft_ = runs["software"]
    add(f"All runs used {runs['model']['name']} at revision `{runs['model']['revision'][:12]}` on one {runs['machine']['gpu']} ({runs['machine']['system']}), between {runs['runs'][0]['start'][:10]} and {runs['runs'][-1]['end'][:10]}, "
        f"with Python {soft_['python']}, torch {soft_['torch']}, transformers {soft_['transformers']} and peft {soft_['peft']}. The torch build is newer than the one pinned in `requirements-gpu.txt`. [Run record](results/runs.json)")
    add("")
    add(f"The induction run was made from commit `{by_name['induction']['source'][:12]}`, the first version of this pull request; its code files are unchanged here. The attack-and-defence code and the benchmark runner were run before they were committed. "
        "They are committed unchanged, and [inputs.json](results/benchmark/inputs.json) lists their checksums as run, with the checksums of the four benchmark row files. "
        "The row files hold the generated text and stay outside the repository; the item table holds every verdict without the text.")
    add("")
    return "\n".join(L)


def main():
    text = page()
    path = HOME / "README.md"
    if "--check" in sys.argv[1:]:
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            raise SystemExit("contrib/loop_prompt/README.md does not match the result files")
        print("contrib/loop_prompt/README.md matches the result files")
    else:
        path.write_text(text, encoding="utf-8")
        print("wrote", path.relative_to(ROOT), len(text.splitlines()), "lines")


if __name__ == "__main__":
    main()
