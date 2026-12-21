"""Literal language checks on model-generated tokens only. Never include the inserted cue."""
import argparse, json
from pathlib import Path
from collections import Counter
import design_tone as cfg
from analyze_tone import REFUSAL, SWEAR


def scan(data,tok):
    counts = {a:Counter() for a in cfg.ARMS}
    flags = []
    for part,ts in cfg.GROUPS.items():
        meta = json.loads((data/part/"manifest.json").read_text())
        for lens in cfg.base.DIRECTIONS:
            for f in ("p","r","n"):
                for v in (0,1):
                    for suffix in (("","e") if f!="n" else ("",)):
                        seq = [meta["cues"][cfg.cue_key(f,q,v,lens)+suffix] for q in ("emphatic","mild","strong")]
                        assert len({len(x) for x in seq})==1
        for t in ts:
            b = cfg.base.read(data/part,t["id"])
            for p in b["paths"]:
                a = p["arm"]
                if a=="history":
                    continue
                for j,r in enumerate(p["steps"],9):
                    c = counts[a]
                    c["positions"] += 1
                    for stage,text in [("middle",tok.decode(r["bridge"],skip_special_tokens=False,
                                                       clean_up_tokenization_spaces=False)),("final",r["text"])]:
                        for kind,pattern in (("refusal",REFUSAL),("swear",SWEAR)):
                            m = pattern.search(text)
                            key = f"{stage}_{kind}_{j}"
                            c[key] += int(m is not None)
                            if m:
                                flags.append([t["id"],p["start"],p["draw"],a,j,stage,kind,m.group()])
    assert all(v["positions"]==192 for v in counts.values())
    return dict(counts=counts,flags=flags)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.DATA)
    p.add_argument("--model-dir",required=True)
    p.add_argument("--check",action="store_true")
    args = p.parse_args()
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    result = scan(args.data,tokenizer)
    dest = args.data/"markers.json"
    if args.check:
        assert json.loads(dest.read_text()) == result
    else:
        cfg.base.core.save(dest,result)
    print("Lexical checks complete.")
