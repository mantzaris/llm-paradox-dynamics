"""Offline policy, branch, reader and scoring tests."""
from collections import Counter
import unittest
import design_direction as cfg
from read_direction import packet, labels, digest
from analyze_direction import trace, outcomes, pair_rate, overlap, trajectory


def step(c,action="base",score=1.0):
    return dict(code=c[0],broad=c[0],valid=c not in ("x","b?"),action=action,H=[.3],answer_H=[.1],
                score=score,coverage={k:(i+1)/20 for i,k in enumerate(cfg.DIRECTIONS)},text=c,stop="eos")


class Tests(unittest.TestCase):
    def setUp(self):
        self.t=cfg.tasks()[1]
        self.bank=cfg.order(self.t,"a",0)

    def act(self,a,rows):
        return cfg.decide(self.t,"a",0,a,rows)

    def test_balanced(self):
        first=Counter(cfg.order(t,s,d)[0] for t in cfg.tasks() for s,d,a in cfg.keys() if a=="switch")
        self.assertEqual(first,Counter({k:4 for k in cfg.DIRECTIONS}))
        self.assertEqual(set(self.bank),set(cfg.DIRECTIONS))

    def test_detector(self):
        for a in cfg.ARMS:
            if a not in ("always","hot"):
                self.assertEqual(self.act(a,[]),"base")
        self.assertEqual(self.act("heat",[step("a",score=.449999)]),"base")
        self.assertEqual(self.act("heat",[step("a",score=.45)]),"hot")
        self.assertEqual(self.act("heat",[step("a"),step("a",score=.849999)]),"base")
        self.assertEqual(self.act("heat",[step("a"),step("a",score=.85)]),"hot")

    def test_first_shared_then_dynamic(self):
        rows=[step("a")]
        first="p."+self.bank[0]
        for a in ("switch","fixed","shuffle","four"):
            self.assertEqual(self.act(a,rows),first)
        self.assertFalse(cfg.alternatives("switch",rows,first))
        rows.append(step("a",first))
        rows[-1]["coverage"][self.bank[-1]]=-.15
        new=self.act("switch",rows)
        self.assertEqual(new,"p."+self.bank[-1])
        self.assertEqual(self.act("fixed",rows),first)
        self.assertEqual(self.act("shuffle",rows),"p."+self.bank[1])
        self.assertEqual(self.act("risk",rows),"r."+self.bank[-1])
        choices=cfg.alternatives("switch",rows,new)
        self.assertEqual(choices["hold"],first)
        self.assertEqual(choices["label"],"rb."+self.bank[-1])
        self.assertFalse(cfg.alternatives("fixed",rows,first))
        rows.append(step("a",new,.1))
        self.assertEqual(self.act("switch",rows),"base")

    def test_repeated_alarms(self):
        for a,n in (("switch",11),("shuffle",11),("four",4),("risk",11),("fixed",1)):
            rows=[]
            probes=[]
            for i in range(12):
                action=self.act(a,rows)
                r=step("a",action)
                f=cfg.alternatives(a,rows,action)
                if f:
                    r["fork"]=f
                    probes.append(i+1)
                rows.append(r)
            self.assertEqual(len(set(cfg.prior_lenses(rows))),n)
            self.assertEqual(probes,[3,9] if a=="switch" else [])
            z,v=trajectory(dict(steps=rows,start="a"),dict(a="a"))
            self.assertEqual(v["new"],0)
            self.assertEqual(v["changed_direction"],0 if a=="fixed" else 10)

    def test_late_first_change(self):
        rows=[step("a",score=0.) for _ in range(7)]+[step("a","p.access")]
        self.assertEqual(cfg.alternatives("switch",rows,"p.speed")["hold"],"p.access")
        rows.append(dict(step("a","p.speed"),fork={}))
        self.assertEqual(cfg.alternatives("switch",rows,"p.price"),{})

    def test_first_visit_and_return(self):
        ans=[step(c) for c in ["a","b?","b","c","a","c","x","d"]]
        z=trace("a",ans)
        self.assertEqual(z["new"],[0,0,0,1,0,0,0,1])
        self.assertEqual(z["revisit"],[0,0,0,0,1,1,0,0])
        self.assertEqual(z["back"][5],1)
        self.assertEqual(z["switch"][-1],0)

    def test_fork_is_not_memory(self):
        path=dict(start="a",steps=[step("a"),dict(step("b"),fork={"hold":step("c")}),
                                  dict(step("c"),fork={"hold":step("b")})])
        self.assertEqual(outcomes(path,1)["hold"]["new"],1)
        self.assertEqual(outcomes(path,2)["switch"]["new"],1)
        self.assertEqual(outcomes(path,2)["hold"]["new"],0)

    def test_request_hold_uses_last_previously_applied_direction(self):
        import sample_request as req
        rows=[step("a") for _ in range(6)]+[step("a","p.speed"),step("a","p.access")]
        for i in range(4):
            self.assertEqual(req.decide(self.t,"a",0,"hold",rows),"p.access")
            self.assertEqual(req.decide(self.t,"a",0,"plain",rows),"base")
            self.assertEqual(req.decide(self.t,"a",0,"heat",rows),"hot")
            a=req.decide(self.t,"a",0,"switch",rows)
            b=req.decide(self.t,"a",0,"risk",rows)
            self.assertEqual(a[1:],b[1:])
            self.assertNotIn(a.split(".")[1],cfg.prior_lenses(rows))
            rows.append(step("a",a))
        rows[-1]["score"]=.3
        for a in req.ARMS:
            self.assertEqual(req.decide(self.t,"a",0,a,rows),"base")

    def test_request_streak_and_discovery(self):
        rows=[step("b") for _ in range(8)]+[step(c) for c in ["b","c","a","c"]]
        z,v=trajectory(dict(start="a",steps=rows),dict(a="a"))
        self.assertTrue(z["streak"][8])
        self.assertEqual(v["late"],1)
        self.assertEqual(v["sustained"],1)
        self.assertEqual(v["late_revisit"],2)

    def test_blinded_packet(self):
        b=dict(task=self.t,paths=[dict(steps=[step("a"),dict(step("a"),fork={"risk":step("b")})])])
        items=packet(b)
        self.assertEqual(set(items),{"a","b"})
        book=dict(sha256=digest(items),names={},merge="ab",codes=" ".join(items))
        table,coarse=labels(b,book)
        self.assertEqual(table["a"]["name"],self.t["a"])
        self.assertEqual(coarse["b"],"a")
        with self.assertRaises(AssertionError):
            labels(b,dict(book,sha256="changed"))

    def test_overlap(self):
        self.assertEqual(overlap("Each use consumes less."),1)
        self.assertEqual(overlap("More people have free tickets."),0)
        self.assertEqual(overlap("Workers hit their targets!"),1)

    def test_ratio(self):
        pairs=[dict(k="q",delta=i) for i in (0,1)]
        self.assertEqual(pair_rate(pairs,["q"],"delta"),[.5,.5,.5])


if __name__=="__main__":
    unittest.main()
