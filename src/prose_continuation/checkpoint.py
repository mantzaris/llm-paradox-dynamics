"""Check sealed collection milestones without inspecting the new choices."""
from prose_priority.checks import require
from prose_priority.design import canonical, digest, read, scenarios
from .design import CUT, LIMIT, ORIGINAL, RESULTS, prefix_id
from .evidence import audit_gate

def verify():
    gate=audit_gate(RESULTS)
    seal=digest((RESULTS/"development.json").read_bytes())
    ids=read(RESULTS/"eligible.json.gz")
    seen=set()
    families={s["family"] for s in scenarios()}
    batches=0
    files=sorted((RESULTS/"suffixes").glob("*.json.gz"))
    require(files,"No family was sealed")
    for path in files:
        family=path.name.removesuffix(".json.gz")
        data=read(path)
        require(family in families and data["source"]==gate["source"] and data["gate"]==seal,"Family provenance")
        assigned={k for k in ids if k.split("/")[0].rsplit("-",1)[0]==family}
        require(set(data["records"])==assigned and not (seen&assigned),"Family completeness")
        expected_batches=set()
        for world in (s for s in scenarios() if s["family"]==family):
            for frame in read(ORIGINAL/"decisions"/(world["id"]+".json.gz")):
                if not assigned.intersection(frame["ids"]):continue
                uid=digest(canonical(frame["ids"]));expected_batches.add(uid)
                batch=data["batches"][uid];device=batch["device"]
                require(batch["seed"]==frame["seed"] and device["device"]=="cuda:0" and device["dtype"]=="bfloat16"
                        and device["width"]==frame["device"]["width"] and device["original_rows"]==len(frame["ids"])==32
                        and device["original_tokens_matched"]==sum(len(r["tokens"]) for r in frame["outputs"])
                        and len(device["rng_at_73"])==64 and device["cache_tensors_checked"]>0
                        and 0<device["reserved_bytes"]<=30000000000 and 0<device["device_used_bytes"]<=32000000000,"Source batch or device")
                for k,original in zip(frame["ids"],frame["outputs"]):
                    if k not in assigned:continue
                    row=data["records"][k];tokens=row["tokens"];ended=row["stop"]=="eos"
                    require(row["seed"]==ids[k]["seed"] and row["batch"]==uid and
                            row["prefill"]==original["prefill"]==ids[k]["prefill"] and
                            row["cue_hash"]==original["cue_hash"]==ids[k]["cue_hash"] and
                            row["prefix_sha256"]==prefix_id(original)==ids[k]["prefix_sha256"],"Wrong native prefix")
                    require(row["total"]==CUT+len(tokens) and 0<len(tokens)==row["added"]<=LIMIT-CUT and
                            row["stop"] in ("eos","cap") and (ended or row["total"]==LIMIT) and
                            all(t not in (151643,151645) for t in tokens[:-1]) and ended==(tokens[-1] in (151643,151645)),"Native stopping")
        require(set(data["batches"])==expected_batches,"Batch completeness")
        batches+=len(expected_batches)
        seen.update(assigned)
    return len(seen),len(files),batches

if __name__=="__main__":
    count,families,batches=verify()
    print(f"Verified {count} registered suffixes in {families} sealed families and {batches} source batches")
