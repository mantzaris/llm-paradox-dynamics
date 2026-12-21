"""Local checks for the cycle, pairing, masking, history, sensibility and re-visits."""
from collections import Counter
import unittest
import design_cycles as cfg
from design_cycles import base
from sample_cycles import jobs
from unittest.mock import patch
from analyze_cycles import score, matched, coverage
from analyze_direction import trace
from read_cycles import norm, packet, labeled, rd


class Tests(unittest.TestCase):
    def setUp(self):
        self.t=base.tasks()[0]
        self.s="a"
        self.d=2
        self.lenses=cfg.bank(self.t,self.s,self.d)

    def step(self,c="a",a="base",sim=1.0):
        return dict(action=a,valid=c!="x" and len(c)==1,code=c[0],text=c,broad=c[0],
                    prefix=[3],seed=3,score=sim,H=[.9],answer_H=[.2],stop="eos")

    def act(self,a,rows):
        return cfg.act(self.t,self.s,self.d,a,rows)

    def test_assignments(self):
        keys=cfg.keys(True)+cfg.keys(False)
        self.assertEqual(len(set(keys)),40)
        first=Counter()
        for t in base.tasks():
            for s in cfg.STARTS:
                for d in cfg.DRAWS:
                    bank=cfg.bank(t,s,d)
                    self.assertEqual(len(set(bank)),4)
                    first[bank[0]]+=1
                    self.assertNotIn(base.seed(t["id"],s,d,0),[base.seed(t["id"],s,x,0) for x in (0,1)])
        self.assertEqual(first,Counter({k:4 for k in base.BENEFITS}))

    def test_gating(self):
        self.assertEqual(self.act("cycle",[]),"base")
        self.assertEqual(self.act("heat",[self.step(sim=.45)]),"hot")
        self.assertEqual(self.act("heat",[self.step(sim=.4499)]),"base")
        self.assertEqual(self.act("risk",[self.step(),self.step(sim=.8499)]),"base")
        self.assertEqual(self.act("risk",[self.step(),self.step(sim=.85)]),"r."+self.lenses[0])
        for a in ("plain","bare"):
            self.assertEqual(self.act(a,[self.step()]),"base")

    def test_skipped_turns(self):
        rows=[]
        for i in range(12):
            a=self.act("cycle",rows)
            rows.append(self.step("a",a,sim=int(i%2==0)))
        self.assertEqual(base.prior_lenses(rows),self.lenses+self.lenses[:2])

    def test_cycling(self):
        for a in cfg.ARMS:
            rows=[]
            forks=[]
            for j in range(12):
                action=self.act(a,rows)
                row=self.step(a=action)
                opts=cfg.forks(a,rows,action)
                if opts:
                    row["fork"]=opts
                    self.assertEqual(set(opts),set(cfg.FORKS))
                    forks.append(j)
                rows.append(row)
            expected=[] if a in ("plain","bare","heat","hotevery") else (
                self.lenses[:1]*11 if a=="fixed" else (self.lenses*3)[:12 if a in cfg.EVERY else 11])
            self.assertEqual(base.prior_lenses(rows),expected)
            self.assertEqual(forks,[8] if a in ("cycle","every") else [])

    def test_prompt(self):
        self.assertEqual(cfg.prompt(self.t,True),cfg.prompt(self.t,False)+cfg.ASK)
        for k in self.lenses:
            c=base.inserts()
            self.assertEqual(c["p."+k].replace("paradox","risk").replace("because","while"),c["r."+k])

    def test_shared_initial_job(self):
        blocks=[dict(task=self.t,paths=[dict(arm=a,start="a",draw=2,steps=[]) for a in cfg.ARMS if a not in cfg.NOASK])]
        todo,assign=jobs(blocks,0)
        self.assertEqual(len(assign),8)
        self.assertEqual(len(todo),4)
        self.assertEqual(len(set(i for p,i,f in assign[:5])),1)

    def test_masked(self):
        b=dict(task=self.t,paths=[dict(steps=[dict(text="New test A",fork={"risk":dict(text="new test a.")}),
                                                     dict(text="New test B")])])
        items,_,_,merge=packet(b)
        self.assertEqual(len(items),2)
        book=dict(sha256=rd.digest(items),names={},merge=merge,codes="a b")
        labeled(b,book)
        self.assertEqual(b["paths"][0]["steps"][0]["raw"],b["paths"][0]["steps"][0]["fork"]["risk"]["raw"])
        with self.assertRaises(AssertionError):
            labeled(b,dict(book,sha256="wrong"))

    def test_weak_mentions_block_credit(self):
        z=trace("a",[self.step(c) for c in ["b?","b","a","b","c","c"]])
        self.assertEqual(z["new"],[0,0,0,0,1,0])
        self.assertEqual(sum(z["revisit"]),2)

    def test_late_quality(self):
        rows=[self.step(x) for x in "aaaabbbbccdx"]
        _,v=score(dict(steps=rows,start="a"),dict(a="a"))
        self.assertEqual((v["new"],v["late"],v["late_good"],v["all_windows"]),(3,2,1,0))
        rows[1]=self.step("f")
        rows[9]=self.step("x")
        _,v=score(dict(steps=rows,start="a"),dict(a="a"))
        self.assertEqual((v["late_good"],v["all_windows"],v["late_strong"]),(0,1,0))

    def test_cross_policy_coverage(self):
        # A weak mention on a different draw rules out question-level exclusivity.
        paths=[]
        for s,d,a in cfg.keys(True):
            rows=[self.step(s) for _ in range(12)]
            if (s,d,a)==("a",2,"cycle"):
                rows[8:11]=[self.step(x) for x in "cde"]
            if (s,d,a)==("a",3,"plain"):
                rows[2]=self.step("c?")
            if (s,d,a)==("a",2,"risk"):
                rows[0]=self.step("d?")
            paths.append(dict(start=s,draw=d,arm=a,steps=rows))
        with patch("read_cycles.joined",return_value=[(dict(task=self.t,paths=paths),{}, {})]):
            got=coverage(None)["adaptive"]
        cnt=got["counts"]["cycle"]
        self.assertEqual((cnt["new"],cnt["late_unshared"],cnt["late_unique"]),(3,2,1))
        self.assertEqual(got["examples"],[[self.t["id"],"a",2,"cycle",11,"e","e"]])

    def test_forks_do_not_advance(self):
        path=dict(steps=[self.step(x) for x in "aaab"],start="a",draw=2)
        alts=dict(plain=self.step("a"),risk=self.step("b"))
        rows=list(matched(self.t,path,3,alts))
        self.assertEqual([u["delta"] for u in rows],[1,0])
        self.assertEqual(len(path["steps"]),4)


if __name__=="__main__":
    unittest.main()
