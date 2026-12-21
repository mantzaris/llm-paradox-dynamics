"""Small offline checks independent of any effects in the sampled data."""
from collections import Counter
import unittest
import numpy as np
import design_controls as cfg
from design_controls import base
from analyze_controls import resamples,bounds
from analyze_pauses import score,paired,pair_summary
from analyze_direction import trace
from read_controls import packet,labeled


class Tests(unittest.TestCase):
    def setUp(self):
        self.t=cfg.GROUPS["fresh"][0]
        self.s="a"
        self.d=4
        self.lenses=cfg.parent.bank(self.t,self.s,self.d)

    def step(self,c="a",act="base"):
        return dict(action=act,valid=c!="x" and len(c)==1,code=c[0],text=c,broad=c[0],
                    prefix=[3],seed=3,score=.7,H=[.9],answer_H=[.2],stop="eos")

    def actions(self,a):
        return [cfg.direction(self.t,self.s,self.d,a,j) for j in range(12)]

    def test_all_schedules(self):
        self.assertEqual(len(cfg.ARMS),13)
        self.assertEqual(self.actions("plain"),["base"]*12)
        for f in cfg.FAMILIES:
            ref=self.actions(f+"_all")
            self.assertEqual(ref,["hot"]*12 if f=="t" else [f+"."+x for x in self.lenses]*3)
            self.assertEqual(self.actions(f+"_resume"),ref[:8]+["base",ref[8],"base",ref[9]])
            self.assertEqual(self.actions(f+"_stop"),ref[:8]+["base"]*4)
            self.assertEqual(self.actions(f+"_skip"),ref[:8]+["base"]+ref[9:])
        with self.assertRaises(AssertionError):
            self.actions("fake")

    def test_saved_starts(self):
        for part,tasks in cfg.GROUPS.items():
            for t in tasks:
                b=cfg.started(part,t)
                self.assertEqual(len(b["paths"]),52)
                self.assertEqual(Counter(len(p["steps"]) for p in b["paths"]),{12:24,9:4,8:24})
                known,need=cfg.pending([b],8)
                self.assertEqual(len(need),8)
                self.assertEqual(len(need.keys()-known.keys()),8)
                self.assertTrue(all(len(v)==3 for v in need.values()))

    def test_questions_resampled_together(self):
        x=resamples(24)
        self.assertTrue(np.all(x[:,:12]<12) and np.all(x[:,12:]>=12))
        self.assertEqual(bounds(np.r_[np.ones(12),np.zeros(12)],x),[.5]*5)
        self.assertEqual(bounds(np.zeros(12),resamples(12)),[0]*5)

    def test_hidden_labels(self):
        b=dict(task=self.t,paths=[dict(steps=[dict(text="Test A",fork={"next":dict(text="test A.")}),
                                                   dict(text="Test B")])])
        items,_,_,_=packet(b)
        self.assertEqual(len(items),2)
        from read_controls import rd
        book=dict(sha256=rd.digest(items),names={},codes="a b")
        labeled(b,book)
        r=b["paths"][0]["steps"][0]
        self.assertEqual(r["raw"],r["fork"]["next"]["raw"])
        with self.assertRaises(AssertionError):
            labeled(b,dict(book,sha256="bad"))

    def test_weak(self):
        z=trace("a",[self.step(x) for x in ("b?","b","a","b","c","c")])
        self.assertEqual(z["new"],[0,0,0,0,1,0])

    def test_first_pause_is_not_persistence(self):
        rows=[self.step(x) for x in "aaaabbbbcccc"]
        _,v=score(dict(steps=rows,start="a"),dict(a="a"))
        self.assertEqual((v["late"],v["post"],v["repeat_gain"],v["strong"]),(1,0,0,0))
        rows[1]=self.step("e")
        rows[10]=self.step("d")
        _,v=score(dict(steps=rows,start="a"),dict(a="a"))
        self.assertEqual((v["late"],v["post"],v["repeat_gain"],v["strong"]),(2,1,1,1))
        rows[9]=rows[11]=self.step("x")
        self.assertFalse(score(dict(steps=rows,start="a"),dict(a="a"))[1]["strong"])

    def test_paired(self):
        p=dict(start="a",steps=[self.step(x) for x in "aaab"])
        v=paired(p,3,dict(a="a"),self.step("a"))
        r=pair_summary([v]*48)
        self.assertEqual(r["win"],48)
        self.assertEqual(r["diff"]["new"],[1,1,1])
        self.assertEqual(len(p["steps"]),4)
        with self.assertRaises(AssertionError):
            paired(p,3,dict(a="a"),dict(self.step("a"),prefix=[9]))


if __name__=="__main__":
    unittest.main()
