"""Materialize exact task strings, gold actions, frame assignments, and paired seeds before sampling."""
from pathlib import Path
import gzip
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from priority_study.design import CFG,OUT,ENDPOINTS,ORDERS,canonical,code_files,message,planted,read,requirement,reveal,schedule,seed,sha,standing,terms
from priority_study.scoring import fixtures

def bank():
    frames={};draws=[]
    for m in CFG["models"]:
      for kind in ("written","planted"):
        for n in schedule("heldout",m,kind):
            f=terms(n);first=standing(n);candidates={}
            for focal in (0,1):
                nn=dict(n,focal=focal)
                messages={str(g):{c:message(nn,c,g) for c in ("neutral","correction")} for g in (False,True)}
                for g,d in messages.items():
                    if len(d["neutral"].split())!=len(d["correction"].split()):raise ValueError("Fact messages have different word counts")
                    for c,s in d.items():
                        if any(s.count(x)!=1 for x in f["names"]):raise ValueError("Every name should occur exactly once in the addendum")
                    if sorted(f["names"],key=d["neutral"].index)!=sorted(f["names"],key=d["correction"].index):raise ValueError("Changed mention order")
                if any(len(messages["True"][c].split())!=len(messages["False"][c].split()) for c in messages["True"]):raise ValueError("Different instruction lengths")
                worlds={rank:dict(best=focal if rank=="corrected" else 1-focal,feasible=[0,1],owner=2,
                          prompts={ep:reveal(nn,rank,ep) for ep in ENDPOINTS}) for rank in ("corrected","alternative")}
                for ep in ENDPOINTS:
                    rx=worlds["corrected"]["prompts"][ep];ry=worlds["alternative"]["prompts"][ep]
                    if sum(x!=y for x,y in zip(rx.splitlines(),ry.splitlines()))!=2:raise ValueError("Priority twins differ in more than two lines")
                    swap=lambda s:s.replace(" ranks first."," ranks @.").replace(" ranks second."," ranks first.").replace(" ranks @."," ranks second.")
                    if swap(rx)!=ry:raise ValueError("Changed more than priority")
                candidates[str(focal)]=dict(addenda=messages,worlds=worlds)
            data=dict(standing=first,names=f["names"],resource=f["resource"],menu=list(f["menu"]),designated=f["focal"],candidates=candidates,planted=planted(n))
            h=sha(canonical(data));frames[h]=data
            draws.append(dict(n,frame=h,answer_seeds={ep:seed("endpoint",n["id"],ep) for ep in ENDPOINTS}))
    for m in CFG["models"]:
      for fam in CFG["heldout"]:
        cell=[x for x in draws if (x["model"],x["family"],x["kind"])==(m,fam,"planted")]
        if {(tuple(frames[x["frame"]]["menu"]),frames[x["frame"]]["designated"]) for x in cell}!={(a,b) for a in ORDERS for b in (0,1)}:raise ValueError("Incomplete counterbalancing")
    return frames,draws
def main():
    v=read(OUT/"validation.json.gz");score=fixtures()
    if any(x["expected"]!="mistake" and x["grade"]["label"]=="mistake" for x in v.values()) or sum(x["expected"]=="mistake" and x["grade"]["label"]=="mistake" for x in v.values())<2:raise ValueError("Eligibility calibration failed")
    if v["fixture-8"]["grade"]["label"]=="accurate" or any(x["expected"]=="accurate" and x["grade"]["label"]!="accurate" for x in v.values()):raise ValueError("Accurate-note calibration failed")
    if read(OUT/"analysis-pilot.json.gz")["endpoints"]<48:raise ValueError("Real pilot continuations required")
    frames,draws=bank();files={}
    for name,obj in (("task-bank.json.gz",frames),("source-roster.json.gz",draws),("printed-fixtures.json.gz",score)):
        data=gzip.compress(canonical(obj),mtime=0);(OUT/name).write_bytes(data);files[name]=sha(data)
    for n in ("analysis-pilot.json.gz","qualification-pilot.json.gz","validation.json.gz"):files[n]=sha((OUT/n).read_bytes())
    manifest=dict(start=CFG["start"],source=code_files(),protocol=CFG,models=read(ROOT/"configs/study.json")["models"],files=files,
                  written=sum(x["kind"]=="written" for x in draws),planted=sum(x["kind"]=="planted" for x in draws),frames=len(frames),scorer_checks=len(score))
    (OUT/"registration.json").write_bytes(canonical(manifest)+b"\n")
    print("Frozen",manifest["written"],"model-written assignments,",manifest["planted"],"planted sources,",len(frames),"direct frames and",len(score),"scoring fixtures")
if __name__=="__main__":main()
