"""Small offline tests for the policy, counterfactual and scoring logic."""
import unittest
from pathlib import Path
import json
import design_adaptive as cfg
from calibrate import calibrate
from analyze_adaptive import trace, ci, forks, pair_rate, audit
from read_adaptive import packet, labels, digest


def step(c,score=.5,a="base"):
    return dict(code=c[0],valid=c not in ("x","b?"),action=a,H=[.3],score=score,text=c)


class Tests(unittest.TestCase):
    def test_calibration(self):
        info=json.loads((cfg.HERE/"calibration.json").read_text())
        self.assertEqual(info["results"],calibrate(info["rows"]))
        self.assertEqual(cfg.CUTS,{"first":.45,"later":.85})

    def test_only_past(self):
        for policy in ("ap","ah","ar","arb","cool"):
            self.assertEqual(cfg.action(policy,[]),"base")
        self.assertEqual(cfg.action("ap",[step("a",.449999)]),"base")
        self.assertEqual(cfg.action("ap",[step("a",.45)]),"p")
        self.assertEqual(cfg.action("ap",[step("a"),step("a",.849999)]),"base")
        self.assertEqual(cfg.action("ap",[step("a"),step("a",.85)]),"p")

    def test_pause_and_swap(self):
        p=[step("a"),step("a",.91,"p")]
        u=[step("b"),step("c",.55)]
        self.assertEqual(cfg.action("cool",p),"base")
        self.assertEqual(cfg.action("ap",p),"p")
        self.assertEqual(cfg.action("cool",p+[step("a",1)]),"p")
        self.assertEqual(cfg.action("yoke",u,p),"p")
        self.assertEqual(cfg.action("yoke",p,u),"base")
        for a,act in zip(("ar","ah","arb"),("r","hot","rb")):
            self.assertEqual(cfg.action(a,p),act)

    def test_first_visit_and_return(self):
        ans=[step(c) for c in ["a","b?","b","c","a","c","x","d"]]
        z=trace("a",ans)
        self.assertEqual(z["new"],[0,0,0,1,0,0,0,1])
        self.assertEqual(z["revisit"],[0,0,0,0,1,1,0,0])
        self.assertEqual(z["back"][5],1)
        self.assertEqual(z["switch"][-1],0)

    def test_fork_does_not_enter_history(self):
        rows=[step("a"),dict(step("b"),off=step("c")),dict(step("c"),off=step("b"))]
        path=dict(start="a",steps=rows)
        z=trace("a",rows)
        z["H"]=[.3]*3
        pairs=forks(path,"q",z)
        self.assertEqual([(x["on"],x["off"]) for x in pairs],[(1,1),(1,0)])
        self.assertEqual(pair_rate(pairs,["q"],"delta"),[.5,.5,.5])

    def test_audit(self):
        cases=[dict(alarm=1,known=0,new=1,invalid=0),dict(alarm=0,known=1,new=0,invalid=0)]
        self.assertEqual(audit(cases),dict(n=2,tp=0,fp=1,tn=0,fn=1,fired_invalid=0,no_fire_invalid=0))
        self.assertEqual(ci([1,1,1]),[1,1,1])

    def test_packet_includes_off(self):
        b=dict(task=dict(id="test",a="first",b="second"),paths=[dict(steps=[
             step("a"),dict(step("a"),off=step("b"))])])
        items=packet(b)
        self.assertEqual(set(items),{"a","b"})
        book=dict(sha256=digest(items),names={},merge="ab",codes=" ".join(items))
        table,coarse=labels(b,book)
        self.assertEqual(table["a"]["name"],"first")
        self.assertEqual(coarse["b"],"a")
        with self.assertRaises(AssertionError):
            labels(b,dict(book,sha256="wrong"))


if __name__=="__main__":
    unittest.main()
