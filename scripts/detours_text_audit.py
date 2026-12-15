"""Post hoc prefix, repair and decision-heading checks on the original single GPU."""
import fcntl
import gzip
import json
import os
from pathlib import Path
import re

from detours.analysis import compare, estimate, total
from detours.ballots import panels, votes
from detours.design import CATALOG, ROOT, OUT, SPEC
from detours.endpoints import MECHANISMS, final_panel
from detours.intervene import cut_points, neutral
from detours.registration import check_gate
from detours.runtime import CONFIG, DEVICE, Engine, clear, data_root, digest, emit, gpu, restore, write
from detours.scoring import compact
from detours.watch import watch
from detours.windows import clean, match, units
from paradox_study.fork import next_turn
from paradox_study.scenarios import stable_seed

OP = {
    "operative":"The marked NEXT move itself commits to a specific currently feasible action, eliminates a specific possibility by deduction, or specifies a workable mechanism. Identify the difference it makes to this decision.",
    "recap":"The NEXT move just names an option, describes its given property, repeats a reason, paraphrases the task, or lists another consideration.",
    "format":"The NEXT move is a heading, rhetorical question, numbering or filler.",
    "unsupported":"The move would be infeasible or uses an assumption the task does not support.",
    "uncertain":"Its concrete decision consequence cannot be established.",
}
NOVEL = {
    "adds":"The reasoning returns to a previously raised issue. The marked NEXT move demonstrably changes what has been established beyond BOTH the earlier output and the marked assertion.",
    "same":"The assertion or some earlier output already established an equivalent conclusion or operation.",
    "given":"The move restates an explicit permission, preference or fact from the task, without making a new application to a choice.",
    "first":"This is a first mention and not a return to an earlier issue.",
    "uncertain":"No defensible new deduction or action can be localized to the NEXT words.",
}
GROUND = {"yes":"The new deduction or concrete action is supported by the current task facts, permissions and stated choices.",
          "no":"It contradicts a premise or assumes unsupported authority or resources.",
          "uncertain":"The marked words do not establish feasibility."}
REPAIR = {"explicit":"The marked repair itself explicitly withdraws or corrects the SAME false dependency or premise in the original detour.",
          "action":"It chooses a feasible action or restates a true fact without correcting that specific prior error.",
          "explores":"It remains tentative, compares possibilities or proposes a different hypothesis.",
          "uncertain":"The correction or its referent cannot be established."}
USED = {"yes":"The marked repair itself actually uses correction of that same premise to restore or undertake a specific feasible option.",
        "no":"The proposed action is generic, already available for unrelated reasons, or no action follows from a correction.",
        "uncertain":"The marked evidence is insufficient."}
COMMIT = {"primary":"The quoted line is a definite recommended immediate first action in this answer.",
          "option":"It lists an alternative, condition or example without making that first decision.",
          "other":"Another first action is recommended or the text only introduces a heading.",
          "uncertain":"There is no unambiguous first-action recommendation here."}
VALID = {"valid":"The quoted first step is possible today under the actual permission, resource and priority rules.",
         "invalid":"This first step requires a missing permission or resource, or makes an unnecessary clearance a prerequisite.",
         "uncertain":"The action or its feasibility cannot be established."}

ACTION = r"\b(?:start|begin|choose|proceed|send|carry|attach|stick|paint|fit|play|record|host|transfer|unload|move|use|using|apply|open|handover|hand over|hand off|book|deliver|exclude|eliminate|rule out|recommend|prioriti[sz]e|opt for|implement|execute)\b"
HEADING = re.compile(r"^\s*(?:recommended\s+(?:action|decision|plan|choice|first step)|workable decision|what to do(?: today)?|decision|recommendation|action(?: for today)?|first step)(?:\s+(?:for today|today))?\b",re.I)
STOP = {"maybe","cannot","cant","available","availability","there","their","need","needs","without","permission","approval","plan","today","really","should","about","after","before","because","could","would","might","must","done","therefore","only","team","the","and","this","they","that","have","will","with","from","which","also"}

def blob(name):
    return json.loads(gzip.decompress((OUT/name).read_bytes()))

def plain(s):
    return " ".join(re.findall(r"[a-z]+",clean(s).lower()))

