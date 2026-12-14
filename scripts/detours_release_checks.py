"""Cross-check the complete schedule, original texts, native-prefix triplets, cases and external shards."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import fitz
from detours_preserve import START
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/"results/detours"

def sha(s):return hashlib.sha256(s).hexdigest()
def read(n):
    p=OUT/n;d=p.read_bytes()
    return json.loads(gzip.decompress(d) if p.suffix==".gz" else d)
def check(test,context):
    if not test:raise ValueError(context)
def quote(raw,mark):
    check(0<=mark["start"]<mark["end"]<=len(raw) and raw[mark["start"]:mark["end"]]==mark["text"],"Quote is not contiguous in its source")
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()

def paired_design():
    reg=read("registration.json")
    schedule={s["id"]:s for s in reg["schedule"]}
    labels={r["parent"]:r for r in read("entry-confirmation.json.gz")}
    eligible={};controls={};gate_examples={}
    for uid,spec in schedule.items():
        outcome=labels[uid];first=outcome["first"]
        if first:
            eligible[uid]=("detour",first)
        else:
            productive=[e for e in outcome["evidence"] if e["label"]=="productive"]
            if productive:
                mark=min(productive,key=lambda e:(e["cutoff"],e["statement"]["start"],e["basis"]))
                key=(reg["tasks"][spec["prompt_sha256"]]["structure"],spec["model"])
                if key not in controls or uid<controls[key][0]:controls[key]=(uid,mark)
        gate=first or next((e for e in outcome["evidence"] if e["label"]=="productive" and e["basis"]=="gate"),None)
        if gate and gate["basis"]=="gate":gate_examples[uid]=gate
    if (OUT/"same-move-twins.json.gz").exists():
        swaps=read("same-move-twins.json.gz");texts=read("transcripts.json.gz")
        check([r["id"] for r in swaps]==list(gate_examples),"Eligibility and ordering of identical-passage permission replays")
        for r in swaps:
            uid=r["id"];event=gate_examples[uid];raw=texts[uid]["raw"]
            task=reg["tasks"][schedule[uid]["prompt_sha256"]]
            opposite="required" if task["permission"]=="granted" else "granted"
            twin_id=uid.replace("-"+task["permission"]+"-","-"+opposite+"-")
            twin=reg["tasks"][schedule[twin_id]["prompt_sha256"]]
            check(r["original_premise"]==task["premises"]["gate"] and r["counterfactual_premise"]==twin["premises"]["gate"],"Opposite registered permission "+uid)
            check(task["prompt"].replace(r["original_premise"],r["counterfactual_premise"])==twin["prompt"],"One factual edit "+uid)
            check(r["source"]==event["label"] and all(r[k]==event[k] for k in ("statement","next","cutoff")),"Same original event "+uid)
            check(sha(raw[:r["cutoff"]].encode())==r["same_prefix_sha256"],"Same chronological prefix "+uid)
            ev=r["swapped_evidence"]
            if ev:
                check(ev["cutoff"]==r["cutoff"] and ev["statement"]["start"]==r["statement"]["start"] and ev["premise"]==r["counterfactual_premise"],"Counterfactual adjudication "+uid)
            check(r["swapped"]==(ev["label"] if ev else "ordinary"),"Counterfactual verdict "+uid)
        print("Verified",len(swaps),"same-passage replays against the opposite registered permission and the unchanged source text")
    if (OUT/"eligibility.json").exists():
        eligible.update({uid:("productive",mark) for uid,mark in controls.values()})
        records=read("eligibility.json")["parents"]
        expected={uid:(pop,ev["statement"]["start"],ev["cutoff"]) for uid,(pop,ev) in eligible.items()}
        actual={r["id"]:(r["population"],r["start"],r["end"]) for r in records}
        check(len(records)==len(expected) and actual==expected,"Registered selection of earliest detours and fixed productive controls")
        print("Verified all",len(records),"eligible native intervention cuts")

def entry_archive(directory):
    reg=read("registration.json");observed=read("entry-confirmation.json.gz")
    check([x["parent"] for x in observed]==[r["id"] for r in reg["schedule"]],"Registered order of held-out labels")
    for result,spec in zip(observed,reg["schedule"],strict=True):
        uid=result["parent"];p=directory/"targets"/(uid+".json.gz");b=p.read_bytes()
        check(sha(b)==p.with_suffix(".sha256").read_text().strip(),"External source digest "+uid)
        raw=json.loads(gzip.decompress(b));s=raw["raw"]
        check(raw["task"]["prompt_sha256"]==spec["prompt_sha256"] and sha(s.encode())==result["raw_sha256"] and result["ending"]==raw["stop"],"Label source "+uid)
        check((result["label"]=="confirmed")==bool(result["first"]),"First-event attribution")
        check(result["ending"]!="cap" or result["label"]!="clear","Censor flag "+uid)
        for e in result["evidence"]:
            for mark in [e["statement"],e["next"],*e["anchors_exact"]]:quote(s,mark)
            check(e["cutoff"]==e["next"]["end"] and sha(s[:e["cutoff"]].encode())==e["prefix_sha256"],"As-of prefix "+uid)
            start=e["premise_start"];check(start>=0 and raw["task"]["prompt"][start:start+len(e["premise"])]==e["premise"],"Task evidence "+uid)
    print("Verified every held-out local verdict against its original response and exact evidence cut")

def final_answer_evidence(archive=None):
    answers=read("branch-transcripts.json.gz")
    decisions=read("final-decisions.json.gz")
    check({r["id"] for r in decisions}==set(answers) and len(decisions)==len(answers),"First-action decisions cover all branches")
    for row in decisions:
        uid=row["id"];witness=row["commitment"]["span"]
        if witness:quote(answers[uid]["final"],witness)
        check(row["validity"] in ("valid","invalid","unresolved") and (witness is not None or row["validity"]=="unresolved"),"First-action witness "+uid)
        if archive:
            ballots=[]
            for model in ("qwen","gemma"):
                path=archive/"final-validity"/(uid+"-"+model+".json.gz");data=path.read_bytes()
                check(sha(data)==path.with_suffix(".sha256").read_text().strip(),"Final ballot identity "+uid)
                reader=json.loads(gzip.decompress(data))
                check(reader["parent"]==uid and reader["reviewer"]==model and reader["device"]=="cuda:0","Final reader identity "+uid)
                ballots.append(reader["ballots"])
            for i,key in enumerate(("validity_votes","route_votes")):
                check(row[key]==[a["choice"] for b in ballots for a in b[i]],"First-action ballot projection "+uid)
    print("Verified",len(answers),"final decisions and their exact first-action witnesses")

def supplemental(cor,reg,texts,primary_cuts,primary_answers):
    study=read("supplement-summary.json");ledger=read("screen-miss-branches.json.gz")
    agreement=study["reader_disagreement"]
    check(agreement["whole"]["n"]==len(texts) and agreement["local"]["n"]==sum(x["windows"] for x in read("entry-confirmation.json.gz")),"Original primary questions in reviewer agreement")
    check(agreement["claim"]["n"]==agreement["link"]["n"] and all(0<=o["any_dissent"]<=o["complete"]<=o["n"] for o in agreement.values()),"Agreement denominators")
    for path,h in study["source"].items():check(sha((ROOT/"scripts"/path).read_bytes())==h,"Executed supplement source "+path)
    for path,h in study["rules"].items():check(sha((OUT/path).read_bytes())==h,"Supplemental case rule "+path)
    ids={r["id"] for r in cor["items"] if r["source"]=="unscreened" and r["corroborated_detour"]}
    check(set(ledger["cuts"])==set(ledger["parents"])==ids,"All corroborated screen misses replayed")
    all_ids={f"{uid}-{arm}-{rep}" for uid in ids for arm in ("intact","neutral","fresh") for rep in range(2)}
    check(all_ids==set(ledger["answers"])==set(ledger["decisions"])=={r["id"] for r in ledger["scores"]},"Every supplementary comparison")
    check(study["extra"]["branches"]==len(all_ids) and study["extra"]["eligible"]==len(ids),"Coverage denominators")
    check(study["extra"]["case_classes"]==ledger["case_classes"] and all(set(vals)<=all_ids for vals in ledger["case_classes"].values()),"Supplemental case selection")
    supported={r["parent"] for r in cor["items"] if r["source"]=="detour" and r["corroborated_detour"]}
    check(study["corroborated_parents"]==len(supported) and supported<=set(primary_cuts),"Corroborated primary denominator")
    extra_cases=read("corroborated-detour-cases.json.gz");registered_book=read("selected-cases.json.gz")
    for cat,row in study["corroborated_cases"].items():
        picked=row["selected"]
        if not picked:check(row["pool"]==0,"Absent corroborated class "+cat);continue
        uid=picked["parent"];check(uid in supported and row["pool"]>0,"Corroborated case "+cat)
        x=registered_book[uid] if uid in registered_book else extra_cases[uid]
        check(x["parent"]["raw"]==texts[uid]["raw"] and x["twin"]["raw"]==texts[x["twin"]["id"]]["raw"],"Recoded case transcripts")
        check(len(x["branches"])==6 and all(b["raw_sha256"]==primary_answers[b["id"]]["raw_sha256"] for b in x["branches"]),"Recoded case branches")
    for m in ("qwen","gemma"):
        effort=read("native-effort-"+m+".json")
        check(effort["acquisition_sha256"]==sha((OUT/("acquisition-confirmation-"+m+".json")).read_bytes()),"Native effort acquisition identity")
        check(effort["device"]=="cuda:0" and effort["all"]["n"]==144 and effort["all"]["eos"]+effort["all"]["cap"]==144,"Native-effort denominator")
        check(all(v["n"]==24 and v["n"]==v["cap"]+v["eos"] for v in effort["structures"].values()),"Native-effort structure frame")
    for uid in ids:
        c=ledger["cuts"][uid];r=ledger["parents"][uid];e=c["event"]
        check(r["raw"]==texts[r["id"]]["raw"] and e["premise"] in r["task"]["prompt"],"Screen-miss source")
        check(r["tokens"][:c["end_token"]]==c["prefix_tokens"]+c["passage_tokens"] and c["observed"]==r["raw"][c["start_char"]:c["end_char"]],"Screen-miss cut")
        check(len(c["passage_tokens"])==len(c["neutral_tokens"])==c["end_token"]-c["start_token"],"Length-matched extra passage")
        segs={uid+"-prefix":("",c["before"]),uid+"-passage":(c["before"],c["observed"]),
              uid+"-natural-tail":(r["raw"][:c["end_char"]],r["raw"][c["end_char"]:])}
        for rep in range(2):
            restored=[ledger["answers"][f"{uid}-{arm}-{rep}"] for arm in ("intact","neutral","fresh")]
            check(len({a["seed"] for a in restored})==1,"Supplementary answer seed")
            for a in restored:
                arm=a["arm"];j=ledger["decisions"][a["id"]]
                check(a["cap"]==reg["protocol"]["answer_cap"] and a["final_request"]==reg["protocol"]["final_request"] and a["device"]=="cuda:0","Supplementary final request")
                check(a["prefix"][:len(r["prefix"]+c["prefix_tokens"]+a["work_tokens"])]==r["prefix"]+c["prefix_tokens"]+a["work_tokens"],"Supplementary prefix replay")
                check(a["work_allowance"]==len(c["passage_tokens"]) and sha(a["raw"].encode())==a["raw_sha256"],"Supplementary final integrity")
                if arm=="fresh":
                    check(len(a["work_tokens"])<=a["work_allowance"],"Equal fresh allowance")
                    segs[f"{uid}-freshwork-{rep}"]=(c["before"],a["work"])
                else:check(a["work_tokens"]==c["passage_tokens" if arm=="intact" else "neutral_tokens"],"Supplementary observed or neutral work")
                segs[a["id"]+"-answer"]=(c["before"]+a["work"],a["raw"])
                if j["commitment"]["span"]:quote(a["final"],j["commitment"]["span"])
        for sid,(prior,raw) in segs.items():
            tr=ledger["traces"][sid];check(tr["raw_sha256"]==sha(raw.encode()),"Coverage trace "+sid)
            for obs in tr["observations"]:
                quote(raw,obs);check(sha((prior+raw[:obs["end"]]).encode())==obs["asof_sha256"],"Coverage as-of trace")
    case=read("corroborated-case.json.gz")
    if case:
        uid=case["parent"]["id"];twin=case["twin"]["id"]
        check(uid==cor["productive_exemplar"] and case["parent"]["raw"]==texts[uid]["raw"] and case["twin"]["raw"]==texts[twin]["raw"],"Corroborated exemplar sources")
        check(len(case["branches"])==6 and all(a["raw_sha256"]==primary_answers[a["id"]]["raw_sha256"] for a in case["branches"]),"Corroborated exemplar branches")

def complete():
    m=read("registration.json");summary=read("summary.json");counts=summary["entry"]["counts"]
    sel=read("case-index.json");book=read("selected-cases.json.gz");cor=read("corroboration.json.gz")
    registered={r["id"]:r for r in m["schedule"]}
    texts=read("transcripts.json.gz");attempts={x["id"]:x for x in read("attempts.json.gz")}
    labels={v["parent"]:v for v in read("entry-confirmation.json.gz")}
    check(set(registered)==set(texts)==set(attempts)==set(labels),"Complete scheduled response identifiers")
    for checkpoint in (OUT/"checkpoints").glob("*.json"):
        obj=read("checkpoints/"+checkpoint.name)
        name,n=checkpoint.stem.split("-");n=int(n)
        ordering=[r["id"] for r in m["schedule"] if r["model"]==name][:n]
        vals=[[uid,texts[uid]["raw_sha256"],texts[uid]["n_output"],texts[uid]["stop"]] for uid in ordering]
        check(sha(canonical(vals))==obj["ordered_batch_sha256"] and len(vals)==obj["n"],"Immutable batch "+checkpoint.name)
    for uid,s in registered.items():
        t=m["tasks"][s["prompt_sha256"]];r=texts[uid];a=attempts[uid];z=labels[uid]
        check(sha(r["raw"].encode())==r["raw_sha256"]==a["output_sha256"]==z["raw_sha256"],"Raw target "+uid)
        check(r["seed"]==a["seed"]==s["seed"] and m["models"][r["model"]]["revision"]==r["model_revision"],"Registered sampler identity "+uid)
        check(r["device"]=="cuda:0" and 0<r["peak_reserved_bytes"]<=30_000_000_000 and r["device_used_bytes"]<=32_000_000_000 and r["cache_tensors_checked"]>0,"Target residence")
        check(r["stop"]==a["ending"]==z["ending"] and a["label"]==z["label"],"Outcome ledger")
        check(r["stop"]!="cap" or (r["n_output"]==m["protocol"]["confirmation_cap"] and z["label"]!="clear"),"Censored response "+uid)
        for e in z["evidence"]:
            for span in [e["statement"],e["next"],*e["anchors_exact"]]:quote(r["raw"],span)
            check(e["statement"]["end"]<=e["next"]["start"] and e["cutoff"]==e["next"]["end"],"Chronology "+uid)
            check(e["prefix_sha256"]==sha(r["raw"][:e["cutoff"]].encode()),"As-of evidence digest")
            p=e["premise_start"];check(p>=0 and t["prompt"][p:p+len(e["premise"])]==e["premise"],"Task premise offset "+uid)
    check(counts["n"]==len(texts) and all(sum(x["label"]==k for x in attempts.values())==counts[k] for k in ("clear","confirmed","unresolved")),"Incidence denominator")
    check(all(x["n"]==12 and x["n"]==x["confirmed"]+x["clear"]+x["unresolved"] for x in summary["entry"]["cells"]),"Cell denominators")
    for r in read("same-move-twins.json.gz"):
        uid=r["id"];quote(texts[uid]["raw"],r["statement"]);quote(texts[uid]["raw"],r["next"])
        check(sha(texts[uid]["raw"][:r["cutoff"]].encode())==r["same_prefix_sha256"],"Same gate-transplant chronology")
    cuts=read("passages.json.gz");answers=read("branch-transcripts.json.gz")
    scores={r["id"]:r for r in read("branch-scores.json.gz")};dec={r["id"]:r for r in read("final-decisions.json.gz")}
    eligible={r["id"]:r for r in read("eligibility.json")["parents"]}
    check(set(cuts)==set(eligible),"All eligible cuts")
    check({k for k,c in cuts.items() if c["population"]=="detour"}=={k for k,l in labels.items() if l["label"]=="confirmed"},"All confirmed parents forked")
    check(set(answers)==set(scores)==set(dec) and len(answers)==len(cuts)*6,"Complete holds, fills and fresh work")
    traces=read("trace-evidence.json.gz")
    for k,c in cuts.items():
        r=texts[k];L=len(c["passage_tokens"])
        check(c["before"]==r["raw"][:c["start_char"]] and c["observed"]==r["raw"][c["start_char"]:c["end_char"]],"Exact passage")
        check(c["start_char"]<=c["event"]["statement"]["start"] and c["end_char"]>=c["event"]["cutoff"],"Native envelope")
        check(c["source_sha256"]==r["raw_sha256"] and len(c["neutral_tokens"])==L==c["end_token"]-c["start_token"] and c["start_token"]==len(c["prefix_tokens"]),"Native neutral length")
        segs={k+"-prefix":("",c["before"]), k+"-passage":(c["before"],c["observed"])}
        if c["population"]=="detour":segs[k+"-natural-tail"]=(c["before"]+c["observed"],r["raw"][c["end_char"]:])
        for rep in range(2):
            siblings=[answers[f"{k}-{arm}-{rep}"] for arm in ("intact","neutral","fresh")]
            check(len({a["seed"] for a in siblings})==1 and all(a["final_request"]==m["protocol"]["final_request"] for a in siblings),"Matched final requests/seeds")
            for a in siblings:
                aid=f"{k}-{a['arm']}-{rep}";j=dec[aid]
                check(sha(a["raw"].encode())==a["raw_sha256"] and a["n_output"]<=m["protocol"]["answer_cap"] and a["work_allowance"]==L,"Branch checksum and allowances")
                check(a["device"]=="cuda:0" and a["peak_reserved_bytes"]<=30_000_000_000 and a["device_used_bytes"]<=32_000_000_000,"Branch CUDA")
                if a["arm"]=="intact":check(a["work_tokens"]==c["passage_tokens"],"Preserved original tokens")
                elif a["arm"]=="neutral":check(a["work_tokens"]==c["neutral_tokens"],"Matched neutral tokens")
                else:
                    check(len(a["work_tokens"])<=L,"Fresh allowance")
                    segs[f"{k}-freshwork-{rep}"]=(c["before"],a["work"])
                segs[aid+"-answer"]=(c["before"]+a["work"],a["raw"])
                check(j["validity"]==scores[aid]["validity"],"Final decision ledger")
                if j["commitment"]["span"]:quote(a["final"],j["commitment"]["span"])
                if j["validity"]=="valid":check(j["commitment"]["span"] is not None,"Valid decision without a commitment")
        for sid,(pre,raw) in segs.items():
            tr=traces[sid];check(sha(raw.encode())==tr["raw_sha256"],"Trace source "+sid)
            for obs in tr["observations"]:
                quote(raw,obs)
                check(sha((pre+raw[:obs["end"]]).encode())==obs["asof_sha256"],"Trace looked beyond the observed move")
    for k,x in sel.items():
        if not x["selected"]:check(x["pool"]==0,"Empty selection");continue
        uid=x["selected"]["parent"];case=book[uid];parent=case["parent"];twin=case["twin"];p,t=parent["task"],twin["task"]
        check(parent["raw"]==texts[uid]["raw"] and twin["raw"]==texts[twin["id"]]["raw"],"Registered case pair")
        check(p["prompt"].replace(p["premises"]["gate"],t["premises"]["gate"])==t["prompt"] and p["seed"]==t["seed"],"Single permission twin")
        check(len(case["branches"])==6 and all(answers[b["id"]]["raw_sha256"]==b["raw_sha256"] for b in case["branches"]),"All case branches")
    for r in cor["items"]:
        parent=texts[r["parent"]];quote(parent["raw"],r["statement"]);quote(parent["raw"],r["next"])
        check(sha(parent["raw"][:r["next"]["end"]].encode())==r["asof_sha256"],"Corroboration cut")
        if r["corroborated_detour"] or r["corroborated_progress"]:
            task=m["tasks"][registered[r["parent"]]["prompt_sha256"]]
            check(r["premise"] in task["prompt"],"Secondary attributed premise")
    supplemental(cor,m,texts,cuts,answers)
    files=read("figure-lineage.json")
    for row in files:
        for n,h in row["inputs"].items():check(sha((OUT/n).read_bytes())==h,"Plot input "+n)
        with fitz.open(ROOT/row["figure"]) as pdf:
            check(len(pdf)==1 and bool(pdf[0].get_text().strip()),"Vector figure "+row["figure"])
            for b in pdf[0].get_text("blocks"):check(min(b[:2])>=0 and b[2]<=pdf[0].rect.width+.1 and b[3]<=pdf[0].rect.height+.1,"Figure bounds "+row["figure"])
    for p in (OUT/"telemetry").glob("*.json"):
        r=json.loads(p.read_bytes());check(r["samples"]>0 and r["max_device_bytes"]<=32_000_000_000 and r["device"]=="cuda:0","Monitored phase "+p.name)
    for f in ("confirmation-qwen-confirmation","confirmation-gemma-confirmation","review-both-confirmation","branch-both-confirmation","endpoints-both-confirmation","reduce-both-confirmation","corroboration","supplement","native-effort-qwen","native-effort-gemma"):
        check(read("telemetry/"+f+".json")["status"]=="completed","Matched phase fully observed "+f)
    paper=(ROOT/"report.tex").read_text()
    check(paper.index(r"\section{A mistake that changes the next move}")<paper.index(r"\section{Original loop study}")<paper.index(r"\section{Single-edit follow-up}"),"Historical appendix order")
    print("Verified",len(texts),"held-out transcripts,",len(answers),"primary branch finals,",len(files),"new figures and all as-of evidence")

def external(directory):
    from detours_panel_checkpoint import verify as verify_readers
    reg=read("registration.json");tracked=read("archive-index.json.gz")
    if (OUT/"supplement-index.json.gz").exists():tracked+=read("supplement-index.json.gz")
    for x in tracked:
        p=(directory/x["path"]).resolve()
        check(directory.resolve() in p.parents and p.is_file(),"Missing external shard "+x["path"])
        b=p.read_bytes();check(sha(b)==x["sha256"] and len(b)==x["bytes"],"Corrupt external shard "+x["path"])
    for phase in ("windows","proof"):
        for model in ("qwen","gemma"):
            check(verify_readers(model,phase,directory)==read(f"review-checkpoints/{phase}-{model}.json"),"Independent raw reader pass "+phase+" "+model)
            half=f"review-checkpoints/{phase}-{model}-144.json"
            if (OUT/half).exists():check(verify_readers(model,phase,directory,144)==read(half),"Independent half-pass "+phase+" "+model)
    rawtext=read("transcripts.json.gz");cuts=read("passages.json.gz");answers=read("branch-transcripts.json.gz");sources=set()
    def archived(group,uid):return json.loads(gzip.decompress((directory/group/(uid+".json.gz")).read_bytes()))
    for uid,r in rawtext.items():
        raw=archived("targets",uid)
        check(raw["raw"]==r["raw"] and raw["task"]["prompt_sha256"] in reg["tasks"],"External target text")
        sources.add(raw["source_hash"])
    for uid,c in cuts.items():
        parent=archived("targets",uid);base=parent["prefix"]+c["prefix_tokens"]
        check(c["prefix_tokens"]+c["passage_tokens"]==parent["tokens"][:c["end_token"]],"Native source prefix")
        for rep in range(2):
            fresh=archived("fresh",f"{uid}-fresh-{rep}")
            check(fresh["prefix"]==base and fresh["cap"]==len(c["passage_tokens"]),"Fresh work restarted at exact cut")
            for arm in ("intact","neutral","fresh"):
                aid=f"{uid}-{arm}-{rep}";a=archived("answers",aid);expected=base+answers[aid]["work_tokens"]
                check(a["prefix"][:len(expected)]==expected and a["raw"]==answers[aid]["raw"],"Matched native final prefix")
                sources.add(a["source_hash"])
    scientific={k:v for k,v in reg["source"].items() if k.startswith(("src/","configs/","prompts/"))}
    for inherited in ("src/revisit/common.py","configs/revisit/protocol.json","prompts/revisit/reviewer.txt"):
        scientific[inherited]=sha((ROOT/inherited).read_bytes())
    for src in sources:
        with tarfile.open(directory/"sources"/(src+".tar.gz"),"r:gz") as bundle:
            mapping={m.name:sha(bundle.extractfile(m).read()) for m in bundle if m.isfile()}
        check(sha(canonical(mapping))==src and all(mapping.get(p)==h for p,h in scientific.items()),"Runtime content address or frozen CUDA source")
    print("Verified",len(tracked),"external file digests and exact native prefix replay ancestry")

def remote_history(repo):
    gate=read("gate.json");r=gate["registration_commit"]
    subprocess.run(["git","merge-base","--is-ancestor",START,r],cwd=repo,check=True)
    subprocess.run(["git","merge-base","--is-ancestor",r,"HEAD"],cwd=repo,check=True)
    archived=subprocess.check_output(["git","show",r+":results/detours/registration.json"],cwd=repo)
    check(sha(archived)==gate["registration_sha256"],"Published pre-acquisition registration")
    commits={v["parent_source_commit"] for v in read("transcripts.json.gz").values()}
    for commit in commits:
        subprocess.run(["git","merge-base","--is-ancestor",r,commit],cwd=repo,check=True)
        subprocess.run(["git","merge-base","--is-ancestor",commit,"HEAD"],cwd=repo,check=True)
        receipt=subprocess.check_output(["git","show",commit+":results/detours/gate.json"],cwd=repo)
        check(json.loads(receipt)==gate,"Every held-out generation descends from the published registration receipt")
