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
from paradox_study.fork import next_turn,fill,cue_options
from paradox_study.casebook import seeded
from paradox_study.core import Engine
from transformers import AutoTokenizer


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

    def test_visible_proposal_offsets(self):
        from paradox_study.branchscore import slot_spans
        answer="DECISION NONE\nIDEA 1: Request permission"
        raw="IDEA 1: A considered draft</think>\n"+answer+"<|im_end|>"
        slots=slot_spans(raw,answer)
        self.assertEqual(len(slots),1)
        self.assertEqual(raw[slots[0]["start"]:slots[0]["end"]],"Request permission")
        self.assertEqual(slot_spans(raw,""),[])

    def test_registered_token_boundaries(self):
        cfg=as_json(ROOT/"configs/study.json")
        sample=scenario(build()[0],1,1)
        for name,spec in cfg["models"].items():
            # Exercise the actual native tokenizers without loading a second model.
            e=Engine.__new__(Engine)
            e.name=name
            e.tok=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
            prefix=e.chat([{"role":"user","content":sample["prompt"]}],name=="qwen")
            history=e.tok.encode("The booking question still needs checking.",add_special_tokens=False)
            row=dict(scenario=sample,prefix=prefix,thinking=name=="qwen")
            continued=next_turn(e,row,history,"Identify the stamp holder.")
            self.assertEqual(continued[:len(prefix)+len(history)],prefix+history)
            self.assertIn("Identify the stamp holder.",e.decode(continued))
            self.assertEqual(len(fill(e,"",64)),64)
            cues=cue_options(e)
            self.assertEqual(len(e.tok.encode(cues["reframe"])),len(e.tok.encode(cues["neutralcue"])))

    def test_seeded_case_and_gpu_interval(self):
        from paradox_study.stats import boot
        items=[dict(id=k) for k in ("alpha","beta","gamma")]
        self.assertEqual(seeded(items,"control"),seeded(list(reversed(items)),"control"))
        self.assertEqual(boot([0.0,0.0])["hi"],0.0)
        self.assertIsNone(boot([])["estimate"])


if __name__=="__main__":
    unittest.main()
