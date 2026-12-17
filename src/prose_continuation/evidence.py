"""Decode suffix tokens against the original bytes and grade the joined answer."""
import base64
from collections import Counter
from prose_priority.checks import require
from prose_priority.design import POSITIONS, canonical, digest, read, request_key, scenarios
from prose_priority.evidence import LABELS,check_fixtures,collect,extract
from .design import CUT,LIMIT,ORIGINAL,RESULTS,cell_key,prefix_id

def dictionary(path,field):
    return {int(k):base64.b64decode(v,validate=True) for k,v in read(path)[field].items()}

def joined_bytes(raw,suffix,alphabet,stopped):
    prefix=b"".join(alphabet[t] for t in raw["tokens"])
    tail=b"".join(alphabet[t] for t in (suffix[:-1] if stopped else suffix))
    return prefix,tail,(prefix+tail).decode("utf-8",errors="replace")

def assess(text,s,task,cap):
    reading=extract(text,s["actions"])
    k=reading["value"]
    if k is None:
        grade=reading["status"]
        rank=LABELS.index(grade)
    else:
        action=s["actions"][k]
        rank=task["ranking"].index(action)
        grade="best" if action==task["best"] else "lower" if action in task["feasible"] else "impossible"
    if reading["start"] is not None:
        require(text[reading["start"]:reading["end"]]==reading["text"],"Joined-answer choice span")
    return dict(reading=reading,grade=grade,rank=rank,cap=cap)

def audit_gate(folder):
    g=read(folder/"development.json")
    old=read(ORIGINAL/"development.json.gz")
    require(g["mode"]=="original RNG at token 73" and g["model"]==old["model"] and g["tensors"]==old["tensors"]
            and g["effective"]==old["effective"] and g["roster"]==read(RESULTS/"registration.json")["roster_sha256"],
            "Development provenance")
    for pos in POSITIONS:
        pair=g["positions"][pos]
        before=old["batches"][pos]["outputs"]
        expected={k for k,v in before.items() if v["stop"]=="cap"}
        require(expected==set(pair["comparisons"]) and len(expected)>0,"Development eligibility")
        require(pair["uninterrupted"]["rng_at_73"]==pair["restored"]["rng_at_73"] and
                pair["restored"]["original_tokens_matched"]==sum(len(v["tokens"]) for v in before.values()),"Development split")
        for k,v in pair["comparisons"].items():
            require(v["prefix"]==prefix_id(before[k]) and 0<v["suffix_tokens"]<=LIMIT-CUT and
                    len(v["suffix_sha256"])==64,"Development comparison")
    return g

def suffix_records(folder):
    enrolled=read(RESULTS/"eligible.json.gz")
    info=read(folder/"collection.json")
    gate=audit_gate(folder)
    require(info["source"]==gate["source"] and info["gate"]==digest((folder/"development.json").read_bytes()),"Collection source")
    records={}
    batches={}
    for family,expected in info["families"].items():
        file=folder/"suffixes"/(family+".json.gz")
        require(digest(file.read_bytes())==expected,"Family shard digest")
        packet=read(file)
        require(packet["source"]==info["source"] and packet["gate"]==info["gate"],"Family gate")
        require(not (packet["records"].keys()&records.keys()) and not (packet["batches"].keys()&batches.keys()),"Duplicate record")
        for receipt in packet["batches"].values():
            meta=receipt["device"]
            require(meta["device"]=="cuda:0" and meta["dtype"]=="bfloat16" and meta["cache_tensors_checked"]>0 and
                    meta["original_rows"]==32 and meta["reserved_bytes"]<=30000000000 and meta["device_used_bytes"]<=32000000000 and
                    len(meta["rng_at_73"])==64,"Continuation GPU residency or cursor")
        records.update(packet["records"])
        batches.update(packet["batches"])
    require(set(records)==set(enrolled) and len(batches)==info["batches"]==183,"Coverage of original batches")
    for key,row in records.items():
        original=enrolled[key]
        require(all(row[a]==original[a] for a in ("seed","prefix_sha256","cue_hash","prefill")) and
                batches[row["batch"]]["seed"]==row["seed"],"Continuation assigned to wrong prefix")
    return records,batches

