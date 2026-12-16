"""Verify the compact control release, raw archive receipts, and every quoted review span."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import fitz
from control_replay_preserve import BASE, ROOT, check
sys.path.insert(0,str(ROOT/"src"))
from priority_study.design import ENDPOINTS, canonical, read as external, roster, seed, terms
from priority_study.scoring import printed

OUT=ROOT/"results/control_replay"

def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return external(OUT/n)
def require(value,context):
    if not value:raise ValueError(context)
def source_files(archive):
    with tarfile.open(fileobj=io.BytesIO(archive),mode="r:*") as t:
        return {m.name:sha(t.extractfile(m).read()) for m in t if m.isfile()}
def archive_index(folder, profiles=("quick","full")):
    result={}
    for profile in profiles:
        root=folder/profile;result[profile]={}
        for keyfile in sorted(root.glob("*/*.json.sha256")):
            raw=keyfile.with_suffix(".gz");data=raw.read_bytes()
            h=sha(data);require(h==keyfile.read_text().strip(),str(raw))
            r=json.loads(gzip.decompress(data));k=raw.relative_to(root).as_posix()
            require(k==r["group"]+"/"+r["id"]+".json.gz","Shard identity "+k)
            result[profile][k]=[h,r["source_hash"],r["parent_source_commit"]]
        for path in sorted((root/"sources").glob("*.tar.gz")):
            content=path.read_bytes();files=source_files(content)
            require(sha(canonical(files))==path.name.split(".")[0],"Runtime source fingerprint")
            result[profile][path.relative_to(root).as_posix()]=[sha(content)]
    return result

def verify(repo=None,archive=None,record=False):
    check(repo)
    z=read("summary.json");r=z["recurrence"];p=z["priority"]
    require(r["paired_effects"] is None and r["second_round_histories"] is None,"Unmeasured conditions")
    generation=z["generation_commit"];analysis=z["analysis_commit"]
    if repo:
        for start,end in ((BASE,"1b662c0"),("1b662c0",generation),(generation,analysis),(analysis,"HEAD")):
            subprocess.run(["git","merge-base","--is-ancestor",start,end],cwd=repo,check=True)
    telems={q.stem:json.loads(q.read_bytes()) for q in (OUT/"telemetry").glob("*.json")}
    reading=read("reading-checks.json")
    require(set(telems)=={"quick-recurrence","quick-score","full-recurrence","full-score","full-priority","full-review-qwen","full-review-gemma","full-reduce","full-reading-checks"},"Stage coverage")
    for name,t in telems.items():
        require(t["status"]=="complete" and t["gpu"] and t["samples"]>0 and 0<t["peak_device_bytes"]<=32_000_000_000 and
                t["device"]=="cuda:0" and t["generation_source"]==generation and t["source"] in (generation,analysis,reading["source"]),"Device receipt "+name)
    if archive and record:
        data=canonical(archive_index(archive))
        (OUT/"archive-index.json.gz").write_bytes(gzip.compress(data,mtime=0))
    idx=read("archive-index.json.gz")
    mid=read("midrun-receipt.json");parents=set(mid["histories"]);partial={}
    for key,value in idx["full"].items():
        group,name=key.split("/",1);uid=name.removesuffix(".json.gz")
        if group=="priority" or (group=="histories" and uid in parents) or (group=="continuations" and uid.rsplit("-c",1)[0] in parents):
            partial[key]=value[0]
    require(len(parents)==36 and mid["priority_endpoints"]==4032 and mid["raw_records"]==len(partial)
            and sha(canonical(partial))==mid["sorted_path_and_compressed_sha256_digest"],"Earlier immutable raw checkpoint")
    if archive:require(idx==archive_index(archive),"External archive hashes")
    if archive and repo:
        source_pairs={(v[2],v[1]) for group in idx.values() for v in group.values() if len(v)==3}
        for commit,key in source_pairs:
            blob=subprocess.check_output(["git","archive",commit,"--","src","configs","prompts"],cwd=repo)
            require(sha(canonical(source_files(blob)))==key,"Committed source differs from runtime "+commit)
    def raw(profile,group,k):
        key=group+"/"+k+".json.gz"
        require(key in idx[profile],"Missing registered shard "+key)
        if not archive:return None
        return external(archive/profile/key)
    hist={profile:read(profile+"-histories.json.gz") for profile in ("quick","full")}
    counts={}
    for profile,rows in hist.items():
        score=read(profile+"-scores.json.gz");sm={v["id"]:v for v in score}
        require(len(rows)==(8 if profile=="quick" else 72),"History frame")
        ids=[];counts[profile]=len(rows)
        for h in rows:
            seedrow=raw(profile,"histories",h["id"])
            if seedrow:require(sha(seedrow["raw"].encode())==h["raw_sha256"],"Seed raw text")
            require(len(h["missing"])+len(h["cuts"])==(1 if profile=="quick" else 2),"Missing cut ledger")
            for c in h["cuts"]:
                k=c["id"];ids.append(k);v=sm[k];tail=raw(profile,"continuations",k)
                require(v["parent"]==h["id"] and v["depth"]==c["depth"] and v["cut"]==c["cut"],"Cut mapping")
                require(v["terminal_alarm"]==(v["stop"]=="cap" and any(a["at"]>=v["n_moves"]-4 for a in v["alarms"])),"Tail endpoint")
                if tail:require(sha(tail["combined"].encode())==v["raw_sha256"] and sha(tail["raw"].encode())==v["gen_sha256"] and
                                v["prefix_sha"]==sha(canonical(seedrow["prefix"]+seedrow["tokens"][:c["cut"]])),"Continuation hash")
        require(len(ids)==len(set(ids))==len(sm) and set(ids)==set(sm),"Full cut coverage")
        counts[profile]+=len(ids)
    original=read("historical-scores.json.gz")
    require(len(original)==len({x["id"] for x in original})==72,"Historical cohort")
    import csv
    with (ROOT/"results/metrics/trials.csv").open() as f:ledger={v["id"]:v for v in csv.DictReader(f)}
    for x in original:require(x["raw_sha256"]==ledger[x["id"]]["raw_sha256"],"Historical raw text")
    plan=read("review-assignment.json");ctx=read("review-contexts.json.gz");judged=read("adjudication.json.gz")
    scores={x["id"]:x for x in read("recurrence-outcomes.json.gz")}
    panes=[read("review-"+m+".json.gz") for m in ("qwen","gemma")]
    require(set(plan)==set(ctx)==set(judged)==set(panes[0])==set(panes[1]),"Blind panel coverage")
    require(all(k in plan for k,x in scores.items() if x["alarms"]),"Missing positive audit")
    for k,windows in plan.items():
        rr=ctx[k];require(sha(rr["raw"].encode())==scores[k]["raw_sha256"],"Audited text")
        for model,pp in zip(("qwen","gemma"),panes):
            b=raw("full","review",k+"-"+model)
            if b:require(pp[k]["votes"]==b["votes"],"Published ballots differ")
        for ix in windows:
            vv=[v for panel in panes for v in panel[k]["votes"][ix]]
            require(len(vv)==4,"Four blind votes")
            ls=[]
            for v in vv:
                span=v["evidence"]
                if span:require(rr["raw"][span["start"]:span["end"]]==span["text"],"Evidence span changed")
                ls.append(v["label"]["choice"] if span else "unclear")
            label="no opportunity" if int(ix)<2 else ls[0] if len(set(ls))==1 and ls[0]!="unclear" else "unresolved"
            require(judged[k][ix]==label,"Four-way verdict")
    require(sum(v["terminal_verified"] for v in scores.values())==r["full"]["verified_terminal"]["hits"],"Confirmed stalls")
    require(len(reading["terminal"])==r["full"]["tail_alarm"]["hits"] and reading["terminal_counts"]["verified"]==r["full"]["verified_terminal"]["hits"],"Terminal paired windows")
    ends=read("priority-endpoints.json.gz");old=external(ROOT/"results/priority/endpoints-heldout-qwen.json.gz")
    native=external(ROOT/"results/priority/native-heldout-qwen.json.gz")
    notes=roster("heldout");assigned={v["id"]:v for v in read("priority-assigned.json.gz")}
    require(len(ends)==len(old)==4032 and set(old)==set(ends) and len(assigned)==168,"Priority coverage")
    for k,x in ends.items():
        o=old[k];ep=o["endpoint"];n=notes[o["source"]];names=terms(n)["names"];arch=o["record"]
        h=native["histories"][k.rsplit("-",1)[0]]+[o["tail"]];ids=[t for s in h for t in native["parts"][s]["ids"]]
        require(x["prefix_sha"]==arch["prefix_sha"]==sha(canonical(ids)) and seed("endpoint",n["id"],ep)==x["seed"]==arch["seed"],"Changed archive prefix or seed")
        require(printed(x["final"],names,ep)==x["printed"] and printed(arch["final"],names,ep)==x["archived_printed"] and arch["raw_sha256"]==x["archived_raw_sha256"],"Printed output")
        require(x["device"]=="cuda:0" and x["cache_tensors_checked"]>0 and x["cap"]==arch["cap"] and x["parent_source_commit"]==generation,"Residency")
        cell=o["priority"]+"/"+("ranking" if o["guard"] else "neutral")+"/"+o["condition"]
        require(assigned[n["id"]]["arms"][cell][ep]["value"]==x["printed"]["value"],"Assigned score")
        b=raw("full","priority",k)
        if b:require(b["prefix"]==ids and sha(b["raw"].encode())==x["raw_sha256"] and b["final"]==x["final"] and b["stop"]==x["stop"],"Raw priority replay")
    for ep in ENDPOINTS:
        rr=[x for k,x in ends.items() if k.endswith("-"+ep)];s=p["agreement"][ep]
        require(len(rr)==s["n"]==1344 and sum(x["printed"]["value"]==x["archived_printed"]["value"] for x in rr)==s["same_choice"] and sum(x["raw_sha256"]==x["archived_raw_sha256"] for x in rr)==s["same_raw"],"Archive agreement")
    require(reading["n"]==1344 and len(reading["flags"])==reading["lexical_flags"],"Decision lexical denominator")
    for uid,span in reading["flags"].items():require(ends[uid]["final"][span["start"]:span["end"]]==span["text"],"Decision quote")
    for k,c in read("priority-cases.json.gz").items():
        for a in c["arms"].values():
            for ep in ENDPOINTS:require(a["endpoints"][ep]==ends[a["id"]+"-"+ep],"Case transcript mismatch")
    f=read("figure-lineage.json")
    for name,inputs in f.items():
        for p0,h in inputs.items():require(sha((ROOT/p0).read_bytes())==h,"Figure input "+p0)
        require(name in (ROOT/"report.tex").read_text(),"Absent figure")
        with fitz.open(ROOT/name) as d:
            require(len(d)==1 and d[0].get_text().strip(),"Empty figure")
            for b in d[0].get_text("blocks"):require(min(b[:2])>=0 and b[2]<=d[0].rect.width and b[3]<=d[0].rect.height,"Clipped figure "+name)
    require(set(idx)=={"quick","full"},"Profiles")
    for profile,expected in (("quick",counts["quick"]),("full",counts["full"]+4032+2*len(plan))):
        require(sum(k.endswith(".json.gz") for k in idx[profile])==expected,"Extra or missing raw shard")
    print("Verified",r["cuts"],"full cuts,",r["audited_windows"],"blind windows and 4032 fresh priority endpoints")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--git",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--record",action="store_true")
    a=p.parse_args();verify(a.git,a.archive,a.record)
