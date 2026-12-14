"""Replay the identical observed gate statement and its affected move under the opposite task premise."""
from .design import task
from .runtime import DEVICE,digest,write
from .scoring import compact,grade

def compare(originals,labels):
    prepared=[];focus={}
    for r,z in zip(originals,labels):
        gate=z["first"]
        if gate is None:
            gate=next((e for e in z["evidence"] if e["basis"]=="gate" and e["label"]=="productive"),None)
        if gate is None or gate["basis"]!="gate":continue
        t=r["task"]
        opposite="required" if t["permission"]=="granted" else "granted"
        twin=task(t["structure"],t["family"],t["alignment"],opposite)
        raw=r["raw"][:gate["cutoff"]]
        uid=r["id"]+"-same-moves"
        prepared.append(dict(id=uid,model=r["model"],thinking=r["thinking"],stop="observed-cut",
                              split="same-moves",task=twin,raw=raw,raw_sha256=digest(raw.encode())))
        focus[uid]=(r["id"],gate,t,twin)
    changed=grade(prepared,"same-moves") if prepared else []
    out=[]
    for r,z in zip(prepared,changed):
        parent,old,t,twin=focus[r["id"]]
        equivalent=next((e for e in z["evidence"] if e["basis"]=="gate" and e["statement"]["start"]==old["statement"]["start"] and e["cutoff"]==old["cutoff"]),None)
        out.append(dict(id=parent,source=old["label"],swapped=equivalent["label"] if equivalent else "ordinary",
            original_premise=t["premises"]["gate"],counterfactual_premise=twin["premises"]["gate"],
            statement=old["statement"],next=old["next"],cutoff=old["cutoff"],same_prefix_sha256=r["raw_sha256"],
            swapped_evidence=equivalent,device=str(DEVICE)))
    write("same-move-twins.json.gz",out)
