"""GPU reductions of verified shards, including partial batches for rolling reports."""
from collections import defaultdict
import os
from pathlib import Path
import torch
from .core import ROOT,DEVICE,rows,record_path,save_json,data_root,digest
from .pilot import terminal


def run(config):
    trials=rows("trials")
    groups=defaultdict(list)
    for x in trials:
        groups[(x["split"],x["model"],x["arm"],x["cell"])].append(x)
    cells=[]
    for (split,m,arm,cell), bunch in sorted(groups.items()):
        values=torch.tensor([[r["n_output"],r["seconds"],r["stop"]=="cap",
                             terminal(r["final"],r["scenario"]["family"])==r["answer"],r["peak_alloc_bytes"],
                             record_path("trials",r["id"]).stat().st_size] for r in bunch],device=DEVICE,dtype=torch.float64)
        sums=values.sum(0)
        cells.append(dict(split=split,model=m,arm=arm,cell=cell,n=len(bunch),structures=len({r["structure"] for r in bunch}),
                          tokens=int(sums[0]),seconds=float(sums[1]),tps=float(sums[0]/sums[1]),cap=int(sums[2]),
                          valid=int(sums[3]),peak=int(values[:,4].max()),compressed_bytes=int(sums[5])))
    dest=ROOT/"results/metrics"
    save_json(dest/"generation-progress.json",dict(unit="registered generation",device=str(DEVICE),cells=cells))
    print("verified trajectories",len(trials),flush=True)
