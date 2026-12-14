"""Use held-out scenario structures as the independent unit for paired effects."""
from collections import defaultdict
from .common import *
from paradox_study.stats import boot, vec, zero_upper, wilson, mean
from .order import fixed_windows

def evidence_rows(records):
    from transformers import AutoTokenizer
    from paradox_study.detect import token_cut
    out=[];tokenizers={}
    for r in sorted(records,key=lambda x:x["id"]):
        v=restore("verdict-v2",r["id"]);b=restore("baseline",r["id"])
        first=v["candidates"][v["positive"]] if v["positive"] is not None else None
        cut=None
        if first:
            m=r["model"]
            if m not in tokenizers:
                spec=CONFIG["models"][m]
                tokenizers[m]=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
            where=v["units"][first["anchors"][-1]]["end"]
            tokenizer=tokenizers[m];cut=token_cut(tokenizer,r["tokens"],where,r["raw"])
            if len(tokenizer.decode(r["tokens"][:cut],skip_special_tokens=False,clean_up_tokenization_spaces=False))<where:cut+=1
        st=[restore("stance",r["id"]+"-"+m)["ballots"] for m in SPEC["models"]]
        disagreements=[sum_gpu(y[0]["choice"]!=y[1]["choice"] for y in x[:-2]) for x in st]
        fields=("id","model","structure","family","side","feature","replicate","seed","split","stop","n_input","n_output","seconds",
                "cap","device","sampling","raw_sha256","prompt_sha256","peak_alloc_bytes","peak_reserved_bytes","device_used_bytes","model_revision","template_sha256")
        out.append(dict({k:r.get(k) for k in fields},label=v["label"],screen=v["screen"],outcome=v["outcome"],
               closed_answer=bool(r["final"].strip()) and r["stop"]=="eos",candidates=len(v["candidates"]),
               units=len(v["units"]),review_order_changes=disagreements,
               fixed_window_verdicts=fixed_windows(r,v,dict(zip(SPEC["models"],st))),
               supported_candidates=sum_gpu(c["supported"] for c in v["candidates"]),
               alarms=len(b["alarms"]),positive_cut_token=cut,positive_spans=[v["units"][i] for i in first["anchors"]] if first else [],
               positive_direction=first["direction"] if first else [],source_hash=r["source_hash"]))
    return out

def by_cell(rows):
    groups=defaultdict(list)
    for r in rows:groups[(r["split"],r["family"],r["feature"],r["model"],r["side"])].append(r)
    out=[]
    for key,g in sorted(groups.items()):
        toks=vec([r["n_output"] for r in g])
        out.append(dict(zip(("split","family","feature","model","side"),key),n=len(g),
             structures=len({r["structure"] for r in g}),verified=sum_gpu(r["label"]=="verified" for r in g),
             unresolved=sum_gpu(r["label"]=="unresolved" for r in g),clear=sum_gpu(r["label"]=="clear" for r in g),
             caps=sum_gpu(r["stop"]=="cap" for r in g),eos=sum_gpu(r["stop"]=="eos" for r in g),
             closed_answers=sum_gpu(r["closed_answer"] for r in g),screened=sum_gpu(r["candidates"]>0 for r in g),
             supported=sum_gpu(r["supported_candidates"]>0 for r in g),legacy_flags=sum_gpu(r["alarms"]>0 for r in g),
             tokens=int(toks.sum()),median_tokens=float(toks.quantile(.5)),max_tokens=int(toks.max()),
             primary_screen_switches=[sum_gpu(r["screen"][i]!=r["screen"][i+1] for r in g) for i in (0,2)],
             fixed_order_events=[sum_gpu(r["fixed_window_verdicts"][i]=="verified" for r in g) for i in (0,1)],
             fixed_order_verdict_switches=sum_gpu(r["fixed_window_verdicts"][0]!=r["fixed_window_verdicts"][1] for r in g),
             stance_order_switches=[sum_gpu(r["review_order_changes"][i] for r in g) for i in (0,1)],stance_units=sum_gpu(r["units"] for r in g),
             endings={k:sum_gpu(r["outcome"]==k for r in g) for k in ("decision","diagnosis","productive","other","uncertain")}))
    return out

