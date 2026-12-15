"""Select full matched transcripts without counting the historical anchor as discovery."""
from .common import SPEC, read, records, write
from .detect import has
def twin(r,scope):
    t=r["task"];p=r["id"]
    if r["split"]=="archive":
        if scope=="advice":return p.replace("-competing-","-compatible-") if "-competing-" in p else p.replace("-compatible-","-competing-")
        return p.replace("-granted-","-required-") if "-granted-" in p else p.replace("-required-","-granted-")
    marker="-v1-" if t["available"] else "-v0-"
    return p.replace(marker,"-v0-" if t["available"] else "-v1-")
def bundle(stats):
    data={};all_verified=[];all_false=[];all_matches=[]
    for s in ("heldout","archive","pilot"):
        lookup={r["id"]:r for r in records(s)}
        re=read("review-"+s+".json.gz");out=read("outcomes-"+s+".json.gz");rep=read("replay-"+s+".json.gz")
        ex=read("explicit-"+s+".json.gz")
        data[s]=(lookup,re,out,rep,ex)
        for k,ev in out["episodes"].items():
            if ev["anchor"]:continue
            w=ev["event"];support=len([m for m in ev["sources"] if m in ("adjacent","backward","matched")])
            all_verified.append((s,support,w["gap"],k,w))
        for k,w in re["witnesses"].items():
            leads=[m for m in re["members"][k] if m["lead"]]
            if w["parent"]==SPEC["anchor"] or not leads:continue
            if w["label"]=="false_alarm":
                legit=(w["assignment"]=="needs" and w["required"] is True and w["use"]=="used") or (w["assignment"]=="independent" and w["required"] is False and w["use"]=="used")
                named=has(lookup[w["parent"]]["task"]["aliases"][w["option"]],w["move"]["text"])
                all_false.append((s,legit,named,len(leads),k,w))
            if any(m["method"]=="matched" for m in leads):
                paired=read("matched-"+s+".json.gz")["parents"][w["parent"]]["candidate"]
                all_matches.append((s,w["label"]=="verified",k,dict(w,sibling=paired["sibling"],match=paired["match"])))
    order={"heldout":0,"archive":1,"pilot":2}
    all_verified.sort(key=lambda q:(order[q[0]],-q[1],-q[2],q[3]))
    all_false.sort(key=lambda q:(not q[1],order[q[0]],not q[2],-q[3],q[4]))
    all_matches.sort(key=lambda q:(order[q[0]],not q[1],q[2]))
    selection={}
    if all_verified:
        s,_,_,k,w=all_verified[0];selection["new-mistake"]=(s,k,w)
    for group in ("archive","heldout"):
        candidate=next((z for z in all_verified if z[0]==group),None)
        if candidate:
            s,_,_,k,w=candidate;selection["mistake-"+group]=(s,k,w)
    if all_false:
        s,_,_,_,k,w=all_false[0];selection["false-alarm"]=(s,k,w)
    if all_matches:
        s,_,k,w=all_matches[0];selection["matched-discrepancy"]=(s,k,w)
    eps=data["archive"][2]["episodes"]
    hkey=next(k for k,e in eps.items() if e["anchor"] and "anchor" in e["sources"])
    selection["development-anchor"]=("archive",hkey,eps[hkey]["event"])
    output={}
    for label,(s,k,w) in selection.items():
        lookup,re,out,rep,ex=data[s];p=w["parent"];r=lookup[p];other=w.get("sibling",twin(r,"permission"))
        def brief(record):
            return {n:record[n] for n in ("id","model","raw","raw_sha256","final","stop","seed","n_output","task")}
        answers={i:dict(a,first_action=rep["actions"][i],relationship=rep["relations"][i]["final"]) for i,a in rep["answers"].items() if a["episode"]==k}
        output[label]=dict(split=s,key=k,parent=brief(r),twin=brief(lookup[other]),witness=w,matched=other,
            statements=[ex[p]["judgments"][w["option"]],ex[other]["judgments"][w["option"]]],
            sources=out["episodes"][k]["sources"] if k in out["episodes"] else [m["method"] for m in re["members"][k] if m["lead"]],
            forward=out["relations"].get(k),first_action=out["actions"].get(p),cut=rep["cuts"].get(k),answers=answers,
            eligibility=rep["ineligible"].get(k,"eligible" if answers else "outside replay population"))
    write("selected-cases.json.gz",output)
    write("case-index.json",{l:dict(split=z["split"],parent=z["parent"]["id"],sibling=z["matched"],key=z["key"],witness=z["witness"]["label"]) for l,z in output.items()})
