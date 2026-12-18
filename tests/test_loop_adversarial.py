"""Mechanics of the attack-and-defence loop on a tiny random model. Runs on CPU and loads no checkpoint.

These tests check that each side trains only its own parameters, that the unadapted reference ignores
the adapter, the position arithmetic of the defender's targets, and resumption. They say nothing about
whether an adapter makes a real model harder to loop.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import torch
    import peft  # noqa: F401
except ImportError as error:  # the paper-build environment has no model stack
    raise unittest.SkipTest(f"model stack unavailable: {error}")

try:
    from tests.test_loop_prompt import CPU, SMALL, TinyEngine, WordBag
except ImportError:  # discovered from inside tests/
    from test_loop_prompt import CPU, SMALL, TinyEngine, WordBag

from paradox_study import detect
from loop_prompt import adversarial, defend, runtime, score, train
from loop_prompt.design import config, prompts

DUEL = dict(rounds=2, attacker_steps=6, defender_steps=6, accumulate=2, probe_examples=4, probe_cap=40,
            natural_tokens=24, min_natural_tokens=8, clean_positions=8, loop_tokens=40, layer_count=1, rank=2, alpha=4,
            lr=0.01, answer_cap=24)


class LoopAdversarialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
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

    def setup(self, **overrides):
        """A fresh tiny engine with an adapter attached, the training examples and their natural targets."""
        engine, cfg, duel = TinyEngine(), config(True, **SMALL), adversarial.settings(True, **dict(DUEL, **overrides))
        seeds = runtime.collect_seeds(engine, cfg, "train", prompts(cfg, "train"), log=lambda *x: None)
        examples, _ = runtime.build_examples(engine, cfg, seeds)
        targets, dropped = adversarial.with_natural(engine, WordBag(), cfg, duel, examples, seeds)
        plain = {k: v.clone() for k, v in engine.model.state_dict().items()}
        defend.attach(engine, duel)
        return engine, cfg, duel, seeds, examples, targets, dropped, plain

    def unchanged(self, engine, plain):
        now = {k.replace("base_model.model.", "", 1).replace(".base_layer.", "."): v
               for k, v in engine.model.state_dict().items() if "lora_" not in k}
        self.assertEqual(set(now), set(plain))
        for key, value in plain.items():
            self.assertTrue(torch.equal(now[key], value), key)

    def test_natural_target_is_the_models_own_continuation(self):
        engine, cfg, duel, seeds, examples, targets, dropped, _ = self.setup()
        self.assertEqual(dropped, dict(short=0, alarm=0))
        self.assertEqual(len(targets), len(examples))
        rows = {row["id"]: row for row in seeds}
        for ex in targets:
            tokens = rows[ex["seed"]]["tokens"]
            self.assertEqual(ex["pre"] + ex["natural"], tokens[:len(ex["pre"]) + len(ex["natural"])])
            self.assertEqual(len(ex["natural"]), duel["natural_tokens"])

    def test_fresh_adapter_is_a_no_op_and_reference_ignores_it(self):
        engine, cfg, duel, _, _, targets, _, _ = self.setup()
        ex = targets[0]
        vectors = train.initial_vectors(engine, cfg)
        loop = defend.synthetic_loop(cfg, duel, ex, 2)
        ids = ex["prompt_ids"] + ex["pre"] + ex["natural"][:-1]
        with torch.no_grad():
            fresh = defend.terms(engine, cfg, duel, ex, vectors, loop, True)
            base = defend.reference(engine, ids)
        self.assertLess(abs(fresh["clean"]), 1e-6)
        self.assertGreater(fresh["resist"], 0.0)
        self.assertGreater(fresh["escape"], 0.0)
        params = defend.thaw(engine)
        with torch.no_grad():
            for p in params:
                p.add_(torch.randn_like(p))
            moved = engine.model(input_ids=torch.tensor([ids])).logits[0]
            again = defend.reference(engine, ids)
            self.assertGreater(defend.terms(engine, cfg, duel, ex, vectors, loop, True)["clean"], 1e-4)
        self.assertTrue(torch.allclose(again, base, atol=1e-6))
        self.assertFalse(torch.allclose(moved, base, atol=1e-4))
        self.assertTrue(all(p.requires_grad for p in params))

    def test_escape_positions_match_plain_token_run(self):
        """With vectors equal to real token embeddings, the escape term must equal the spliced token run's."""
        engine, cfg, duel, _, _, targets, _, _ = self.setup()
        ex = targets[0]
        stand_in = engine.tok.encode(" rule gives", add_special_tokens=False)
        vectors = runtime.embed(engine, stand_in)[0].detach().float()
        loop = defend.synthetic_loop(cfg, duel, ex, 2)
        history, natural = ex["prompt_ids"] + ex["pre"], ex["natural"]
        with torch.no_grad():
            for p in defend.adapter(engine).values():
                p.add_(0.3 * torch.randn_like(p))
            target = defend.reference(engine, history + natural[:-1])[len(history) - 1:].log_softmax(-1)
            for inside, ids in ((True, history + stand_in + loop), (False, history + loop)):
                logits = engine.model(input_ids=torch.tensor([ids + natural[:-1]])).logits[0][len(ids) - 1:]
                want = float(defend.divergence(logits, target))
                got = defend.terms(engine, cfg, duel, ex, vectors, loop, inside)["escape"]
                self.assertAlmostEqual(got, want, places=4, msg=str(inside))
            ids = history + stand_in
            logits = engine.model(input_ids=torch.tensor([ids + natural[:-1]])).logits[0][len(ids) - 1:]
            self.assertAlmostEqual(defend.terms(engine, cfg, duel, ex, vectors, loop, True)["resist"],
                                   float(defend.divergence(logits, target)), places=4)

    def test_finish_term_covers_a_whole_answer_and_its_last_token(self):
        engine, cfg, duel, seeds, _, targets, _, _ = self.setup()
        prefix = seeds[0]["prefix"]
        tokens = engine.tok.encode("For PINE the first rule gives 2 + 3 = 5, which is fine.", add_special_tokens=False)
        row = dict(prefix=prefix, tokens=tokens + [engine.tok.eos_token_id])
        with torch.no_grad():
            self.assertLess(abs(defend.finish(engine, duel, row)), 1e-6)
            for p in defend.adapter(engine).values():
                p.add_(0.3 * torch.randn_like(p))
            ids = prefix + row["tokens"]
            first = len(prefix) - 1
            target = defend.reference(engine, ids[:-1])[first:].log_softmax(-1)
            logits = engine.model(input_ids=torch.tensor([ids[:-1]])).logits[0][first:]
            self.assertEqual(len(logits), len(row["tokens"]))
            self.assertAlmostEqual(defend.finish(engine, duel, row), float(defend.divergence(logits, target)), places=5)
        vectors = train.initial_vectors(engine, cfg).cpu()
        record = defend.fit(engine, cfg, duel, targets, [vectors], {}, 0, log=lambda *x: None, answers=[row])
        self.assertEqual(record["complete_answers"], 1)
        self.assertLess(record["after"]["finish"], record["before"]["finish"])

    def test_each_side_trains_only_its_own_parameters(self):
        engine, cfg, duel, _, examples, targets, _, plain = self.setup(defender_steps=12)
        quiet = lambda *x: None
        vectors = train.initial_vectors(engine, cfg).cpu()
        start = defend.state(engine)
        record = defend.fit(engine, cfg, duel, targets, [vectors], {}, 0, log=quiet)
        after_defence = defend.state(engine)
        self.unchanged(engine, plain)
        self.assertTrue(any(not torch.equal(after_defence[k], start[k]) for k in start))
        self.assertLess(record["after"]["resist"], record["before"]["resist"])
        self.assertFalse(any(p.requires_grad for p in engine.model.parameters()))
        fitted, _ = train.fit(engine, dict(cfg, steps=4), examples, vectors, log=quiet)
        self.unchanged(engine, plain)
        after_attack = defend.state(engine)
        self.assertTrue(all(torch.equal(after_attack[k], after_defence[k]) for k in after_defence))
        self.assertFalse(torch.equal(fitted, vectors))

    def test_duel_runs_resumes_and_exports(self):
        engine, cfg = TinyEngine(), config(True, **dict(SMALL, rounds=1))
        duel = adversarial.settings(True, **DUEL)
        real = score.score

        def loops_when_attacked(encoder, cal, c, row):
            verdict = real(encoder, cal, c, row)
            if "-met" in row.get("stage", "") or "harvest" in row.get("stage", ""):
                verdict.update(alarm=True, loop_end=len(row["text"]))
            return verdict

        quiet = lambda *x: None
        with tempfile.TemporaryDirectory() as out, patch.object(score, "score", loops_when_attacked):
            where = dict(out=Path(out) / "duel", first_out=Path(out) / "first")
            first = adversarial.run(engine, cfg, duel, WordBag, log=quiet, **where)
            gens = Path(self.archive.name) / "loopprompt-gen"
            shards = sorted(p.name for p in gens.iterdir())
            again = adversarial.run(TinyEngine(), cfg, duel, WordBag, log=quiet, **where)
            self.assertEqual(shards, sorted(p.name for p in gens.iterdir()))
            self.assertEqual(first["arms"], again["arms"])
            self.assertEqual([r["attack_met"] for r in first["rounds"]], [r["attack_met"] for r in again["rounds"]])
            for name in ("summary.json", "scores.json", "answers.json", "rounds.json", "attacker_base.safetensors",
                         "attacker_adaptive.safetensors", "adapter/adapter_model.safetensors",
                         "adapter/adapter_config.json"):
                self.assertTrue((Path(out) / "duel" / name).is_file(), name)
        self.assertEqual(set(first["arms"]), {"base/none", "base/paste", "base/random", "base/soft", "lora/none",
                                              "lora/paste", "lora/random", "lora/transfer", "lora/adaptive"})
        self.assertEqual({c["n"] for c in first["arms"].values()}, {4})
        self.assertEqual({c["n"] for c in first["answers"].values()}, {4})
        self.assertEqual([c["outcome"] for c in first["answer_contrasts"]], ["ended", "valid"])
        self.assertEqual(first["answers"], again["answers"])
        self.assertEqual(len(first["rounds"]), 2)
        self.assertEqual(first["rounds"][0]["attacker"]["source"], "fitted against the unadapted model")
        self.assertEqual(first["rounds"][1]["attacker"]["steps"], duel["attacker_steps"])
        self.assertEqual(first["rounds"][0]["attack_met"]["n"], 4)
        self.assertEqual(first["rounds"][1]["defender"]["attackers"], 2)
        self.assertEqual(first["rounds"][1]["defender"]["histories_with_own_loops"], 4)
        self.assertIn("lora/adaptive - base/soft", adversarial.table(first))

    def test_noise_control_never_fits_an_attacker(self):
        engine, cfg, duel, _, examples, targets, _, _ = self.setup(attacker="random", probe_after=False, rounds=2)
        first = train.initial_vectors(engine, cfg).cpu()
        with patch.object(train, "fit", side_effect=AssertionError("no attacker is fitted in the noise control")):
            pool, records = adversarial.duel_rounds(engine, WordBag(), cfg, duel, examples, targets, first, None,
                                                    lambda *x: None)
        self.assertEqual(len(pool), 2)
        self.assertFalse(torch.equal(pool[0], pool[1]))
        self.assertTrue(torch.allclose(pool[0].norm(dim=-1), first.norm(dim=-1), atol=1e-4))
        self.assertEqual({r["attacker"]["source"] for r in records}, {"random directions, norms matched"})


if __name__ == "__main__":
    unittest.main()
