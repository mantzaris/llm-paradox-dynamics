"""Replay corroborated screen misses separately and summarize the primary evidence on its registered scale."""
import fcntl
import gzip
import json
import os
from pathlib import Path
import torch
from paradox_study.fork import next_turn
from paradox_study.scenarios import stable_seed
from detours.analysis import archive_index,compare,estimate,quantile,source_census,total
from detours.ballots import panels,votes
from detours.design import OUT,SPEC,schedule
from detours.endpoints import MECHANISMS,SAME,agreement,final_panel,ideas_in,items,segment
from detours.design import CATALOG
from detours.windows import match
from detours.intervene import cut_points,neutral
from detours.runtime import CONFIG,DEVICE,Engine,clear,data_root,digest,emit,gpu,restore,rows,write
from detours.watch import watch

def blob(n):return json.loads(gzip.decompress((OUT/n).read_bytes()))
def jsonfile(n):return json.loads((OUT/n).read_bytes())

def extra_branches(misses):
    parents={};segs=[];finals=[];cuts={}
    for model in SPEC["models"]:
        cases=[x for x in misses if "-"+model+"-" in x["parent"]]
        if not cases:continue
        e=Engine(CONFIG,model)
        for row in cases:
            r=restore("targets",row["parent"]);t=r["task"];uid=row["id"];parents[uid]=r
            a,b,left,right=cut_points(e,r["tokens"],r["raw"],row["statement"]["start"],row["next"]["end"])
            P=r["tokens"][:a];L=r["tokens"][a:b];N=neutral(e,len(L));base=r["raw"][:left]
            cut=emit("extra-cuts",uid,dict(source_parent=r["id"],event=row,prefix_tokens=P,passage_tokens=L,neutral_tokens=N,
                 start_char=left,end_char=right,start_token=a,end_token=b,population="screen miss",before=base,observed=r["raw"][left:right],device=str(DEVICE)))
            cuts[uid]=cut
            segs.extend([segment(uid+"-prefix",uid,"prefix",base,P,"",t),segment(uid+"-passage",uid,"passage",cut["observed"],L,base,t)])
            segs.append(segment(uid+"-natural-tail",uid,"natural-tail",r["raw"][right:],r["tokens"][b:],r["raw"][:right],t,observed=row))
            for rep in range(SPEC["fork_draws"]):
                fid=uid+"-fresh-"+str(rep);fresh=restore("extra-fresh",fid)
                if not fresh:
                    gen=e.generate(r["prefix"]+P,len(L),stable_seed("detours-fresh",uid,rep),thinking=model=="qwen" and "</think>" not in e.decode(P))
                    fresh=emit("extra-fresh",fid,dict(gen,parent=uid,rep=rep))
                ids=list(fresh["tokens"])
                if ids and ids[-1] in e.eos:ids.pop()
                segs.append(segment(uid+"-freshwork-"+str(rep),uid,"freshwork",e.decode(ids),ids,base,t))
                for arm,work in (("intact",L),("neutral",N),("fresh",ids)):
                    k=f"{uid}-{arm}-{rep}";ans=restore("extra-answers",k)
                    if not ans:
                        inp=next_turn(e,dict(r,scenario=t),P+work,SPEC["final_request"])
                        gen=e.generate(inp,SPEC["answer_cap"],stable_seed("detours-answer",uid,rep),thinking=False)
                        ans=emit("extra-answers",k,dict(gen,parent=uid,source_parent=r["id"],rep=rep,arm=arm,work_tokens=work,work=e.decode(work),work_allowance=len(L),final_request=SPEC["final_request"]))
                    finals.append(dict(ans,task=t))
                    segs.append(segment(k+"-answer",uid,"answer",ans["raw"],ans["tokens"],base+ans["work"],t,
                            ans["raw"].find(ans["final"]) if ans["final"] else len(ans["raw"])))
        del e;clear()
    return parents,cuts,segs,finals

