"""Verify closed CUDA acquisitions without looking at intermediate decision quality."""
import argparse
from pathlib import Path
from first_decision.design import OUT
from first_decision.runtime import load, save, schedule
from paradox_study.core import restore,digest,canonical
def main():
    ap=argparse.ArgumentParser();ap.add_argument("split");ap.add_argument("model");ap.add_argument("n",type=int);a=ap.parse_args()
    bs=[b for b in schedule(a.split) if b["model"]==a.model][:a.n]
    if len(bs)!=a.n:raise ValueError("Checkpoint outside schedule")
    ac=load("ack-"+a.split+"-"+a.model+".json");cert=[]
    for b in bs:
        ack=ac.get(b["frame_id"])
        if ack is None:raise ValueError("Incomplete frame acknowledgement")
        recs=[]
        if ack["choice_free"]:
            tails={};histories={}
            for arm in b["arms"]:
                for ep in ("decision","belief"):
                    uid=b["id"]+"-"+arm+"-"+ep;r=restore("planted-"+a.split,uid)
                    if r is None or r["device"]!="cuda:0" or r["cache_tensors_checked"]<=0 or r["peak_reserved_bytes"]>30000000000 or r["device_used_bytes"]>32000000000:raise ValueError("Missing CUDA record "+uid)
                    if r["common_sha"]!=ack["common_sha"] or r["seed"]!=b[ep+"_seed"] or digest(canonical(r["prefix"]))!=r["prefix_sha"]:raise ValueError("Native ancestry "+uid)
                    tail=tails.setdefault(ep,r["tail_sha"]);h=histories.setdefault(arm,r["history_sha"])
                    if r["tail_sha"]!=tail or r["history_sha"]!=h:raise ValueError("Mismatched episode")
                    recs.append([uid,r["prefix_sha"],r["raw_sha256"]])
        cert.append(dict(id=b["id"],choice_free=ack["choice_free"],native=recs))
    save("checkpoints/"+a.split+"-"+a.model+"-"+str(a.n)+".json.gz",cert)
    print("Verified",len(cert),"registered blocks with matched native prefixes and GPU residence.")
if __name__=="__main__":main()
