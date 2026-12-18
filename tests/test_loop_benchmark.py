"""Mechanics of the benchmark runner, its report and the post hoc repetition measure. Runs on CPU, loads no checkpoint.

A tiny random model with a random adapter answers a few made-up items. The tests check batching, the
pairing of the adapted and unadapted rows, resumption, answer parsing and the report's arithmetic.
They say nothing about any real model's accuracy.
"""
import csv
import importlib.util
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import torch
    from peft import LoraConfig, get_peft_model
    from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers
    from transformers import AutoModelForCausalLM, AutoTokenizer, PreTrainedTokenizerFast, Qwen3Config, Qwen3ForCausalLM
except ImportError as error:  # the paper-build environment has no model stack
    raise unittest.SkipTest(f"model stack unavailable: {error}")

ROOT = Path(__file__).resolve().parents[1]
TASKS = ["arc", "winogrande", "logiqa"]


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run, report, posthoc = script("loop_benchmark_run"), script("loop_benchmark_report"), script("loop_posthoc_repeats")


def build(folder):
    items = {
        "arc": [dict(id=f"arc-{i}", task="arc", question=f"Which planet number {i} is largest?",
                     options=["Mars", "Jupiter", "Venus", "Earth"][:4 if i else 3], answer=1, gen=True) for i in range(6)],
        "winogrande": [dict(id=f"winogrande-{i}", task="winogrande", sentence=f"Sarah was better than Maria so _ got case {i}.",
                            options=["Sarah", "Maria"], answer=i % 2, gen=True) for i in range(6)],
        "logiqa": [dict(id=f"logiqa-{i}", task="logiqa", passage="All parks are north of the hall. " * (i + 1),
                        question="Which follows?", options=["The park is north.", "The hall is north.", "Neither.", "Both."],
                        answer=0, gen=i < 5) for i in range(6)]}
    (folder / "items").mkdir()
    for task, rows in items.items():
        (folder / "items" / f"{task}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    corpus = [json.dumps(r) for rows in items.values() for r in rows] + [
        run.ASK + " A. B. C. D. Passage: Question: Choices: Answer: Sentence: Choose the option that correctly fills the blank"]
    special = ["<|endoftext|>", "<|im_start|>", "<|im_end|>", "<think>", "</think>"]
    raw = Tokenizer(models.BPE())
    raw.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    raw.decoder = decoders.ByteLevel()
    raw.train_from_iterator(corpus, trainers.BpeTrainer(vocab_size=400, special_tokens=special, show_progress=False,
                                                        initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
    tok = PreTrainedTokenizerFast(tokenizer_object=raw, eos_token="<|im_end|>", pad_token="<|endoftext|>")
    tok.chat_template = ("{% for m in messages %}<|im_start|>{{ m['role'] }}\n{{ m['content'] }}<|im_end|>\n{% endfor %}"
                         "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}")
    torch.manual_seed(0)
    model = Qwen3ForCausalLM(Qwen3Config(vocab_size=len(tok), hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                                         num_attention_heads=4, num_key_value_heads=2, head_dim=8,
                                         max_position_embeddings=4096)).eval()
    model.generation_config.eos_token_id = tok.eos_token_id
    tok.save_pretrained(folder / "model")
    model.save_pretrained(folder / "model")
    adapted = get_peft_model(model, LoraConfig(r=2, lora_alpha=4, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM"))
    with torch.no_grad():
        for name, p in adapted.named_parameters():
            if "lora_B" in name:
                p.add_(0.5 * torch.randn_like(p))
    adapted.save_pretrained(folder / "adapter")
    return items


def benchmark(folder, out, *extra):
    argv = ["loop_benchmark_run.py", "--items", str(folder / "items"), "--out", str(folder / out), "--adapter", str(folder / "adapter"),
            "--model", str(folder / "model"), "--device", "cpu", "--dtype", "float32", "--budget", "40", "--gen-batch", "4",
            "--ll-batch", "4", *extra]
    with patch.object(sys, "argv", argv), patch("builtins.print"):
        run.main()
    with open(folder / out / "rows.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


class LoopBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        cls.items = build(cls.folder)
        cls.rows = benchmark(cls.folder, "both")
        cls.by = {(r["task"], r["mode"], r["decoding"], r["model"], r["id"]): r for r in cls.rows}
        cls.tok = AutoTokenizer.from_pretrained(cls.folder / "model")
        cls.model = AutoModelForCausalLM.from_pretrained(cls.folder / "model").eval()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_every_item_is_scored_once_for_each_model(self):
        self.assertEqual(len(self.by), len(self.rows))
        generated = sum(r["gen"] for rows in self.items.values() for r in rows)
        self.assertEqual(len(self.rows), 2 * (18 + 2 * generated))

    def test_batched_likelihoods_match_one_at_a_time(self):
        for task, rows in self.items.items():
            for item in rows:
                want = []
                for context, continuation in run.loglik_requests(item):
                    c = self.tok.encode(context, add_special_tokens=False)
                    y = self.tok.encode(continuation, add_special_tokens=False)
                    with torch.no_grad():
                        steps = self.model(input_ids=torch.tensor([(c + y)[:-1]])).logits[0].log_softmax(-1)
                    want.append(float(sum(steps[len(c) - 1 + j, t] for j, t in enumerate(y))))
                got = self.by[(task, "loglik", "-", "base", item["id"])]
                for a, b in zip(want, got["scores"]):
                    self.assertAlmostEqual(a, b, places=3)
                self.assertEqual(got["pred"], max(range(len(want)), key=lambda i: want[i]))
        changed = sum(self.by[(t, "loglik", "-", "base", r["id"])]["scores"] != self.by[(t, "loglik", "-", "lora", r["id"])]["scores"]
                      for t, rows in self.items.items() for r in rows)
        self.assertEqual(changed, 18)

    def test_unadapted_rows_ignore_the_adapter(self):
        for task, rows in self.items.items():
            for item in rows[:3]:
                chat = self.tok.apply_chat_template([{"role": "user", "content": run.gen_prompt(item)}], tokenize=False,
                                                    add_generation_prompt=True, enable_thinking=True)
                ids = self.tok.encode(chat, add_special_tokens=False)
                with torch.no_grad():
                    out = self.model.generate(input_ids=torch.tensor([ids]), max_new_tokens=40, do_sample=False,
                                              pad_token_id=self.tok.pad_token_id)[0, len(ids):].tolist()
                end = next((j for j, t in enumerate(out) if t == self.tok.eos_token_id), None)
                out = out if end is None else out[:end + 1]
                self.assertEqual(self.tok.decode(out, skip_special_tokens=False), self.by[(task, "gen", "greedy", "base", item["id"])]["text"])

    def test_adapter_alone_repeats_the_paired_rows_and_a_rerun_adds_none(self):
        alone = benchmark(self.folder, "alone", "--only", "lora")
        self.assertEqual({r["model"] for r in alone}, {"lora"})
        self.assertEqual(len(alone), len(self.rows) // 2)
        for r in alone:
            twin = self.by[(r["task"], r["mode"], r["decoding"], "lora", r["id"])]
            self.assertEqual((r.get("text"), r.get("scores"), r["pred"], r.get("seed")),
                             (twin.get("text"), twin.get("scores"), twin["pred"], twin.get("seed")))
        self.assertEqual(len(benchmark(self.folder, "both")), len(self.rows))

    def test_answer_parsing(self):
        parse = run.parse_answer
        self.assertEqual(parse("<think>x ANSWER: A</think>\nSo.\nANSWER: C", 4), (True, 2))
        self.assertEqual(parse("<think>x</think>\n**ANSWER: b**", 4), (True, 1))
        self.assertEqual(parse("<think>x</think>\nANSWER: (D)", 4), (True, 3))
        self.assertEqual(parse("<think>x</think>\nThe answer is B.", 4), (True, None))
        self.assertEqual(parse("<think>still thinking ANSWER: A", 4), (False, None))
        self.assertEqual(parse("<think>x</think>\nANSWER: E", 4), (True, None))
        self.assertEqual(parse("<think>x</think>\nANSWER: Apple", 4), (True, None))
        boxed = dict(answered=False, pred=None)
        self.assertEqual(report.lenient(dict(boxed, text="<think>x</think>\n$$\n\\boxed{\\text{D}}\n$$")), 3)
        self.assertEqual(report.lenient(dict(boxed, text="<think>x</think>\n\\boxed{A} then \\boxed{B}")), 1)
        self.assertIsNone(report.lenient(dict(boxed, text="<think>\\boxed{C}")))
        self.assertIsNone(report.lenient(dict(boxed, text="<think>x</think>\nThe answer is B.")))
        self.assertEqual(report.lenient(dict(answered=True, pred=2, text="<think>x</think>\nANSWER: C \\boxed{A}")), 2)

    def test_repetition_measures(self):
        loop = list(range(100, 140)) + [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] * 12
        found = run.repeats(loop)
        self.assertTrue(found["ends_in_cycle"])
        self.assertEqual(found["period"], 10)
        self.assertGreater(found["copied_share"], 0.5)
        fresh = run.repeats(list(range(300)))
        self.assertFalse(fresh["ends_in_cycle"])
        self.assertEqual(fresh["copied_share"], 0.0)
        before = list(range(1000, 1100))
        stuck = posthoc.measures(before, before[-20:] * 10)
        self.assertTrue(stuck["ends_in_cycle"])
        self.assertEqual(stuck["period"], 20)
        self.assertEqual(stuck["copied_share"], 185 / 200)  # the first 15 runs straddle the cut and are new
        left = posthoc.measures(before, before[-20:] * 5 + list(range(2000, 2100)))
        self.assertFalse(left["ends_in_cycle"])
        self.assertEqual((left["first_half"], left["second_half"]), (0.85, 0.0))
        self.assertEqual(posthoc.measures(before, list(range(3000, 3200)))["copied_share"], 0.0)
        pasted = posthoc.history(dict(example="C01-00-m-n512-c60", span_tokens=10, arm="paste"), dict(tokens=before))
        self.assertEqual(pasted, before[:60] + before[50:60] * 3)
        self.assertEqual(posthoc.history(dict(example="C01-00-m-n512-c60", span_tokens=10, arm="soft"), dict(tokens=before)), before[:60])

    def test_report_arithmetic(self):
        self.assertAlmostEqual(report.mcnemar([1] * 15 + [0] * 3, [0] * 15 + [1] * 3)[2],
                               2 * sum(math.comb(18, k) for k in range(4)) / 2 ** 18)
        self.assertEqual(report.mcnemar([1, 0, 1], [1, 0, 1]), (0, 0, 1.0))
        benchmark(self.folder, "alone", "--only", "lora")
        manifest = dict(runs=[dict(path="both/rows.jsonl", budget=40, models=dict(base="unadapted", lora="adapter")),
                              dict(path="alone/rows.jsonl", budget=40, models=dict(lora="copy"))],
                        tasks=TASKS, models=["unadapted", "adapter", "copy"], pairs=[["adapter", "unadapted"], ["adapter", "copy"]],
                        draws=200, seed=1)
        items = report.load_runs(str(self.folder), manifest)
        report.write_items(self.folder / "items.csv.gz", items)
        first = (self.folder / "items.csv.gz").read_bytes()
        again = report.read_items(self.folder / "items.csv.gz")
        report.write_items(self.folder / "items.csv.gz", again)
        self.assertEqual(first, (self.folder / "items.csv.gz").read_bytes())
        per_model, contrasts, by_budget = report.tables(again, manifest)
        self.assertEqual(by_budget, [])
        for row in per_model:
            if row["model"] == "copy" or row["scoring"] != "strict":
                continue
            mode, decoding = ("loglik", "-") if row["setting"] == "likelihood" else ("gen", row["setting"].split("-")[0])
            name = dict(unadapted="base", adapter="lora")[row["model"]]
            chosen = [r for r in self.rows if (r["mode"], r["decoding"], r["model"]) == (mode, decoding, name)
                      and row["task"] in (r["task"], "pooled")]
            self.assertEqual(row["n"], len(chosen))
            self.assertAlmostEqual(row["accuracy"], sum(r["correct"] for r in chosen) / len(chosen))
        same = [c for c in contrasts if (c["first"], c["second"]) == ("adapter", "copy")]
        self.assertTrue(same and all(c["difference"] == 0 and c["lo"] == 0 and c["hi"] == 0 for c in same))
        self.assertTrue(all(c["mcnemar_p"] in ("", 1.0) for c in same))
        report.write(self.folder / "contrasts.csv", contrasts)
        with open(self.folder / "contrasts.csv", newline="") as f:
            self.assertEqual(len(list(csv.DictReader(f))), len(contrasts))

    def test_committed_tables_follow_from_the_committed_items(self):
        home = ROOT / "contrib" / "loop_prompt" / "results" / "benchmark"
        manifest = json.loads((ROOT / "configs" / "loop_prompt" / "benchmark.json").read_text())
        made = report.tables(report.read_items(home / "items.csv.gz"), manifest)
        for name, rows in zip(("models.csv", "contrasts.csv", "by_budget.csv"), made):
            report.write(self.folder / name, rows)
            self.assertEqual((self.folder / name).read_bytes(), (home / name).read_bytes(), name)

    def test_results_page_matches_its_files(self):
        page = script("loop_results_readme")
        self.assertEqual(page.page(), (ROOT / "contrib" / "loop_prompt" / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