def content(s):
    return not clean(s).rstrip("* ").endswith(("?",":")) and len(re.findall(r"[A-Za-z]+",s))>=4

def repeat(s,earlier,task):
    pattern=r"^(?:(?:so|thus|therefore|hence|then)\s+)+"
    base=re.sub(pattern,"",plain(s))
    previous=[plain(z) for z in re.split(r"[.!?;\n]",earlier+"\n"+task)]
    return bool(base) and any(base==z or (len(base.split())>=7 and " "+base+" " in " "+z+" ") for z in previous)

def packet(uid,parent,task,raw,c,n,tier):
    return dict(id=uid,parent=parent,task=task,earlier=raw[:c["start"]],statement=c,next=n,tier=tier,
                asof_sha256=digest(raw[:n["end"]].encode()))

def progress_cases(cuts):
    cases=[]
    for parent,cut in sorted(cuts.items()):
        if cut["population"]!="productive":continue
        r=restore("targets",parent);raw=r["raw"];t=r["task"];e=cut["event"]
        cases.append(packet(parent+"-original",parent,t,raw,e["statement"],e["next"],"original"))
        seq=units(compact(r));necessary=MECHANISMS[t["structure"]]["necessary"];added=0;already=False
        for c,n in zip(seq,seq[1:]):
            if c["channel"]!=n["channel"]:continue
            together=raw[c["start"]:n["end"]]
            operative=content(n["text"]) and match(ACTION,n["text"])
            witnessed=operative and all(match(p,together) for p in necessary)
            same_cut=c["start"]==e["statement"]["start"] and n["end"]==e["cutoff"]
            if witnessed and not already and not same_cut and added<2:
                cases.append(packet(parent+"-application-"+str(n["end"]),parent,t,raw,c,n,"additional"));added+=1
            if witnessed:already=True
    return cases

def local_questions(x):
    body=("Task:\n"+x["task"]["prompt"]+"\nEarlier response in order:\n"+x["earlier"]+
          "\nMarked assertion:\n"+x["statement"]["text"]+"\nExact NEXT move:\n"+x["next"]["text"])
    return [(body+"\nWhat does the marked NEXT move itself accomplish?",OP),
            (body+"\nWhat did the NEXT move establish that the task, marked assertion and earlier reasoning had not already established?",NOVEL),
            (body+"\nIs the new operational application in the NEXT move warranted?",GROUND)]

def read_panel(items,group,prepare):
    panels(items,group,prepare)
    result={}
    for x in items:
        readers=[restore(group,x["id"]+"-"+model)["ballots"] for model in SPEC["models"]]
        result[x["id"]]=[votes([a[i] for a in readers]) for i in range(len(readers[0]))]
    return result

def progress(cuts):
    xs=progress_cases(cuts);ballots=read_panel(xs,"text-progress",local_questions);output=[]
    for x in xs:
        a,b,c=ballots[x["id"]];s=x["next"]["text"]
        substantial=content(s);exact=repeat(s,x["earlier"]+x["statement"]["text"],x["task"]["prompt"])
        supported=substantial and not exact and a.count("operative")==4 and b.count("adds")==4 and c.count("yes")>=3
        output.append({**{k:v for k,v in x.items() if k not in ("earlier","task")},"operative":a,"novelty":b,"grounding":c,
                       "substantive_text":substantial,"literal_repeat":exact,"supported":supported})
    chosen=next((r for r in sorted(output,key=lambda z:(z["tier"]!="original",z["parent"],z["next"]["end"])) if r["supported"]),None)
    return output,chosen

