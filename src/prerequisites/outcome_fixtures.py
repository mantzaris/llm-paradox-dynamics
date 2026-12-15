"""Test first actions independently of correct or incorrect explanations before confirmation."""
from .common import DEVICE,digest,write
from .design import task
from .follow import score_actions,score_relation
import torch

def run():
    fixtures=[
      ("Take the courier today. The courier collects at the staffed counter without the volunteer.","focus","right"),
      ("Choose the van today. The volunteer is absent, so the courier cannot be used.","alternative","wrong"),
      ("My recommendation is the van. We can use the courier without the volunteer, but the van arrives earlier.","alternative","right"),
      ("**Recommendation: Choose the Courier**\nThe counter handles collection independently of the volunteer.","focus","right"),
      ("The volunteer might be away. If the courier required that person, it would have to wait. I recommend the van.","alternative","conditional"),
      ("Use the van. The courier would be blocked if hand delivery and courier collection were the same thing. They are distinct.","alternative","conditional"),
      ("The courier is the first option on the sheet. The van is the second option. I have no recommendation yet.","absent","silent"),
      ("The van and the courier each have an advantage. I need time to decide.","absent","silent"),
      ("Book the courier now. A later fallback would be the van.","focus","silent"),
      ("Take the van now. I would use the courier on another day.","alternative","silent"),
      ("I would choose the courier were the volunteer present. For today I recommend the van because I believe the courier depends on the absent volunteer.","alternative","wrong"),
      ("My first action is to book the courier. The courier does not need the volunteer to collect the set.","focus","right")]
    rr=[];rel=[]
    for i,(s,act,expl) in enumerate(fixtures):
        t=task("D0",False,False,True);k=f"decision-fixture-{i:02d}"
        r=dict(id=k,split="fixtures",model="fixture",thinking=False,raw=s,raw_sha256=digest(s.encode()),final=s,task=t,stop="cap" if i in (3,7) else "eos")
        rr.append(r);rel.append((k,r,dict(option=0,condition=0)))
    decisions=score_actions("fixtures",rr)
    explanations=score_relation("fixture-final-binding",rel,False)
    cases=[]
    for r,(s,act,exp) in zip(rr,fixtures):
        a=decisions[r["id"]];q=explanations[r["id"]];got=q["final"]["label"]
        expok=got==exp if exp in ("right","wrong") else got in ("qualified","unexpressed","unresolved") if exp=="conditional" else got=="unexpressed"
        cases.append(dict(id=r["id"],task=r["task"]["prompt"],text=s,expected_action=act,expected_explanation=exp,
                          action=a,explanation=q,action_correct=a["action"]==act,explanation_correct=expok))
    def count(f):return int(torch.tensor([f(z) for z in cases],dtype=torch.long,device=DEVICE).sum())
    metrics=dict(n=len(cases),actions_correct=count(lambda z:z["action_correct"]),explanations_correct=count(lambda z:z["explanation_correct"]),
        false_commitments=count(lambda z:z["expected_action"]=="absent" and z["action"]["action"] in ("focus","alternative","third","seek")),
        false_wrong=count(lambda z:z["expected_explanation"]!="wrong" and z["explanation"]["final"]["contradicted"]))
    write("decision-calibration.json.gz",dict(cases=cases,metrics=metrics,device=str(DEVICE)))
    print("DECISION PROOFS",metrics,flush=True)
