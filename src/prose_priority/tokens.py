"""Verify every emitted token and each rendered native history on the model host."""
import base64
from transformers import AutoTokenizer
from recovery_confirmation.token_audit import token_bytes
from .checks import require
from .design import MODEL,digest,histories,history_key,read,render,scenarios,standing,update

def audit(folder,raw):
    reg=read(folder/"native-registry.json.gz")
    tok=AutoTokenizer.from_pretrained("Qwen/Qwen3-4B",revision=MODEL,local_files_only=True)
    require(digest(str(tok.chat_template).encode())==reg["template"],"Pinned tokenizer")
    ids=set(reg["instruction"])
    for seq in reg["parts"].values():ids.update(seq)
    for v in raw.values():ids.update(v["tokens"])
    values=token_bytes(tok,sorted(ids))
    def decode(seq):return b"".join(values[i] for i in seq).decode("utf-8",errors="replace")
    for v in raw.values():
        seq=v["tokens"]
        require(decode(seq[:-1] if v["stop"]=="eos" else seq)==v["answer"] and digest(decode(seq).encode())==v["raw_sha"],"Original answer token/byte identity")
    marker="MatchProseCueBoundary"
    parts={h:decode(t) for h,t in reg["parts"].items()}
    for s in [*scenarios(True),*scenarios()]:
        for n,m,r,b,p in histories():
            turns=[dict(role="user",content=standing(s)),dict(role="assistant",content=reg["forms"][s["id"]]["forms"][n]+"\n"+marker),
                   dict(role="user",content=update(s,m)),dict(role="assistant",content="Noted."),dict(role="user",content=render(s,r,b,p))]
            expected=tok.apply_chat_template(turns,tokenize=False,add_generation_prompt=True,enable_thinking=False)
            h=reg["histories"][history_key(s,n,m,r,b,p)]
            require(expected.split(marker)==[parts[h["left"]],parts[h["right"]]],"Printed input differs from saved model tokens")
    return dict(outputs=len(raw),histories=len(reg["histories"]),model=MODEL,
                bytes={str(i):base64.b64encode(value).decode() for i,value in values.items()})