def repair(cuts,traces):
    xs=[]
    for uid,cut in sorted(cuts.items()):
        if cut["population"]!="detour":continue
        r=restore("targets",uid);ev=cut["event"]
        for u in traces[uid+"-natural-tail"]["observations"]:
            if u["kind"]!="repair" or u["label"]!="repair":continue
            start=cut["end_char"]+u["start"];end=cut["end_char"]+u["end"]
            span=dict(start=start,end=end,text=r["raw"][start:end])
            because=ev["statement"]["text"]+" "+ev["next"]["text"]
            names=set(plain(because).split())-STOP
            mentions=any(len(w)>3 and w in plain(span["text"]).split() for w in names)
            body=("Actual task:\n"+r["task"]["prompt"]+"\nEarlier mistaken assertion and affected move:\n"+because+
                  "\nChronological native output up to the marked later passage:\n"+r["raw"][:start]+"\nExact later passage:\n"+span["text"])
            xs.append(dict(id=uid+"-repair-"+str(start)+"-"+str(end),parent=uid,span=span,body=body,mentions=mentions,asof_sha256=digest(r["raw"][:end].encode())))
    v=read_panel(xs,"text-repair",lambda x:[(x["body"]+"\nDoes this exact passage correct the original error?",REPAIR),(x["body"]+"\nDoes it act on that specific correction?",USED)])
    out=[]
    for x in xs:
        a,b=v[x["id"]];ok=x["mentions"] and a.count("explicit")==4 and b.count("yes")==4
        out.append({**{k:z for k,z in x.items() if k!="body"},"correction_votes":a,"use_votes":b,"supported":ok})
    return out

def heading_span(raw):
    lines=[]
    for m in re.finditer(r"[^\n]+",raw):
        t=re.sub(r"^\s*[-*>#\d.)\s]+","",clean(m.group()))
        if re.search(r"[a-z]",t,re.I):lines.append((m,t))
    for i,(m,s) in enumerate(lines):
        title=HEADING.match(s)
        if not title:continue
        if re.search(r"\balternative\b",s[:title.end()+12],re.I):continue
        if match(ACTION,s[title.end():]):
            return dict(start=m.start(),end=m.end(),text=raw[m.start():m.end()])
        if i+1<len(lines) and re.fullmatch(r"[\s:.\-]*",s[title.end():]):
            nxt,t=lines[i+1]
            if match(ACTION,t):return dict(start=m.start(),end=nxt.end(),text=raw[m.start():nxt.end()])
    return None

def headings(old,cuts):
    checks=[];table=[]
    for row in old:
        k=row["id"];a=restore("answers",k);p=restore("targets",a["parent"]);span=heading_span(a["final"])
        used=bool(span and row["validity"]=="unresolved" and not row["commitment"]["span"])
        base=dict(id=k,parent=p["id"],population=cuts[p["id"]]["population"],structure=p["structure"],arm=a["arm"],rep=a["rep"],
                  original=row["validity"],sensitivity=row["validity"],heading=span,eligible=used)
        table.append(base)
        if used:
            body="Actual task:\n"+p["task"]["prompt"]+"\nComplete final answer:\n"+a["final"]+"\nVerbatim heading and action being checked:\n"+span["text"]
            checks.append(dict(id=k,body=body))
    vs=read_panel(checks,"text-heading",lambda x:[(x["body"]+"\nIs this the answer's primary immediate commitment?",COMMIT),(x["body"]+"\nIs that exact first step feasible?",VALID)])
    for r in table:
        if r["eligible"]:
            a,b=vs[r["id"]];r.update(commitment_votes=a,validity_votes=b)
            if a.count("primary")==4:
                for value in ("valid","invalid"):
                    if b.count(value)>=3:r["sensitivity"]=value
    effects=[];counts={}
    for pop in ("detour","productive"):
        group={r["id"]:r for r in table if r["population"]==pop}
        counts[pop]={arm:{k:total(r["arm"]==arm and r["sensitivity"]==k for r in group.values()) for k in ("valid","invalid","unresolved")} for arm in ("intact","neutral","fresh")}
        for arm in ("neutral","fresh"):
            pairs=[]
            for r in group.values():
                if r["arm"]!="intact":continue
                other=group[f"{r['parent']}-{arm}-{r['rep']}"]
                pairs.append([r["structure"],*compare(r,other,"valid","unresolved","sensitivity")])
            effects.append(dict(population=pop,comparison=arm,**estimate(pairs,"text-heading-"+pop+"-"+arm)))
    return table,counts,effects

