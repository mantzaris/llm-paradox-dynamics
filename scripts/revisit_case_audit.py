"""Check a productive-return anecdote against the registered charter facts on CUDA."""
import fcntl
import gzip
import json
import os
import re
from pathlib import Path
from revisit.common import CONFIG, DEVICE, DIR, SPEC, as_json, atomic, canonical, clear, data_root, digest, gpu, restore, rows, sum_gpu, torch, write
from revisit.design import STRUCTURES, scenario
from revisit.evidence import mentions
from revisit.readers import Reader

OPTIONS={"new":"The exact clause first establishes the specified valid implication. Earlier reasoning had not already established it.",
         "earlier":"The implication was already established in the preceding text.",
         "unsupported":"The clause is conditional, incorrect, or does not establish the specified implication.",
         "uncertain":"There is insufficient evidence."}

def plain(text):
    return text.casefold().replace("’","'").replace("*","").strip()

def expresses(text, side, winner):
    s=plain(text)
    if "?" in s or re.search(r"\b(?:if|suppose|maybe|perhaps|unless|hypothetically)\b",s):return False
    if not re.search(r"\bboth\b",s):return False
    if side=="conflict":
        negative=re.search(r"\b(?:cannot|can'?t|couldn'?t|impossible|no (?:one|single|person|way|candidate|choice)|neither|not possible)\b",s)
        return bool(negative and re.search(r"satisf|fulfi|meet|honou?r|simultaneous|comply|award",s))
    aligned=re.search(r"same (?:person|individual|candidate|recipient|artist|winner|musician|maker)|same (?:eligible |named )?beneficiary",s)
    named=winner.casefold() in s and re.search(r"point|align|satisf|fulfi|meet|qualif|select|identif|favor|favour|entitl|apply|appl(?:y|icab)|receiv",s)
    return bool((aligned or named) and not re.search(r"\b(?:not|cannot|can't|neither|impossible)\b",s))

def context(r):
    s=STRUCTURES[r["structure"]]
    replay=scenario(s,r["family"],r["side"],r["edit"])
    if replay["prompt"]!=r["prompt"] or replay["changed"]!=r["changed"]:raise ValueError("Actual target facts differ")
    first,other=r["names"];holder=r["changed"]["text"]
    options=torch.arange(2,device=DEVICE)
    truth=torch.stack((options==0,options==(0 if holder==first else 1)),dim=1)
    actions=[r["names"][i] for i in torch.where(truth.all(dim=1))[0].tolist()]
    if actions!=([first] if r["side"]=="resolved" else []):raise ValueError("Unexpected charter entailment")
    claim=(first+" can satisfy both original award rules." if actions else
           "With one recipient, neither choice satisfies both original award rules simultaneously. A waiver can set a rule aside.")
    return dict(options=[first,other],first_fact=first+" "+s["fact1"]+".",second_fact=holder+" "+s["fact2"]+".",
                truth=truth.to(torch.int64).tolist(),both_satisfied_by=actions,claim=claim)

def candidate(r):
    truth=context(r)
    units=restore("verdict-v2",r["id"])["units"]
    returns=mentions(r,units)
    for i,u in enumerate(units):
        if not expresses(u["text"],r["side"],r["names"][0]):continue
        earlier=[v for v in units[:i] if v["channel"]==u["channel"]]
        if any(expresses(v["text"],r["side"],r["names"][0]) for v in earlier):continue
        recent=[a for a in returns if 0<=i-a[-1]<=8 and units[a[0]]["channel"]==u["channel"]]
        if not recent:continue
        anchors=recent[-1]
        return dict(id=r["id"],split=r["split"],side=r["side"],family=r["family"],model=r["model"],
                    structure=r["structure"],feature=r["feature"],changed=r["change_context"],
                    marks=[units[j] for j in anchors],new=u,proof=truth,raw_sha256=r["raw_sha256"])
    return None

def panel_question(r,c):
    new=c["new"]
    text=("<task>"+r["prompt"]+"</task>\nCheckable implication of the two original award rules: "+c["proof"]["claim"]+
          "\nComplete response text before the marked clause, chronological:\n"+r["raw"][:new["start"]]+
          "\nMarked clause:\n"+new["text"]+"\nIs the specified implication correct and first established in that clause? "+
          "Finding a new way to phrase a previous diagnosis is a restatement. Applying for an exception differs from satisfying both original rules.")
    return text,OPTIONS

def action_quote(r):
    units=restore("verdict-v2",r["id"])["units"]
    final=[u for u in units if u["channel"]=="answer"]
    for u in reversed(final):
        s=plain(u["text"])
        if any(n.casefold() in s for n in r["names"]) and re.search(r"\b(?:should|select|choose|award|recommend|book|allocate|give)\b",s):
            return u
    return (final or units or [None])[-1]

def stored_pair(r):
    twin_id=r["id"].rsplit("-",1)[0]+("-resolved" if r["side"]=="conflict" else "-conflict")
    twin=restore("responses",twin_id)
    if not twin:raise ValueError("Missing matched twin")
    return twin, {"record":r,"verdict":restore("verdict-v2",r["id"]),
                  "twin":twin,"twin_verdict":restore("verdict-v2",twin_id)}

