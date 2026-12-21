import json
import unittest
import numpy as np
import design_rhythm as cfg
from analyze_rhythm import aggregate
from metrics_rhythm import compute, question, record, pair
from read_rhythm import norm
from analyze_timing import weights


def row(c, action="base", i=0):
    return dict(text=c, code=c[0], broad=c[0], valid=c!="x" and "?" not in c, action=action,
                prefix=[i], seed=i, H=[0.9], answer_H=[1.2], score=0.7)


def dummy(part,task):
    """A mechanism first appears on every break. Continuations always repeat the starting idea."""
    paths = []
    for s,d,a in cfg.keys(part):
        steps = []
        for j in range(cfg.start(a),cfg.length(a)):
            code = s
            if a in cfg.CYCLING:
                for i,v in enumerate("cde",1):
                    if j==cfg.cut(a,i):
                        code = v
            steps.append(row(code,cfg.direction(task,s,d,a,j),j))
        paths.append(dict(start=s,draw=d,arm=a,steps=steps))
    return dict(task=task,paths=paths)


class Test(unittest.TestCase):
    def test_calendars(self):
        for a in cfg.CYCLING:
            expected = [7,8,15,16,23,24] if a[1]=="6" else [9,10,19,20,29,30]
            v = [cfg.active(a,j) for j in range(30)]
            self.assertEqual([j+1 for j,x in enumerate(v) if x is None],expected)
            self.assertEqual([x for x in v if x is not None],list(range(24)))
            for i in (1,2,3):
                f = a+"_"+str(i)
                self.assertEqual(cfg.start(f),expected[2*(i-1)]-1)
                self.assertEqual([cfg.active(f,j) for j in range(cfg.start(f))],v[:cfg.start(f)])
                self.assertEqual(cfg.active(f,cfg.start(f)),i*int(a[1]))
        self.assertTrue(all(cfg.active("plain",j) is None for j in range(30)))

    def test_scheduled_branches(self):
        t = cfg.GROUPS["fresh"][2]
        blocks = [cfg.started("fresh",t)]
        target = 0
        for j in range(8,30):
            known,pending = cfg.pending(blocks,j)
            for key,views in pending.items():
                self.assertEqual(len(key[1]),j)
                for v in views:
                    v.append(known.get(key,row("a",key[-1],j)))
                target += len(views)
        self.assertEqual(target,656)
        table = cfg.index(blocks[0])
        for s,d,a in table:
            path = cfg.history(table,s,d,a)
            self.assertEqual(len(path),cfg.length(a))
            self.assertEqual([r["action"] for r in path],
                             [cfg.direction(t,s,d,a,j) for j in range(len(path))])
            if a not in cfg.MAIN:
                cut = cfg.start(a)
                self.assertEqual(path[:cut],table[s,d,a[:2]][:cut])
                self.assertEqual(len(table[s,d,a]),2)

    def test_inherit(self):
        for part,tasks in cfg.GROUPS.items():
            self.assertEqual(len(tasks),12)
            for t in tasks:
                b = cfg.started(part,t)
                self.assertEqual(len(b["paths"]),100)
                self.assertEqual(sum(len(p["steps"]) for p in b["paths"]),328)
                self.assertEqual(sum(cfg.length(a)-cfg.start(a)
                                     for _,_,a in cfg.index(b)),984)
        self.assertIn("../pause_timing/ratings.json",cfg.sources())

    def test_weak_consumes_code(self):
        rows = [row(x) for x in "a b? x b c d c".split()]
        z = compute("a",rows,dict(a="a"))
        self.assertEqual(z["new"],[0,0,0,0,1,1,0])
        self.assertEqual(z["weak"],[0,1,1,0,0,0,0])
        self.assertEqual(z["known"],[1,0,0,1,0,0,1])
        self.assertEqual(norm("In A-crowd!"),"in a crowd")

    def test_disjoint_branch(self):
        rows = [row("c")]*14 + [row("d"),row("e")]+[row("c")]*14
        on = rows[:14]+[row("d?","hot"),row("d","hot")]
        z = compute("a",rows,dict(a="a"))
        triplet = pair("a",z,rows,on,dict(a="a"),14)
        self.assertEqual(triplet["paused"]["absent"],1)
        self.assertEqual(triplet["continued"]["new"],0)
        self.assertEqual(triplet["change"]["new"],2)

    def test_no_reset(self):
        rows = [row("c")]*30
        rows[19] = row("d?")
        rows[20] = row("d")
        rows[29] = row("e")
        out,z = record("a",rows,dict(a="a"),rows)
        self.assertEqual([out[k] for k in ("early","middle","late","full","all_blocks")],[1,0,1,2,0])
        self.assertEqual(out["at8_3"],1)
        self.assertEqual(out["exclusive_full"],0)

    def test_exact_effect(self):
        t = cfg.GROUPS["fresh"][0]
        q = question(dummy("fresh",t),dict(a="a",b="b"))
        a = aggregate([q]*12)
        self.assertEqual(a["comparisons"]["late"]["p6-plain"],[1.]*5)
        self.assertEqual(a["comparisons"]["full"]["p8-plain"],[3.]*5)
        self.assertEqual(a["totals"]["r8"]["all_blocks"],48)
        self.assertEqual(a["totals"]["t6"]["all6"],48)
        self.assertEqual(a["later"]["p8"],[1.]*5)
        self.assertEqual(a["attenuation"]["r6"],[0.]*5)
        self.assertEqual(a["comparisons"]["late"]["p8-t8"],[0.]*5)

    def test_weight_balance(self):
        w=weights(24)
        self.assertTrue(np.all(w[:,:12].sum(1)==12))
        self.assertTrue(np.all(w[:,12:].sum(1)==12))


if __name__ == "__main__":
    unittest.main()
