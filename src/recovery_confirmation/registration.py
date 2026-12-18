"""Materialize the assignment frame, rule oracle, overlap audit and archived scorer fixtures."""
from collections import Counter
import re
import sys
from .design import CFG,PILOT,RESULTS,ROOT,RANKS,STATES,canonical,digest,read,save,scenarios,validate,oracle

PRIOR=["pilots/decision_recovery/families.json","configs/structures.json","results/manifests/structures.json",
       "configs/revisit/structures.json","configs/detours/scenarios.json","configs/prerequisites/scenarios.json",
       "configs/first_decision/scenarios.json","configs/decision_rescue/families.json","configs/priority/families.json"]
def texts(x):
    if isinstance(x,str):yield x
    elif isinstance(x,list):
        for v in x:yield from texts(v)
    elif isinstance(x,dict):
        for k,v in x.items():
            yield k;yield from texts(v)
def normalized(x):
    return " ".join(re.findall("[a-z0-9]+",x.lower()))
def overlap():
    catalog={}
    for source in PRIOR:
        for phrase in texts(read(ROOT/source)):
            norm=normalized(phrase)
            if norm:catalog.setdefault(norm,source)
    entries=[(v,set(v.split()),src) for v,src in catalog.items() if 1<=len(v.split())<=22]
    rows=[]
    for s in scenarios():
        for kind,val in [("family",s["title"]),("goal",s["goal"]),*[("action",a) for a in s["actions"]]]:
            q=normalized(val);terms=set(q.split())
            near,_,source=max(entries,key=lambda z:len(terms&z[1])/len(terms|z[1]))
            if q in catalog:raise ValueError(("Existing phrase",q,catalog[q]))
            rows.append(dict(scenario=s["id"],kind=kind,text=val,closest=near,source=source,
                             token_jaccard=len(terms&set(near.split()))/len(terms|set(near.split()))))
    return dict(method="Whole-phrase identity after case and punctuation normalization, plus nearest token-set Jaccard for every family, goal and action.",catalog={p:digest((ROOT/p).read_bytes()) for p in PRIOR},comparisons=rows)
def register():
    frame=validate();worlds=scenarios()
    sys.path.insert(0,str(PILOT))
    from validation import validate as pilot_fixtures
    fixtures=pilot_fixtures()
    if fixtures!=read(PILOT/"evidence/scorer-validation.json.gz"):raise ValueError("Frozen scorer fixture drift")
    save(RESULTS/"assignments.json.gz",frame)
    save(RESULTS/"scorer-fixtures.json.gz",fixtures)
    save(RESULTS/"overlap.json.gz",overlap())
    answers={s["id"]:{r:{b:oracle(s,r,b) for b in STATES} for r in RANKS} for s in worlds}
    save(RESULTS/"rule-checks.json.gz",answers)
    files=[CFG/"families.json",CFG/"protocol.md",PILOT/"scoring.py",PILOT/"evidence/decision-cues.safetensors",
           *[RESULTS/n for n in ("assignments.json.gz","scorer-fixtures.json.gz","overlap.json.gz","rule-checks.json.gz")]]
    save(RESULTS/"registration.json",dict(assignments=len(frame),families=24,vignettes=96,independent_seeds=288,
         vignettes_by_discussed_menu_position=dict(Counter(str(s["menu"].index(s["focal"])+1) for s in worlds)),
         by_menu_order=dict(Counter("".join(str(i+1) for i in s["menu"]) for s in worlds)),
         frame_hash=digest(canonical(frame)),seeds={s["id"]:s["seeds"] for s in worlds},
         files={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in files}))
    print("Registered",len(frame),"assignments and",len(answers)*4,"printed-rule checks")
if __name__=="__main__":register()
