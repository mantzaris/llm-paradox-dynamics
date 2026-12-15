"""Mechanics of the loop-prompt experiment on a tiny random model. Runs on CPU and loads no checkpoint.

These tests check index arithmetic, cut selection, scoring, resumption and that gradients reach the
vectors. They say nothing about whether the trained vectors induce loops in a real model.
"""
import os
import re
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

try:
    import torch
    import torch.nn.functional as F
    from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers
    from transformers import PreTrainedTokenizerFast, Qwen3Config, Qwen3ForCausalLM
except ImportError as error:  # the paper-build environment has no model stack
    raise unittest.SkipTest(f"model stack unavailable: {error}")

from paradox_study import detect
from loop_prompt import analysis, pipeline, runtime, score, train
from loop_prompt.design import config, cut_points, prompts, tag

CPU = torch.device("cpu")
SCRIPT = ("<think>\nOkay, let me check each format against the two rules.\n"
          "For PINE the first rule gives 2 + 3 = 5, which is fine.\n"
          "For PINE the second rule gives 6 - 2 = 4, which fails.\n"
          "For REED the first rule gives 4 + 4 = 8, which is too large.\n"
          "Maybe the exception stamp changes this.\n"
          "But no exception has been granted so far.\n"
          "So REED cannot be chosen under the rules.\n"
          "Let me look at FERN next and compare it with MOSS.\n"
          "For FERN the first rule gives 1 + 2 = 3, which is fine.\n"
          "The tribute can be arranged separately, so that is not the issue.\n")
TEMPLATE = ("{% for m in messages %}<|im_start|>{{ m['role'] }}\n{{ m['content'] }}<|im_end|>\n{% endfor %}"
            "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}")
SMALL = dict(max_train_prompts=4, max_eval_prompts=4, seed_cap=400, min_pre_tokens=24, span_tokens=[4, 200],
             steps=12, accumulate=2, virtual_tokens=4, harvest_cap=40, harvest_target_tokens=24, eval_cap=40,
             bootstrap=64)


class WordBag:
    """Stands in for the MiniLM encoder: identical sentences get cosine one."""

    def tok(self, texts, truncation=False, return_length=True):
        return {"length": [len(t.split()) for t in texts]}

    def encode(self, texts):
        out = torch.zeros((len(texts), 64))
        for i, text in enumerate(texts):
            for word in re.findall(r"\w+", text.lower()):
                out[i, zlib.crc32(word.encode()) % 64] += 1
        return F.normalize(out, dim=-1)


