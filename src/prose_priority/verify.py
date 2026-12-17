"""Offline checks of the registered roster, model outputs, paired estimates and intervals."""
import argparse
import base64
from itertools import product
from pathlib import Path
import subprocess
import numpy as np

from .cases import select
from .checks import check_bank,fixtures,require
from .design import (CUES,MESSAGES,NOTES,NUMBERED,POSITIONS,RANKS,REFERENCE,RESULTS,ROOT,STATES,assignments,
                     canonical,digest,histories,history_key,read,render,save,scenarios,standing,update)
from .evidence import GRADES,check_fixtures,collect,gate_checks
from .register import historical

def registration():
    reg=read(RESULTS/"registration.json");stim=check_bank();frame=list(assignments())
    require(reg["reference"]==REFERENCE and len(frame)==36864 and len(stim)==768,"Registration dimensions")
    require(read(RESULTS/"stimuli.json.gz")==stim and reg["stimuli_hash"]==digest(canonical(stim)),"Stimuli")
    require(read(RESULTS/"assignments.json.gz")==frame and reg["frame_hash"]==digest(canonical(frame)),"Assignments")
    require(all(digest((ROOT/p).read_bytes())==h for p,h in reg["frozen_inputs"].items()),"Frozen inputs")
    require(check_fixtures()==35 and fixtures()==reg["fixtures"],"Frozen scorer and language fixtures")
    return reg

