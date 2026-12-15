"""Tabulate the registered endpoints and actual device telemetry on the study GPU."""
import fcntl
import os
from pathlib import Path
import torch
from prerequisites.analysis import counts, indicator, tally
from prerequisites.common import CONFIG, DEVICE, OUT, SPEC, gpu, load, read, write

def choice_changes(pairs):
    result={}
    for j,arm in ((1,"corrected"),(2,"fresh")):
        observed=[r for r in pairs if "unresolved" not in (r["quality"][0],r["quality"][j])]
        changed=[r for r in observed if r["actions"][0]!=r["actions"][j]]
        result[arm]=dict(n=len(pairs),observed=indicator(observed,lambda _:True),changed=indicator(changed,lambda _:True),
            structures=sorted({r["structure"] for r in changed}),
            improvements=indicator(observed,lambda r:r["quality"][0]!="best" and r["quality"][j]=="best"),
            losses=indicator(observed,lambda r:r["quality"][0]=="best" and r["quality"][j]!="best"),
            changes=[dict(episode=r["episode"],draw=r["draw"],from_action=r["actions"][0],to_action=r["actions"][j]) for r in changed])
    return result
def summarize(split,study):
    parents=study["parents"]
    follow=[r for r in study["forward"] if not r["anchor"]]
    cohort=read("review-"+split+".json.gz")["population"]
    held=split!="archive"
    tasks=read("registration.json")
    if split=="archive":
        from prerequisites.common import records
        lookup={r["id"]:r for r in records(split)}
    else:
        lookup={k:dict(v,task=(tasks["pilot"][k] if split=="pilot" else None))
                for model in SPEC["models"] for k,v in read("targets-"+split+"-"+model+".json.gz").items()}
        if split=="heldout":
            for row in tasks["schedule"]:
                lookup[row["id"]]["task"]=tasks["tasks"][row["prompt_sha256"]]
    cls=("best","feasible-unranked","dominated","infeasible","delay","unresolved")
    states=("right","wrong","mixed","qualified","unexpressed","unresolved")
    f={}
    for group,rr in (("all",follow),*((m,[r for r in follow if r["model"]==m]) for m in SPEC["models"])):
        f[group]=dict(n=len(rr),after_correct=indicator(rr,lambda r:r["later"]["correct"]),
            after_wrong=indicator(rr,lambda r:r["later"]["contradicted"]),
            after_doubt=indicator(rr,lambda r:r["later"]["qualified_doubt"]),
            repeats_in_final=indicator(rr,lambda r:r["subsequent_final"]["contradicted"]),
            explanations=counts(rr,lambda r:r["final"]["label"],states),
            action=counts(rr,lambda r:r["quality"],cls),
            bad_explanation_feasible_unranked=indicator(rr,lambda r:r["final"]["contradicted"] and r["quality"]=="feasible-unranked"))
    mechanisms={}
    for p in cohort:mechanisms.setdefault(lookup[p]["task"]["structure"],[]).append(p)
    models={}
    for m in SPEC["models"]:
        ids=[p for p in cohort if lookup[p]["model"]==m]
        models[m]=dict(n=len(ids),verified=indicator(ids,lambda p:p in parents),
                       by_method={k:v["equal"]["by_model"][m]["verified"] for k,v in study["methods"].items()})
    by_structure={s:dict(n=len(ids),verified=indicator(ids,lambda p:p in parents),
                       models={m:indicator(ids,lambda p:p in parents and lookup[p]["model"]==m) for m in SPEC["models"]})
                  for s,ids in sorted(mechanisms.items())}
    evidence={}
    for r in follow:evidence.setdefault(r["parent"],set()).update(r["sources"])
    protected={p for p,tags in evidence.items() if not tags.intersection(("adjacent","backward","matched"))}
    status={r["parent"]:r["old_label"] for r in follow}
    paths=dict(unique=len(evidence),structures=sorted({lookup[p]["task"]["structure"] for p in evidence}),
        outside_detectors=len(protected),only_filler=sorted(p for p in protected if evidence[p]=={"filler"}),
        only_audit=sorted(p for p in protected if evidence[p]=={"audit"}),both_controls=sorted(p for p in protected if evidence[p]=={"filler","audit"}),
        excluding_dispatch=indicator(evidence,lambda p:lookup[p]["task"]["structure"]!="H1"),
        original_labels=counts(evidence,lambda p:status[p],("confirmed","clear","unresolved")))
    if not paths["structures"] and mechanisms:
        alpha=torch.tensor(.05,dtype=torch.float64,device=DEVICE)
        paths["zero_structure_upper95"]=float(1-alpha.pow(1/len(mechanisms)))
    slots=read("review-"+split+".json.gz")["slots"]
    localization={}
    for name,file in (("adjacent","adjacent"),("backward","trace"),("matched","matched")):
        bank=read(file+"-"+split+".json.gz")
        if name=="matched":bank=bank["parents"]
        flagged={p for p,q in bank.items() if q["candidate"]} & set(cohort)
        ranked={q["parent"] for q in slots[name] if q["lead"]}
        localization[name]=dict(any_lead_in_known_positive=indicator(evidence,lambda p:p in flagged),
                equal_lead_in_known_positive=indicator(evidence,lambda p:p in ranked),known_positive_parents=len(evidence))
        gaps=[bank[p]["candidate"]["gap"] for p in flagged]
        localization[name]["gap"]=dict(same=tally(x==0 for x in gaps),adjacent=tally(x==1 for x in gaps),
                    nonadjacent=tally(x>1 for x in gaps),maximum=int(torch.tensor(gaps,device=DEVICE).max()) if gaps else None)
    paths["parent_retrieval"]=localization
    review=read("review-"+split+".json.gz")
    failures={}
    for method in ("adjacent","backward","matched"):
        rows=[review["witnesses"][key] for key,members in review["members"].items()
              if any(m["lead"] and m["method"]==method and m["parent"] in cohort for m in members)
              and review["witnesses"][key]["label"]!="verified"]
        failures[method]=dict(n=len(rows),
            grounded_assignment=indicator(rows,lambda w:(w["assignment"]=="needs" and w["required"] is True) or
                                                    (w["assignment"]=="independent" and w["required"] is False)),
            missing_use=indicator(rows,lambda w:w["votes"][2].count("mentioned")>=3 or
                    w["votes"][3].count("separate")>=3 or w["votes"][4].count("ordinary")>=3),
            other_referent=indicator(rows,lambda w:w["governed_operation"] not in ("uncertain","o"+str(w["option"])) or
                    w["operative_resource"] not in ("uncertain","c"+str(w["condition"]))),
            lost_at_binding=indicator(rows,lambda w:w["development_v3_label"]=="verified"))
    paths["unconfirmed_lead_checks"]=failures
    episodes=read("outcomes-"+split+".json.gz")["episodes"]
    strict=set();by_grammar={"literal_adjacent":set(),"literal_single":set()}
    for event in episodes.values():
        if event["anchor"]:continue
        w=event["event"];parent=event["parent"]
        if w["governed_votes"].count("o"+str(w["option"]))>=3 and w["prerequisite_votes"].count("c"+str(w["condition"]))>=3:strict.add(parent)
        if w.get("exclusive_adjacent"):by_grammar["literal_adjacent"].add(parent)
        if w.get("canonical_dependency"):by_grammar["literal_single"].add(parent)
    paths["strict_referents"]=dict(parents=sorted(strict),structures=sorted({lookup[p]["task"]["structure"] for p in strict}),
        literal_adjacent=sorted(by_grammar["literal_adjacent"]),literal_single=sorted(by_grammar["literal_single"]))
    out=dict(follow=f,models=models,structures=by_structure,evidence_paths=paths,paired_choices=choice_changes(study["branching"]["pairs"]))
    if held:
        acts=read("outcomes-"+split+".json.gz")["actions"]
        out["actions_by_model"]={m:counts([p for p in cohort if lookup[p]["model"]==m],lambda p:acts[p]["quality"],cls) for m in SPEC["models"]}
        ex=read("explicit-"+split+".json.gz");errors={}
        for model in SPEC["models"]:
            for kind,sign,feasible in (("rejected_feasible","blocked",True),("admitted_blocked","feasible",False)):
                ids=[p for p in cohort if lookup[p]["model"]==model and lookup[p]["task"]["feasible"][0]==feasible and ex[p]["judgments"][0]["label"]==sign]
                ranked=[p for p in ids if lookup[p]["task"]["preferred"]]
                errors[model+"-"+kind]=dict(n=len(ids),focal_preferred=len(ranked),actions=counts(ids,lambda p:acts[p]["quality"],cls),
                        actions_when_preferred=counts(ranked,lambda p:acts[p]["quality"],cls),verified_any=indicator(ids,lambda p:p in evidence),ids=ids)
        out["explicit_errors"]=errors
    return out
