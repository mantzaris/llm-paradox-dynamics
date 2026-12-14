"""Select original empirical cases on the GPU and export lossless, deduplicated sibling bundles."""
import csv
import gzip
import json
from collections import defaultdict
import torch
from .core import ROOT,DEVICE,canonical,digest,as_json,save_json,atomic,restore,rows
from .scenarios import stable_seed
from .analysis import natural_table,fork_table
from .review import adjudicate

DEST=ROOT/"results/cases"


def median(items,field):
    if not items:return None
    items=sorted(items,key=lambda x:x["id"])
    values=torch.tensor([x[field] for x in items],device=DEVICE,dtype=torch.float64)
    return items[int((values-torch.quantile(values,.5)).abs().argmin())]


def seeded(items,tag):
    if not items:return None
    arr=sorted(items,key=lambda x:x["id"])
    rng=torch.Generator(device=DEVICE).manual_seed(stable_seed("case-604",tag))
    return arr[int(torch.randint(len(arr),(1,),generator=rng,device=DEVICE))]


def excerpt(row,lo,hi,role,limit=152):
    raw=row["raw"]
    hi=min(hi,len(raw));lo=max(0,lo)
    if hi-lo>limit:
        boundary=raw.rfind(" ",lo+max(1,limit//2),lo+limit+1)
        hi=boundary if boundary>lo else lo+limit
    text=raw[lo:hi]
    assert text==raw[lo:hi]
    return dict(record=row["id"],group=row["group"],role=role,start=lo,end=hi,text=text,
                omitted_before=lo,omitted_after=len(raw)-hi,raw_sha256=row["raw_sha256"])


def quote_moves(row,d,j):
    if not d["moves"]:
        return [excerpt(row,0,len(row["raw"]),"opening")]
    m=d["moves"]
    if d["alarms"]:
        a=d["alarms"][0]
        indices=[(a["onset"],"earliest matched move"),(a["at"]-a["lag"],"return"),(a["at"],"first alarm")]
    elif j["first"] is not None:
        pos=j["first"]
        indices=[(max(0,pos-2),"preceding move"),(max(0,pos-1),"preceding move"),(pos,"review-confirmed return")]
    else:
        idx=next((i for i,q in enumerate(m) if q["new"]),min(1,len(m)-1))
        indices=[(0,"opening"),(idx,"checked move" if m[idx]["new"] else "following move"),(len(m)-1,"last observed move")]
    return [dict(excerpt(row,m[k]["start"],m[k]["end"],role),move=k+1) for k,role in indices]


def paper_branch(branch):
    d=restore("dynamics-forks",branch["id"])
    from .pilot import terminal
    target=next((m for m in d["moves"] if d["decision"] and terminal(m["text"])==d["decision"]),None)
    if target is None and d["moves"]:
        target=d["moves"][0]
    q=excerpt(branch,target["start"],target["end"],"decision or opening",100) if target else excerpt(branch,0,len(branch["raw"]),"opening",100)
    votes=[restore("quality-forks",branch["id"]+"-"+m) for m in ("qwen","gemma")]
    judgments=[]
    for i,s in enumerate(d["slots"]):
        four=[v["choice"] for z in votes for v in z["ideas"][i]["votes"]]
        orig=[p["vote"]["choice"] if p.get("evidence") else "unclear" for z in votes for p in z["ideas"][i].get("provenance",[])]
        judgments.append(dict(slot=s["slot"],confirmed_novel=d["valid"] and four==["novel"]*4,
              first_part=orig[0] if len(orig)==4 and len(set(orig))==1 and orig[0]!="unclear" else "unresolved"))
    return dict(id=branch["id"],arm=branch["arm"],depth=branch["depth"],source=branch["source"],rep=branch["rep"],
             valid=d["valid"],termination=d["termination"],quote=q,
             slot_judgments=judgments,slots=[excerpt(branch,s["start"],s["end"],"proposal",170) for s in d["slots"]])


def run(config):
    table,_=natural_table()
    forks=fork_table()
    natural=[r for r in table if r["split"]=="confirmation" and r["arm"]=="ordinary" and r["source_family"]=="factorial"]
    natural_by={r["id"]:r for r in natural}
    by_parent=defaultdict(list)
    for f in forks:by_parent[f["parent"]].append(f)
    choices=[]
    def add(rule,pool,chosen,parentkey="id",note=""):
        choices.append(dict(rule=rule,pool_size=len(pool),pool_sha256=digest(canonical(sorted([x["id"] for x in pool]))),
                            parent=chosen[parentkey] if chosen else None,
                            focus=chosen["id"] if chosen and parentkey=="parent" else None,note=note))
    stalls=[r for r in natural if r["status"]=="event"]
    for subtype in ("literal","alternating","paraphrase","semantic-review"):
        group=[r for r in stalls if r["subtype"]==subtype]
        add("median-dwell-"+subtype,group,median(group,"dwell_moves"),note="Median observed dwell within subtype; ties by registered ID.")
    exemplar=next((natural_by[x["parent"]] for x in choices if x["parent"]),None)
    productive=[r for r in natural if r["status"]=="no_event" and r["productive"]]
    matched=[r for r in productive if exemplar and r["structure"]==exemplar["structure"] and r["cell"]==exemplar["cell"]]
    add("same-scenario-productive",matched,seeded(matched,"matched"))
    add("productive-control",productive,seeded(productive,"productive"),note="Recurrent window with a new keyed milestone.")
    advancing=[f for f in forks if f["arm"]=="keep" and f["source"]=="progressing" and f["depth"]=="early" and f["rep"]==0]
    add("locally-supported-progress",advancing,seeded(advancing,"local-progress"),"parent",
        note="A registered comparison cut exhibiting a keyed new check or four-vote progress, including globally unresolved trajectories.")
    disagreement=[r for r in natural if (r["alarm"] and not r["confirmed_alarm"]) or (not r["alarm"] and r["status"]=="event")]
    add("detector-review-disagreement",disagreement,seeded(disagreement,"unresolved"),
        note="An uncorroborated detector alarm or a four-vote cycle on an unflagged trajectory.")
    unflagged=[r for r in natural if not r["alarm"]]
    add("seeded-unflagged",unflagged,seeded(unflagged,"unflagged"))
    paired=defaultdict(dict)
    for r in natural:paired[(r["structure"],r["cell"])][r["model"]]=r
    different=[v["qwen"] for v in paired.values() if len(v)==2 and
               (v["qwen"]["correct"]!=v["gemma"]["correct"] or {v["qwen"]["status"],v["gemma"]["status"]}=={"event","no_event"})]
    div=seeded(different,"divergence")
    add("cross-model",different,div)
    if div:
        mate=paired[(div["structure"],div["cell"])]["gemma"]
        add("cross-model-comparison",[mate],mate)
    failed=[f for f in forks if f["arm"]=="reframe" and not f["valid"] and f["source"]=="natural" and f["depth"]=="early"]
    add("failed-natural-exit",failed,seeded(failed,"failed"),"parent")
    controlled_fail=[f for f in forks if f["arm"]=="reframe" and not f["valid"] and f["source"]=="controlled" and f["depth"]=="early"]
    add("failed-controlled-exit",controlled_fail,seeded(controlled_fail,"controlled-failure"),"parent")
    usable=[f for f in forks if f["arm"]=="keep" and f["depth"]=="early" and f["rep"]==0 and
             {"neutral","rollback","fresh","condense"}.issubset({x["arm"] for x in by_parent[f["parent"]] if x["source"]==f["source"] and x["depth"]=="early" and x["rep"]==0})]
    nat_usable=[f for f in usable if f["source"]=="natural"]
    add("paired-passage",nat_usable or usable,seeded(nat_usable or usable,"paired-passage"),"parent",
        "Prioritize the first confirmed alarm; otherwise show the registered control source.")
    novel=[f for f in usable if f["source"]=="natural" and f["ideas"]>0]
    top=sorted(novel,key=lambda x:(-x["ideas"],x["id"]))
    add("novel-at-natural-alarm",novel,top[0] if top else None,"parent")
    control_novel=[f for f in usable if f["source"]!="natural" and f["ideas"]>0]
    top=sorted(control_novel,key=lambda x:(-x["ideas"],x["id"]))
    add("novel-on-control",control_novel,top[0] if top else None,"parent")
    # Select an observed factorial example for the anatomy panel even if both rare categories are empty.
    checked=[r for r in natural if r["correct"] and r["status"]=="no_event"]
    add("checked-progress",checked,seeded(checked,"checked"))
    cards=[];objects={};token_pool={};scenarios={}
    def include(group,uid):
        key=group+"/"+uid
        if key in objects:return
        rec=restore(group,uid)
        if rec is None:raise ValueError("Unknown ledger record "+key)
        if "raw_sha256" in rec and digest(rec["raw"].encode())!=rec["raw_sha256"]:
            raise ValueError("Raw evidence hash mismatch")
        value=dict(rec)
        for field in ("prefix","history_ids"):
            if field in value:
                seq=value.pop(field);sha=digest(canonical(seq));token_pool[sha]=seq;value[field+"_ref"]=sha
        if "scenario" in value:
            sc=value.pop("scenario");sha=digest(canonical(sc));scenarios[sha]=sc;value["scenario_ref"]=sha
        objects[key]=value
    bundled_parents={}
    def bundle_parent(parent):
        if parent in bundled_parents:return bundled_parents[parent]
        if parent not in natural_by:raise ValueError("Case outside registered confirmation frame")
        row=restore("trials",parent)
        if row["group"]!="trials" or row["scenario"]["family"]!="factorial" or not row["tokens"]:
            raise ValueError("Unregistered case origin")
        include("trials",parent);include("detected",parent)
        for judge in ("qwen","gemma"):include("reviews",parent+"-"+judge)
        siblings=[]
        for x in by_parent[parent]:
            include("forks",x["id"]);include("dynamics-forks",x["id"])
            for judge in ("qwen","gemma"):include("quality-forks",x["id"]+"-"+judge)
            siblings.append(x["id"])
        for group in ("fresh","edits","edit-checks","exclude-forks"):
            for rec in rows(group):
                if rec.get("parent")==parent:include(group,rec["id"])
        bundled_parents[parent]=siblings
        return siblings
    for selection in choices:
        parent=selection["parent"]
        if parent is None:continue
        siblings=bundle_parent(parent)
        row=restore("trials",parent);d=restore("detected",parent);j=adjudicate(row,d)
        focus=restore("forks",selection["focus"]) if selection["focus"] else None
        branch=focus or next((restore("forks",x["id"]) for x in by_parent[parent] if x["arm"]=="keep" and x["depth"]=="early" and x["rep"]==0),None)
        summaries=[]
        if branch:
            for x in by_parent[parent]:
                if x["depth"]==branch["depth"] and x["source"]==branch["source"] and x["rep"]==branch["rep"] and x["arm"] in (
                        "keep","neutral","condense","rollback","fresh","reframe","remove-distinction","uncued"):
                    summaries.append(paper_branch(restore("forks",x["id"])))
        qs=quote_moves(row,d,j)
        if selection["rule"]=="locally-supported-progress":
            ix=branch["at"]
            qs=[dict(excerpt(row,d["moves"][i]["start"],d["moves"][i]["end"],label),move=i+1)
                for i,label in ((ix-1,"preceding move"),(ix,"supported progress cut"))]
        src=row["scenario"];start=src["prompt"].index(src["fact_holder"])
        idx=(d["alarms"][0]["at"] if d["alarms"] else len(d["moves"])-1)
        rv=[]
        for judge in ("qwen","gemma"):
            all_r=restore("reviews",parent+"-"+judge)["windows"]
            w=all_r.get(str(idx))
            if w:rv.append(dict(reviewer=judge,votes=[v["label"]["choice"] for v in w["onset"]],
                                evidence=[v["evidence"] for v in w["onset"]]))
        cards.append(dict(**selection,id="case-"+selection["rule"],model=row["model"],structure=row["structure"],split=row["split"],
                  aggregate_cell=f"confirmation/{row['model']}/ordinary/{row['cell']}",
                  cell_denominator=sum(v["model"]==row["model"] and v["cell"]==row["cell"] for v in natural),
                  source="ordinary",status=j["status"],correct=j["valid_key"],key=row["answer"],scene=src["scene"],rule_text=src["rule"],
                  checked_witness=src["winner"] if not src["logical"] else [],detector_alarm=bool(d["alarms"]),reviews=rv,
                  fact_location=dict(part="C",start=start,end=start+len(src["fact_holder"]),text=src["fact_holder"]),
                  quotes=qs,branches=summaries,sibling_ids=siblings))
    from .proposal_census import census
    positives=census(config,forks,by_parent,excerpt,paper_branch)
    for item in positives["items"]:bundle_parent(item["parent"])
    save_json(DEST/"credited-proposals.json",positives)
    bundle=dict(schema=1,records=objects,token_sequences=token_pool,scenarios=scenarios)
    atomic(DEST/"records.json.gz",gzip.compress(canonical(bundle),compresslevel=9,mtime=0))
    atomic(DEST/"index.jsonl",b"".join(canonical(c)+b"\n" for c in cards))
    save_json(DEST/"selection.json",dict(device=str(DEVICE),choices=choices,eligible_ordinary_trials=len(natural),
              unique_parents=len({c["parent"] for c in cards}),bundled_parents=len(bundled_parents),credited_occurrences=len(positives["items"])))
    notes=["# Original casebook","",f"The selection frame contains {len(natural)} registered confirmation trajectories under ordinary decoding.",
           "Offsets are zero-based and half-open. Quotations preserve embedded line breaks using JSON escaping. The complete texts and all compared siblings are in the compressed evidence bundle.",""]
    empty=[c["rule"] for c in choices if c["parent"] is None]
    if empty:notes+=["Selection rules with zero eligible cases include "+", ".join(empty)+".",""]
    for c in cards:
        notes += [f"## {c['rule']}","",f"Trial \u0060{c['parent']}\u0060, cell \u0060{c['aggregate_cell']}\u0060. The selection pool contains {c['pool_size']} cases. The aggregate cell has {c['cell_denominator']} trials.","",
                  c["scene"].capitalize()+". "+c["rule_text"]+f" The checked decision is {c['key']}.",""]
        for q in c["quotes"]:
            notes += [f"- Move {q.get('move','unsegmented')} at characters {q['start']}–{q['end']}  "+json.dumps(q["text"],ensure_ascii=False)]
        ballots=", ".join(v["reviewer"]+" "+"/".join(v["votes"]) for v in c["reviews"])
        notes+=["",f"Detector alarm {str(c['detector_alarm']).lower()}. Automated entry {c['status']}. Selected-window labels in presentation order were {ballots or 'unavailable'}.",
                f"The holder first appears in the problem at characters {c['fact_location']['start']}–{c['fact_location']['end']}. Complete compared siblings {len(c['sibling_ids'])}.",""]
        shown=[b for b in c["branches"] if b["id"]==c["focus"] or b["arm"] in ("keep","neutral","fresh")]
        for b in shown:
            q=b["quote"]
            notes += [f"- \u0060{b['id']}\u0060. {b['source']} history, {b['depth']} cut, draw {b['rep']+1}, {b['termination']} endpoint. Characters {q['start']}–{q['end']}  "+json.dumps(q["text"],ensure_ascii=False)]
            for slot,verdict in zip(b["slots"],b["slot_judgments"]):
                if verdict["confirmed_novel"]:
                    notes+=[f"  - Credited proposal at characters {slot['start']}–{slot['end']}, first supported section {verdict['first_part']}. "+json.dumps(slot["text"],ensure_ascii=False)]
        if shown:notes.append("")
    notes+=["", "## Supplementary census of credited proposals", "",
            f"All {len(positives['items'])} credited slot occurrences in eligible recorded branches appear in `credited-proposals.json`, with the complete sibling families in the compressed bundle. This census was added after inspection of the branch totals. It retains the frozen labels and the original selection rules."]
    atomic(DEST/"casebook.md",("\n".join(notes).rstrip()+"\n").encode())
    print("casebook",len(cards),"cards",len(objects),"records",flush=True)