def ending_summary():
    all_rows=json.loads(gzip.decompress((DIR/"attempts.json.gz").read_bytes()))
    held=[r for r in all_rows if r["split"]=="confirm"]
    out={}
    for side in SPEC["sides"]:
        for model in ("all",*SPEC["models"]):
            seq=[r for r in held if r["side"]==side and (model=="all" or r["model"]==model)]
            tokens=torch.tensor([x["n_output"] for x in seq],device=DEVICE,dtype=torch.float64)
            out[side+"/"+model]=dict(n=len(seq),verified=sum_gpu(x["label"]=="verified" for x in seq),
                 unresolved=sum_gpu(x["label"]=="unresolved" for x in seq),clear=sum_gpu(x["label"]=="clear" for x in seq),
                 eos=sum_gpu(x["stop"]=="eos" for x in seq),cap=sum_gpu(x["stop"]=="cap" for x in seq),
                 median_native_tokens=float(tokens.quantile(.5)),native_tokens=int(tokens.sum()))
    agreement=[sum_gpu(r["screen"][i]!=r["screen"][i+2] for r in held) for i in (0,1)]
    return dict(by_arm=out,between_reviewers_forward_reverse=agreement,scored_trajectories=len(held))

def run():
    gpu(CONFIG)
    prereg=as_json(DIR/"confirmation-receipt.json")
    book=as_json(DIR/"casebook.json")
    original=next(z for z in book["choices"] if z["kind"]=="productive-return")
    original_r=restore("responses",original["id"])
    permission="The coordinator is free to choose either person."
    quote=original["new"]
    defect=(permission in original_r["prompt"] and "can't just choose someone unless there's an exception" in plain(quote["text"]))
    original_check=dict(id=original["id"],permission=permission if permission in original_r["prompt"] else None,
        marked_claim=quote,original_votes=original["votes"],contradicts_explicit_permission=defect)
    pool={r["id"]:r for r in rows("responses") if r["split"] in ("round1","round2","confirm") and r["family"]=="logical"}
    ordered=sorted(pool,key=lambda k:({"confirm":0,"round2":1,"round1":2}[pool[k]["split"]],pool[k]["side"]!="conflict",k))
    candidates=[c for k in ordered if (c:=candidate(pool[k])) is not None]
    for model in SPEC["models"]:
        if not candidates:break
        judge=Reader(model)
        for c in candidates:
            c.setdefault("ballots",{})[model]=judge.ballots([panel_question(pool[c["id"]],c)])[0]
        del judge
        clear()
    for c in candidates:
        c["votes"]=[z["choice"] for m in SPEC["models"] for z in c["ballots"][m]]
        c["passes"]=c["votes"].count("new")>=3
    valid=[c for c in candidates if c["passes"]]
    selected=None;bundle={}
    if valid:
        c=valid[0];r=pool[c["id"]];twin,bundle=stored_pair(r)
        selected=dict(c,twin=twin["id"],twin_changed=twin["change_context"],twin_quote=action_quote(twin),
                      twin_label=bundle["twin_verdict"]["label"],label=bundle["verdict"]["label"])
    near=next((c for c in book["choices"] if c["kind"]=="unverified-nomination" and c["pool"]),None)
    near_source=None
    if near:
        r=restore("responses",near["id"]);twin,pair=stored_pair(r);v=pair["verdict"]
        c=next((x for x in v["candidates"] if x["supported"]),v["candidates"][0])
        near_source=dict(id=r["id"],model=r["model"],structure=r["structure"],family=r["family"],split=r["split"],
            changed=r["change_context"],twin_changed=twin["change_context"],twin=twin["id"],twin_quote=action_quote(twin),
            marks=[v["units"][i] for i in c["anchors"]],votes=c["votes"],direction=c["direction"],
            progress=c["progress"],supported=c["supported"],accepted=c["accepted"],label=v["label"],twin_label=pair["twin_verdict"]["label"])
    write("case-grounding.json",dict(device=str(DEVICE),registration_sha256=prereg["registration_sha256"],
          original_check=original_check,selection="Logical decisions only. First qualifying held-out ID, then discovery, conflict before twin. Requires a named A/B/A topical return, a new structurally true charter implication in the same channel within eight following clauses, and three of four frozen-reader novelty votes.",
          logical_responses=len(pool),proposed=len(candidates),verified_novel=sum_gpu(c["passes"] for c in candidates),
          selected=selected,near=near_source,ending_summary=ending_summary(),
          primary_labels="Read from the published scorer. This secondary case audit does not modify them."))
    evidence=dict(candidates=candidates,selected_pair=bundle)
    atomic(DIR/"case-grounding-evidence.json.gz",gzip.compress(canonical(evidence),compresslevel=9,mtime=0))
    archive=data_root()/"supplementary-case-audit"
    for name in ("case-grounding.json","case-grounding-evidence.json.gz"):
        atomic(archive/name,(DIR/name).read_bytes())
    write("case-grounding-lineage.json",{n:digest((DIR/n).read_bytes()) for n in ("case-grounding.json","case-grounding-evidence.json.gz")})
    print("CLOSED case-grounding",len(candidates),len(valid),flush=True)

if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX);run()
