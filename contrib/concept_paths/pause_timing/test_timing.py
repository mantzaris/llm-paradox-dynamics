"""Small offline checks independent of any effects in the sampled data."""
from collections import Counter
import unittest
import numpy as np
import design_timing as cfg
from design_timing import base
from analyze_timing import weights,band,summarize_path
from analyze_direction import trace
from read_timing import packet,labeled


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
        return [cfg.direction(self.t,self.s,self.d,a,j) for j in range(cfg.length(a))]

    def test_all_schedules(self):
        self.assertEqual(len(cfg.ARMS),19)
        self.assertEqual(self.actions("plain"),["base"]*16)
        for f in cfg.FAMILIES:
            ref=self.actions(f+"_all")
            self.assertEqual(ref,["hot"]*16 if f=="t" else [f+"."+x for x in self.lenses]*4)
            for n in (2,4,6,8,10):
                self.assertEqual(self.actions(f+"_"+str(n)),ref[:n]+["base"]*6)
        with self.assertRaises(AssertionError):
            self.actions("p_7")

    def test_archive_and_matched_jobs(self):
        for part,tasks in cfg.GROUPS.items():
            for t in tasks:
                b=cfg.started(part,t)
                self.assertEqual(len(b["paths"]),76)
                self.assertEqual(Counter(len(p["steps"]) for p in b["paths"]),{12:28,2:12,4:12,6:12,10:12})
                self.assertEqual(sum(cfg.length(p["arm"])-len(p["steps"]) for p in b["paths"]),376)
                known,need=cfg.pending([b],2)
                self.assertEqual(sum(map(len,need.values())),12)
                self.assertLessEqual(len(need.keys()-known.keys()),12)
                self.assertTrue(all(p["arm"].endswith("_2") for v in need.values() for p in v))
                self.assertTrue(all(key[-1]=="base" and len(key[1])==2 for key in need))

    def test_balanced_sets(self):
        w=weights(24)
        self.assertTrue(np.all(w[:,:12].sum(1)==12) and np.all(w[:,12:].sum(1)==12))
        self.assertEqual(band(w,{"x":np.r_[np.ones(12),np.zeros(12)]})["x"],[.5]*5)
        x=band(w,{"a":np.zeros(24),"b":np.arange(24)})
        self.assertEqual(x["a"][:3],[0,0,0])
        self.assertAlmostEqual(x["a"][4],x["b"][4]-x["b"][0],places=6)

    def test_hidden_labels(self):
        b=dict(task=self.t,paths=[dict(steps=[dict(text="Test A",fork={"next":dict(text="test A.")}),
                                                   dict(text="Test B")])])
        items,_,_,_=packet(b)
        self.assertEqual(len(items),2)
        from read_timing import rd
        book=dict(sha256=rd.digest(items),names={},codes="a b")
        labeled(b,book)
        r=b["paths"][0]["steps"][0]
        self.assertEqual(r["raw"],r["fork"]["next"]["raw"])
        with self.assertRaises(AssertionError):
            labeled(b,dict(book,sha256="bad"))

    def test_sibling(self):
        from compare_timing import inspect
        def make(seq):
            return [dict(self.step(x),number=0,raw=x) for x in seq.split()]
        off=make("a b c d e f g x")
        on=make("a b h i c? d x x")
        plain=make("a b f f f f f f")
        v=inspect("a",2,off,on,plain,{"f"},[])
        self.assertEqual((v["first"],v["first_later"],v["first_missing"]),(1,1,0))
        self.assertEqual((v["four"],v["unflagged"],v["before_sibling"]),(4,3,2))
        self.assertEqual((v["six"],v["no_sensible_match"],v["no_mention"],v["beyond_both"]),(5,4,3,2))
        off[2]["number"]=1
        self.assertEqual(inspect("a",2,off,on,plain,set(),["c?"])["suggested"],3)

    def test_weak(self):
        z=trace("a",[self.step(x) for x in ("b?","b","a","b","c","c")])
        self.assertEqual(z["new"],[0,0,0,0,1,0])

    def test_history_and_window(self):
        def check(seq,n):
            return summarize_path(dict(steps=[self.step(c) for c in seq],start="a"),{"a":"a"},n)
        v=check("abccabdzrq",2)
        self.assertEqual([v["lag"+str(i)] for i in range(1,7)],[1,0,0,0,1,1])
        self.assertEqual([v[k] for k in ("before","first","next","four","tail","six","cume")],[1,1,0,1,2,3,4])
        self.assertEqual(v["first_again"],1)
        self.assertEqual(v["sustained"],0)
        self.assertEqual(check("abcccccc",2)["first_again"],0)
        self.assertEqual(check("abccddeeff",4)["sustained"],1)
        self.assertEqual(check(["a","c?","c","c","a","a","a","a"],2)["six"],0)
        with self.assertRaises(AssertionError):
            check("abcccccc",4)


if __name__=="__main__":
    unittest.main()
