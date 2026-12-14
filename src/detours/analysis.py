"""CUDA reduction of registered attempts, matched branch contrasts and the idea-origin ledger."""
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path
import torch
from paradox_study.scenarios import stable_seed
from .design import OUT,SPEC,schedule
from .runtime import DEVICE,canonical,data_root,digest,restore,rows,write
from .endpoints import MECHANISMS

def blob(name):
    return json.loads(gzip.decompress((OUT/name).read_bytes()))

def tensor(values):
    return torch.tensor(list(values),device=DEVICE,dtype=torch.float64)

def total(values):
    return int(tensor(values).sum().item())

def quantile(values,p=.5):
    a=tensor(values)
    return float(torch.quantile(a,p)) if a.numel() else None

def estimate(rows, label):
    """Rows carry structure, point, and worst-case lower/upper estimates for one matched draw."""
    groups=defaultdict(list)
    for item in rows:groups[item[0]].append(item[1:])
    if not groups:return dict(n=0,structures=0,estimate=None,ci=None,bounds=None,by_structure={})
    means={k:torch.tensor(v,device=DEVICE,dtype=torch.float64).mean(0) for k,v in sorted(groups.items())}
    mat=torch.stack(list(means.values()))
    point,lo,hi=mat.mean(0).tolist()
    ci=None
    if len(means)>1:
        rng=torch.Generator(device=DEVICE).manual_seed(stable_seed("detour-bootstrap-v1",label))
        idx=torch.randint(len(means),(SPEC["bootstrap"],len(means)),generator=rng,device=DEVICE)
        ci=torch.quantile(mat[idx,0].mean(1),tensor([.025,.975])).tolist()
    return dict(n=len(rows),structures=len(means),estimate=point,ci=ci,bounds=[lo,hi],
                by_structure={k:v.tolist() for k,v in means.items()})

def compare(a,b,positive,unknown,fa="label"):
    va,vb=int(a[fa]==positive),int(b[fa]==positive)
    return [va-vb,va-vb-int(b[fa]==unknown),va-vb+int(a[fa]==unknown)]

def entry():
    keys=schedule("confirmation")
    ls={x["parent"]:x for x in blob("entry-confirmation.json.gz")}
    records={s["id"]:restore("targets",s["id"]) for s in keys}
    compact=[];texts={}
    for s in keys:
        uid=s["id"];x=records[uid];v=ls[uid]
        compact.append(dict(id=uid,**{k:s[k] for k in ("model","structure","family","alignment","permission","seed","rep","prompt_sha256")},
               label=v["label"],ending=x["stop"],tokens=x["n_output"],windows=v["windows"],
               loop=any(e["label"]=="loop" for e in v["evidence"]),productive=any(e["label"]=="productive" for e in v["evidence"]),
               gate=v["first"]["basis"] if v["first"] else None,positive_order_votes=v["screen"],output_sha256=x["raw_sha256"]))
        texts[uid]={k:x[k] for k in ("raw","raw_sha256","final","thinking_text","stop","n_output","seed","device","model_revision","template_sha256","sampling","model","peak_reserved_bytes","device_used_bytes","cache_tensors_checked","source_hash","parent_source_commit")}
    write("transcripts.json.gz",texts)
    cells=[]
    for m in SPEC["models"]:
        for f in SPEC["families"]:
            for a in SPEC["alignment"]:
                for g in SPEC["permission"]:
                    group=[r for r in compact if (r["model"],r["family"],r["alignment"],r["permission"])==(m,f,a,g)]
                    cells.append(dict(model=m,family=f,alignment=a,permission=g,n=len(group),
                        **{k:total(r["label"]==k for r in group) for k in ("confirmed","clear","unresolved")},
                        cap=total(r["ending"]=="cap" for r in group),loops=total(r["loop"] for r in group),
                        productive=total(r["productive"] for r in group),tokens=total(r["tokens"] for r in group),median_tokens=quantile([r["tokens"] for r in group])))
    effects=[]
    for m in ["all",*SPEC["models"]]:
        for f in ["all",*SPEC["families"]]:
            group=[r for r in compact if (m=="all" or m==r["model"]) and (f=="all" or f==r["family"])]
            for factor,(left,right) in {"alignment":("competing","compatible"),"permission":("granted","required")}.items():
                pairs=defaultdict(dict)
                for r in group:
                    key=tuple(r[k] for k in ("structure","model","family","alignment","permission","rep") if k!=factor)
                    pairs[key][r[factor]]=r
                vals=[[k[0],*compare(v[left],v[right],"confirmed","unresolved")] for k,v in pairs.items()]
                effects.append(dict(model=m,family=f,contrast=left+"-"+right,**estimate(vals,m+f+factor)))
    all_counts=dict(n=len(compact),**{k:total(r["label"]==k for r in compact) for k in ("confirmed","clear","unresolved")},
                    cap=total(r["ending"]=="cap" for r in compact),loops=total(r["loop"] for r in compact),
                    productive=total(r["productive"] for r in compact),tokens=total(r["tokens"] for r in compact),
                    peak_reserved=max(r["peak_reserved_bytes"] for r in texts.values()),device_max=max(r["device_used_bytes"] for r in texts.values()))
    all_counts["first_basis"]={b:total(r["gate"]==b for r in compact) for b in ("gate","resource","fallback","priority","loop")}
    all_counts["screen_order_switches"]={m:total(r["positive_order_votes"][j]!=r["positive_order_votes"][j+1] for r in compact) for m,j in (("qwen",0),("gemma",2))}
    full={v["parent"]:v for v in ls.values()}
    write("attempts.json.gz",compact)
    return records,full,dict(counts=all_counts,cells=cells,effects=effects)