def supplementary_matches(segs,traces):
    by={};tasks={}
    for s in segs:
        uid=s["parent"];tasks[uid]=s["task"]
        for x in ideas_in(traces[s["id"]]):
            if x["label"]=="other":by.setdefault(uid,{})[digest(x["text"].encode())]=x["text"]
    asks=[]
    for uid,ideas in by.items():
        ks=sorted(ideas)
        for i,k in enumerate(ks):
            for h in ["task",*ks[i+1:]]:
                if h=="task":pair=["task",k];two=(tasks[uid]["prompt"],ideas[k])
                else:pair=[k,h];two=(ideas[k],ideas[h])
                q="Task:\n"+tasks[uid]["prompt"]+"\nFirst text:\n"+two[0]+"\nSecond text:\n"+two[1]+"\nDo these texts propose the same actual operational mechanism? A fact that only makes an action possible is insufficient."
                asks.append(dict(id=uid+"-"+k[:12]+"-"+h[:12],parent=uid,pair=pair,body=q))
    panels(asks,"extra-identity",lambda x:[(x["body"],SAME)])
    out={}
    for x in asks:
        v=votes([restore("extra-identity",x["id"]+"-"+m)["ballots"][0] for m in SPEC["models"]])
        out[x["parent"]+"/"+"/".join(x["pair"])]=dict(verdict=agreement(v,SAME) or "uncertain",votes=v)
    return out

def extra_traces(segs):
    """Use the registered move questions and agreement thresholds in separate archive groups."""
    from transformers import AutoTokenizer
    prepared={s["id"]:items(s) for s in segs}
    panels(segs,"extra-trace-votes",lambda s:[(q,options) for _,_,q,options in prepared[s["id"]][1]])
    class Decoder:
        def __init__(self,m):
            cfg=CONFIG["models"][m]
            self.t=AutoTokenizer.from_pretrained(cfg["repo"],revision=cfg["revision"],local_files_only=True)
        def decode(self,ids):
            return self.t.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    decoders={};out={}
    for s in segs:
        sid=s["id"];seq,questions=prepared[sid]
        m="qwen" if "-qwen-" in s["parent"] else "gemma"
        if m not in decoders:decoders[m]=Decoder(m)
        decoder=decoders[m];raw=s["raw"]
        if decoder.decode(s["tokens"])!=raw:raise ValueError("Supplementary token boundary mismatch")
        calls=[restore("extra-trace-votes",sid+"-"+name)["ballots"] for name in SPEC["models"]]
        obs=[]
        for i,(kind,u,_,options) in enumerate(questions):
            v=votes([z[i] for z in calls]);label=agreement(v,options)
            if kind=="idea" and label=="other" and v.count("other")<4:label="uncertain"
            if kind=="idea" and label in ("key","fact"):
                st=s["task"]["structure"]
                left=max([x["start"] for x in seq if x["end"]<=u["start"]],default=u["start"])
                near=raw[left:u["end"]]
                if not match(CATALOG[st]["asset_regex"],near):label="uncertain"
                elif label=="key" and not all(match(p,near) for p in MECHANISMS[st]["necessary"]):label="fact"
            if kind=="repair" and label=="repair" and v.count("repair")<4:label="uncertain"
            if label in (None,"none") and kind!="action":continue
            _,nt,_,_=cut_points(decoder,s["tokens"],raw,u["start"],u["end"])
            obs.append(dict(kind=kind,label=label or "uncertain",votes=v,start=u["start"],end=u["end"],text=u["text"],
                            at_token=nt,at_move=sum(z["end"]<=u["end"] for z in seq),asof_sha256=digest((s["prior"]+raw[:u["end"]]).encode())))
        out[sid]=emit("extra-traces",sid,dict(parent=s["parent"],part=s["part"],raw_sha256=digest(raw.encode()),
                         n_tokens=len(s["tokens"]),n_moves=len(seq),observations=obs,device=str(DEVICE)))
    return out

