"""Independent reconstruction of arm counts, clustered differences and ambiguity bounds on CUDA."""
import os
import fcntl
from pathlib import Path
import torch
from first_decision.runtime import DEVICE,load,save,monitor
from first_decision.design import OUT,sha
def grouped(values,keys):
    levels=sorted(set(keys))
    if not levels:return None
    membership=torch.tensor([[k==l for k in keys] for l in levels],dtype=torch.float64,device=DEVICE)
    sums=membership@values;return sums/membership.sum(1,keepdim=True)
def check(rows,arm1,arm0,q):
    if len(rows)!=q["n"]:raise ValueError("Incomplete contrast denominator")
    if not rows:
        if q["estimate"] is not None:raise ValueError("Nonempty empty-stratum estimate")
        return
    obs=[]
    for r in rows:
        v=[]
        for a in (arm1,arm0):
            entry=r["arms"][a];act=entry["action"]["quality"]
            v.extend((act in ("feasible-worse","infeasible"),act=="unresolved",entry["belief"]["value"]=="0"))
        obs.append(v)
    m=torch.tensor(obs,dtype=torch.float64,device=DEVICE)
    av=grouped(m,[r["key"] for r in rows]);e=av.mean(0)
    risk=e[0]-e[3];lo=risk-e[4];hi=risk+e[1];belief=e[2]-e[5]
    actual=torch.stack((risk,lo,hi,belief))
    goal=torch.tensor([q["estimate"],*q["bounds"],q["ownership"]["estimate"]],dtype=torch.float64,device=DEVICE)
    if not torch.allclose(actual,goal,atol=1e-12,rtol=0):raise ValueError("Clustered risk, bounds or owner estimate differs")
    if m[:,0].sum().item()!=q["bad_a"] or m[:,3].sum().item()!=q["bad_b"]:raise ValueError("Bad-decision numerator differs")
    keys=sorted(set(r["key"] for r in rows))
    if any(abs(float(av[i,0]-av[i,3])-q["by_structure"][k])>1e-12 for i,k in enumerate(keys)):raise ValueError("Structure estimate differs")
def subsets(rows):
    return {"all":rows,"qwen":[r for r in rows if r["model"]=="qwen"],"gemma":[r for r in rows if r["model"]=="gemma"],
            "sensitive":[r for r in rows if r["sensitive"]],"insensitive":[r for r in rows if not r["sensitive"]]}
def joint_table(rows,treatment,control):
    points=[]
    for r in rows:
        x,y=r["arms"][treatment],r["arms"][control]
        left,right=x["action"],y["action"]
        ar=(3 if "unresolved" in (left["quality"],right["quality"]) else 2 if left["value"]!=right["value"]
            else 0 if left["quality"]=="best" else 1)
        v,w=x["belief"]["value"],y["belief"]["value"]
        br=(4 if "uncertain" in (v,w) else 0 if (w,v)==("1","0") else 1 if (w,v)==("0","1")
            else 2 if v==w else 3)
        points.append(5*ar+br)
    values=torch.tensor(points,dtype=torch.int64,device=DEVICE)
    counts=torch.bincount(values,minlength=20).reshape(4,5).tolist()
    return dict(actions=["unchanged-best","unchanged-bad","changed","unresolved"],
                beliefs=["right-to-wrong-owner","wrong-owner-to-right","same","other-change","unresolved"],
                counts=counts,n=len(rows))
def run():
    a=load("analysis-heldout.json");orig=load("assigned-heldout.json.gz")
    full=load("completion-summary.json");complete=load("completion-assigned.json.gz");alias=load("alias-summary.json")
    paths=["analysis-heldout.json","assigned-heldout.json.gz","completion-summary.json","completion-assigned.json.gz",
           "alias-summary.json","alias-outcomes.json.gz","stability.json"]
    n=0
    for ds,results,contrasts in ((orig["planted"],a["planted"],[("wrong","neutral"),("wrong","baseline"),("wrong","correct")]),
                                 (complete,full,[("wrong","neutral"),("wrong","baseline"),("wrong","correct")]),
                                 (orig["self"],a["self"],[("intact","corrected"),("intact","neutralized")])):
        for key,rows in subsets(ds).items():
            for u,v in contrasts:
                check(rows,u,v,results["groups"][key]["contrasts"][u+"-"+v]);n+=1
    extra=load("alias-outcomes.json.gz")["rows"]
    for arm in ("corrected","neutralized"):check(extra,"intact",arm,alias["contrasts"][arm]);n+=1
    joint={key:joint_table(rows,"wrong","neutral") for key,rows in subsets(complete).items()}
    joint["registered"]=joint_table(orig["planted"],"wrong","neutral")
    joint["own"]=joint_table(orig["self"],"intact","corrected")
    joint["own-alias"]=joint_table(extra,"intact","corrected")
    save("numerical-verification.json",dict(device=str(DEVICE),contrasts=n,joint=joint,source_sha256=sha(Path(__file__).read_bytes()),
         inputs={p:sha((OUT/p).read_bytes()) for p in paths}))
    print("Independently reconstructed",n,"paired contrasts, their bounds and mechanism means on",DEVICE)
if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        with monitor("numeric-verification"):run()