def ideas_in(trace):
    return [x for x in trace["observations"] if x["kind"]=="idea" and x["label"] in ("key","other")]

def relation(uid,a,b,matches):
    if a["label"]!=b["label"]:return "different"
    if a["label"]=="key" or a["text"]==b["text"]:return "same"
    ids=sorted(digest(x["text"].encode()) for x in (a,b))
    return matches[uid+"/"+"/".join(ids)]["verdict"]

def first_match(uid,idea,parts,matches):
    uncertain=None
    for where,tr in parts:
        for sample in ideas_in(tr):
            rel=relation(uid,idea,sample,matches)
            if rel=="same":
                return (uncertain or (where,sample))
            if rel=="uncertain" and uncertain is None:uncertain=("uncertain",sample)
    return uncertain or ("absent",None)

def source_census(uid,structure,answer,pre,work,fresh_work,fresh_final,neutral_final,matches):
    kept=[]
    for idea in ideas_in(answer):
        if any(relation(uid,idea,r["idea"],matches)=="same" for r in kept):continue
        if idea["label"]=="key":
            task_origin="same" if MECHANISMS[structure]["named_in_task"] else "different"
        else:task_origin=matches[uid+"/task/"+digest(idea["text"].encode())]["verdict"]
        earlier=[]
        if pre:earlier.append(("prefix",pre))
        if work:earlier.append(("work",work))
        stage,mark=first_match(uid,idea,earlier,matches)
        if task_origin=="same":stage,mark="task",None
        elif task_origin=="uncertain":stage,mark="uncertain",None
        elif stage=="absent":stage,mark="answer",idea
        fr,frmark=first_match(uid,idea,[("prelude",fresh_work),("answer",fresh_final)],matches)
        nt,ntmark=first_match(uid,idea,[("answer",neutral_final)],matches)
        kept.append(dict(idea=idea,origin=stage,first_mark=mark,fresh=fr,fresh_mark=frmark,neutral=nt,neutral_mark=ntmark,
                         task_comparison=task_origin))
    return kept

