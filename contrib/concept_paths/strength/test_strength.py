"""Offline test suite. Pass a data folder as STRENGTH_DATA to check another copy."""
import json
import os
from pathlib import Path
import unittest
import numpy as np
from study import cfg, ARMS, load, limits, tension, v
import metrics
import semantic


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(os.environ.get("STRENGTH_DATA",cfg.HERE/"data"))
        cls.rows,cls.marks = load(cls.folder)
        cls.x,cls.context = semantic.read(cls.folder,cls.rows)
        cls.samples = metrics.dist_trials(cls.rows,cls.marks,cls.x,cls.context)
        cls.summary = json.loads((cls.folder/"summary.json").read_text())

    def test_paired_design(self):
        self.assertEqual(len(self.samples),1824)
        self.assertEqual(len(ARMS),len(set(ARMS)))
        for k,pool in self.rows.items():
            for d in range(4):
                self.assertEqual({pool[a,d]["seed"] for a in ARMS},{cfg.prescribed(k,d)})
                for a in ARMS:
                    r = pool[a,d]
                    if len(r["tokens"])<cfg.PULSE:
                        self.assertFalse(r["late"])
                    self.assertEqual(bool(r["late"]),self.samples[k,a,d]["late_hot"] is not None)

    def test_reversals(self):
        t = cfg.parents()["traffic"]["history"]["task"]
        for n in range(5):
            for d in range(4):
                s = cfg.rules(t,n,d)
                self.assertEqual(s.count("do not"),n)
                self.assertEqual(s.count("yes implies no"),n)
                self.assertEqual(s.count("no implies no"),4-n)
        self.assertEqual(len({cfg.rules(t,1,d) for d in range(4)}),4)
        self.assertEqual(len({cfg.rules(t,4,d) for d in range(4)}),1)
        self.assertEqual(cfg.insert(t,"gain8",0)[1],cfg.insert(t,"zero",0)[0])
        self.assertEqual(cfg.insert(t,"gain8",0)[0],cfg.insert(t,"four",0)[0])
        self.assertNotIn("do not",cfg.insert(t,"sham8",0)[0])

    def test_word_controls(self):
        for b in cfg.parents().values():
            t = b["history"]["task"]
            cues = limits.choices(t)
            self.assertEqual(cues["help"],tension.cue(t,"help"))
            self.assertEqual(cues["hurt"],tension.cue(t,"hurt"))
            for a,b in [("help","hurt"),("easier","harder")]:
                self.assertEqual(cues[a].replace("easier","harder"),cues[b])
        for key in ("again8","hurt12","hurt16","hurt32"):
            self.assertEqual(limits.pair(key),("hurt","help"))
        self.assertEqual(limits.pair("risk8"),("harder","easier"))

    def test_bounds_and_exclusion(self):
        for (k,a,d),s in self.samples.items():
            self.assertLessEqual(s["novel"],s["frame"])
            self.assertLessEqual(s["frame"],s["move"])
            self.assertLessEqual(s["move"],s["linked"])
            self.assertEqual(s["frame"],s["route"]+s["diagnosis"])
            self.assertTrue(0<=s["hot"]<=2)
            self.assertTrue(0<=s["copy"]<=1)
            if a in metrics.BASELINES:
                self.assertFalse(s["novel"])
            if s["level"]:
                self.assertIn(s["quote"],v.clean(self.rows[k][a,d]["text"]))

    def test_distance_reference(self):
        i = ARMS.index("hot")
        self.assertAlmostEqual(self.samples["traffic","hot",3]["hot"],
                               metrics.distance(self.x[0,3,i,2],self.x[0,0,i,2]))
        self.assertAlmostEqual(self.samples["traffic","help",2]["family"],0,places=5)
        self.assertEqual(self.x.shape,(12,4,38,3,384))
        self.assertEqual(self.context.shape,(12,2,384))

    def test_coverage_of_copy(self):
        self.assertEqual(metrics.covered([],list(range(100))),0)
        self.assertEqual(metrics.covered(list(range(24)),list(range(24))),1)
        self.assertEqual(metrics.covered([],list(range(20))*2),.5)
        self.assertEqual(metrics.covered([1]*12,[]),0)

    def test_report_totals(self):
        for a in ARMS:
            q = [s for k,s in self.samples.items() if k[1]==a]
            self.assertEqual(len(q),48)
            observed = metrics.rounded(metrics.aggregate(q))
            self.assertEqual(observed,self.summary["groups"][a])
            self.assertEqual(sum(observed["status"].values()),48)
            self.assertEqual(sum(observed["coverage"].values()),observed["frame"])
        self.assertNotIn("novel",self.summary["comparisons"]["hurt8-hot"])
        self.assertIn("novel",self.summary["comparisons"]["hurt8-hurt4"])

    def test_paired_replay_is_separate(self):
        self.assertEqual(self.summary["groups"]["hurt8"]["n"],48)
        self.assertEqual(self.summary["groups"]["again8"]["n"],48)
        g = self.summary["comparisons"]["hurt8-hot"]["frame"]
        self.assertEqual(len(g["leave_one"]),12)
        direct = self.summary["groups"]["hurt8"]["frame"]-self.summary["groups"]["hot"]["frame"]
        self.assertAlmostEqual(g["delta"],direct/48,places=6)


if __name__=="__main__":
    unittest.main()
