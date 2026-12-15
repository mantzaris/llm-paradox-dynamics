"""Recover the exact native message boundaries for every target and every sibling from committed logic and external archives."""
import argparse
from transformers import AutoTokenizer
from first_decision.design import frame,world,self_blocks,SPEC,sha
from first_decision.runtime import CONFIG,load,save,schedule,own_schedule
from paradox_study.core import restore,canonical
def main():
    ap=argparse.ArgumentParser();ap.add_argument("split");ap.add_argument("--aliases",action="store_true");a=ap.parse_args();split=a.split
    notes=load("own-review-"+split+".json.gz");frames={};tails={};edits={};parents={}
    if a.aliases:
        listed=load("alias-audit.json.gz")["additional"]
        notes={k:dict(eligible=k in listed,edits=listed[k]["edits"] if k in listed else {}) for k in notes}
    def put(d,ids,text):
        h=sha(canonical(ids));entry=dict(ids=ids,text=text)
        if h in d and d[h]!=entry:raise ValueError("Token dictionary collision")
        d[h]=entry;return h
    for model in SPEC["models"]:
        spec=CONFIG["models"][model];tok=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
        def dec(ids):return tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        ack=load("ack-"+split+"-"+model+".json")
        for kind in (("alias",) if a.aliases else ("planted","self")):
            blocks=([b for b in schedule(split) if b["model"]==model] if kind=="planted" else
                    [b for n in own_schedule(split) if n["model"]==model and notes[n["id"]]["eligible"] for b in self_blocks(n)])
            for b in blocks:
                f=frame(b["key"],b["mapping"],b["order"]);t=world(f,b["target"],b["available"],b["prefer"])
                if kind=="planted" and not ack[b["frame_id"]]["choice_free"]:continue
                src=restore("ack-"+split,b["frame_id"]) if kind=="planted" else restore("own-notes-"+split,b["note"])
                first=f["first"] if kind=="planted" else f["self_first"]
                rendered=tok.apply_chat_template([dict(role="user",content=first)],tokenize=False,add_generation_prompt=True,enable_thinking=False)
                if src["prefix"]!=tok.encode(rendered,add_special_tokens=False):raise ValueError("Initial template differs")
                parent_id=kind+"-"+src["id"]
                parents[parent_id]=dict(model=model,first=first,initial=put(frames,src["prefix"],dec(src["prefix"])),emitted=src["raw"],thinking=src["thinking_text"])
                for arm in b["arms"]:
                    for ep in ("decision","belief"):
                        uid=b["id"]+"-"+arm+"-"+ep;r=restore(kind+"-"+split,uid)
                        cut=r["common_n"];last=r["history_n"];ids=r["prefix"]
                        shared,change,end=ids[:cut],ids[cut:last],ids[last:]
                        if kind=="planted":
                            if common_bad(src,ack[b["frame_id"]],shared,dec):raise ValueError("Prior choice audit failed")
                            expected=("\n"+f["notes"][arm]) if arm!="baseline" else ""
                        else:
                            if shared!=src["prefix"]:raise ValueError("Own note root differs")
                            expected=notes[b["note"]]["edits"][arm]
                        if dec(change)!=expected or t[ep] not in dec(end):raise ValueError("Decoded note or delayed prompt differs "+uid)
                        if dec(shared+change)!=dec(shared)+expected or dec(ids)!=dec(shared)+expected+dec(end):raise ValueError("Tokenizer changed a splice")
                        if put(frames,shared,dec(shared))!=r["common_sha"] or put(tails,end,dec(end))!=r["tail_sha"]:raise ValueError("Boundary ancestry")
                        put(edits,change,expected)
    save(("native-alias-dictionary-" if a.aliases else "native-dictionary-")+split+".json.gz",dict(parents=parents,common=frames,tails=tails,additions=edits))
    print("Verified native decoded prompts, choice-free prefixes, interventions and sibling boundaries for",split)
def common_bad(source,ack,ids,decode):
    p=source["prefix"]
    return ids[:len(p)]!=p or decode(ids[len(p):])!=ack["native"] or source["tokens"][:len(ids)-len(p)]!=ids[len(p):] or source["thinking_text"]!=""
if __name__=="__main__":main()