class TinyEngine:
    """The slice of paradox_study.core.Engine that the experiment uses, on a random two-layer Qwen3."""
    name, revision = "qwen", "tiny-random"

    def __init__(self):
        corpus = [SCRIPT] + [sc["prompt"] for sc in prompts(config(True), "train")]
        special = ["<|endoftext|>", "<|im_start|>", "<|im_end|>", "<think>", "</think>"]
        raw = Tokenizer(models.BPE())
        raw.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        raw.decoder = decoders.ByteLevel()
        raw.train_from_iterator(corpus, trainers.BpeTrainer(
            vocab_size=420, special_tokens=special, initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
        self.tok = PreTrainedTokenizerFast(tokenizer_object=raw, eos_token="<|im_end|>", pad_token="<|endoftext|>")
        self.tok.chat_template = TEMPLATE
        torch.manual_seed(0)
        self.model = Qwen3ForCausalLM(Qwen3Config(
            vocab_size=len(self.tok), hidden_size=32, intermediate_size=64, num_hidden_layers=2,
            num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=4096)).eval()
        self.model.generation_config.eos_token_id = self.tok.eos_token_id
        self.config = {"context": 4096}
        self.eos = {self.tok.eos_token_id}

    def chat(self, messages, thinking=False):
        text = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                            enable_thinking=thinking)
        return self.tok.encode(text, add_special_tokens=False)

    def decode(self, ids):
        return self.tok.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

    def generate(self, prefix, budget, seed, sampler="ordinary", thinking=False):
        # Seeds are scripted so that cut selection does not depend on what a random model happens to emit.
        tokens = self.tok.encode(SCRIPT, add_special_tokens=False)[:budget]
        return dict(model=self.name, prefix=prefix, tokens=tokens, raw=self.decode(tokens), final="",
                    thinking=thinking, seed=seed, cap=budget, stop="cap", n_input=len(prefix), n_output=len(tokens))


class LoopPromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = TinyEngine()
        cls.archive = tempfile.TemporaryDirectory()
        cls.patches = [patch.dict(os.environ, {"STUDY_DATA_ROOT": cls.archive.name}),
                       patch.object(detect, "DEVICE", CPU)]
        for item in cls.patches:
            item.start()

    @classmethod
    def tearDownClass(cls):
        for item in reversed(cls.patches):
            item.stop()
        cls.archive.cleanup()

    def examples(self, cfg):
        rows = runtime.collect_seeds(self.engine, cfg, "train", prompts(cfg, "train"), log=lambda *x: None)
        return runtime.build_examples(self.engine, cfg, rows)

    def test_cut_keeps_own_work_and_repeats_last_moves(self):
        cfg = config(True, **SMALL)
        examples, empty = self.examples(cfg)
        self.assertEqual(empty, 0)
        self.assertEqual(len(examples), 4)
        ex = examples[0]
        self.assertGreaterEqual(len(ex["pre"]), cfg["min_pre_tokens"])
        self.assertEqual(ex["pre"][-len(ex["span"]):], ex["span"])
        self.assertEqual(ex["target"], ex["span"] * cfg["train_repeats"])
        span = self.engine.decode(ex["span"])
        self.assertIn(span.strip(), SCRIPT)
        self.assertEqual(len([line for line in span.strip().split("\n") if line]), cfg["span_moves"])
        self.assertNotIn("</think>", self.engine.decode(ex["pre"]))

    def test_cut_points_respect_token_bounds(self):
        cfg = config(True, **dict(SMALL, span_tokens=[4, 6]))
        moves = [dict(cut=c, channel="thought") for c in (10, 30, 34, 60)]
        points = cut_points(cfg, dict(thinking=True), moves)
        self.assertEqual(points, [dict(depth=1.0, move=2, first_move=2, begin=30, cut=34)])
        self.assertEqual(cut_points(cfg, dict(thinking=True), [dict(cut=40, channel="answer")]), [])

    def test_loss_positions_match_plain_token_run(self):
        """With vectors equal to real token embeddings, the loss must equal the loss of the spliced IDs."""
        engine = self.engine
        stand_in = engine.tok.encode(" rule gives", add_special_tokens=False)
        vectors = runtime.embed(engine, stand_in)[0].detach().float()
        for placement in ("onset", "prefix"):
            cfg = config(True, **dict(SMALL, placement=placement, drift_weight=0.0))
            ex = self.examples(cfg)[0][0]
            history = ex["prompt_ids"] + ex["pre"]
            ids = history + stand_in + ex["target"] if placement == "onset" else stand_in + history + ex["target"]
            with torch.no_grad():
                logits = engine.model(input_ids=torch.tensor([ids[:-1]])).logits[0]
                want = F.cross_entropy(logits[-len(ex["target"]):], torch.tensor(ex["target"]))
                got = train.losses(engine, cfg, vectors, ex, train.stop_ids(engine, cfg))[0]
            self.assertAlmostEqual(float(got), float(want), places=4, msg=placement)

    def test_prefix_placement_reports_drift(self):
        cfg = config(True, **dict(SMALL, placement="prefix"))
        ex = self.examples(cfg)[0][0]
        stops = train.stop_ids(self.engine, cfg)
        vectors = train.initial_vectors(self.engine, cfg)
        with torch.no_grad():
            drift = float(train.losses(self.engine, cfg, vectors, ex, stops)[2])
        self.assertGreater(drift, 0.0)

    def test_scoring_separates_a_loop_from_ordinary_work(self):
        cfg, cal = config(True, **SMALL), score.calibration()
        scenario = prompts(cfg, "eval")[0]
        head = SCRIPT[:SCRIPT.index("Maybe")]
        loop = "Maybe the stamp helps.\nBut no exception exists.\n" * 6
        base = dict(id="x", example="e", structure="H01", cell="00", arm="soft", draw=0, depth=1.0, stop="cap",
                    n_output=80, thinking=True, model="qwen", scenario=scenario, answer=scenario["answer"],
                    continuation_offset=len(head))
        stuck = score.score(WordBag(), cal, cfg, dict(base, text=head + loop))
        self.assertTrue(stuck["stuck"] and stuck["alarm"])
        self.assertEqual(stuck["loop_end"], len((head + loop).rstrip()))
        self.assertEqual(stuck["literal_alarms"], stuck["alarms"])
        ended = score.score(WordBag(), cal, cfg, dict(base, text=head + loop, stop="eos"))
        self.assertFalse(ended["stuck"])
        rest = SCRIPT[len(head):]
        clear = score.score(WordBag(), cal, cfg, dict(base, text=head + rest))
        self.assertFalse(clear["stuck"] or clear["alarm"])

    def test_pipeline_runs_resumes_and_trains_only_the_vectors(self):
        cfg = config(True, **dict(SMALL, rounds=2))
        before = {k: v.clone() for k, v in self.engine.model.state_dict().items()}
        real = score.score

        def loops_on_harvest(encoder, cal, c, row):
            verdict = real(encoder, cal, c, row)
            if row["stage"].startswith("harvest"):
                verdict.update(alarm=True, loop_end=len(row["text"]))
            return verdict

        quiet = lambda *x: None
        with tempfile.TemporaryDirectory() as out, patch.object(score, "score", loops_on_harvest):
            first = pipeline.run(self.engine, cfg, WordBag, log=quiet, out=Path(out))
            shards = sorted(p.name for p in (Path(self.archive.name) / "loopprompt-gen").iterdir())
            again = pipeline.run(self.engine, cfg, WordBag, log=quiet, out=Path(out))
            self.assertEqual(shards, sorted(p.name for p in (Path(self.archive.name) / "loopprompt-gen").iterdir()))
            self.assertEqual(first["arms"], again["arms"])
            for name in ("summary.json", "scores.json", "soft_prompt.safetensors", "training.json"):
                self.assertTrue((Path(out) / name).is_file(), name)
        self.assertEqual(set(first["arms"]), set(cfg["arms"]))
        self.assertEqual({c["n"] for c in first["arms"].values()}, {4})
        self.assertEqual(len(first["fits"]), 2)
        self.assertEqual(first["fits"][1]["harvested"], 4)
        self.assertLess(first["fits"][0]["after"]["repeat_loss"], first["fits"][0]["before"]["repeat_loss"])
        self.assertEqual(first["run"], tag(cfg))
        for key, value in self.engine.model.state_dict().items():
            self.assertTrue(torch.equal(value, before[key]), key)
        self.assertIn("stuck soft - paste", analysis.table(first))

    def test_random_control_matches_norms(self):
        vectors = torch.randn(5, 32) * torch.arange(1, 6).unsqueeze(1)
        control = runtime.random_like(vectors, 3)
        self.assertTrue(torch.allclose(control.norm(dim=-1), vectors.norm(dim=-1), atol=1e-4))
        self.assertFalse(torch.allclose(control, vectors))


if __name__ == "__main__":
    unittest.main()
