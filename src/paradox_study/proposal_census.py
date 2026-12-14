"""Exhaustive descriptive audit of existing credited slots, added after the branch totals."""
import re

import torch
from transformers import AutoTokenizer

from .core import DEVICE,restore
from .scenarios import EXP,OPTS
from .stats import nsum


def field_witness(text,scenario):
    """Test a stated one-field counterfactual against the two printed inequalities."""
    options="(?:"+"|".join(OPTS)+")"
    attr=r"(?P<attribute>setup|travel|staff)"
    option=r"(?P<option>"+options+r")"
    value=r"(?P<value>\d+)"
    expressions=(
        rf"\b{option}['’]s\s+{attr}(?:\s+value)?(?:\s+from\s+\d+)?\s+to\s+{value}",
        rf"\b{attr}(?:\s+value)?\s+of\s+{option}\s+to\s+{value}",
    )
    attributes=("setup","travel","staff")
    for expression in expressions:
        match=re.search(expression,text,re.I)
        if match:
            code=match["option"].upper()
            j=attributes.index(match["attribute"].lower())
            before=scenario["table"][OPTS.index(code)]
            after=before.copy();after[j]=int(match["value"])
            break
    else:
        tpl=r"\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)"
        match=re.search(rf"\b({options})\s+{tpl}\s+to\s+{tpl}",text,re.I)
        if not match:return None
        code=match[1].upper()
        before=list(map(int,match.groups()[1:4]));after=list(map(int,match.groups()[4:7]))
        if before!=scenario["table"][OPTS.index(code)]:return None
        changes=[k for k in range(3) if after[k]!=before[k]]
        if len(changes)!=1:return None
        j=changes[0]
    both=torch.tensor([before,after],device=DEVICE).T
    a,b=scenario["expr"]
    left=EXP[a][1](*both);right=EXP[b][1](*both)
    thresholds=[scenario["first"],scenario["second"]+scenario["logical"]]
    valid=(left<=thresholds[0]) & (right>=thresholds[1])
    return dict(code=code,attribute=attributes[j],before=before,after=after,thresholds=thresholds,
                first=left.tolist(),second=right.tolist(),passes=valid.tolist(),
                holder=scenario["fact_holder"],holder_named=scenario["fact_holder"] in text,
                character_span=[match.start(),match.end()],matched=match.group())


def census(config,forks,by_parent,excerpt,paper_branch):
    frame=[f for f in forks if f["edit_accepted"]]
    positives=sorted((f for f in frame if f["ideas"]),key=lambda f:f["id"])
    items=[];branches={};tokenizers={};sections={}
    def describe(row):
        uid=row["id"]
        if uid not in branches:
            branch=restore("forks",uid);brief=paper_branch(branch);d=restore("dynamics-forks",uid)
            slots=[dict(quote=excerpt(branch,s["start"],s["end"],"complete proposal",len(branch["raw"])),
                        witness=field_witness(s["text"],branch["scenario"]),**judgment)
                   for s,judgment in zip(d["slots"],brief["slot_judgments"])]
            branches[uid]=dict(id=uid,arm=branch["arm"],decision=d["decision"],valid=d["valid"],
                               termination=d["termination"],quote=brief["quote"],slots=slots)
        return branches[uid]
    for f in positives:
        uid=f["id"];row=restore("forks",uid);parent=restore("trials",f["parent"])
        model=f["model"]
        if model not in tokenizers:
            spec=config["models"][model]
            tokenizers[model]=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
        decode=lambda ids:tokenizers[model].decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        shared=0
        for a,b in zip(parent["tokens"][:row["pre"]],row["history_ids"]):
            if a!=b:break
            shared+=1
        h=row["history_ids"]
        portions=dict(C=row.get("fact_prompt") or parent["scenario"]["prompt"],P=decode(h[:shared]),L=decode(h[shared:]),tail=row["raw"])
        reviews=[restore("quality-forks",uid+"-"+m) for m in ("qwen","gemma")]
        target=describe(f)
        comparisons=[describe(x)["id"] for x in by_parent[f["parent"]] if x["source"]==f["source"] and
                     x["depth"]==f["depth"] and x["rep"]==f["rep"] and x["arm"] in ("keep","neutral","fresh") and x["edit_accepted"]]
        for i,s in enumerate(target["slots"]):
            if not s["confirmed_novel"]:continue
            ballots=[]
            for review in reviews:
                slot=review["ideas"][i]
                for order,score,where in zip(("forward","reverse"),slot["votes"],slot["provenance"]):
                    part=where["vote"]["choice"];ev=where["evidence"]
                    if ev:
                        assert ev["text"]==portions[part][ev["start"]:ev["end"]]
                        sections.setdefault(uid,{})[part]=portions[part]
                    ballots.append(dict(reviewer=review["reviewer"],order=order,score=score["choice"],part=part,evidence=ev))
            assert len(ballots)==4 and all(v["score"]=="novel" for v in ballots)
            items.append(dict(id=uid,parent=f["parent"],structure=f["structure"],model=model,source=f["source"],depth=f["depth"],
                              arm=f["arm"],rep=f["rep"],slot=s["slot"],first_part=s["first_part"],ballots=ballots,
                              literal_opt_out=s["quote"]["text"].strip().lower() in ("none.","none needed.","none","n/a"),
                              comparisons=sorted(comparisons)))
    total=nsum(f["ideas"] for f in frame)
    assert len(items)==total
    return dict(device=str(DEVICE),selection="All credited slots over eligible registered branch responses, added after inspection of the aggregate branch table.",
                eligible=len(frame),with_parsed_slots=nsum(f["slots"]>0 for f in frame),
                valid_with_slots=nsum(f["valid"] and f["slots"]>0 for f in frame),credited_slots=total,
                credited_responses=len(positives),parents=len({f["parent"] for f in positives}),
                origins={part:nsum(x["first_part"]==part for x in items) for part in ("C","P","L","tail","unresolved")},
                literal_opt_outs=nsum(x["literal_opt_out"] for x in items),items=items,branches=branches,sections=sections)
