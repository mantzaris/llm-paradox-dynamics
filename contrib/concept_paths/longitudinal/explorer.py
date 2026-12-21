"""Build a self-contained comparison of the public transcripts and their detached probes."""
import argparse
import json
from pathlib import Path

import numpy as np

import analysis
import copy_control
import measure
import plan
import reading
from records import answers, probes, checked, paths
from plan import ARMS, DRAWS, HERE, pilot

NAMES = ["Baseline · 0.6", "Sustained heat · 1.1", "Annealed pulse", "Random vectors",
         "Related paradox", "Unrelated paradox", "Consistent twin", "Weakened loop vectors",
         "Entropy matched", "Initial vectors", "Hot, then 0.6", "Rotated hot, then 0.6"]


def build(folder, dest):
    data = checked(folder)
    labels, memory = analysis.read_codes(folder,data)
    copied = copy_control.load(folder)
    evidence = {}
    for h,code,k,p,m,v,r in reading.eligible(data, {lab["tracked"]:lab["trace"]
               for lab in labels.values() if "tracked" in lab}, memory):
        evidence.setdefault((k,p["draw"],p["arm"]),{})[v] = copied[h]["text"]
    x = measure.load(folder,data)
    tasks = {}
    for task in pilot.tasks()[:len(data)]:
        k = task["id"]
        paths_here = paths(data[k])
        draws = []
        for d in range(DRAWS):
            group = {}
            for a in ARMS:
                p = paths_here[a,d]
                score = labels.get((k,d,a))
                recall = {v:memory[k,a,d,v]["text"] for v in ("full","anchor")} if a in reading.TRACK_ARMS else {}
                group[a] = dict(reply=answers(p),probe=probes(p),score=score,recall=recall,
                                copies=evidence.get((k,d,a),{}),
                                caps=[[False]+[t["stop"]=="cap" for t in p["turns"]],
                                      [t["stop"]=="cap" for t in p["probes"]]])
            draws.append(group)
        tasks[k] = dict(prompt=task["prompt"],cue=pilot.aside(task,"related").strip(),draws=draws)
    distances = {}
    for i,a in enumerate(ARMS):
        for b in ARMS[i:]:
            vals = analysis.get_dist(x,a,b)
            distances[a+"/"+b] = np.round(vals,5).tolist()
    obj = dict(tasks=tasks,arms=dict(zip(ARMS,NAMES,strict=True)),questions=plan.QUESTIONS,
               probe=plan.PROBE,copy_prompt=copy_control.QUESTION,recall=reading.recover.RECALL,stages=plan.STAGES,distances=distances)
    encoded = json.dumps(obj,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    dest.write_text((HERE/"explorer.html").read_text().replace("/*DATA*/",encoded))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--folder",type=Path,default=HERE/"data")
    args = parser.parse_args()
    build(args.folder,args.destination)
