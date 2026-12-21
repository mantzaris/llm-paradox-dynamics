"""Small hand checks independent of model weights."""
import unittest
from analyze_discovery import unique, behavior, discovery
from analyze_isolation import factorial, CELLS, joined
import discovery as cfg
import isolate as iso


class Measures(unittest.TestCase):
    def test_weak_veto_draw_and_family(self):
        rows = [dict(arm=a,code=c,broad=g,valid=ok,draw=d,name=c)
                for a,c,g,ok,d in (("p","x","A",False,0),("p","s","B",True,1),
                                  ("p","s","B",True,6),("p","t","A",True,0),
                                  ("r","t","A",False,2),("r","u","B",True,3),
                                  ("r","s","B",True,8))]
        self.assertEqual(unique(rows,"p",["r"]),{"s"})
        self.assertFalse(unique(rows,"p",["r"],"broad"))
        b = discovery({"test":rows},["p","r"],keys=["test"])["arms"]["p"]
        self.assertEqual((b["count"],b["recurring"]),(1,1))

    def test_jump_vs_dispersion(self):
        def measure(codes):
            return behavior([dict(start=s, code=c, valid=c!="x", leakage=c=="x")
                             for s in "ab" for c in codes])
        same = measure("cccc")
        self.assertEqual((same["jump"],same["third"],same["dispersion"]),(1,1,0))
        split = measure("acdx")
        self.assertEqual((split["jump"],split["third"],split["leakage"]),(5/8,4/8,2/8))
        self.assertAlmostEqual(split["dispersion"],4/12)

    def test_signs(self):
        x = factorial(dict(p=[8],rb=[6],pw=[3],r=[1]),CELLS)
        self.assertEqual([x[m][0] for m in ("label","relation","interaction")],[2,5,0])

    def test_controls(self):
        for t in cfg.tasks():
            k=t["id"]
            self.assertEqual(sorted(cfg.card(k,d) for d in range(4)),list(range(4)))
            for d in range(4):
                c={**cfg.cues(t,d),**iso.cues(t,d)}
                self.assertEqual(c["p"].replace("paradox.","risk."),c["rb"])
                self.assertEqual(c["pw"].replace("paradox.","risk."),c["r"])
                self.assertEqual(c["pw"].replace(" while "," because "),c["p"])
                if "odd" in c:
                    self.assertEqual(c["odd"].replace("false.","true."),c["plain"])
                    self.assertEqual(c["neg"].replace("false.","true."),c["pos"])

    def test_join(self):
        t=joined(cfg.HERE/"data")
        self.assertEqual(sum(map(len,t.values())),3712)
        for k,rows in t.items():
            seen={}
            for r in rows:
                if "raw" in r:
                    self.assertEqual(seen.setdefault(r["text"],r["raw"]),r["raw"])
                if r["draw"]>=8:
                    self.assertTrue(set(r["narrow"])<=set(r["marks"]))


if __name__=="__main__":
    unittest.main()
