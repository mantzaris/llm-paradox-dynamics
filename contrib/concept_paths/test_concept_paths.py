"""Run directly from this directory. The sampling tests use a tiny CPU model."""
import json
from types import SimpleNamespace
import unittest

import analyze
import design
import evidence


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = design.HERE / "pilot"
        cls.data = evidence.read(cls.path)

    def test_coverage_and_packets(self):
        packets = [evidence.masked(self.data, variant) for variant in (False, True, 2)]
        self.assertEqual([len(group) for group in packets], [144, 144, 192])
        self.assertEqual(len({analyze.key(r) for g in packets for r in g.values()}), 480)
        self.assertEqual(set(design.ARMS), set(analyze.READ))
        for b in self.data.values():
            self.assertEqual(b["inserts"]["weak_loop"]["positions"], 20)
            for r in b["records"]:
                self.assertEqual(r["text"], r["bridge"] + r["suffix"])

    def test_twin(self):
        for task in design.tasks():
            a = design.aside(task, "related")
            self.assertEqual(a.replace("do not", "in fact"), design.aside(task, "resolved"))
            self.assertNotEqual(task["group"], task["other"])
            self.assertEqual(a.replace(task["group"], task["other"]), design.aside(task, "unrelated"))
            self.assertEqual(design.aside(task, "base"), "")

    def test_temperature_schedule(self):
        self.assertAlmostEqual(design.heat("anneal", 0), design.HOT)
        self.assertAlmostEqual(design.heat("anneal", design.PULSE-1), design.BASE)
        for arm in design.ARMS:
            self.assertEqual(design.heat(arm, design.PULSE), design.HOT if arm == "hot" else design.BASE)

    def test_published_tables(self):
        for name, text in analyze.calculate(self.path).items():
            self.assertEqual((self.path / name).read_text(), text)
        out = json.loads((self.path / "summary.json").read_text())
        self.assertEqual(out["calibrated_steps"], 48*64)
        self.assertLess(out["mean_abs_bits"], .02)
        for pair, values in out["comparisons"].items():
            a, b = pair.split("-")
            self.assertEqual(sum(values[i] for i in ("a_only", "b_only", "both", "neither")), 48)
            self.assertEqual(values["a_only"] + values["both"], out["direct"][a]["new"])
            self.assertEqual(values["b_only"] + values["both"], out["direct"][b]["new"])

    def test_source_and_weights(self):
        meta = json.loads((self.path / "provenance.json").read_text())
        for path, digest in meta["config_hashes"].items():
            self.assertEqual(design.sha((design.ROOT / path).read_bytes()), digest)
        model = design.ROOT / "contrib/loop_prompt/results/induction/soft_prompt.safetensors"
        self.assertEqual(design.sha(model.read_bytes()), design.WEIGHTS)
        self.assertEqual(meta["qwen"]["sha"], design.REV)


class SamplerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import experiment
            import torch
            from transformers import Qwen3Config, Qwen3ForCausalLM
        except ImportError as e:
            raise unittest.SkipTest(f"Optional GPU packages unavailable: {e}")
        global exp, th
        exp, th = experiment, torch
        torch.manual_seed(19)
        config = Qwen3Config(vocab_size=64, hidden_size=32, intermediate_size=48, head_dim=8,
                            num_hidden_layers=1, num_attention_heads=4, num_key_value_heads=2)
        cls.engine = SimpleNamespace(model=Qwen3ForCausalLM(config).eval())

    def test_pulse_removal(self):
        e = self.engine
        ex = {"prompt_ids": [3, 4], "pre": [5, 6]}
        after = exp.history_after_pulse(e, ex, [[7, 8], [9, 10]])
        for block, bridge in zip(after, [[7, 8], [9, 10]]):
            th.testing.assert_close(block, exp.runtime.embed(e, [3, 4, 5, 6]+bridge))

    def test_cache_left_padding(self):
        e = self.engine
        prefixes = [[1, 2], [3, 4, 5, 6]]
        with th.inference_mode():
            _, cache, mask, pos = exp.prefill(e, [exp.runtime.embed(e, p) for p in prefixes])
            cached, *_ = exp.advance(e, th.tensor([7, 8]), cache, mask, pos)
            for i, ids in enumerate(prefixes):
                single, *_ = exp.prefill(e, [exp.runtime.embed(e, ids+[7+i])])
                th.testing.assert_close(cached[i], single[0], atol=1e-5, rtol=1e-5)

    def test_entropy_matching_and_ties(self):
        logits = th.tensor([[1., 0., -1.], [2., 0., -2.]])
        target = exp.entropy((logits / th.tensor([[.6], [1.1]])).softmax(-1))
        temps = exp.match_temperature(logits, target)
        th.testing.assert_close(temps, th.tensor([.6, 1.1]), atol=.0005, rtol=0)
        low = exp.match_temperature(th.zeros_like(logits), target)
        self.assertTrue((low < .006).all())

    def test_paired_races_follow_token_id(self):
        ids = th.tensor([[[1, 2, 0], [2, 0, 1]], [[1, 2, 0], [2, 0, 1]]])
        p = th.tensor([[[.5, .3, .2], [.3, .2, .5]]]).repeat(2, 1, 1)
        races = th.tensor([[1., 1., .01], [.01, 1., 1.]])
        self.assertEqual(exp.pick(ids, p, races).tolist(), [2, 2, 0, 0])


if __name__ == "__main__":
    unittest.main()