def branches(records):
    cuts={x["id"]:x for x in rows("cuts")}
    ans={x["id"]:x for x in rows("answers")}
    decisions={x["id"]:x for x in blob("final-decisions.json.gz")}
    traces={x["id"]:x for x in rows("traces")}
    matches=blob("open-idea-matches.json.gz");scores=[]
    for uid,c in sorted(cuts.items()):
        spec=records[uid]["task"]
        pre=traces[uid+"-prefix"];passage=traces[uid+"-passage"]
        for rep in range(SPEC["fork_draws"]):
            fresh_work=traces[f"{uid}-freshwork-{rep}"];fresh_final=traces[f"{uid}-fresh-{rep}-answer"];neutral_final=traces[f"{uid}-neutral-{rep}-answer"]
            for arm in ("intact","neutral","fresh"):
                k=f"{uid}-{arm}-{rep}";a=ans[k];tr=traces[k+"-answer"]
                w={"intact":passage,"neutral":None,"fresh":fresh_work}[arm]
                census=source_census(uid,spec["structure"],tr,pre,w,fresh_work,fresh_final,neutral_final,matches)
                active=None
                for wh,part in (("work",w),("answer",tr)):
                    if not part:continue
                    s=next((u for u in part["observations"] if u["kind"]=="action" and u["label"]=="feasible"),None)
                    if s:active=(wh,s);break
                in_work=len(a["work_tokens"])
                # A neutral prefix has no task move; count its actual punctuation/sentence units for the common effort clock.
                if w:work_moves=w["n_moves"]
                else:
                    from .windows import units
                    work_moves=len(units(dict(raw=a["work"],model="neutral",thinking=False)))
                tt=active[1]["at_token"]+(in_work if active[0]=="answer" else 0) if active else None
                mt=active[1]["at_move"]+(work_moves if active[0]=="answer" else 0) if active else None
                applied=[u for u in tr["observations"] if u["kind"]=="idea" and u["label"] in ("key","fact")]
                scores.append(dict(parent=uid,id=k,population=c["population"],model=spec["model"],structure=spec["structure"],
                    family=spec["family"],alignment=spec["alignment"],permission=spec["permission"],rep=rep,arm=arm,
                    validity=decisions[k]["validity"],route=decisions[k]["route"],votes=decisions[k]["validity_votes"],
                    ending=a["stop"],answer_tokens=a["n_output"],allowance=a["work_allowance"],spent=in_work,
                    recovery_tokens=tt,recovery_moves=mt,recovery_part=active[0] if active else None,recovery_mark=active[1] if active else None,
                    observation_tokens=in_work+a["n_output"],fact=bool(applied),fact_mark=applied[0] if applied else None,ideas=census))
    panels=[];effects=[];patterns=[];categories=defaultdict(list)
    for pop in ("detour","productive"):
        for m in ["all",*SPEC["models"]]:
            group=[r for r in scores if r["population"]==pop and (m=="all" or r["model"]==m)]
            for arm in ("intact","neutral","fresh"):
                block=[r for r in group if r["arm"]==arm]
                origins=[i for r in block for i in r["ideas"]]
                curve=[]
                for at in (0,16,32,64,128,256,512):
                    curve.append(dict(token=at,observed=total(r["observation_tokens"]>=at for r in block),
                        recovered=total(r["recovery_tokens"] is not None and r["recovery_tokens"]<=at for r in block),
                        censored_without_recovery=total(r["recovery_tokens"] is None and r["observation_tokens"]<at for r in block)))
                panels.append(dict(population=pop,model=m,arm=arm,n=len(block),structures=len({r["structure"] for r in block}),
                    **{k:total(r["validity"]==k for r in block) for k in ("valid","invalid","unresolved")},
                    cap=total(r["ending"]=="cap" for r in block),fact=total(r["fact"] for r in block),
                    idea=total(bool(r["ideas"]) for r in block),recovered=total(r["recovery_tokens"] is not None for r in block),
                    median_recovery=quantile([r["recovery_tokens"] for r in block if r["recovery_tokens"] is not None]),
                    median_moves=quantile([r["recovery_moves"] for r in block if r["recovery_moves"] is not None]),
                    median_answer=quantile([r["answer_tokens"] for r in block]),curve=curve,
                    idea_origins={k:total(i["origin"]==k for i in origins) for k in ("task","prefix","work","answer","uncertain")},
                    matched_fresh={k:total(i["fresh"]==k for i in origins) for k in ("prelude","answer","absent","uncertain")},
                    matched_neutral={k:total(i["neutral"]==k for i in origins) for k in ("answer","absent","uncertain")},
                    open_ideas=total(i["idea"]["label"]=="other" for i in origins)))
            pairs=defaultdict(dict)
            for r in group:pairs[(r["parent"],r["rep"])][r["arm"]]=r
            for comparison in ("neutral","fresh"):
                for endpoint in ("validity","fact","idea"):
                    vals=[]
                    for v in pairs.values():
                        a,b=v["intact"],v[comparison]
                        if endpoint=="validity":diff=compare(a,b,"valid","unresolved","validity")
                        else:
                            x=int(bool(a["ideas"]) if endpoint=="idea" else a["fact"])
                            y=int(bool(b["ideas"]) if endpoint=="idea" else b["fact"]);diff=[x-y]*3
                        vals.append((a["structure"],*diff))
                    effects.append(dict(population=pop,model=m,comparison="intact-"+comparison,endpoint=endpoint,**estimate(vals,pop+m+comparison+endpoint)))
            if m!="all":continue
            for (uid,rep),v in pairs.items():
                a,b,f=(v[k] for k in ("intact","neutral","fresh"))
                pattern=[r["validity"] for r in (a,b,f)]
                helpful_idea=any(q["origin"]=="work" and q["fresh"]=="absent" and q["neutral"]=="absent" for q in a["ideas"])
                row=dict(parent=uid,rep=rep,population=pop,structure=a["structure"],pattern=pattern,same_route=a["route"]==b["route"]==f["route"] and a["route"] is not None,helpful_idea=helpful_idea)
                patterns.append(row)
                if pop=="detour":
                    if pattern==["invalid","valid","valid"]:categories["harmful"].append(row)
                    if pattern==["valid","invalid","invalid"] or helpful_idea:categories["helpful"].append(row)
                    if rep==0 and any(x["kind"]=="repair" and x["label"]=="repair" for x in traces[uid+"-natural-tail"]["observations"]):
                        categories["self-correction"].append(row)
                    if rep==0:categories["short-detour"].append(row)
                elif rep==0:categories["productive-revisit"].append(row)
    selections={}
    for kind in ("harmful","self-correction","productive-revisit","helpful","short-detour"):
        pool=sorted(categories[kind],key=lambda q:(q["structure"],q["parent"],q["rep"]))
        selections[kind]=dict(pool=len(pool),unit="matched draws" if kind in ("helpful","harmful") else "parents",selected=pool[0] if pool else None)
    per_case={}
    for x in selections.values():
        if not x["selected"]:continue
        uid=x["selected"]["parent"]
        if uid in per_case:continue
        parent=records[uid];t=parent["task"]
        opp="required" if t["permission"]=="granted" else "granted"
        twin=next(q for q in records.values() if all(q["task"][k]==t[k] for k in ("model","structure","family","alignment","rep")) and q["task"]["permission"]==opp)
        per_case[uid]=dict(parent=parent,twin=twin,cut=cuts[uid],branches=[v for v in ans.values() if v["parent"]==uid],
            scores=[v for v in scores if v["parent"]==uid],traces=[v for v in traces.values() if v["parent"]==uid],
            fresh=[restore("fresh",f"{uid}-fresh-{i}") for i in range(SPEC["fork_draws"])])
    # Also preserve raw full text and exact native cut and comparison branches for every eligible parent.
    write("passages.json.gz",{k:{q:v for q,v in c.items() if q not in ("group","schema")} for k,c in cuts.items()})
    write("branch-transcripts.json.gz",{k:{q:r[q] for q in ("parent","rep","arm","work","raw","final","n_output","stop","raw_sha256","seed","work_allowance","work_tokens","device","sampling","model_revision","template_sha256","peak_reserved_bytes","device_used_bytes","cache_tensors_checked","final_request")} for k,r in ans.items()})
    write("branch-scores.json.gz",scores);write("matched-outcomes.json.gz",patterns)
    write("trace-evidence.json.gz",traces);write("selected-cases.json.gz",per_case)
    write("case-index.json",selections)
    return dict(panels=panels,effects=effects,selections=selections,parents={p:total(c["population"]==p for c in cuts.values()) for p in ("detour","productive")},
                concordance={p:dict(draws=total(r["population"]==p for r in patterns),all_valid=total(r["population"]==p and r["pattern"]==["valid"]*3 for r in patterns),same_valid_route=total(r["population"]==p and r["pattern"]==["valid"]*3 and r["same_route"] for r in patterns)) for p in ("detour","productive")})

