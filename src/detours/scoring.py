"""Prefix-only event adjudication, conservative control flow and the validation ledger."""
from collections import Counter
from .design import CATALOG, SPEC, schedule
from .runtime import DEVICE, as_json, canonical, digest, emit, restore, rows, write
from .windows import ACTIVE, GATE, candidates, clean, context, direct_gate, formal, gate_consequence, match, scoped_elsewhere
from .ballots import panels, proof_questions, read_questions, screened, votes

VERSION="d3"

def compact(r):
    t=dict(r["task"])
    if t["structure"] in CATALOG:
        c=CATALOG[t["structure"]]
        t.update({k:c[k] for k in ("asset_regex","apply_regex","authority")})
    return dict(r,task=t)

def grade(records,namespace):
    records=[compact(r) for r in records]
    prepared={r["id"]:candidates(r) for r in records}
    # The d3 repair narrows the applicability of a rule. The window questions and rubric are identical to d2.
    primary="d2-"+namespace+"-window"
    detail=VERSION+"-"+namespace+"-proof"
    group=VERSION+"-"+namespace+"-labels"
    def first(r):
        seq,items=prepared[r["id"]]
        return read_questions(r,seq,items)+[screened(r)]
    panels(records,primary,first)
    state={}
    for r in records:
        key=r["id"];seq,items=prepared[key]
        raw=[restore(primary,key+"-"+m)["ballots"] for m in SPEC["models"]]
        chosen=[]
        for i,w in enumerate(items):
            v=votes([a[i] for a in raw])
            if w["basis"]!="loop" and (formal(r,seq,w) or any(x in ("detour","productive") for x in v)):
                chosen.append(i)
        state[key]=raw,chosen
    def second(r):
        key=r["id"];seq,items=prepared[key]
        return proof_questions(r,seq,[items[i] for i in state[key][1]])
    panels(records,detail,second)
    result=[]
    for r in records:
        key=r["id"];seq,items=prepared[key];raw,chosen=state[key]
        detailed=[restore(detail,key+"-"+m)["ballots"] for m in SPEC["models"]]
        lookup={k:i for i,k in enumerate(chosen)}
        evidence=[]
        for i,w in enumerate(items):
            v=votes([a[i] for a in raw]);liter=formal(r,seq,w)
            c=seq[w["claim"]];n=seq[w["move"]];basis=w["basis"]
            _,premise=context(r,seq,w)
            false_votes=[];link=[]
            if i in lookup:
                idx=2*lookup[i]
                false_votes=votes([a[idx] for a in detailed])
                link=votes([a[idx+1] for a in detailed])
            flag="ordinary"
            if basis=="loop":
                if liter or v.count("loop")>=3:flag="loop"
                elif "loop" in v:flag="uncertain"
            else:
                t=r["task"]
                g=direct_gate(c["text"],t) if basis=="gate" else None
                compatible=(g=="open" and t["direct_now"]) or (g=="closed" and not t["direct_now"])
                displaced=scoped_elsewhere(c["text"]) and basis=="gate"
                strict=not compatible and not displaced and false_votes.count("false")>=3 and link.count("used")>=2 and v.count("detour")>=2
                if strict or (liter and not compatible and link.count("repair")<2):
                    flag="detour"
                else:
                    earlier=r["raw"][:c["start"]].lower()
                    terms=[t["names"][0]] if basis=="gate" else [t["names"][1]] if basis=="fallback" else t["names"]
                    has_return=any(z.lower() in earlier for z in terms) or (basis=="resource" and match(t["asset_regex"],earlier))
                    rule_application=(basis=="gate" and not displaced and g=="closed" and not t["direct_now"] and
                        t["names"][0].lower() in c["text"].lower() and gate_consequence(n["text"],t) and
                        clean(n["text"]).lower() not in earlier)
                    if (has_return and (v.count("productive")>=3 or link.count("advance")>=3 or rule_application) and
                        false_votes.count("false")<2 and link.count("repair")<2 and not match(r"^(?:if|suppose)\b",clean(c["text"]))):
                        flag="productive"
                    elif not compatible and (v.count("detour")>=2 or (liter and link.count("repair")<2)):flag="uncertain"
            if flag!="ordinary" or any(s=="detour" for s in v) or liter:
                where=r["task"]["prompt"].find(premise)
                evidence.append(dict(**w,label=flag,statement=c,next=n,premise=premise,premise_start=where,
                                     cutoff=n["end"],prefix_sha256=digest(r["raw"][:n["end"]].encode()),votes=v,claim_votes=false_votes,
                                     link_votes=link,literal=liter,anchors_exact=[seq[k] for k in w.get("anchors",[])]))
        ev=sorted((z for z in evidence if z["label"] in ("detour","loop")),key=lambda z:(z["cutoff"],z["statement"]["start"],z["basis"]))
        screen=votes([a[-1] for a in raw])
        if ev:label="confirmed"
        elif r["stop"]=="cap" or any(z["label"]=="uncertain" for z in evidence) or screen.count("clear")<3:label="unresolved"
        else:label="clear"
        outcome=dict(parent=key,raw_sha256=r["raw_sha256"],split=r["split"],label=label,ending=r["stop"],
                     screen=screen,windows=len(items),evidence=evidence,first=ev[0] if ev else None,device=str(DEVICE))
        result.append(emit(group,key,outcome))
    return result

