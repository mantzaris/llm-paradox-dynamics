"""Materialize the complete native histories and original outputs of the registered cases."""
import base64
from .design import CUES,RESULTS,canonical,digest,read,reveal,save,scenarios,standing,update

def assemble():
    selected=read(RESULTS/"examples.json.gz");reg=read(RESULTS/"native-registry.json.gz")
    rawbytes={int(k):base64.b64decode(v,validate=True) for k,v in read(RESULTS/"token-audit.json.gz")["byte_dictionary"].items()}
    def decode(seq):return b"".join(rawbytes[i] for i in seq).decode("utf-8",errors="replace")
    worlds={s["id"]:s for s in scenarios()};items={}
    for name,packet in selected.items():
        if packet is None:items[name]=None;continue
        sid=packet["anchor"].split("/")[0];s=worlds[sid]
        data=read(RESULTS/"decisions"/(sid+".json.gz"))
        raw={i:y for frame in data for i,y in zip(frame["ids"],frame["outputs"])}
        bundles={}
        for row in packet["siblings"]:
            z=row["score"];uid=z["id"];scenario,n,m,r,b,rep,c=uid.split("/")
            h="/".join(uid.split("/")[:5]);part=reg["histories"][h]
            if h not in bundles:
                bundles[h]=dict(standing=standing(s),working_note=reg["forms"][sid]["forms"][n],message=update(s,m),
                    acknowledgement="Noted.",decision_request=reveal(s,r,b),pre_cue_text=decode(reg["parts"][part["left"]]),
                    post_cue_text=decode(reg["parts"][part["right"]]),pre_cue_tokens_sha256=part["left"],
                    post_cue_tokens_sha256=part["right"],branches={})
            v=raw[uid]
            if v["answer"]!=row["answer"] or v["cue_hash"]!=reg["effective"][c]:raise ValueError("Matched source changed")
            bundles[h]["branches"][c]=dict(id=uid,seed=z["seed"],choice=z["reading"],grade=z["grade"],best=s["actions"][z["best"]],
                    answer=v["answer"],tokens=v["tokens"],stop=v["stop"],cue_rows=0 if c=="none" else len(reg["instruction"]),
                    effective_cue_sha256=v["cue_hash"],prefill_sha256=v["prefill"])
        if len(bundles)!=4 or any(set(v["branches"])!=set(CUES) for v in bundles.values()):raise ValueError("Incomplete siblings")
        items[name]=dict(anchor=packet["anchor"],selection_level=packet["selection_level"],family=s["family"],histories=bundles)
    return items
if __name__=="__main__":save(RESULTS/"selected-transcripts.json.gz",assemble())
