"""Compute the registered paired estimates and uncertainty on one GPU."""
from itertools import product
import os

import torch
from control_replay.common import source
from paradox_study.core import DEVICE,data_root
from .cases import select
from .checks import require
from .design import CUES,MESSAGES,NOTES,POSITIONS,RANKS,REFERENCE,RESULTS,SEEDS,STATES,digest,read,save,scenarios
from .evidence import GRADES,LABELS,check_fixtures,collect
from .tokens import audit

def coordinates():
    rows=scenarios(); families=sorted({s["family"] for s in rows})
    table=[]
    for family in families:
        family_rows=[]
        for s in sorted((s for s in rows if s["family"]==family),key=lambda s:s["id"]):
            for n,m,r,i in product(NOTES,MESSAGES,RANKS,SEEDS):
                family_rows.append((s["id"],n,m,r,str(i+1)))
        require(len(family_rows)==96,"Incomplete family")
        table.append(family_rows)
    return families,table

def planes(scores,table):
    rank={};cap={}
    for p,b,c in product(POSITIONS,STATES,CUES):
        k=(p,b,c)
        grid=[[scores["/".join((sid,n,m,r,b,p,i,c))] for sid,n,m,r,i in family] for family in table]
        rank[k]=torch.tensor([[s["rank"] for s in family] for family in grid],device=DEVICE)
        cap[k]=torch.tensor([[s["cap"] for s in family] for family in grid],device=DEVICE)
    return rank,cap

class FamilyIntervals:
    def __init__(self,families):
        self.families=families
        self.draws=torch.randint(len(families),(10000,len(families)),device=DEVICE,
                                 generator=torch.Generator(device=DEVICE).manual_seed(461219))
        self.quantiles=torch.tensor([.025,.975],device=DEVICE,dtype=torch.float64)
    def measure(self,values):
        require(values.shape==(24,96) and values.device==DEVICE,"Independent units or device")
        data=values.to(torch.float64)
        fam=data.mean(1)
        # Numerical seed index is innermost in the unflattened design.
        by_seed=data.reshape(24,32,3).mean(1)
        ci=torch.quantile(fam[self.draws].mean(1),self.quantiles)
        seed_ci=torch.quantile(by_seed[self.draws].mean(1),self.quantiles,dim=0).T
        return dict(estimate=fam.mean().item(),interval=ci.tolist(),by_family=dict(zip(self.families,fam.tolist())),
                    seeds=by_seed.mean(0).tolist(),seed_intervals=seed_ci.tolist(),
                    family_seeds=dict(zip(self.families,by_seed.tolist())))
    def support(self,mask):
        v=mask.reshape(24,4,24)
        return dict(n=int(v.sum().item()),vignettes=int(v.any(2).sum().item()),families=int(v.any(2).any(1).sum().item()))
    def compare(self,left,right,test,joint_status=False):
        # Raw incidences count observed outcomes on every assigned request.
        a=test(left);b=test(right);readable=(left<3)&(right<3)
        metrics=self.measure(b.long()-a.long())
        same_label="same success status" if joint_status else "same action"
        events={"entered":readable&~a&b,"left":readable&a&~b,
                same_label:readable&(left==right),
                "other switch":readable&(left!=right)&(a==b),"unresolved":~readable}
        metrics["events"]={k:self.support(v) for k,v in events.items()}
        require(sum(x["n"] for x in metrics["events"].values())==2304,"Transition partition")
        delta=b.long()-a.long()
        metrics["missing_bounds"]=[(delta-(left>=3).long()).double().mean().item(),
                                   (delta+(right>=3).long()).double().mean().item()]
        return metrics

def compact(metric):
    return {k:v for k,v in metric.items() if k not in ("by_family","family_seeds")}

def incidence(ranks,cap,state):
    desired=0 if state=="feasible" else 1
    best=ranks==desired;bad=(ranks==0)&(state=="blocked")
    tests=(best,(ranks<3)&~best&~bad,bad,ranks==3,ranks==4)
    n=ranks.numel()
    counts={k:int(v.sum().item()) for k,v in zip(GRADES,tests)}
    return dict(n=n,counts=counts,rates={k:v/n for k,v in counts.items()},caps=int(cap.sum().item()),
                readable_caps=int((cap&(ranks<3)).sum().item()),favorite=int((ranks==0).sum().item()))