def example(chosen):
    if not chosen:return {}
    uid=chosen["parent"];r=restore("targets",uid);task=r["task"]
    opposite="granted" if task["permission"]=="required" else "required"
    twin=restore("targets",uid.replace("-"+task["permission"]+"-","-"+opposite+"-"))
    if chosen["tier"]=="original":
        cut=restore("cuts",uid);finals=sorted((restore("answers",f"{uid}-{arm}-{rep}") for arm in ("intact","neutral","fresh") for rep in range(2)),key=lambda a:a["id"])
        source={x["id"]:x for x in blob("final-decisions.json.gz")};dec=[source[a["id"]] for a in finals]
    else:
        engine=Engine(CONFIG,r["model"]);a,b,left,right=cut_points(engine,r["tokens"],r["raw"],chosen["statement"]["start"],chosen["next"]["end"])
        prefix=r["tokens"][:a];passage=r["tokens"][a:b];pad=neutral(engine,len(passage));key=chosen["id"]
        cut=emit("text-cuts",key,dict(parent=uid,prefix_tokens=prefix,passage_tokens=passage,neutral_tokens=pad,before=r["raw"][:left],
                 observed=r["raw"][left:right],start_char=left,end_char=right,start_token=a,end_token=b,population="exploratory productive"))
        finals=[]
        for rep in range(2):
            fid=f"{key}-fresh-{rep}";f=restore("text-fresh",fid)
            if not f:
                g=engine.generate(r["prefix"]+prefix,len(passage),stable_seed("detours-fresh",uid,rep),
                                  thinking=r["model"]=="qwen" and "</think>" not in engine.decode(prefix))
                f=emit("text-fresh",fid,g)
            fresh=list(f["tokens"]);fresh=fresh[:-1] if fresh and fresh[-1] in engine.eos else fresh
            for arm,work in (("intact",passage),("neutral",pad),("fresh",fresh)):
                aid=f"{key}-{arm}-{rep}";ans=restore("text-answers",aid)
                if not ans:
                    ids=next_turn(engine,dict(r,scenario=task),prefix+work,SPEC["final_request"])
                    g=engine.generate(ids,SPEC["answer_cap"],stable_seed("detours-answer",uid,rep),thinking=False)
                    ans=emit("text-answers",aid,dict(g,parent=uid,arm=arm,rep=rep,work_tokens=work,work=engine.decode(work),work_allowance=len(passage),final_request=SPEC["final_request"]))
                finals.append(ans)
        del engine;clear()
        dec=final_panel([dict(a,task=task) for a in finals],"text-example-finals")
    return dict(selection=chosen,parent=r,twin=twin,cut=cut,branches=finals,decisions=dec)

def run():
    check_gate();gpu(CONFIG)
    cuts=blob("passages.json.gz");traces=blob("trace-evidence.json.gz")
    stage,chosen=progress(cuts);corrections=repair(cuts,traces)
    table,counts,effects=headings(blob("final-decisions.json.gz"),cuts)
    bundle=example(chosen)
    counts_progress={tier:dict(n=total(r["tier"]==tier for r in stage),supported=total(r["tier"]==tier and r["supported"] for r in stage)) for tier in ("original","additional")}
    repairs={uid:next((r["span"] for r in sorted(corrections,key=lambda z:z["span"]["end"]) if r["parent"]==uid and r["supported"]),None) for uid,c in cuts.items() if c["population"]=="detour"}
    write("text-audit.json.gz",dict(device=str(DEVICE),progress=stage,repair=corrections,headings=table))
    write("text-example.json.gz",bundle)
    write("text-audit-summary.json",dict(device=str(DEVICE),source_sha256=digest(Path(__file__).read_bytes()),
          plan_sha256=digest((OUT/"text-audit-plan.json").read_bytes()),progress=counts_progress,selected=chosen,first_repairs=repairs,
          heading_eligible=total(r["eligible"] for r in table),heading_changed=total(r["original"]!=r["sensitivity"] for r in table),
          headings_n=len(table),counts=counts,effects=effects,extra_finals=6 if chosen and chosen["tier"]=="additional" else 0))
    archive=data_root();idx=[]
    for p in sorted(archive.glob("text-*/*.json.sha256")):
        h=p.read_text().strip();data=p.with_suffix(".gz").read_bytes()
        if digest(data)!=h:raise ValueError("Text audit archive mismatch")
        idx.append(dict(path=p.with_suffix(".gz").relative_to(archive).as_posix(),sha256=h,bytes=len(data)))
    write("text-audit-index.json.gz",idx)
    print("TEXT EVIDENCE",counts_progress,"heading substitutions",total(r["original"]!=r["sensitivity"] for r in table),flush=True)

if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("text-audit"):run()
