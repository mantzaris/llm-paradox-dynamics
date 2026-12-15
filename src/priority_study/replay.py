"""Eight matched histories for each original note, with independently sampled diagnostic siblings."""
from first_decision.runtime import CONFIG, Engine, clear, payload, rec, tail
from paradox_study.core import restore
from .design import CFG, ENDPOINTS, canonical, message, reveal, roster, sample, seed, sha, standing, stem
from .runtime import compact,save

def run(split,model):
    sources=roster(split);e=Engine(CONFIG,model);parts={};histories={};ends={};basekeys={}
    def put(ids):
        key=sha(canonical(ids));parts[key]=dict(ids=ids,text=e.decode(ids));return key
    for i,k in enumerate(sample([k for k,n in sources.items() if n["model"]==model],"acquisition-order"),1):
        n=sources[k];first=standing(n);prefix=e.chat([dict(role="user",content=first)],False)
        if n["kind"]=="planted":note=e.tok.encode(n["text"],add_special_tokens=False)
        else:
            orig=restore("notes-"+split,k)
            if prefix!=orig["prefix"]:raise ValueError("Different source prefix")
            note=payload(e,orig)
        if e.decode(note)!=n["text"]:raise ValueError("Source text changed")
        common=[put(prefix),put(note)];basekeys[k]=common
        arms=[(g,c) for g in (False,True) for c in ("neutral","correction")]
        for guard,cond in sorted(arms,key=lambda item:seed("execution",k,*item)):
            add=message(n,cond,guard);add_ids=tail(e,first,add)
            ack=e.tok.encode("Received.",add_special_tokens=False)
            history=common+[put(add_ids),put(ack)];actual=prefix+note+add_ids+ack
            if e.decode(actual)!="".join(parts[key]["text"] for key in history):raise ValueError("Native splice")
            for rank in sorted(("corrected","alternative"),key=lambda v:seed("reveal-order",k,guard,cond,v)):
                arm=stem(k,rank,guard,cond);histories[arm]=history
                for ep in ENDPOINTS:
                    msg=reveal(n,rank,ep);suffix=tail(e,first,msg)
                    if msg not in e.decode(suffix):raise ValueError("Missing reveal")
                    cap=CFG["decision_cap" if ep=="decision" else "probe_cap"]
                    uid=arm+"-"+ep;r=rec(e,"endpoints-"+split,uid,actual+suffix,cap,seed("endpoint",k,ep))
                    ends[uid]=dict(source=k,priority=rank,guard=guard,condition=cond,endpoint=ep,tail=put(suffix),record=compact(r))
        if i%6==0:print("REPLAY",split,model,i,k,flush=True)
        if i%6==0:
            save("endpoints-"+split+"-"+model+".json.gz",ends)
            save("native-"+split+"-"+model+".json.gz",dict(parts=parts,histories=histories,bases=basekeys))
    save("endpoints-"+split+"-"+model+".json.gz",ends)
    save("native-"+split+"-"+model+".json.gz",dict(parts=parts,histories=histories,bases=basekeys))
    del e;clear()