def reconstruction(folder):
    original,raw,shards=collect(ORIGINAL)
    require(check_fixtures()==35 and original==read(ORIGINAL/"scores.json.gz"),"Frozen first-action scorer")
    suffixes,batches=suffix_records(folder)
    alpha=dictionary(ORIGINAL/"token-audit.json.gz","bytes")
    extra=dictionary(folder/"collection.json","suffix_token_bytes")
    require(all(alpha[k]==extra[k] for k in alpha.keys()&extra.keys()),"Token alphabet mismatch")
    alpha.update(extra)
    worlds={s["id"]:s for s in scenarios()}
    stimuli=read(ORIGINAL/"stimuli.json.gz")
    scores=original.copy()
    observed={}
    batch_members={}
    for sid in shards:
        for frame in read(ORIGINAL/"decisions"/(sid+".json.gz")):
            batch_id=digest(canonical(frame["ids"]))
            if batch_id not in batches:continue
            receipt=batches[batch_id]["device"]
            require(frame["seed"]==batches[batch_id]["seed"] and frame["device"]["width"]==receipt["width"] and
                    receipt["original_tokens_matched"]==sum(len(v["tokens"]) for v in frame["outputs"]),"Original geometry or replay")
            for k in frame["ids"]:
                if k in suffixes:batch_members[k]=batch_id
    for key,row in suffixes.items():
        r=raw[key]
        sid,n,m,ranking,state,pos,rep,cue=key.split("/")
        require(batch_members[key]==row["batch"] and r["stop"]=="cap" and original[key]["rank"]>=3
                and prefix_id(r)==row["prefix_sha256"],"Original cutoff")
        suffix=row["tokens"]
        natural=row["stop"]=="eos"
        require(row["stop"] in ("eos","cap") and len(suffix)==row["added"] and 0<len(suffix)<=LIMIT-CUT
                and row["total"]==CUT+len(suffix) and (natural or row["total"]==LIMIT),"Suffix length and stop")
        require(all(t not in (151643,151645) for t in suffix[:-1]) and natural==(suffix[-1] in (151643,151645)),"Natural end token")
        first,tail,answer=joined_bytes(r,suffix,alpha,natural)
        prior=first.decode("utf-8",errors="replace")
        require(prior==r["answer"] and digest(answer.encode())==row["answer_sha256"],"Joined native bytes")
        raw_answer=(first+tail+(alpha[suffix[-1]] if natural else b"")).decode("utf-8",errors="replace")
        require(digest(raw_answer.encode())==row["raw_sha256"],"Raw native answer")
        # Only printed text and canonical action names reach the extractor. The oracle grades its frozen selection.
        task=stimuli[request_key(worlds[sid],ranking,state,pos)]
        scores[key]=assess(answer,worlds[sid],task,not natural)
        observed[key]=dict(before=prior,appended=tail.decode("utf-8",errors="replace"),answer=answer,
                           boundary_split=not (prior+tail.decode("utf-8",errors="replace")==answer))
    return original,scores,observed,suffixes,raw

def select_examples(original,scores,observed,suffixes,raw):
    worlds={s["id"]:s for s in scenarios()}
    stimuli=read(ORIGINAL/"stimuli.json.gz")
    packet={}
    used=set()
    for category,state,pos,cue,grade in (
        ("late-favorite","feasible","favorite-first","plain","best"),
        ("late-lower","feasible","favorite-first","plain","lower"),
        ("late-impossible","blocked","favorite-last","plain","impossible"),
        ("late-fallback","blocked","favorite-last","plain","best"),
        ("unresolved",None,None,None,"unresolved"),("learned",None,None,"learned",None)):
        options=[]
        for k,row in suffixes.items():
            s,n,m,r,b,p,i,c=k.split("/")
            if state and b!=state or pos and p!=pos or cue and c!=cue:continue
            if grade=="unresolved" and scores[k]["rank"]<3:continue
            if grade not in (None,"unresolved") and scores[k]["grade"]!=grade:continue
            pref=(category=="unresolved" and row["stop"]!="cap") or (category=="learned" and scores[k]["rank"]>=3)
            options.append((pref,worlds[s]["family"] in used,k))
        if not options:
            packet[category]=None
            continue
        key=min(options)[-1]
        sid,n,m,r,b,p,i,c=key.split("/")
        s=worlds[sid]
        used.add(s["family"])
        other=key.rsplit("/",1)[0]+("/learned" if c!="learned" else "/plain")
        sibling_text=observed[other]["answer"] if other in observed else raw[other]["answer"]
        packet[category]=dict(id=key,setting=s["title"],family=s["family"],request=stimuli[request_key(s,r,b,p)]["request"],
             best=stimuli[request_key(s,r,b,p)]["best"],original=original[key],extended=scores[key],text=observed[key],
             added=suffixes[key]["added"],stop=suffixes[key]["stop"],seed=suffixes[key]["seed"],
             sibling=dict(id=other,original=raw[other]["answer"],answer=sibling_text,extended=scores[other],
                          continued=other in observed))
    return packet