def check_history_bytes(raw):
    audit=read(RESULTS/"token-audit.json.gz")
    dictionary={int(k):base64.b64decode(v,validate=True) for k,v in audit["bytes"].items()}
    def decode(tokens):
        return b"".join(dictionary[t] for t in tokens).decode("utf-8",errors="replace")
    require(len(raw)==audit["outputs"]==36864 and audit["histories"]==3104,"Token audit scope")
    for uid,v in raw.items():
        seq=v["tokens"]
        require(decode(seq[:-1] if v["stop"]=="eos" else seq)==v["answer"] and digest(decode(seq).encode())==v["raw_sha"],"Token/answer mismatch "+uid)
    reg=read(RESULTS/"native-registry.json.gz")
    decoded={h:decode(seq) for h,seq in reg["parts"].items()}
    for s in [*scenarios(True),*scenarios()]:
        for n,m,r,b,p in histories():
            h=reg["histories"][history_key(s,n,m,r,b,p)]
            l=decoded[h["left"]];right=decoded[h["right"]]
            require(standing(s) in l and l.endswith(reg["forms"][s["id"]]["forms"][n]+"\n"),"Original standing rules and note")
            tail="<|im_end|>\n<|im_start|>user\n"+update(s,m)+"<|im_end|>\n"
            require(right.startswith(tail) and render(s,r,b,p) in right and right.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n"),"Actual model request or answer boundary")

def outcomes(scores):
    headline=read(RESULTS/"headline.json");effects=read(RESULTS/"comparisons.json.gz");avail=read(RESULTS/"availability.json.gz")
    draws=read(RESULTS/"bootstrap.json.gz");families=draws["families"];weights=np.array(draws["weights"],dtype=np.int16)
    require(weights.shape==(10000,24) and (weights>=0).all() and (weights.sum(1)==24).all() and draws["seed"]==461219,"Family bootstrap weights")
    lookup={s["id"]:s["family"] for s in scenarios()}
    require(families==sorted(set(lookup.values())),"Family order")
    grouped={f:sorted(k for k,v in lookup.items() if v==f) for f in families}
    by_id={sid:(f,j) for f,fam in enumerate(families) for j,sid in enumerate(grouped[fam])}
    ranks={k:np.full((24,96),-1) for k in product(POSITIONS,STATES,CUES)}
    caps={k:np.zeros((24,96),bool) for k in ranks}
    for uid,score in scores.items():
        sid,n,m,r,b,p,i,c=uid.split("/");f,j=by_id[sid]
        col=(((j*2+NOTES.index(n))*2+MESSAGES.index(m))*2+RANKS.index(r))*3+int(i)-1
        ranks[p,b,c][f,col]=score["rank"];caps[p,b,c][f,col]=score["cap"]
    require(all((v>=0).all() for v in ranks.values()),"Missing matched observation")
    def close(x,y,label):
        require(np.allclose(x,y,rtol=0,atol=2e-12),label)
    def stats(x,z):
        fam=x.mean(1);seed=x.reshape(24,32,3).mean(1)
        close(z["estimate"],fam.mean(),"Estimate")
        close([z["by_family"][f] for f in families],fam,"Family means")
        close(z["seeds"],seed.mean(0),"Seed-index effects")
        close([z["family_seeds"][f] for f in families],seed,"Family/seed effects")
        close(z["interval"],np.quantile(np.einsum("df,f->d",weights,fam)/24,[.025,.975]),"Paired family interval")
        close(z["seed_intervals"],np.quantile(np.einsum("df,fs->ds",weights,seed)/24,[.025,.975],axis=0).T,"Seed intervals")
    def support(mask):
        m=mask.reshape(24,4,24)
        return dict(n=int(m.sum()),vignettes=int(m.any(axis=2).sum()),families=int(m.any(axis=(1,2)).sum()))
    def paired(key,left,right,which,joint=False):
        out=effects[key];a=left==which;b=right==which;ok=(left<3)&(right<3)
        delta=b.astype(int)-a.astype(int);stats(delta,out)
        tests=[ok&~a&b,ok&a&~b,ok&(left==right),ok&(left!=right)&(a==b),~ok]
        labels=["entered","left","same success status" if joint else "same action","other switch","unresolved"]
        require(out["events"]=={k:support(m) for k,m in zip(labels,tests)},"Pair transitions "+key)
        close(out["missing_bounds"],[(delta-(left>=3)).mean(),(delta+(right>=3)).mean()],"Missing bounds")
        return delta
    for b in STATES:
        which_best=0 if b=="feasible" else 1
        for p,c in product(POSITIONS,CUES):
            x=ranks[p,b,c];missing=x>=3;best=x==which_best;impossible=(x==0)&(b=="blocked")
            tests=[best,~missing&~best&~impossible,impossible,x==3,x==4]
            k="/".join((b,p,c));z=headline["cells"][k]
            require(z["n"]==2304 and z["counts"]=={g:int(v.sum()) for g,v in zip(GRADES,tests)}
                    and z["caps"]==caps[p,b,c].sum() and z["favorite"]==(x==0).sum() and
                    z["readable_caps"]==(caps[p,b,c]&~missing).sum(),"Outcome counts")
            for g,v in zip(GRADES,tests):close(z["rates"][g],v.mean(),"Outcome rate")
        for label,which in (("favorite",0),("best",which_best)):
            ds=[paired("/".join((b,label,"learned-minus-plain",p)),ranks[p,b,"plain"],ranks[p,b,"learned"],which) for p in POSITIONS]
            d=ds[1]-ds[0];z=effects["/".join((b,label,"interaction"))];stats(d,z)
            ok=np.logical_and.reduce([ranks[p,b,c]<3 for p,c in product(POSITIONS,("learned","plain"))])
            require(z["unresolved_four_way"]==support(~ok) and z["four_readable_changes"]=={str(i):support(ok&(d==i)) for i in range(-2,3)},"Interaction support")
            for c in CUES:paired("/".join((b,label,"last-minus-first",c)),ranks[POSITIONS[0],b,c],ranks[POSITIONS[1],b,c],which)
    joint={}
    for p,c in product(POSITIONS,CUES):
        a=ranks[p,"feasible",c];b=ranks[p,"blocked",c];ok=(a==0)&(b==1);valid=(a<3)&(b<3)
        require(avail["matrices"][p+"/"+c]==np.bincount((a*5+b).ravel(),minlength=25).reshape(5,5).tolist(),"Availability transitions")
        z=avail["switch"][p+"/"+c];stats(ok,z)
        require(z["correct"]==ok.sum() and z["unresolved"]==(~valid).sum() and z["n"]==2304,"Matched switch count")
        joint[p,c]=np.where(valid,(~ok).astype(int),3)
    for p in POSITIONS:paired("switch/learned-minus-plain/"+p,joint[p,"plain"],joint[p,"learned"],0,True)
    for c in CUES:paired("switch/last-minus-first/"+c,joint[POSITIONS[0],c],joint[POSITIONS[1],c],0,True)
    for source,view in ((effects,headline["primary"]),(avail["switch"],headline["switch_rates"])):
        for k,values in view.items():require(all(source[k][f]==v for f,v in values.items()),"Reader-facing estimate")

def release_receipt(registered,headline,repo):
    path=RESULTS/"release-verification.json"
    if not path.is_file():
        return
    receipt=read(path)
    counts={c:sum(v["n"] for k,v in headline["cells"].items() if k.endswith("/"+c)) for c in CUES}
    require(receipt["reference"]==REFERENCE and receipt["frozen_trees"]==registered["historical"]
            and receipt["decisions"]==headline["n"] and receipt["cue_counts"]==counts,"Release scope")
    required={"README.md","report.tex","references.bib","report.pdf","configs/prose_priority/protocol.md",
              "figures/prose_priority/first-decisions.pdf","figures/prose_priority/cue-effects-by-family.pdf"}
    hashes=receipt["artifacts"]
    successor=ROOT/"results/prose_continuation/registration.json"
    roots=read(successor)["previous"] if successor.is_file() else {}
    def released_hash(name):
        if name in roots:return roots[name]
        return digest((ROOT/name).read_bytes())
    require(required<=set(hashes) and all(released_hash(name)==value for name,value in hashes.items()),
            "Release artifact digest")
    builds=receipt["builds"]
    require([b["run"] for b in builds]==[1,2] and all(b["pdf_sha256"]==hashes["report.pdf"]
            and len(b["log_sha256"])==64 for b in builds),"Two exact clean builds")
    if repo:
        candidate=receipt["paper_commit"]
        require(subprocess.run(["git","merge-base","--is-ancestor",candidate,"HEAD"],cwd=repo).returncode==0,
                "Checked paper commit ancestry")
        require(all(digest(subprocess.check_output(["git","show",candidate+":"+name],cwd=repo))==value
                    for name,value in hashes.items()),"Checked paper commit content")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--stage",choices=("registration","development","partial","full"),default="full")
    parser.add_argument("--git",type=Path);args=parser.parse_args()
    registered=registration()
    if args.git:
        require(historical(args.git,"HEAD")==historical(args.git,REFERENCE)==registered["historical"],"Earlier evidence, pilot or figures changed")
        for p,h in registered["prior_paper"].items():
            require(digest(subprocess.check_output(["git","show",REFERENCE+":"+p],cwd=args.git))==h,"Reference manuscript")
        require(digest((ROOT/"references.bib").read_bytes().split(b"\n% Sources for the prose continuation\n",1)[0])==registered["prior_paper"]["references.bib"],"Single frozen bibliography")
    if args.stage!="registration":gate_checks(RESULTS)
    if args.stage in ("partial","full"):
        full=args.stage=="full";scores,raw,shards=collect(RESULTS,partial=not full,read_choices=full)
        if full:
            h=read(RESULTS/"headline.json")
            require(h["n"]==len(raw)==36864 and h["shards"]==shards and h["assignment_hash"]==registered["frame_hash"],"Roster or shard hashes")
            require(scores==read(RESULTS/"scores.json.gz"),"Blinded action scores")
            for stage,key in (("development","generation"),("evaluate","generation"),("analyze","analysis")):
                t=read(RESULTS/f"telemetry/prose-priority-{stage}.json")
                require(t["status"]=="complete" and t["source"]==h[key] and t["baseline"]==REFERENCE and
                        t["device"]=="cuda:0" and 0<t["peak_device_bytes"]<=32000000000,"GPU stage provenance")
            check_history_bytes(raw);outcomes(scores)
            require(select(scores,raw)==read(RESULTS/"examples.json.gz"),"Registered transcript selection")
            if (RESULTS/"figure-lineage.json").exists():
                for path,entry in read(RESULTS/"figure-lineage.json").items():
                    require(digest((ROOT/path).read_bytes())==entry["sha256"] and all(digest((ROOT/k).read_bytes())==v for k,v in entry["inputs"].items()),"Figure lineage")
            release_receipt(registered,h,args.git)
        print("Reconciled",len(raw),"actual decisions in",len(shards),"complete vignettes")
    print("Verified prose study",args.stage)
if __name__=="__main__":main()
