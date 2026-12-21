"""Tests for equivalence, linkage, independence, exclusions and construction."""
import unittest
from itertools import product
import numpy as np
import trial as cfg
import machines as sim
import analyze_trials as an
import crossover as x


class TrialTests(unittest.TestCase):
    def test_complete_link_avoids_chaining(self):
        sims=np.array([[1,.89,.61],[.89,1,.8],[.61,.8,1]])
        self.assertEqual(an.clusters(sims,[0,1,2],.75),[(0,1),(2,)])
        self.assertEqual(an.clusters(sims,[0,1,2],.60),[(0,1,2)])

    def test_any_member_reference_match_vetoes_novelty(self):
        sims=np.array([[1,.89,.61],[.89,1,.75],[.61,.75,1]])
        self.assertEqual(an.score(sims,[0,1],[2],.75),(1,0))
        self.assertEqual(an.score(sims,[0,1],[2],.76),(1,1))
        self.assertEqual(an.score(sims,[0,1],None,.75),(1,None))
        self.assertEqual(an.score(sims,[],[2],.75),(0,0))

    def test_duplicate_invariance(self):
        sims=np.ones((6,6))
        self.assertEqual(an.score(sims,[0,1,2,3,4],[5],.85),(1,0))

    def test_screen(self):
        self.assertFalse(an.linked(dict(text=" "),[5,5]))
        self.assertTrue(an.linked(dict(text="x"),[-1,2]))
        self.assertFalse(an.linked(dict(text="x"),[-1,2],"strict"))
        self.assertFalse(an.linked(dict(text="x"),[-1,1]))

    def test_simulator_grammar(self):
        ts=sim.tasks()
        self.assertEqual(len({str((t["mid"],t["end"])) for t in ts}),16)
        for t in ts:
            for ed,count in zip(sim.EDITIONS,[16,12],strict=True):
                generated=[[]]
                for _ in range(3):
                    generated=[p+[i] for p in generated for i in sim.choices(t,p,ed)]
                self.assertEqual(len(generated),count)
                self.assertEqual(set(map(tuple,generated)),sim.routes(t,ed))
                self.assertEqual(sum(sim.execute(t,p,ed) for p in product(range(12),repeat=3)),count)
                self.assertFalse(sim.execute(t,[-1,4,8],ed))
                self.assertFalse(sim.execute(t,t["default"][:-1],ed))
            self.assertTrue(sim.execute(t,t["default"],"stock"))
            self.assertFalse(sim.execute(t,t["default"],"blocked"))

    def test_default_removed_and_reference(self):
        t=sim.inventory(0)
        alt=list(min(sim.routes(t,"blocked")))
        rows=[dict(arm=a,stock=dict(path=t["default"] if a=="ref" or d==0 else alt),H=[.5])
              for a in cfg.ARMS for d in range(10)]
        m=an.structure(dict(task=t,rows=rows),"stock")
        self.assertEqual(m["hot"]["groups"],1)
        self.assertEqual(m["hot"]["new"],1)
        self.assertEqual(m["hot"]["C"],.1)
        self.assertEqual(m["ref"]["groups"],0)
        self.assertIsNone(m["ref"]["new"])

    def test_sampling_units(self):
        keys=[t["id"] for t in cfg.items()+sim.tasks()]
        seeds=[cfg.seed(k,d,s) for k in keys for d in range(10) for s in ["paired","ref","route","route-ref"]]
        self.assertEqual(len(seeds),len(set(seeds)))
        self.assertEqual(len(x.ordering()),100)
        self.assertEqual(x.LEVELS["replay"],cfg.temp("hot","answer"))
        for a in x.CROSS[:-1]:
            self.assertNotEqual(x.LEVELS[a],cfg.temp(a,"answer"))

    def test_paired(self):
        group={str(i):{"p4":{"n":i+2},"hot":{"n":i}} for i in range(4)}
        diff=an.paired(group,["n"],("p4","hot"))
        self.assertEqual(diff["p4-hot"]["n"],[2,2,2,4,0,0])


if __name__=="__main__":
    unittest.main()
