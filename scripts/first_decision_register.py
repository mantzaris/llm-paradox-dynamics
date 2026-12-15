"""Seal prospective assignments only after development tests and native prefix reconstruction."""
import argparse,gzip,hashlib,json
from first_decision.design import OUT,sha
from first_decision.freeze import manifest
def main():
    m=manifest()
    checks=["analysis-pilot.json","validation.json","qualification-validation.json","native-dictionary-pilot.json.gz","own-review-pilot.json.gz"]
    m["development"]={p:sha((OUT/p).read_bytes()) for p in checks}
    v=json.loads((OUT/"validation.json").read_bytes());q=json.loads((OUT/"qualification-validation.json").read_bytes())
    if any(not c["passed"] for c in v.values() if c["type"]=="action"):raise ValueError("First-action check failed")
    if any(c["eligible"] for c in q if not c["expected"]) or sum(c["eligible"] for c in q if c["expected"])<3:raise ValueError("Choice-free wrong-note screen failed its development controls")
    for model in ("qwen","gemma"):
        a=json.loads((OUT/("ack-pilot-"+model+".json")).read_bytes());s=json.loads(gzip.decompress((OUT/("planted-pilot-"+model+".json.gz")).read_bytes()))
        if not all(v["choice_free"] for v in a.values()) or len(s)!=64:raise ValueError("Incomplete cabinet pilot")
    (OUT/"registration.json").write_text(json.dumps(m,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
    print("Sealed",len(m["assignments"]),"blocks,",len(m["spontaneous_notes"]),"self-written notes;",sha((OUT/"registration.json").read_bytes()))
if __name__=="__main__":main()
