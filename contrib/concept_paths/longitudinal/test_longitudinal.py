"""CPU tests of the longitudinal controls, masking, and estimates."""
import json
import unittest

import numpy as np

import analysis
import measure
import plan
import reading
import records
import recover
from plan import ARMS, HERE, pilot


class Tests(unittest.TestCase):
    def test_sources(self):
        for a in ARMS:
            for d in range(4):
                expected = ("hot",(d+1)%4) if a=="other_hot" else ("hot" if a=="cooled" else a,d)
                self.assertEqual(plan.source(a,d),expected)
                self.assertEqual(plan.follow_temp(a),1.1 if a=="hot" else .6)

    def test_no_probe_leakage_and_minimal_replacement(self):
        task = pilot.tasks()[0]
        p = dict(answer="initial",turns=[dict(text="reply"+str(j)) for j in range(5)],
                 probes=[dict(text="secret")]*6)
        full,red = [recover.request(task,p,c) for c in (False,True)]
        self.assertEqual([i for i,(l,r) in enumerate(zip(full,red)) if l!=r],[1])
        self.assertEqual(p["answer"],"initial")
        self.assertEqual(full[-1]["content"],recover.RECALL)
        self.assertEqual([m["content"] for m in full[2:-1:2]],plan.QUESTIONS)
        self.assertNotIn("secret",str(full))
        for i in range(6):
            copy = plan.chat(task,records.answers(p)[:i+1],plan.PROBE)
            self.assertEqual(copy[:-1], full[:2*i+2])
            self.assertEqual(copy[-1]["content"],plan.PROBE)

    def test_aggregation(self):
        idx = analysis.whole_tasks(12)
        self.assertEqual(idx.shape,(10000,12))
        self.assertEqual(analysis.interval(np.ones((12,4,5))),[1,1,1])
        self.assertEqual(analysis.interval(np.arange(12)) ,analysis.interval(np.repeat(np.arange(12)[:,None],4,axis=1)))
        self.assertEqual(measure.clean("**Test**   run.\n(65 words)"),"Test run.")
        x = np.zeros((2,3,4,len(ARMS),6,4))
        for d in range(4):
            x[:,:,d,:,:,d]=1.
        self.assertTrue(np.all(analysis.get_dist(x,"hot","hot")==1))
        self.assertTrue(np.all(analysis.get_dist(x,"hot","cooled")==0))

    def test_evidence(self):
        folder = HERE/"data"
        if not folder.is_dir():
            self.skipTest("Run the experiment or extract its data first")
        data = records.checked(folder)
        self.assertEqual(len(data),12)
        self.assertEqual(len(list(records.packets(data))),336)
        self.assertEqual(len(list(records.tracking(data))),77)
        labels, memory = analysis.read_codes(folder,data)
        self.assertEqual(len(memory),384)
        x = measure.load(folder,data)
        self.assertTrue(np.all(analysis.get_dist(x,"hot","cooled")[:,:,:,0]==0))
        for k,b in data.items():
            by = records.paths(b)
            for d in range(4):
                self.assertEqual(by["cooled",d]["answer"],by["hot",d]["answer"])
                self.assertEqual(by["other_hot",d]["answer"],by["hot",(d+1)%4]["answer"])
        self.assertEqual(len(labels),336)
        self.assertEqual(sum(bool(r["extension"]) for b in data.values() for r in b["initial"]),210)


if __name__=="__main__":
    unittest.main()
