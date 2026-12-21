"""Fast checks of the study's contrasts, schedules and first-mention rule."""
import unittest
import numpy as np
import design_tone as cfg
from analyze_tone import PRIMARY, rescore, pair, REFUSAL, SWEAR
from analyze_timing import weights, band


class Tests(unittest.TestCase):
    def test_conditions(self):
        self.assertEqual(len(set(cfg.ARMS)),26)
        self.assertEqual(len(PRIMARY),10)
        self.assertEqual(len(set(PRIMARY)),10)
        self.assertEqual(len(cfg.GROUPS),2)

    def test_balance(self):
        for part, ts in cfg.GROUPS.items():
            for t in ts:
                variants = [[cfg.variant(t,s,d) for d in cfg.draws(part)] for s in cfg.STARTS]
                self.assertTrue(all(sorted(x)==[0,1] for x in variants + list(zip(*variants))))

    def test_contrasts(self):
        lib, guided = cfg.library()
        for part,ts in cfg.GROUPS.items():
            for t in ts:
                for s in cfg.STARTS:
                    for d in cfg.draws(part):
                        for q in cfg.TONES:
                            phrase = cfg.TONES[q][cfg.variant(t,s,d)]
                            for f in cfg.FRAMES:
                                a = f+"_"+q
                                k = cfg.action(t,s,d,a,8)
                                self.assertIn(phrase,lib[k])
                                self.assertEqual(k in guided,f!="n")
                                if f!="n":
                                    self.assertEqual(lib[k].replace("gets harder","gets easier"),lib[k+"e"])
                                    self.assertIn(cfg.base.BENEFITS[cfg.frame(t,s,d)],lib[k])
                                self.assertEqual(cfg.action(t,s,d,a,9),cfg.base.BASE)

    def test_only_one_pulse(self):
        t = next(iter(cfg.GROUPS.values()))[0]
        self.assertEqual(cfg.action(t,"b",4,"plain",8),"base")
        self.assertEqual(cfg.action(t,"b",4,"hot",8),"hot")
        self.assertTrue(all(cfg.action(t,"b",4,a,9)=="base" for a in cfg.ARMS))

    def test_first_visit(self):
        self.assertEqual(rescore("b",["a","c?","c","a"]),[0,0])
        self.assertEqual(rescore("a",["b","x","c","c"]),[1,0])
        self.assertEqual(rescore("a",["x","x","d?","d"]),[0,0])
        self.assertEqual(rescore("a",["b","d","a","f"]),[0,1])

    def test_wording_change(self):
        def example(text):
            return [dict(text=text,seed=j,prefix=[2],valid=True,code="b") for j in range(2)]
        z = dict(total=1,first=1,next=0)
        p = pair(example("More users"),example("More clients"),z,z)
        self.assertEqual(p["same"],0)
        self.assertEqual(p["changed_both_valid"],0)
        self.assertEqual(p["win"],0)
        self.assertEqual(p["absent"],0)

    def test_markers(self):
        self.assertTrue(SWEAR.search("Oh damn!"))
        self.assertFalse(SWEAR.search("A dam overflows."))
        self.assertTrue(REFUSAL.search("I can't assist with that."))
        self.assertFalse(REFUSAL.search("Customers cannot find help."))

    def test_question_draws(self):
        w = weights(24)
        self.assertTrue((w[:,:12].sum(1)==12).all() and (w[:,12:].sum(1)==12).all())
        b = band(w,{"equal":np.zeros(24),"fixed":np.ones(24)})
        self.assertEqual(b["equal"],[0]*5)
        self.assertEqual(b["fixed"],[1]*5)


if __name__ == "__main__":
    unittest.main()