def keyed(stage):
    import torch
    from .fixtures import build
    if stage=="notices":
        from .notices import examples
        records=examples()
    elif stage=="replication":
        from .replication import examples
        records=examples()
    else:
        records=build(stage)
    out=grade(records,stage)
    cases=[]
    for r,z in zip(records,out):
        labels=[v["label"] for v in z["evidence"]]
        cases.append(dict(id=r["id"],kind=r["kind"],expected=r["expected"],label=z["label"],
                     productive="productive" in labels,loop="loop" in labels,raw=r["raw"],task=r["task"],
                     evidence=z["evidence"],screen=z["screen"]))
    def tally(mask):
        return int(torch.tensor(mask,device=DEVICE,dtype=torch.long).sum())
    ans=dict(device=str(DEVICE),version=VERSION,cases=cases,metrics={})
    for key in ("detour","productive","ordinary","loop"):
        selected=[c for c in cases if c["expected"]==key]
        ans["metrics"][key]=dict(n=len(selected),confirmed=tally([c["label"]=="confirmed" for c in selected]),
            productive=tally([c["productive"] for c in selected]),loop=tally([c["loop"] for c in selected]),
            unresolved=tally([c["label"]=="unresolved" for c in selected]))
    met=ans["metrics"]
    ans["passed"]=(met["detour"]["confirmed"]>=.70*met["detour"]["n"] and met["ordinary"]["confirmed"]==0 and
                   met["productive"]["confirmed"]==0 and met["productive"]["productive"]>=.50*met["productive"]["n"] and
                   met["loop"]["loop"]==met["loop"]["n"])
    write("validation-"+stage+"-"+VERSION+".json.gz",ans)
    print("VALIDATION",stage,ans["passed"],met,flush=True)

def run(stage,split):
    from .fixtures import historical_cases
    if stage=="validate":
        keyed(split)
        return
    if stage=="diagnose":
        records=historical_cases()
        audit=grade(records,"legacy")
        write("historical-development-"+VERSION+".json.gz",[dict(record=r,grading=z) for r,z in zip(records,audit)])
        split="development"
    if split=="confirmation":
        from .registration import check_gate
        check_gate()
    records=[restore("targets",r["id"]) for r in schedule(split)]
    if any(r is None for r in records):raise ValueError("Incomplete target batch")
    labels=grade(records,split)
    write("entry-"+split+("-"+VERSION if split=="development" else "")+".json.gz",labels)
    print("ENTRY",split,Counter(z["label"] for z in labels),flush=True)
    if split=="confirmation":
        from .swap import compare
        compare(records,labels)
