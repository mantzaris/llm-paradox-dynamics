"""CPU tests. These use synthetic proposals to check the estimands."""
import unittest
import numpy as np
import target_design as cfg
import read_targets as audit
from analyze_targets import metrics,interval,transition,redirections,triplets
from screen import labels


class TargetTests(unittest.TestCase):
    def test_design(self):
        tasks=cfg.tasks()
        self.assertEqual(len(set(cfg.index())),160)
        self.assertEqual(len(cfg.index())*len(tasks),3840)
        for f in ("Queues","Resources","Workload"):
            for source in ("prior","new"):
                self.assertEqual(sum(t["source"]==source and t["family"]==f for t in tasks),4)
        for a in cfg.ARMS:
            for v in (0,1):
                if a in cfg.CONTRAST:
                    x,y,g=cfg.CONTRAST[a]
                    self.assertEqual(g,8)
                    self.assertEqual(cfg.cues(v)[x].replace("harder","easier"),cfg.cues(v)[y])
                elif a not in ("base","heat","hot"):
                    self.assertIn(a,cfg.cues(v))

    def test_shared_topics(self):
        for v in (0,1):
            for t in cfg.TARGETS:
                cues=cfg.cues(v)
                for p in ("lens","p1","r1"):
                    self.assertEqual(cues[p+t].split(".")[0],"\n\nConsider "+cfg.LENSES[v][t])

    def test_target_invariant(self):
        base=np.array([list("VVVUUCCX"),list("RVRRRUUU")])
        d,_=metrics({"f"+t:base for t in cfg.TARGETS},"f")
        np.testing.assert_allclose(d,0)

    def test_perfect_substitution(self):
        y={"f"+t:np.full((24,8),t) for t in cfg.TARGETS}
        d,h=metrics(y,"f")
        np.testing.assert_allclose(d,1)
        self.assertEqual(interval(h.mean(1)),[100]*3)
        self.assertEqual(transition(y,"fV","fR")["VR"],192)

    def test_unclassified_stays_in(self):
        d,h=metrics({"f"+t:np.array([[t,"X","C","-"]]) for t in cfg.TARGETS},"f")
        np.testing.assert_allclose(d,.25)
        np.testing.assert_allclose(h,.25)

    def test_inverted(self):
        d,_=metrics({"f"+t:np.array([[u]]) for t,u in zip("VUR","URV",strict=True)},"f")
        np.testing.assert_allclose(d,-.5)

    def test_review_index(self):
        self.assertEqual(len(cfg.tasks())*len(set(audit.PRIMARY)),312)
        self.assertLessEqual(set(audit.PRIMARY),set(cfg.ARMS))
        for t in cfg.tasks():
            self.assertIn(audit.selected(t["id"]),range(cfg.DRAWS))

    def test_redirection(self):
        y={"p1"+t:np.full((24,2),t) for t in cfg.TARGETS}
        y["heat"]=np.full((24,2),"V")
        r=redirections(y)["p1"]
        self.assertEqual(r["detail"]["V"]["entered"],0)
        self.assertEqual(r["detail"]["U"]["entered"],48)
        self.assertAlmostEqual(r["rate"][0],200/3,places=4)
        self.assertEqual(triplets(y)["p1"]["ordered"],48)
        self.assertEqual(redirections(y,{k:np.full_like(v,"-") for k,v in y.items()})["p1"]["rate"][0],0)

    def test_label_order(self):
        self.assertEqual(labels([[1,2,0,0,0],[3,0,0,0,0]]),["V","U","V"])


if __name__=="__main__":
    unittest.main()