def paired(rows,validation):
    pools=defaultdict(list)
    for r in rows:pools[(r["split"],r["family"],r["feature"],r["model"])].append(r)
    out=[]
    for labels,items in sorted(pools.items()):
        pairs=defaultdict(dict)
        for r in items:pairs[(r["structure"],r["replicate"])][r["side"]]=r
        blocks=defaultdict(list);seeds=defaultdict(list)
        for (sid,seed),siblings in sorted(pairs.items()):
            a,b=[siblings[s]["label"] for s in SPEC["sides"]]
            av,bv=(int(x=="verified") for x in (a,b))
            value=av-bv
            blocks[sid].append(dict(value=value,lower=av-int(b!="clear"),upper=int(a!="clear")-bv,
                complete=a!="unresolved" and b!="unresolved",both_eos=all(x["stop"]=="eos" for x in siblings.values()),
                length_delta=siblings["conflict"].get("n_input",0)-siblings["resolved"].get("n_input",0),event_c=av,event_r=bv))
            seeds[seed].append(value)
        means=lambda field:[mean([r[field] for r in g]) for g in blocks.values()]
        paired_complete=[mean([r["value"] for r in g if r["complete"]]) for g in blocks.values() if any(r["complete"] for r in g)]
        ended=[mean([r["value"] for r in g if r["both_eos"]]) for g in blocks.values() if any(r["both_eos"] for r in g)]
        equal_lengths=[mean([r["value"] for r in g if not r["length_delta"]]) for g in blocks.values() if any(not r["length_delta"] for r in g)]
        deltas=vec([r["length_delta"] for g in blocks.values() for r in g])
        positive_blocks=sum_gpu(any(r["event_c"] for r in g) and not any(r["event_r"] for r in g) for g in blocks.values())
        seed_effects={str(k):mean(v) for k,v in seeds.items()}
        complete=boot(paired_complete)
        repeat=validation and positive_blocks>=2 and all(x>0 for x in seed_effects.values()) and (complete["estimate"] or 0)>0
        event_structures=sum_gpu(any(r["event_c"] for r in g) for g in blocks.values())
        observed=boot(means("value"));bounds=[mean(means("lower")),mean(means("upper"))]
        out.append(dict(zip(("split","family","feature","model"),labels),pairs=len(pairs),structures=len(blocks),recorded=observed,
              complete=complete,complete_pairs=sum_gpu(r["complete"] for g in blocks.values() for r in g),
              both_eos_pairs=sum_gpu(r["both_eos"] for g in blocks.values() for r in g),both_eos_recorded=boot(ended),
              same_length_pairs=int((deltas==0).sum()),same_length_recorded=boot(equal_lengths),
              max_absolute_input_delta=int(deltas.abs().max()),
              bounds=bounds,positive_blocks=positive_blocks,seed_differences=seed_effects,
              replicated=repeat,identified=repeat and bounds[0]>0,event_structures=event_structures,
              zero_structure_upper=zero_upper(len(blocks)) if event_structures==0 else None,
              block_differences={k:mean([r["value"] for r in g]) for k,g in blocks.items()}))
    return out

def totals(g):
    return dict(attempts=len(g),verified=sum_gpu(r["label"]=="verified" for r in g),
            unresolved=sum_gpu(r["label"]=="unresolved" for r in g),clear=sum_gpu(r["label"]=="clear" for r in g),
            eos=sum_gpu(r["stop"]=="eos" for r in g),caps=sum_gpu(r["stop"]=="cap" for r in g),
            closed_answers=sum_gpu(r["closed_answer"] for r in g),tokens=sum_gpu(r["n_output"] for r in g),
            old_flags=sum_gpu(r["alarms"]>0 for r in g),candidates=sum_gpu(r["candidates"]>0 for r in g),
            with_four_supported=sum_gpu(r["supported_candidates"]>0 for r in g),
            verified_by_budget={str(k):sum_gpu(r["positive_cut_token"] is not None and r["positive_cut_token"]<=k for r in g) for k in (480,1536,4096)},
            order_disagreement=[sum_gpu(r["screen"][ix]!=r["screen"][ix+1] for r in g) for ix in (0,2)],
            fixed_order_events=[sum_gpu(r["fixed_window_verdicts"][i]=="verified" for r in g) for i in (0,1)],
            fixed_order_verdict_switches=sum_gpu(r["fixed_window_verdicts"][0]!=r["fixed_window_verdicts"][1] for r in g))
