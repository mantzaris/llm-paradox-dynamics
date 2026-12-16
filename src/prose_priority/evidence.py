"""Reconcile source assignments and decode choice spans from the frozen scorer."""
import sys
from .checks import require
from .design import (CUES,NUMBERED,PILOT,POSITIONS,RANKS,RESULTS,STATES,canonical,digest,read,
                     request_key,scenarios)

sys.path.insert(0,str(PILOT))
from scoring import extract

GRADES=("best","lower","impossible","no explicit choice","ambiguous")
LABELS=("favorite","second","third","no explicit choice","ambiguous")

def check_fixtures():
    fixtures=read(NUMBERED/"scorer-fixtures.json.gz")
    require(fixtures["source"]==digest((PILOT/"scoring.py").read_bytes()),"Frozen scorer source")
    for row in fixtures["fixtures"]:
        require(extract(row["answer"],row["names"])==row["reading"],"Archived choice fixture")
    return len(fixtures["fixtures"])

def gate_checks(folder):
    reg=read(folder/"native-registry.json.gz");gate=read(folder/"development.json.gz")
    old=read(NUMBERED/"native-registry.json.gz")
    require(digest(canonical(reg))==gate["registry_sha"],"GPU input registry")
    for key in ("model","template","note_end","instruction","forms","tensors","effective"):
        require(reg[key]==old[key],"Changed archived input "+key)
    require(len(reg["histories"])==2*len(old["histories"])==3104,"Native history count")
    require(all(digest(canonical(seq))==h for h,seq in reg["parts"].items()),"Corrupt native tokens")
    for k,parts in reg["histories"].items():
        previous=old["histories"][k.rsplit("/",1)[0]]
        require(parts["left"]==previous["left"] and reg["parts"][parts["left"]]==old["parts"][previous["left"]]
                and reg["parts"][parts["right"]][0]==reg["note_end"],"Changed note boundary or history")
    for pos in POSITIONS:
        d=[gate["matches"][pos+"/"+c] for c in CUES]
        require(all(v["native_single_parity"] for v in d) and len({v["output"]["prefill"] for v in d})==4
                and len({canonical(v["native"]) for v in d})==1,"Four-cue development receipt")
        meta=gate["batches"][pos]["meta"]
        require(meta["rows"]==32 and meta["device"]=="cuda:0" and meta["cache_tensors_checked"]>0
                and 0<meta["peak_reserved_bytes"]<=30_000_000_000 and 0<meta["device_used_bytes"]<=32_000_000_000,
                "Development device or budget")
    require(gate["roster"]==read(RESULTS/"registration.json")["frame_hash"],"Gate is from another study")
    return reg,gate

def collect(folder, partial=False, read_choices=True):
    reg,gate=gate_checks(folder);manifest=dict(read(RESULTS/"assignments.json.gz"))
    stimuli=read(RESULTS/"stimuli.json.gz")
    seal=digest((folder/"development.json.gz").read_bytes()); seen={};scores={}; hashes={}
    worlds={s["id"]:s for s in scenarios()};prefixes={}
    for path in sorted((folder/"decisions").glob("*.json.gz")):
        sid=path.name[:-8];s=worlds[sid];frames=read(path);hashes[sid]=digest(path.read_bytes())
        require(len(frames)==12,"Incomplete vignette "+sid)
        for frame in frames:
            meta=frame["device"]
            require(frame["source"]==gate["source"] and frame["gate"]==seal and len(frame["ids"])==len(frame["outputs"])==meta["rows"]==32,
                    "Frame source or batch")
            require(meta["device"]=="cuda:0" and meta["dtype"]=="bfloat16" and meta["model_revision"]==reg["model"]
                    and meta["cache_tensors_checked"]>0 and 0<meta["peak_reserved_bytes"]<=30_000_000_000
                    and 0<meta["device_used_bytes"]<=32_000_000_000,"Device placement or ceiling")
            for uid,obs in zip(frame["ids"],frame["outputs"]):
                scenario,n,m,r,b,p,rep,c=uid.split("/")
                require(scenario==sid and uid not in seen and uid in manifest and frame["seed"]==manifest[uid],"Assignment or seed")
                h=uid.rsplit("/",2)[0]
                require(h in reg["histories"] and obs["cue_hash"]==reg["effective"][c] and len(obs["prefill"])==64
                        and prefixes.setdefault((h,c),obs["prefill"])==obs["prefill"],"Cue or input receipt")
                tokens=obs["tokens"];stop=obs["stop"]
                require(0<len(tokens)<=72 and stop in ("cap","eos") and (stop=="eos" or len(tokens)==72)
                        and (tokens[-1] in (reg["note_end"],151643))==(stop=="eos"),"Native stopping")
                suffixes=("<|im_end|>","<|endoftext|>") if stop=="eos" else ("",)
                require(any(digest((obs["answer"]+x).encode())==obs["raw_sha"] for x in suffixes),"Original text hash")
                seen[uid]=obs
                if read_choices:
                    reading=extract(obs["answer"],s["actions"])
                    if reading["start"] is not None:
                        require(obs["answer"][reading["start"]:reading["end"]]==reading["text"],"Invalid quotation")
                    fact=stimuli[request_key(s,r,b,p)]
                    choice=reading["value"]
                    if choice is None:
                        grade=reading["status"];rank=LABELS.index(grade)
                    else:
                        action=s["actions"][choice];rank=fact["ranking"].index(action)
                        grade="best" if action==fact["best"] else "lower" if action in fact["feasible"] else "impossible"
                    scores[uid]=dict(reading=reading,rank=rank,grade=grade,cap=stop=="cap")
    for h,c in prefixes:
        require(len({prefixes[h,z] for z in CUES})==4,"Duplicate treatment input")
    if not partial:require(set(seen)==set(manifest) and len(hashes)==96,"Incomplete fixed roster")
    return scores,seen,hashes