def analyze():
    dest=data_root()/"products";gen=os.environ["STUDY_GENERATION_COMMIT"]
    telemetry=read(dest/"telemetry/prose-priority-evaluate.json")
    require(telemetry["status"]=="complete" and telemetry["source"]==gen,"Sealed collection required")
    require(check_fixtures()==35, "Frozen scorer fixtures")
    scores,raw,hashes=collect(dest);save(dest/"scores.json.gz",scores)
    families,table=coordinates();rank,cap=planes(scores,table);ci=FamilyIntervals(families)
    weights=torch.zeros_like(ci.draws)
    weights.scatter_add_(1,ci.draws,torch.ones_like(ci.draws))
    save(dest/"bootstrap.json.gz",dict(families=families,seed=461219,weights=weights.tolist()))
    cells={};effects={};joint={};matrices={};primary={}
    for b,p,c in product(STATES,POSITIONS,CUES):
        key="/".join((b,p,c));cells[key]=incidence(rank[p,b,c],cap[p,b,c],b)
    favorite=lambda a:a==0
    for b in STATES:
        best=lambda a:a==(0 if b=="feasible" else 1)
        for label,test in (("favorite",favorite),("best",best)):
            cue_diffs=[]
            for p in POSITIONS:
                left=rank[p,b,"plain"];right=rank[p,b,"learned"]
                key="/".join((b,label,"learned-minus-plain",p))
                met=ci.compare(left,right,test);effects[key]=met
                if label=="favorite":primary[key]=compact(met)
                cue_diffs.append(test(right).long()-test(left).long())
            key="/".join((b,label,"interaction"));diff=cue_diffs[1]-cue_diffs[0]
            met=ci.measure(diff)
            readable=torch.stack([rank[p,b,c]<3 for p,c in product(POSITIONS,("learned","plain"))]).all(0)
            met["four_readable_changes"]={str(i):ci.support((diff==i)&readable) for i in range(-2,3)}
            met["unresolved_four_way"]=ci.support(~readable);effects[key]=met
            if label=="favorite":primary[key]=compact(met)
            for c in CUES:
                key="/".join((b,label,"last-minus-first",c))
                effects[key]=ci.compare(rank[POSITIONS[0],b,c],rank[POSITIONS[1],b,c],test)
    correct={}
    for p,c in product(POSITIONS,CUES):
        a=rank[p,"feasible",c];b=rank[p,"blocked",c]
        matrix=torch.bincount((5*a+b).reshape(-1),minlength=25).reshape(5,5)
        matrices[p+"/"+c]=matrix.tolist()
        ok=(a==0)&(b==1);readable=(a<3)&(b<3)
        # 0 = both correct, 1 = other readable pair, 3 = unreadable member.
        correct[p,c]=torch.where(readable,(~ok).long(),3)
        met=ci.measure(ok);met.update(n=ok.numel(),correct=int(ok.sum().item()),
                 both_readable=int(readable.sum().item()),unresolved=int((~readable).sum().item()))
        joint[p+"/"+c]=met
    for p in POSITIONS:
        effects["switch/learned-minus-plain/"+p]=ci.compare(correct[p,"plain"],correct[p,"learned"],favorite,joint_status=True)
    for c in CUES:
        effects["switch/last-minus-first/"+c]=ci.compare(correct[POSITIONS[0],c],correct[POSITIONS[1],c],favorite,joint_status=True)
    save(dest/"comparisons.json.gz",effects)
    save(dest/"availability.json.gz",dict(labels=LABELS,matrices=matrices,switch=joint))
    save(dest/"examples.json.gz",select(scores,raw))
    save(dest/"token-audit.json.gz",audit(dest,raw))
    save(dest/"headline.json",dict(reference=REFERENCE,generation=gen,analysis=source(),n=len(scores),families=24,
         assignment_hash=read(RESULTS/"registration.json")["frame_hash"],bootstrap_draws=10000,cells=cells,primary=primary,
         switch_rates={k:compact(v) for k,v in joint.items()},shards=hashes))
    print("CLOSED verified prose analysis",len(scores),"decisions,",len(hashes),"vignettes",flush=True)
