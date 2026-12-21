"""Small offline checks independent of any effects in the sampled data."""
from collections import Counter
import unittest
import design_pauses as cfg
from design_pauses import base
from sample_pauses import jobs
from analyze_pauses import score,paired,pair_summary
from analyze_direction import trace
from read_pauses import packet,labeled


class Tests(unittest.TestCase):
    def setUp(self):
        self.t=cfg.tasks()[0]
        self.s="a"
        self.d=4
        self.lenses=cfg.parent.bank(self.t,self.s,self.d)

    def step(self,c="a",act="base"):
        return dict(action=act,valid=c!="x" and len(c)==1,code=c[0],text=c,broad=c[0],
                    prefix=[3],seed=3,score=.7,H=[.9],answer_H=[.2],stop="eos")

    def actions(self,a):
        return [cfg.action(self.t,self.s,self.d,a,j) for j in range(12)]

    def test_assignments(self):
        first=Counter()
        for t in cfg.tasks():
            for s in cfg.STARTS:
                for d in cfg.DRAWS:
                    bank=cfg.parent.bank(t,s,d)
                    self.assertEqual(len(set(bank)),4)
                    first[bank[0]]+=1
                    self.assertEqual(cfg.parent.prompt(t,True),t["prompt"]+cfg.parent.ASK)
        self.assertEqual(first,Counter({k:4 for k in base.BENEFITS}))

    def test_dose_and_phase(self):
        for a in ("alt","reverse","blocks","risk"):
            cues=[x.split(".")[1] for x in self.actions(a) if x!="base"]
            self.assertEqual(cues,self.lenses+self.lenses[:2])
        self.assertEqual(self.actions("alt")[1::2],["base"]*6)
        self.assertEqual(self.actions("reverse")[::2],["base"]*6)
        self.assertEqual(self.actions("blocks")[2::4],["base"]*3)
        self.assertEqual(self.actions("heat"),["hot","base"]*6)
        self.assertEqual(self.actions("heatall"),["hot"]*12)
        self.assertEqual(self.actions("plain"),["base"]*12)

    def test_shared_history_design(self):
        ref=self.actions("continuous")
        self.assertEqual(ref,["p."+x for x in self.lenses]*3)
        self.assertEqual(self.actions("resume"),ref[:8]+["base",ref[8],"base",ref[9]])
        self.assertEqual(self.actions("stop"),ref[:8]+["base"]*4)
        self.assertEqual(self.actions("riskall"),[k.replace("p.","r.") for k in ref])

    def test_force_does_not_advance(self):
        self.assertEqual([j for j in range(12) if cfg.fork("alt",j)],[9,11])
        self.assertEqual(cfg.action(self.t,"a",4,"alt",9,True),self.actions("alt")[10])
        self.assertEqual(cfg.action(self.t,"a",4,"alt",11,True),"p."+self.lenses[2])
        with self.assertRaises(AssertionError):
            cfg.action(self.t,"a",4,"plain",11,True)

    def test_initial_jobs(self):
        b=dict(task=self.t,paths=[dict(arm=a,start="a",draw=4,steps=[]) for a in cfg.ARMS])
        todo,refs=jobs([b],0)
        self.assertEqual(len(todo),4)
        self.assertEqual(len(refs),11)
        self.assertEqual(refs[0][1],refs[1][1])
        self.assertEqual(refs[2][1],refs[5][1])

    def test_archive(self):
        for t in base.tasks():
            b=cfg.archived(t)
            self.assertEqual(len(b["paths"]),12)
            for i in range(0,12,3):
                a,b1,b2=[p["steps"] for p in b["paths"][i:i+3]]
                self.assertEqual(len(a),12)
                self.assertEqual(len(b1),9)
                self.assertEqual(a[:8],b1[:8])
                self.assertEqual(b1,b2)
                self.assertEqual(a[8]["prefix"],b1[8]["prefix"])
                self.assertEqual(b1[8]["action"],"base")
            todo,refs=jobs([b],9)
            self.assertEqual(len(todo),8)
            self.assertEqual(len(refs),8)

    def test_hidden_labels(self):
        b=dict(task=self.t,paths=[dict(steps=[dict(text="Test A",fork={"next":dict(text="test A.")}),
                                                   dict(text="Test B")])])
        items,_,_,_=packet(b)
        self.assertEqual(len(items),2)
        from read_pauses import rd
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
