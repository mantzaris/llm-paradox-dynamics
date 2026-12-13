"""Data and resumption checks. Invoke on the assigned GPU for task arithmetic."""
import gzip
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import torch
from paradox_study.core import canonical,digest,emit,restore,record_path,DEVICE,as_json,ROOT,gpu
from paradox_study.scenarios import build,scenario,truth,SPLIT_LETTER
from paradox_study.pilot import terminal
from paradox_study.detect import fixture_episodes


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gpu(as_json(ROOT/"configs/study.json"))

    def test_solver_and_split(self):
        shapes=build()
        self.assertEqual(len(shapes),44)
        self.assertEqual(len({tuple(s["expr"]) for s in shapes}),len(shapes))
        texts=set()
        for s in shapes:
            a,b,c,d=[scenario(s,l,v) for l in (0,1) for v in (0,1)]
            self.assertEqual(a["answer"],b["answer"])
            self.assertEqual(c["answer"],"NONE")
            self.assertEqual(a["rule"],b["rule"])
            self.assertNotEqual(a["rule"],c["rule"])
            for v in (a,b,c,d):
                self.assertNotIn(v["prompt"],texts)
                texts.add(v["prompt"])
        self.assertEqual({truth(i)["answer"] for i in range(4)},{"0","1","2"})

    def test_key(self):
        self.assertEqual(terminal("**DECISION NONE**"),"NONE")
        self.assertIsNone(terminal("They asked for DECISION NONE or a code."))
        self.assertIsNone(terminal("DECISION PINE\nDECISION NONE"))

    def test_archive_resume(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{"STUDY_DATA_ROOT":td}):
            a=emit("test","a",{"raw":"example"})
            path=record_path("test","a")
            sha=digest(path.read_bytes())
            self.assertEqual(emit("test","a",{"raw":"discarded retry"}),a)
            self.assertEqual(digest(path.read_bytes()),sha)
            # Simulate interruption before completion marker, then retry.
            path.with_suffix(".sha256").unlink()
            self.assertIsNone(restore("test","a"))
            b=emit("test","a",{"raw":"new verified attempt"})
            self.assertEqual(b["raw"],"new verified attempt")
            path.write_bytes(b"corruption")
            with self.assertRaises(ValueError):
                restore("test","a")

    def test_keyed_control_split(self):
        a=fixture_episodes()
        b=fixture_episodes(True)
        self.assertFalse({i["raw"] for i in a}&{i["raw"] for i in b})
        self.assertTrue(any(i["label"]=="productive" for i in b))


if __name__=="__main__":
    unittest.main()