def heldout_casebook():
    from prerequisites.cases import twin
    from prerequisites.common import records
    lookup={r["id"]:r for r in records("heldout")};out=read("outcomes-heldout.json.gz")
    primary=read("replay-heldout.json.gz");purpose=read("purpose-audit.json.gz");extra=read("purpose-replay.json.gz")
    fidelity=read("fidelity-replay.json.gz") if (OUT/"fidelity-replay.json.gz").is_file() else None
    named=read("endpoint-audit.json.gz")["splits"]["heldout"];sides=read("explicit-heldout.json.gz")
    book={}
    def original(r):
        return {field:r[field] for field in ("id","model","seed","raw","raw_sha256","final","stop","n_output","task")}
    for ep,ev in out["episodes"].items():
        r=lookup[ev["parent"]];other=lookup[twin(r,"availability")];o=ev["event"]["option"]
        arms={k:dict(v,first_action=primary["actions"][k],registered_reason=primary["relations"][k]["final"],
                     named_reason=named["branches"][k]["final"])
              for k,v in primary["answers"].items() if v["episode"]==ep}
        relocation=purpose["relocated"].get(ep)
        more={k:v for k,v in extra["answers"].items() if v["episode"]==ep}
        book[ep]=dict(original=original(r),availability_twin=original(other),sources=ev["sources"],witness=ev["event"],
            feasibility=[sides[p]["judgments"][o] for p in (r["id"],other["id"])],
            first_actions=[out["actions"][p] for p in (r["id"],other["id"])],
            chronology=dict(first_action=out["actions"][r["id"]]["witness"],move=ev["event"]["move"]),
            registered_forward=out["relations"][ep],named_forward=named["original"][ep],primary_cut=primary["cuts"].get(ep),
            primary_ineligible=primary["ineligible"].get(ep),primary_answers=arms,operation_check=purpose["rows"][ep],
            later=purpose["rows"].get(relocation),later_candidates=[w for w in purpose["rows"].values() if w.get("original")==ep],
            later_edit=extra["proposals"].get(ep),later_cut=extra["cuts"].get(ep),
            later_status=extra["status"].get(ep),later_answers=more,
            later_explanation_evidence={k:v for k,v in extra["evidence"].items() if v["answer"] in more})
        if fidelity:
            book[ep]["fidelity"]=dict(status=fidelity["status"][ep],proposal=fidelity["proposals"].get(ep),cut=fidelity["cuts"].get(ep),
                answers={k:a for k,a in fidelity["answers"].items() if a["episode"]==ep})
    if fidelity:
        from prerequisites.analysis import branch_metrics
        answers=fidelity["answers"];base=dict(answers=answers,cuts=fidelity["cuts"],actions={k:a["action"] for k,a in answers.items()},
            ineligible={k:v for k,v in fidelity["status"].items() if k not in fidelity["cuts"]})
        tables={name:branch_metrics(dict(base,relations={k:dict(final=a[field]) for k,a in answers.items()}),out["episodes"],lookup)
                for name,field in (("registered","registered_reason"),("named","named_reason"))}
        tables["reused_controls"]=indicator(answers,lambda k:answers[k]["source_group"]=="answers")
        tables["paired_choices"]=choice_changes(tables["registered"]["pairs"])
        approved={ep for ep,p in fidelity["proposals"].items() if p["votes"][0].count("pure")>=3 and p["votes"][1].count("repaired")>=3}
        tables["edit_review"]=dict(approved=sorted(approved),n=indicator(approved,lambda _:True),
            pairs=choice_changes([row for row in tables["registered"]["pairs"] if row["episode"] in approved]))
        retained={k for v in purpose["methods"].values() for k in v["retained"]}
        strict=[k for k in retained if book[k]["witness"]["governed_votes"].count("o"+str(book[k]["witness"]["option"]))>=3
                and book[k]["witness"]["prerequisite_votes"].count("c"+str(book[k]["witness"]["condition"]))>=3]
        tables["strict_location"]=dict(n=indicator(strict,lambda _:True),parents=sorted(book[k]["original"]["id"] for k in strict),
                                       structures=sorted({book[k]["original"]["task"]["structure"] for k in strict}))
        tables["device"]=str(DEVICE)
        write("fidelity-summary.json",tables)
    write("heldout-casebook.json.gz",book)
