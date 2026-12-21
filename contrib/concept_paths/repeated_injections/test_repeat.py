"""Hand-check trajectory accounting independently of generator outputs."""
import unittest
from analyze_repeat import hbits,trace,ci
import design_repeat as cfg


def rows(seq):
    return [dict(valid=x.islower() and x!="x",code=x.lower()) for x in seq]


class Measures(unittest.TestCase):
    def test_two_state_oscillation(self):
        z=trace("a",rows("babababa"))
        self.assertEqual(sum(z["new"]),1)
        self.assertEqual(sum(z["switch"]),8)
        self.assertEqual(sum(z["revisit"]),7)
        self.assertEqual(sum(z["back"]),7)
        self.assertEqual(sum(z["alternating"]),6)
        self.assertEqual(hbits("babababa"),1.)

    def test_breaks(self):
        z=trace("a",rows("bbxcaaBb"))
        self.assertEqual(z["new"],[1,0,0,1,0,0,0,0])
        self.assertEqual(sum(z["stay"]),2)
        self.assertEqual(sum(z["back"]),0)
        self.assertEqual(sum(z["valid"]),6)
        self.assertEqual(sum(z["switch"]),2)
        self.assertEqual(sum(z["revisit"]),1)

    def test_veto(self):
        self.assertEqual(trace("a",rows("Ccb"))["new"],[0,0,1])
        self.assertEqual(trace("a",rows("bca"),initial=("b",))["new"],[0,1,0])

    def test_bits(self):
        self.assertEqual(hbits([]),0)
        self.assertEqual(hbits("eeeeeeee"),0)
        self.assertEqual(hbits("abcdefgh"),3)
        self.assertEqual(ci([1,1,1]),[1,1,1])

    def test_history(self):
        t=cfg.tasks()[0]
        z=cfg.history(t,"Hi","a",["first","second","third"])
        self.assertEqual(sorted([t["a"],"first","second","third"],key=z.index),
                         [t["a"],"first","second","third"])
        cues=cfg.inserts()
        self.assertEqual(cues["p"].replace("paradox.","risk."),cues["rb"])
        self.assertEqual(cues["r"].replace(" while "," because "),cues["rb"])
        self.assertTrue(all(cues[a].replace(" harder "," easier ")==cues[a+"e"] for a in cfg.GUIDED))
        self.assertEqual(cfg.policy("once",0),"p")
        self.assertEqual(cfg.policy("once",1),"base")

    def test_optional_logits(self):
        try:
            from sample_repeat import probe,fit,torch,ex
        except ImportError:
            self.skipTest("Optional sampling dependencies unavailable")
        base=torch.arange(25).float().unsqueeze(0)
        ov,oi=base.topk(20)
        gp=(ov/1.5).softmax(-1)
        op=(ov/fit(ov,ex.entropy(gp))).softmax(-1)
        same=probe(base,oi,gp,ov,oi,op)
        self.assertLess(float(same.abs().max()),.0001)
        shifted=oi.clone()
        shifted[0,0]=0
        w,m,tv,res=probe(base,shifted,gp,ov,oi,op)[0].tolist()
        self.assertEqual(w,1.)
        self.assertAlmostEqual(m,float(gp[0,0]),5)
        self.assertAlmostEqual(tv,m,5)
        self.assertLess(res,.0001)


if __name__=="__main__":
    unittest.main()