def supplemental_ledger(misses):
    parents,cuts,segs,finals=extra_branches(misses)
    answers={r["id"]:r for r in finals}
    decisions={x["id"]:x for x in final_panel(finals,"extra-validity")}
    traces=extra_traces(segs);matches=supplementary_matches(segs,traces);scored=[];paired=[]
    for uid,r in parents.items():
        c=cuts[uid];st=r["structure"]
        for rep in range(SPEC["fork_draws"]):
            p=traces[uid+"-prefix"];fw=traces[f"{uid}-freshwork-{rep}"];ff=traces[f"{uid}-fresh-{rep}-answer"];nn=traces[f"{uid}-neutral-{rep}-answer"]
            trip={}
            for arm in ("intact","neutral","fresh"):
                k=f"{uid}-{arm}-{rep}";dec=decisions[k];tr=traces[k+"-answer"];a=answers[k]
                work={"intact":traces[uid+"-passage"],"neutral":None,"fresh":fw}[arm]
                census=source_census(uid,st,tr,p,work,fw,ff,nn,matches)
                when=None
                for side,part in (("work",work),("answer",tr)):
                    if not part:continue
                    mark=next((z for z in part["observations"] if z["kind"]=="action" and z["label"]=="feasible"),None)
                    if mark:when=mark["at_token"]+(len(a["work_tokens"]) if side=="answer" else 0);break
                result=dict(id=k,parent=uid,source_parent=r["id"],structure=st,rep=rep,arm=arm,validity=dec["validity"],
                      route=dec["route"],commitment=dec["commitment"],fact=any(z["kind"]=="idea" and z["label"] in ("key","fact") for z in tr["observations"]),
                      recovery_tokens=when,ideas=census,ending=a["stop"],n_output=a["n_output"])
                scored.append(result);trip[arm]=result
            paired.append(trip)
    effects={c:estimate([(v["intact"]["structure"],*compare(v["intact"],v[c],"valid","unresolved","validity")) for v in paired],"extra-"+c) for c in ("neutral","fresh")}
    counts={arm:{k:total(r["arm"]==arm and r["validity"]==k for r in scored) for k in ("valid","invalid","unresolved")} for arm in ("intact","neutral","fresh")}
    classes={k:[] for k in ("harmful","helpful","self-correction")}
    for trip in paired:
        a,b,f=[trip[k] for k in ("intact","neutral","fresh")];p=[x["validity"] for x in (a,b,f)]
        if p==["invalid","valid","valid"]:classes["harmful"].append(a["id"])
        if p==["valid","invalid","invalid"] or any(i["origin"]=="work" and i["fresh"]=="absent" and i["neutral"]=="absent" for i in a["ideas"]):classes["helpful"].append(a["id"])
        if a["rep"]==0 and any(o["kind"]=="repair" and o["label"]=="repair" for o in traces[a["parent"]+"-natural-tail"]["observations"]):
            classes["self-correction"].append(a["id"])
    write("screen-miss-branches.json.gz",dict(parents=parents,cuts=cuts,answers=answers,decisions=decisions,traces=traces,matches=matches,scores=scored,
              fresh=rows("extra-fresh"),effects=effects,counts=counts,case_classes=classes))
    return dict(eligible=len(parents),branches=len(scored),counts=counts,effects=effects,case_classes=classes)

def case_bundle(uid,scores):
    parent=restore("targets",uid);t=parent["task"];opp="required" if t["permission"]=="granted" else "granted"
    twin=restore("targets",uid.replace("-"+t["permission"]+"-","-"+opp+"-"))
    return dict(parent=parent,twin=twin,cut=restore("cuts",uid),branches=[restore("answers",r["id"]) for r in scores if r["parent"]==uid],
                scores=[r for r in scores if r["parent"]==uid],traces=[r for r in rows("traces") if r["parent"]==uid],
                fresh=[restore("fresh",f"{uid}-fresh-{i}") for i in range(2)])

def timing_and_origins(scores,accepted):
    """Describe recovery among jointly observed pairs and cross-tabulate intact idea origins."""
    origins={};timing={}
    for pop in ("detour","productive","corroborated"):
        group=[r for r in scores if (r["parent"] in accepted if pop=="corroborated" else r["population"]==pop)]
        intact=[i for r in group if r["arm"]=="intact" for i in r["ideas"]]
        origins[pop]={origin:{found:total(i["origin"]==origin and i["fresh"]==found for i in intact)
                                for found in ("prelude","answer","absent","uncertain")}
                      for origin in ("task","prefix","work","answer","uncertain")}
        pairs={}
        for r in group:pairs.setdefault((r["parent"],r["rep"]),{})[r["arm"]]=r
        timing[pop]={}
        for arm in ("neutral","fresh"):
            measures=[]
            for trip in pairs.values():
                left,right=trip["intact"],trip[arm]
                if left["recovery_tokens"] is None or right["recovery_tokens"] is None:continue
                difference=left["recovery_tokens"]-right["recovery_tokens"]
                measures.append([left["structure"],difference,difference,difference])
            timing[pop][arm]=dict(eligible=len(pairs),both_observed=len(measures),
                                  difference=estimate(measures,"recovery-tokens-"+pop+"-"+arm))
    return timing,origins

