"""Small checks of the scoring rules and assignment structure. Run without optimization."""
import unittest
import numpy as np
from reproduce import (CUTS, SCHEDULES, data, events, histories, hits,
                       intervals, labels, complementary_yield)


def answer(code, valid=True):
    return {"code":code, "valid":valid}


class Scoring(unittest.TestCase):
    def test_first_mentions(self):
        rows = [answer("a"),answer("c",False),answer("c"),answer("x",False),
                answer("d"),answer("e"),answer("d")]
        self.assertEqual(list(events("a",rows)),[0,0,0,0,1,1,0])
        self.assertEqual(labels("a",rows),{"d","e"})

    def test_weak_mention_is_path_specific(self):
        rows = [answer("c",False),answer("d")]
        other = [answer("c"),answer("d")]
        self.assertEqual(labels("a",other)-labels("a",rows),{"c"})

    def test_branch_remembers_prior_text(self):
        past = [answer("b"),answer("e",False)]
        branch = [answer("b"),answer("e"),answer("c")]
        self.assertEqual(hits("a",past+branch)[-3:].tolist(),[0,0,1])

    def test_question_pairing(self):
        f = np.arange(24)/10
        a = intervals({"zero":f-f,"fixed":np.ones(24)})
        self.assertEqual(a["zero"],[0.0]*5)
        self.assertEqual(a["fixed"],[1.0]*5)

    def test_timing_prefix_and_lengths(self):
        blocks = data("timing")
        for q,s,d,t in histories(blocks):
            for prefix in "prt":
                ref = t[prefix+"_all"]
                self.assertEqual(len(ref),16)
                for k in CUTS:
                    branch = t[prefix+"_"+str(k)]
                    self.assertEqual(len(branch),k+6)
                    self.assertEqual(branch[:k],ref[:k])
        a = complementary_yield(blocks)["added"]
        self.assertAlmostEqual(a["plain"],132/96)
        self.assertAlmostEqual(a["p_8"],145/96)

    def test_later_forks_and_shared_histories(self):
        long = list(histories(data("cycles")))
        tone = list(histories(data("tone")))
        self.assertEqual(len(long),96)
        for (q,s,d,t),(v,y,z,u) in zip(long,tone,strict=True):
            self.assertEqual((q["id"],s,d),(v["id"],y,z))
            self.assertEqual([r["text"] for r in t["plain"][:8]],
                             [r["text"] for r in u["history"]])
            self.assertEqual(len(u),27)
            self.assertEqual(len(t),25)
            for a in SCHEDULES:
                self.assertEqual(len(t[a]),30)
                if a!="plain":
                    for i in (1,2,3):
                        self.assertEqual(len(t[a+"_"+str(i)]),2)


if __name__ == "__main__":
    unittest.main()
