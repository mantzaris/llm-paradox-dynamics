"""Independently audit the eligible population, all endpoint records, and the paired family estimates."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess
import numpy as np
from prose_priority.checks import require
from prose_priority.design import CUES,MESSAGES,NOTES,POSITIONS,RANKS,STATES,canonical,digest,read,scenarios
from prose_priority.evidence import GRADES
from .design import EXPECTED,ORIGINAL,REFERENCE,RESULTS,ROOT,cell_key,historical,roster
from .evidence import audit_gate,reconstruction,select_examples

def registration(repo):
    data=read(RESULTS/"registration.json")
    ids=read(RESULTS/"eligible.json.gz")
    require(ids==roster() and data["roster_sha256"]==digest(canonical(ids)) and data["by_cue"]==EXPECTED and
            data["by_cell"]=={k:sum(cell_key(uid)==k for uid in ids) for k in data["by_cell"]},"Registration")
    require(all(digest((ROOT/p).read_bytes())==v for p,v in data["frozen_files"].items()),"Frozen source file changed")
    if repo is not None:
        require(historical(repo,"HEAD")==historical(repo,REFERENCE)==data["historical"],"Published evidence or figures changed")
        for p,h in data["previous"].items():
            require(digest(subprocess.check_output(["git","show",REFERENCE+":"+p],cwd=repo))==h,"Frozen root artifact")
    return ids

def numbers(original,extended,suffixes):
    h=read(RESULTS/"summary.json")
    full=read(RESULTS/"paired-estimates.json.gz")
    seeds=read(ORIGINAL/"bootstrap.json.gz");families=seeds["families"]
    weights=np.array(seeds["weights"],dtype=np.int64)
    require(weights.shape==(10000,24) and h["weights_sha256"]==digest((ORIGINAL/"bootstrap.json.gz").read_bytes()),"Prior family draws")
    mapping={}
    for i,fam in enumerate(families):
        for j,sid in enumerate(sorted(s["id"] for s in scenarios() if s["family"]==fam)):
            mapping[sid]=(i,j)
    def matrices(scores):
        result={k:np.full((24,96),-1,dtype=np.int64) for k in product(STATES,POSITIONS,CUES)}
        for k,v in scores.items():
            sid,n,m,r,b,p,i,c=k.split("/")
            f,j=mapping[sid]
            col=(((2*j+NOTES.index(n))*2+MESSAGES.index(m))*2+RANKS.index(r))*3+int(i)-1
            result[b,p,c][f,col]=v["rank"]
        require(all((x>=0).all() for x in result.values()),"Paired trial grid")
        return result
    old,new=matrices(original),matrices(extended)
    def check(a,b):require(np.allclose(a,b,rtol=0,atol=2e-12),"Independent numerical reconstruction")
    def stats(x,z):
        fam=x.mean(1);seed=x.reshape(24,32,3).mean(1)
        check(z["estimate"],fam.mean())
        check(z["interval"],np.quantile(weights@fam/24,[.025,.975]))
        check(z["seeds"],seed.mean(0))
        check(z["seed_intervals"],np.quantile(weights@seed/24,[.025,.975],axis=0).T)
        check([z["by_family"][f] for f in families],fam)
        check([z["family_seeds"][f] for f in families],seed)
    def support(x):
        v=x.reshape(24,4,24)
        return dict(n=int(v.sum()),vignettes=int(v.any(2).sum()),families=int(v.any(axis=(1,2)).sum()))
    for b,p in product(STATES,POSITIONS):
        for metric in ("favorite","best"):
            wanted=0 if metric=="favorite" or b=="feasible" else 1
            k="/".join((b,p,metric));item=full[k];reader=h["comparisons"][k]
            ds=[]
            for t,grid in (("72",old),("256",new)):
                l,r=grid[b,p,"plain"],grid[b,p,"learned"]
                a=l==wanted;z=r==wanted;valid=(l<3)&(r<3)
                d=z.astype(int)-a.astype(int);ds.append(d)
                info=item["endpoints"][t];stats(d,info)
                require(info["net_n"]==d.sum() and info["events"]=={label:support(mask) for label,mask in (
                      ("entered",valid&~a&z),("left",valid&a&~z),("same action",valid&(l==r)),
                      ("other switch",valid&(l!=r)&(a==z)),("unresolved",~valid))},"Paired moves")
                require(all(info[name]==value for name,value in reader["endpoints"][t].items()),"Endpoint table")
            delta=ds[1]-ds[0];stats(delta,item["change"])
            require(item["change"]["net_n"]==delta.sum() and all(item["change"][name]==value for name,value in reader["change"].items()),"Endpoint change")
            if "closure" in item:
                sign=1 if b=="feasible" else -1
                cl=item["closure"];closed=-sign*delta;stats(closed,cl)
                require((cl["early_n"],cl["late_n"],cl["net_n"])==(sign*ds[0].sum(),sign*ds[1].sum(),closed.sum()),"Count gap")
                den=weights@(sign*ds[0].sum(1));num=weights@closed.sum(1);valid=den!=0
                ratio=cl["fraction_closed"]
                check(ratio["estimate"],closed.sum()/(sign*ds[0].sum()))
                check(ratio["interval"],np.quantile(num[valid]/den[valid],[.025,.975]))
                require(ratio["draws"]==valid.sum() and ratio["zero_denominator"]==(~valid).sum() and
                        all(cl[name]==value for name,value in reader["closure"].items()),"Ratio support")
    def counts(scores,keys):
        return dict(Counter(scores[k]["grade"] for k in keys))
    def disposition(keys,d):
        require(d["n"]==len(keys) and {k:v for k,v in d["new"].items() if v}==counts(extended,keys) and
                {k:v for k,v in d["original"].items() if v}==counts(original,keys) and
                {k:v for k,v in d["stops"].items() if v}==dict(Counter(suffixes[k]["stop"] for k in keys)),"Continuation yield")
    for c in CUES:disposition([k for k in suffixes if k.endswith("/"+c)],h["by_cue"][c])
    for cell,v in h["cells"].items():
        keys=[k for k in original if cell_key(k)==cell]
        require(len(keys)==2304,"Fixed cell denominator")
        disposition([k for k in keys if k in suffixes],v["continuations"])
        for t,sc in (("72",original),("256",extended)):
            z=v[t];got=counts(sc,keys)
            require(z["n"]==len(keys) and z["counts"]=={g:got.get(g,0) for g in GRADES} and
                    z["favorite"]==sum(sc[k]["rank"]==0 for k in keys),"Outcome counts")
            for g in GRADES:check(z["rates"][g],z["counts"][g]/2304)

def verify(repo=None,stage="full"):
    ids=registration(repo)
    if stage!="registration":audit_gate(RESULTS)
    if stage!="full":return
    old,new,observed,suffixes,raw=reconstruction(RESULTS)
    h=read(RESULTS/"summary.json")
    require(h["reference"]==REFERENCE and (h["assigned"],h["continued"],h["carried"])==(36864,731,36133) and
            set(suffixes)==set(ids) and len(old)==36864 and all(old[k]==new[k] for k in old.keys()-suffixes.keys()),"Endpoint population")
    require({k:[v["rank"],new[k]["rank"]] for k,v in old.items()}==read(RESULTS/"endpoints.json.gz") and
            {k:new[k] for k in suffixes}==read(RESULTS/"rescored.json.gz"),"All endpoint records")
    cases=read(RESULTS/"examples.json.gz")
    require(select_examples(old,new,observed,suffixes,raw)==cases,"Registered example selection")
    from .show import show
    for case in (v for v in cases.values() if v):
        result=show(case["id"])
        require((result["original_72"],result["appended"],result["complete"],result["first_reading"],result["grade"])==
                (case["text"]["before"],case["text"]["appended"],case["text"]["answer"],case["extended"]["reading"],case["extended"]["grade"]),
                "Single-replay reader")
    for phase,field in (("development","generation"),("evaluate","generation"),("analyze","analysis")):
        t=read(RESULTS/f"telemetry/prose-continuation-{phase}.json")
        require(t["source"]==h[field] and t["baseline"]==REFERENCE and t["status"]=="complete" and t["device"]=="cuda:0"
                and 0<t["peak_device_bytes"]<=32000000000,"GPU stage")
    numbers(old,new,suffixes)
    if (RESULTS/"primary-gap.json").is_file():
        from .index import claims
        require(all(read(p)==expected for p,expected in claims(h).items()),"Headline claim files")
    if repo:
        prior=read(RESULTS/"registration.json")["previous"]
        bib=(ROOT/"references.bib").read_bytes().split(b"\n% Sources for the prose continuation\n",1)[0]
        require(digest(bib)==prior["references.bib"],"Published bibliography prefix")
    if (RESULTS/"figure-lineage.json").is_file():
        for p,v in read(RESULTS/"figure-lineage.json").items():
            require(digest((ROOT/p).read_bytes())==v["sha256"] and all(digest((ROOT/k).read_bytes())==x for k,x in v["inputs"].items()),"Figure audit")
    if (RESULTS/"release-verification.json").is_file():
        release=read(RESULTS/"release-verification.json")
        require(release["reference"]==REFERENCE and release["frozen_trees"]==read(RESULTS/"registration.json")["historical"]
                and (release["decisions"],release["continued"],release["carried"])==(36864,731,36133)
                and release["cue_counts"]==EXPECTED,"Release coverage")
        files=release["artifacts"]
        require({"README.md","report.tex","report.pdf","references.bib","results/prose_continuation/endpoints.json.gz",
                 "results/prose_continuation/collection.json","results/prose_continuation/cases.md"}<=set(files)
                and all(digest((ROOT/p).read_bytes())==v for p,v in files.items()),"Published paper artifacts")
        require([v["run"] for v in release["builds"]]==[1,2] and all(v["pdf_sha256"]==files["report.pdf"]
                and len(v["log_sha256"])==64 for v in release["builds"]),"Independent offline builds")
        if repo:
            paper=release["paper_commit"]
            require(subprocess.run(["git","merge-base","--is-ancestor",paper,"HEAD"],cwd=repo).returncode==0
                    and all(digest(subprocess.check_output(["git","show",paper+":"+p],cwd=repo))==v
                            for p,v in files.items()),"Source of checked paper")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--stage",choices=("registration","development","full"),default="full")
    parser.add_argument("--git",type=Path)
    args=parser.parse_args()
    verify(args.git,args.stage)
    print("Verified continuation",args.stage)
