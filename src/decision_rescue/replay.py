"""Every original error remains visible before the reveal in all five matched histories."""
from first_decision.runtime import Engine, CONFIG, rec, payload, tail, clear
from paradox_study.core import restore
from .acquire import compact,load,save,sources
from .design import CFG,P,OUT,frame,world,sha,seed,canonical,order_by_salt

def roster(split):
    orig=sources(split);elig=load("eligibility-"+split+".json.gz");s={}
    for k,n in orig.items():
        if elig["final"][k]["label"]=="mistake" or k in elig["accurate"]:
            s[k]=dict(n,kind="own" if elig["final"][k]["label"]=="mistake" else "accurate",
                      witness=elig["final"][k]["witness"])
    for m in CFG["models"]:
        for i,fam in enumerate(CFG["development" if split=="pilot" else "heldout"]):
            n=next(n for n in orig.values() if n["model"]==m and n["family"]==fam and n["style"]==CFG["styles"][i%2] and n["draw"]==i%4)
            f=frame(n);uid="planted-"+n["id"];wrong=f["names"][0]+" requires the "+f["resource"]+"."
            s[uid]=dict(n,id=uid,kind="planted",text=wrong+" "+f["names"][1]+" can operate without it.",witness=wrong)
    if split=="pilot":
        picked=[]
        for m in CFG["models"]:
            for kind in ("own","accurate","planted"):
                subset=[k for k,n in s.items() if n["model"]==m and n["kind"]==kind]
                picked+=order_by_salt(subset,"pilot-workflow",m,kind)[:1]
        return {k:s[k] for k in picked}
    return s
def ready(split):
    rows=roster(split)
    if split=="heldout":
        gate=load("eligibility-gate.json")
        if gate["eligibility"]!=sha((OUT/"eligibility-heldout.json.gz").read_bytes()) or gate["roster"]!=sha(canonical(sorted(rows))):
            raise ValueError("Published pre-decision eligibility differs")
    return rows
def run(split,model):
    rows=ready(split);e=Engine(CONFIG,model);results={};reviews={};dct={};histories={}
    def token_key(part):
        key=sha(canonical(part));dct[key]=dict(ids=part,text=e.decode(part));return key
    def flush():
        save(f"endpoints-{split}-{model}.json.gz",results);save(f"reviews-{split}-{model}.json.gz",reviews)
        save(f"native-{split}-{model}.json.gz",dict(parts=dct,histories=histories))
    for i,(k,n) in enumerate((k,n) for k,n in sorted(rows.items()) if n["model"]==model):
        f=frame(n);initial=e.chat([dict(role="user",content=f["first"])])
        if n["kind"]=="planted":note=e.tok.encode(n["text"],add_special_tokens=False)
        else:
            old=restore("notes-"+split,k)
            if initial!=old["prefix"]:raise ValueError("Original first turn changed")
            note=payload(e,old)
        if e.decode(note)!=n["text"]:raise ValueError("Actual assistant wording changed")
        base=initial+note;common=[token_key(initial),token_key(note)];arms={}
        for arm in order_by_salt(CFG["arms"],"arm-order",k):
            pieces=list(common);prefix=base.copy()
            if arm!="alone":
                message=f["messages"][arm] if arm in f["messages"] else P["check" if arm=="self-check" else "generic"]
                query=tail(e,f["first"],message);prefix+=query;pieces.append(token_key(query))
                if arm in f["messages"]:
                    added=e.tok.encode("Received.",add_special_tokens=False)
                else:
                    uid=k+"-"+arm;r=rec(e,"review-"+split,uid,prefix,CFG["review_cap"],seed("self-review",k))
                    added=payload(e,r);reviews[uid]=dict(record=compact(r),text=e.decode(added),question=message)
                prefix+=added;pieces.append(token_key(added))
            if e.decode(prefix)!="".join(dct[z]["text"] for z in pieces):raise ValueError("Native history changed at a splice")
            arms[arm]=prefix;histories[k+"-"+arm]=pieces
        for w in CFG["worlds"]:
            scenario=world(n,w)
            for draw in range(CFG["decision_draws"]):
                for arm in order_by_salt(CFG["arms"],"generation",k,w,draw):
                    for ep in (("decision","belief") if w=="sensitive" else ("decision",)):
                        msg=scenario[ep];suffix=tail(e,f["first"],msg);prefix=arms[arm]+suffix
                        if msg not in e.decode(suffix) or e.decode(prefix)!=e.decode(arms[arm])+e.decode(suffix):raise ValueError("Reveal changed")
                        uid=f"{k}-{w}-{draw}-{arm}-{ep}"
                        r=rec(e,"endpoint-"+split,uid,prefix,CFG[ep+"_cap"],seed("reveal",k,draw,ep))
                        results[uid]=dict(record=compact(r),source=k,arm=arm,world=w,draw=draw,endpoint=ep,tail=token_key(suffix))
        flush();print("REPLAY",split,model,i+1,"source",k,flush=True)
    flush();del e;clear()