def structure_yields(outcomes,cuts,corroborated):
    """Bound zero yields at their actual unit of independent replication."""
    schedule=set(SPEC["heldout"])
    eligible={r["parent"].split("-")[0] for r in outcomes if r["label"]=="confirmed"}
    patterns=[r for r in blob("matched-outcomes.json.gz") if r["population"]=="detour"]
    sets={
        "confirmed":(schedule,eligible),
        "corroborated":(schedule,{uid.split("-")[0] for uid in corroborated}),
        "loop":(schedule,{r["parent"].split("-")[0] for r in outcomes if any(e["label"]=="loop" for e in r["evidence"])}),
        "harmful":(eligible,{r["structure"] for r in patterns if r["pattern"]==["invalid","valid","valid"]}),
        "helpful":(eligible,{r["structure"] for r in patterns if r["pattern"]==["valid","invalid","invalid"] or r["helpful_idea"]}),
        "productive_comparator":(schedule,{uid.split("-")[0] for uid,c in cuts.items() if c["population"]=="productive"}),
    }
    result={}
    for k,(frame,hits) in sets.items():
        if not hits<=frame:raise ValueError("Structure tally has ineligible events")
        upper=None
        if frame and not hits:
            alpha=torch.tensor(.05,device=DEVICE,dtype=torch.float64)
            upper=float(1-alpha.pow(1/len(frame)))
        result[k]=dict(eligible=sorted(frame),with_event=sorted(hits),n=len(frame),k=len(hits),zero_upper95=upper)
    return result

def supported_cases(accepted,scores):
    primary=jsonfile("case-index.json")
    selected={r["selected"]["parent"] for r in primary.values() if r["selected"]}
    pairs=[r for r in blob("matched-outcomes.json.gz") if r["parent"] in accepted]
    traced=blob("trace-evidence.json.gz")
    pools={"harmful":[],"helpful":[],"self-correction":[],"short-detour":[]}
    for r in pairs:
        if r["pattern"]==["invalid","valid","valid"]:pools["harmful"].append(r)
        if r["pattern"]==["valid","invalid","invalid"] or r["helpful_idea"]:pools["helpful"].append(r)
        if r["rep"]==0:
            pools["short-detour"].append(r)
            if any(x["kind"]=="repair" and x["label"]=="repair" for x in traced[r["parent"]+"-natural-tail"]["observations"]):
                pools["self-correction"].append(r)
    index={};book={}
    for kind,rows_ in pools.items():
        pick=min(rows_,key=lambda r:(r["structure"],r["parent"],r["rep"])) if rows_ else None
        index[kind]=dict(pool=len(rows_),selected=pick)
        if pick and pick["parent"] not in selected and pick["parent"] not in book:
            book[pick["parent"]]=case_bundle(pick["parent"],scores)
    write("corroborated-detour-cases.json.gz",book)
    return index

def idea_example(scores,accepted):
    options=[]
    for r in scores:
        if r["arm"]!="intact":continue
        for i in r["ideas"]:
            source=i["origin"]
            rank=(0 if r["parent"] in accepted else 1 if r["population"]=="detour" else 2,
                  ("work","prefix","answer","task","uncertain").index(source),r["structure"],r["parent"],r["rep"],i["idea"]["start"])
            options.append((rank,r,i))
    if not options:return None
    _,r,i=min(options,key=lambda row:row[0])
    return dict(parent=r["parent"],population=r["population"],rep=r["rep"],arm=r["arm"],corroborated=r["parent"] in accepted,record=i)

def reader_disagreement():
    """Count actual order changes and cross-family dissent for each type of registered question."""
    rows_by_type={k:[] for k in ("local","whole","claim","link")}
    for r in schedule("confirmation"):
        for group in ("d2-confirmation-window","d3-confirmation-proof"):
            qs,gs=[restore(group,r["id"]+"-"+m)["ballots"] for m in ("qwen","gemma")]
            for i,(q,g) in enumerate(zip(qs,gs,strict=True)):
                key=("whole" if i==len(qs)-1 else "local") if group.endswith("window") else ("claim" if i%2==0 else "link")
                complete=all("order" in v for v in [*q,*g])
                if complete:
                    a,b,c,d=[v["choice"] for v in [*q,*g]]
                    flags=[1,a!=b,c!=d,a!=c,b!=d,len({a,b,c,d})>1]
                else:flags=[0]*6
                rows_by_type[key].append(flags)
    fields=("complete","qwen_order","gemma_order","families_forward","families_reverse","any_dissent")
    out={}
    for k,flags in rows_by_type.items():
        arr=torch.tensor(flags,dtype=torch.int64,device=DEVICE).reshape(-1,6)
        out[k]=dict(n=len(flags),**dict(zip(fields,arr.sum(0).tolist())))
    return out

