"""Freeze every standing frame, withheld world, label, seed and outcome rule before confirmation."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from decision_rescue.design import CFG,OUT,canonical,frame,protocol_sources,read,schedule,seed,sha,world
def main():
    p=argparse.ArgumentParser();p.add_argument("--eligibility",action="store_true");a=p.parse_args()
    if a.eligibility:
        raise SystemExit("The model-free roster is sealed by scripts/rescue_verify.py --seal-eligibility")
    fx=read(OUT/"screen-validation.json.gz")
    for field in ("result","audit"):
        fp=sum(r["expected"]!="mistake" and r[field]["label"]=="mistake" for r in fx.values())
        tp=sum(r["expected"]=="mistake" and r[field]["label"]=="mistake" for r in fx.values())
        if fp or tp<3:raise ValueError("Calibration: "+field+f" detected {tp} positives and {fp} false admissions")
    pilot=read(OUT/"analysis-pilot.json.gz")
    if pilot["owned"]!=48 or not pilot["blocks"]:raise ValueError("Complete native pilot required")
    frames={};worlds={};roster=[]
    for n in schedule("heldout"):
        f=frame(n);uid=sha(canonical(f));frames[uid]=f
        ws={w:world(n,w) for w in CFG["worlds"]};wid=sha(canonical(ws));worlds[wid]=ws
        if len(set(w["best"] for w in ws.values()))!=3:raise ValueError("A first-turn choice is already determined")
        if any(v["best"] not in v["feasible"] for v in ws.values()):raise ValueError("Incorrect oracle")
        roster.append(dict(n,frame=uid,worlds=wid,review_seed=seed("self-review",n["id"]),
             endpoint_seeds={ep:seed("reveal",n["id"],0,ep) for ep in ("decision","belief")}))
    paths=["analysis-pilot.json.gz","assigned-pilot.json.gz","eligibility-pilot.json.gz","screen-validation.json.gz"]
    result=dict(start=CFG["start"],protocol=CFG,models=read(ROOT/"configs/study.json")["models"],sources=protocol_sources(),
                pilot={n:sha((OUT/n).read_bytes()) for n in paths},roster=roster,frames=frames,worlds=worlds)
    (OUT/"registration.json").write_bytes(canonical(result)+b"\n")
    print("Frozen",len(roster),"source notes,",len(frames),"unique frames and",len(worlds),"sets of four reveals.")
if __name__=="__main__":main()
