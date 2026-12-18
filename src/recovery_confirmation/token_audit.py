"""Bind the recorded token IDs to the printed prompts and answers without refitting or generation."""
import base64
import fcntl
import os
from pathlib import Path
from transformers import AutoTokenizer
from control_replay.common import monitor,source
from paradox_study.core import data_root
from .design import MODEL,REFERENCE,canonical,digest,histories,key,read,reveal,save,scenarios,standing,update

def token_bytes(tok,ids):
    """Invert the byte-level BPE alphabet, retaining the tokenizer's added tokens verbatim."""
    printable=[*range(33,127),*range(161,173),*range(174,256)]
    order=printable+[b for b in range(256) if b not in printable]
    inverse={chr(b if i<len(printable) else 256+i-len(printable)):b for i,b in enumerate(order)}
    added=set(tok.added_tokens_decoder)
    values={}
    for i in ids:
        token=tok.convert_ids_to_tokens(i)
        values[i]=token.encode() if i in added else bytes(inverse[c] for c in token)
    return values
def audit():
    dest=data_root()/"products";reg=read(dest/"native-registry.json.gz");summ=read(dest/"summary.json")
    tok=AutoTokenizer.from_pretrained("Qwen/Qwen3-4B",revision=MODEL,local_files_only=True)
    if digest(str(tok.chat_template).encode())!=reg["template"]:raise ValueError("Template mismatch")
    ids=set(reg["instruction"])
    for p in reg["parts"].values():ids.update(p)
    frames={sid:read(dest/"decisions"/(sid+".json.gz")) for sid in summ["family_files"]}
    for batches in frames.values():
        for frame in batches:
            for row in frame["outputs"]:ids.update(row["tokens"])
    raw=token_bytes(tok,sorted(ids))
    def decode(seq):return b"".join(raw[i] for i in seq).decode("utf-8",errors="replace")
    checked=0
    for batches in frames.values():
        for frame in batches:
            for v in frame["outputs"]:
                seq=v["tokens"];word=decode(seq)
                if digest(word.encode())!=v["raw_sha"] or decode(seq[:-1] if v["stop"]=="eos" else seq)!=v["answer"]:
                    raise ValueError("Native token/answer mismatch")
                checked+=1
    n=0
    for s in [*scenarios(True),*scenarios()]:
        for form,msg,r,b in histories(s):
            ref=reg["histories"][key(s,form,msg,r,b)];left=decode(reg["parts"][ref["left"]]);right=decode(reg["parts"][ref["right"]])
            note=reg["forms"][s["id"]]["forms"][form]
            messages=[dict(role="user",content=standing(s)),dict(role="assistant",content=note+"\n"),dict(role="user",content=update(s,msg)),
                      dict(role="assistant",content="Noted."),dict(role="user",content=reveal(s,r,b))]
            # The chat template may trim a trailing newline. A marker fixes the pilot's insertion boundary.
            marker="ResolveNativeAuditBoundary";messages[1]["content"]+=marker
            expected=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,enable_thinking=False)
            if expected.split(marker)!=[left,right]:raise ValueError("Native prefix or suffix drift")
            n+=1
    save(dest/"token-audit.json.gz",dict(source=source(),generation=summ["generation_source"],model=MODEL,
         histories=n,outputs=checked,byte_dictionary={str(k):base64.b64encode(v).decode() for k,v in raw.items()}))
if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("recovery-confirmation","token-audit",baseline=REFERENCE):audit()
    print("CLOSED token audit",flush=True)