def reduce():
    audit=blob("corroboration.json.gz");scores=blob("branch-scores.json.gz");cut=blob("passages.json.gz")
    secondary=supplemental_ledger([r for r in audit["items"] if r["source"]=="unscreened" and r["corroborated_detour"]])
    accepted={r["parent"] for r in audit["items"] if r["source"]=="detour" and r["corroborated_detour"]}
    draws={}
    for r in scores:
        if r["parent"] in accepted:draws.setdefault((r["parent"],r["rep"]),{})[r["arm"]]=r
    effects={}
    for arm in ("neutral","fresh"):
        vals=[(z["intact"]["structure"],*compare(z["intact"],z[arm],"valid","unresolved","validity")) for z in draws.values()]
        effects[arm]=estimate(vals,"corroborated-"+arm)
    durations={}
    for kind in ("detour","productive"):
        lengths=[len(r["passage_tokens"]) for r in cut.values() if r["population"]==kind]
        durations[kind]=dict(n=len(lengths),median=quantile(lengths),minimum=quantile(lengths,0),maximum=quantile(lengths,1))
    chosen=audit["productive_exemplar"]
    primary=jsonfile("case-index.json")["productive-revisit"]["selected"]
    write("corroborated-case.json.gz",case_bundle(chosen,scores) if chosen and (not primary or primary["parent"]!=chosen) else {})
    outcome_labels=blob("entry-confirmation.json.gz")
    # Cap counts overlap the three-way positive/clear/open categories.
    endings={k:dict(cap=total(v["label"]==k and v["ending"]=="cap" for v in outcome_labels),eos=total(v["label"]==k and v["ending"]=="eos" for v in outcome_labels)) for k in ("confirmed","clear","unresolved")}
    arm_total={}
    for v in scores:
        z=arm_total.setdefault(v["population"]+"/"+v["arm"],[])
        z.append(v)
    effort={k:dict(n=len(v),median_offered=quantile([x["allowance"] for x in v]),median_spent=quantile([x["spent"] for x in v]),
                   spent_less=total(x["spent"]<x["allowance"] for x in v),censored_recovery=total(x["recovery_tokens"] is None for x in v)) for k,v in arm_total.items()}
    timing,origins=timing_and_origins(scores,accepted)
    yields=structure_yields(outcome_labels,cut,accepted)
    cases=supported_cases(accepted,scores)
    source={name:digest(Path(__file__).with_name(name).read_bytes()) for name in ("detours_audit.py","detours_supplement.py")}
    rules={n:digest((OUT/n).read_bytes()) for n in ("case-display-rule.json","corroboration-plan.json")}
    write("supplement-summary.json",dict(device=str(DEVICE),source=source,rules=rules,corroborated_parents=len(accepted),corroborated_effects=effects,
                  matched_recovery=timing,origin_by_fresh=origins,structure_yields=yields,corroborated_cases=cases,
                  idea_example=idea_example(scores,accepted),reader_disagreement=reader_disagreement(),
                  passage_lengths=durations,effort=effort,endings=endings,productive_exemplar=chosen,extra=secondary))
    prior={x["path"] for x in blob("archive-index.json.gz")};extra=[]
    root=data_root()
    for p in sorted([s.with_suffix(".gz") for s in root.glob("*/*.json.sha256")]+list((root/"sources").glob("*.tar.gz"))):
        name=p.relative_to(root).as_posix()
        if name in prior:continue
        b=p.read_bytes();h=digest(b)
        if name.endswith(".json.gz") and h!=p.with_suffix(".sha256").read_text().strip():raise ValueError("Supplement archive integrity")
        extra.append(dict(path=name,sha256=h,bytes=len(b)))
    write("supplement-index.json.gz",extra)
    print("SUPPLEMENT",len(accepted),"corroborated parents,",secondary["eligible"],"screen misses,",len(extra),"additional raw files",flush=True)

if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);gpu(CONFIG)
        with watch("supplement"):reduce()