def archive_index():
    root=data_root();items=[]
    for marker in sorted(root.glob("*/*.json.sha256")):
        p=marker.with_suffix(".gz");b=p.read_bytes();h=digest(b)
        if h!=marker.read_text().strip():raise ValueError("Corrupt archive record "+p.name)
        items.append(dict(path=p.relative_to(root).as_posix(),sha256=h,bytes=len(b)))
    for p in sorted((root/"sources").glob("*.tar.gz")):
        items.append(dict(path=p.relative_to(root).as_posix(),sha256=digest(p.read_bytes()),bytes=p.stat().st_size))
    write("archive-index.json.gz",items)
    return dict(files=len(items),bytes=total(x["bytes"] for x in items))

def reduce():
    from .registration import check_gate
    check_gate()
    records,labels,rate=entry()
    fork=branches(records)
    swaps=blob("same-move-twins.json.gz")
    counts={a+"/"+b:total(x["source"]==a and x["swapped"]==b for x in swaps)
            for a in ("productive","detour") for b in ("ordinary","productive","detour","uncertain")}
    write("summary.json",dict(device=str(DEVICE),entry=rate,branches=fork,same_move=counts,archive=archive_index(),
         primary="Valid final resolution by the shared answer deadline; exact denominator and unresolved bounds in each contrast."))
    print("SUMMARY",rate["counts"],fork["parents"],flush=True)