def main():
    lock=Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock"
    with lock.open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX);gpu(CONFIG)
        stats=read("summary.json")
        rows=[load(p) for p in sorted((OUT/"telemetry").glob("*.json"))]
        finished=[r for r in rows if r.get("status")=="complete"]
        peak=max(r["peak_device_bytes"] for r in rows)
        if peak>SPEC["ceiling_bytes"]:raise ValueError("Device ceiling exceeded")
        supp={s:summarize(s,stats[s]) for s in ("archive","pilot","heldout")}
        cases=[r for n in ("calibration","calibration-challenge","calibration-replication","calibration-referents","calibration-adjacent","calibration-canonical") for r in read(n+".json.gz")["cases"]]
        groups={"task leaves dependency open":[r for r in cases if r["expected"]=="open"],
                "conditional only":[r for r in cases if r["expected"]=="negative" and ("conditional" in r["kind"] or "hypothetical" in r["kind"])],
                "silence":[r for r in cases if r["kind"] in ("silence","silent")]}
        supp["calibration_outcomes"]={k:dict(n=len(v),outcomes=counts(v,lambda r:r["result"]["label"],("verified","false_alarm","open","unresolved"))) for k,v in groups.items()}
        supp["telemetry"]=dict(device=str(DEVICE),total_stages=len(rows),completed=len(finished),
            earliest_recorded=min(r["start"] for r in rows),latest_recorded=max(r["end"] for r in finished),
            sampled_stage_seconds=round(sum(r["end"]-r["start"] for r in finished),2),peak_device_bytes=peak,
            samples=tally(r["samples"] for r in rows),target_bytes=SPEC["allocation_bytes"],ceiling_bytes=SPEC["ceiling_bytes"])
        write("supplement.json",supp)
        if (OUT/"purpose-replay.json.gz").exists() and (OUT/"endpoint-audit.json.gz").exists():
            heldout_casebook()
        print("Published episode, structure and device tables.",flush=True)
if __name__=="__main__":main()
