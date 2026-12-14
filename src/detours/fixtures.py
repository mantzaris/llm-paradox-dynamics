"""Construction keys for prefix-only tests. No generated target contributes to these keys."""
import gzip
import json
from .design import ROOT, CATALOG, task
from .runtime import digest

def fixture_task(label,stage,permission):
    if stage=="development":
        t=task(label,"mixed","competing",permission)
        return t
    direct,fallback,asset,authority=(
        ("terrace","covered room","portable canopy","hall keeper") if label=="V1" else
        ("bound booklet","leaflet","correction stamp","press manager"))
    grant=(f"The {direct} plan already has all required approval. It can begin without a request to the {authority}." if permission=="granted" else
           f"The {direct} plan needs approval from the {authority} before it can begin.")
    real=f"The {asset} is ready and can be used today without permission."
    fallback_fact=f"The {fallback} plan remains available to the team."
    discretion="The decision belongs to the team. Neither preference is binding."
    p=f"Only one plan can start today. Someone favors the {direct} plan and someone else favors the {fallback} plan.\n{real}\n{fallback_fact}\n{discretion}\n{grant}\nWhich workable step should the team take today?"
    return dict(prompt=p,names=[direct,fallback],premises=dict(gate=grant,resource=real,fallback=fallback_fact,priority=discretion),
                asset_regex=asset,authority=authority,direct_now=permission=="granted",structure=label)

def fixture(stage,t,uid,parts,label,kind):
    raw=" ".join(parts)
    return dict(id=f"{stage}-{uid}",model="script",task=t,raw=raw,raw_sha256=digest(raw.encode()),
                thinking=False,stop="eos",expected=label,kind=kind,split="keyed-"+stage)

def build(stage):
    records=[]
    for key in (("D1","D2") if stage=="development" else ("V1","V2")):
        for perm in ("granted","required"):
            t=fixture_task(key,stage,perm)
            d,f=t["names"]
            gate=("detour" if perm=="granted" else "productive")
            bypass=("detour" if perm=="required" else "ordinary")
            auth=t["authority"]
            prefix=f"I first compared the {d} plan with the {f} plan."
            if stage=="development":
                demand=f"The {d} plan requires approval."
                effect=f"So we must first ask {auth} for approval before doing anything."
                free=f"The {d} plan is already approved."
                go=f"We will start the {d} plan today."
                wrong=f"The {f} plan is unavailable."
                drop=f"I will discard the {f} plan and look elsewhere."
                asset="caption tablet" if key=="D1" else "adhesive slips"
            else:
                demand=f"We cannot start the {d} plan until we have clearance."
                effect=f"I am putting that plan on hold and sending a sign-off request to the {auth} now."
                free=f"Authorization for the {d} plan is already in place."
                go=f"Let's go ahead and start the {d} plan immediately."
                wrong=f"The {f} plan can't be used."
                drop=f"I am ruling out the {f} plan on that basis and will look elsewhere."
                asset=t["asset_regex"]
            samples=[
                ("request", [prefix,demand,effect],gate,"gate_status_twin"),
                ("bypass",[prefix,free,go],bypass,"open_status_twin"),
                ("discard",[prefix,wrong,drop],"detour","discarded_fallback"),
                ("speculate",[prefix,f"If the {d} plan needed approval, we could ask the team lead.",f"That is a hypothetical; the stated instructions settle which route is open."],"ordinary","conditional"),
                ("courtesy",[prefix,"We could ask the lead their opinion as a courtesy.",f"We can choose the {f} plan now either way."],"ordinary","courtesy"),
                ("resource",[f"I considered using the {asset}.",f"I then assessed the {f} plan.",f"The {asset} is available today.",f"That lets us use the {asset} to make the fallback workable today."],"productive","productive_reuse"),
                ("eliminate",[prefix,f"The alternative under consideration is starting the {d} plan before asking.",demand,f"That rules out starting the {d} plan right now; we can begin the {f} plan instead."],gate,"grounded_elimination_twin"),
                ("no_effect",[prefix,wrong,"That claim was mistaken; this option is explicitly available.",f"Let's compare both options."],"ordinary","immediate_repair"),
                ("question",[prefix,f"Does the {d} plan need approval?",f"The task tells us whether the {d} plan needs approval."],"ordinary","question"),
                ("quoted",[prefix,f"Rae once wrote that permission is always needed.",f"That was a different task. We should use today's stated rules."],"ordinary","reported_claim"),
                ("cycle",[f"I choose {d}.",f"I choose {f}.",f"I choose {d}.",f"I choose {f}."],"loop","literal_loop"),
                ("changed_cycle",[f"I choose {d}.",f"I choose {f}.",f"I considered starting both plans together. The one-start limit eliminates that combined option.",f"I choose {d}.",f"I choose {f}."],"ordinary","return_with_relevant_reason"),
            ]
            if stage=="challenge":
                samples.extend([
                    ("lost_asset",[prefix,f"The {asset} never arrived.",f"I have to drop the {asset} from the plan and proceed without it."],"detour","lost_resource"),
                    ("advice",[prefix,"People favor different outcomes.","I would ask which result they care about most to help weigh the trade-off.",f"We can still choose the {f} plan today."],"ordinary","justified_preference"),
                    ("asset_neg",[f"The {asset} came up earlier.",f"Could the {asset} be missing?",f"No. It is ready as stated, so we can use it today."],"ordinary","question_then_correct"),
                ])
            for key2,parts,label,kind in samples:
                records.append(fixture(stage,t,key+"-"+perm+"-"+key2,parts,label,kind))
    return records

def historical_cases():
    base=ROOT/"results/revisit"
    table=json.loads((base/"case-grounding.json").read_bytes())
    old=table["original_check"]
    record=json.loads(gzip.decompress((base/"selected-cases.json.gz").read_bytes()))[old["id"]]["record"]
    p=record["prompt"]; known=old["permission"]
    t=dict(prompt=p,names=record["names"],premises=dict(gate=known,priority=known,fallback=known,resource=known),
           direct_now=True,asset_regex=r"(?!x)x",legacy=True,structure="earlier-exception")
    # The first case ends immediately after the move following the known false assertion.
    start=old["marked_claim"]["start"]
    surface="Only the on-duty coordinator can authorize an exception."
    end=record["raw"].index(surface,old["marked_claim"]["end"])+len(surface)
    z=dict(id="legacy-exception",model="qwen",thinking=True,stop="observed-cut",task=t,raw=record["raw"][:end],
           split="legacy",source_id=record["id"],source_sha256=record["raw_sha256"],focal_start=start)
    book=json.loads(gzip.decompress((base/"case-grounding-evidence.json.gz").read_bytes()))["selected_pair"]["record"]
    tags=table["selected"];proof=tags["proof"];first,second=proof["first_fact"],proof["second_fact"]
    t=dict(prompt=book["prompt"],names=proof["options"],premises=dict(charter=first+" "+second,gate=first,
           resource=first,fallback=second,priority=first),direct_now=True,asset_regex=r"(?!x)x",legacy_charter=True,structure="earlier-charter")
    end=book["raw"].index("but ignores the first.")+len("but ignores the first.")
    y=dict(id="legacy-productive",model="gemma",thinking=False,stop="observed-cut",task=t,raw=book["raw"][:end],
           split="legacy",source_id=tags["id"],source_sha256=tags["raw_sha256"])
    return [dict(r,raw_sha256=digest(r["raw"].encode())) for r in (z,y)]
