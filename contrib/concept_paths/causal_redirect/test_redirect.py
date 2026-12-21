"""Small, data-free tests for the paired design and mechanism metrics."""
import unittest
import numpy as np
import analyze as an
import design_redirect as cfg
import audit,screen


class Tests(unittest.TestCase):
    def test_design(self):
        tasks=cfg.tasks()
        self.assertEqual(len(tasks)*len(cfg.index()),5184)
        self.assertEqual([sum(t["family"]==f for t in tasks) for f in an.FAMILIES],[8,8,8])
        self.assertEqual(len(set(cfg.index())),216)
        self.assertEqual(len({cfg.seed(t["id"],d) for t in tasks for d in range(cfg.DRAWS)}),144)
        for t in tasks:
            self.assertNotIn(t["unit"],t["prompt"])
            self.assertNotIn(t["volume"],t["prompt"])
            self.assertLess(max(audit.selected(t["id"],s) for s in cfg.STARTS),cfg.DRAWS)

    def test_word_controls(self):
        for t in cfg.tasks():
            cues=cfg.cues(t)
            self.assertEqual(cues["bh"].replace("harder","easier"),cues["be"])
            self.assertEqual(cues["bh"].replace("better","worse"),cues["wh"])
            self.assertEqual(cues["wh"].replace("harder","easier"),cues["we"])
            self.assertEqual(cues["risk_h"].replace("harder","easier"),cues["risk_e"])
            self.assertNotIn(t["unit"],cues["bh"])
            self.assertNotIn(t["volume"],cues["bh"])

    def test_label_order(self):
        for i in range(24):
            self.assertEqual(screen.order(i,1),screen.order(i,0)[::-1])
            self.assertEqual(set(screen.order(i,0)),set(cfg.CLASSES))
        self.assertEqual(screen.labels([[9,2,1,1,0],[0,4,1,2,2]]),["V","V","U"])

    def test_symmetric_switch(self):
        a=np.zeros((24,3,4,2),dtype=int)
        a[:,:,0,0]=1
        a[:,:,1,1]=1
        d=an.summary(a,audit.PRIMARY)
        flow=d["flows"]["b8"]
        self.assertEqual(flow["changed"],144)
        self.assertEqual(flow["into_V"],flow["out_of_V"])
        self.assertEqual(d["all"]["paired"]["b8-heat"]["delta"],0)
        self.assertFalse(d["criterion"])

    def test_selective_change(self):
        a=np.ones((24,3,4,2),dtype=int)
        a[:,:,1,:]=0
        d=an.summary(a,audit.PRIMARY)
        for k in an.KEYS:
            self.assertEqual(d["all"]["paired"][k]["lo"],100)
        self.assertTrue(d["criterion"])
        a[:,0,1,:]=1
        self.assertFalse(an.summary(a,audit.PRIMARY)["criterion"])

    def test_class_specific_effects_sum_to_zero(self):
        a=np.ones((24,3,len(cfg.ARMS),3),dtype=int)
        a[:,:,cfg.ARMS.index("b8"),:]=2
        d=an.summary(a,cfg.ARMS,True)["classes"]
        changes=[d[c]["b8-heat"]["delta"] for c in cfg.CLASSES]
        self.assertEqual(changes,[0,-100,100,0,0])
        self.assertEqual(sum(changes),0)

    def test_task_resampling(self):
        d=np.array([1.,1.,-1.,-1.])
        r=an.interval(d,an.boot(4))
        self.assertEqual(r["delta"],0.)
        self.assertEqual(r["signs"],[2,0,2])
        self.assertEqual((r["lo"],r["hi"]),(-1.,1.))

    def test_main_mechanism_and_other(self):
        x=np.array([0,0,1,1,4,4,2,3])
        y=np.array([0,1,1,2,4,2,0,3])
        d=an.agreement(x,y)
        self.assertEqual((d["exact"],d["binary"],d["n"]),(4,6,8))

    def test_reading_code_separation(self):
        labels={t["id"]:[dict(arm=a,measure=int(i==0),induced=int(i==1),label="V")
                    for a in audit.PRIMARY for i in range(3)] for t in cfg.tasks()}
        r=an.measurements(labels)
        self.assertEqual(r["all"]["b8"]["measured"],24)
        self.assertEqual(r["all"]["b8"]["induced"],24)
        self.assertEqual(r["all"]["b8"]["induced_measured"],0)


if __name__=="__main__":
    unittest.main()
