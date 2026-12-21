"""Verify archives and every shared history. Tokenizer and embedding checks are optional."""
import argparse
from pathlib import Path
import json
import math
import design_tone as cfg
from design_tone import base, parent
from detector import Reader


def verify(data, tok=None, reader=None, partial=False):
    nt = slots = unique = 0
    library, guided = cfg.library()
    for part,tasks in cfg.GROUPS.items():
        folder = data/part
        if partial and not (folder/"manifest.json").exists():
            continue
        info = json.loads((folder/"manifest.json").read_text())
        old = json.loads((cfg.OLD/"data"/part/"manifest.json").read_text())
        assert info["sources"] == cfg.sources() and info["parents"] == cfg.provenance(part)
        assert info["draws"] == list(cfg.draws(part)) and info["model"] == base.core.REV
        assert info["arms"] == list(cfg.ARMS) and info["cut"] == cfg.CUT
        assert info["request"] == parent.ASK and info["batch"] == cfg.BATCH
        assert info["max_cost"] == cfg.LIMIT and set(info["cues"]) == set(library)
        for k in ("model","request","draws","gpu","eos","exclude","torch","transformers"):
            assert info[k] == old[k]
        for a in guided:
            assert sum(x != y for x,y in zip(info["cues"][a],info["cues"][a+"e"],strict=True)) == 1
            assert library[a].replace("gets harder","gets easier") == library[a+"e"]
        if tok:
            def enc(s):
                return tok.encode(s,add_special_tokens=False)
            assert info["cues"] == {k:enc(v) for k,v in library.items()}
        for t in tasks:
            if partial and not (folder/(t["id"]+".sha256")).exists():
                continue
            nt += 1
            b = base.read(folder,t["id"])
            ref = cfg.opening(part,t)
            assert {**b,"paths":[]} == {**ref,"paths":[]}
            table, expected = cfg.prev.index(b), cfg.prev.index(ref)
            assert len(table) == len(b["paths"]) == 4*27 and list(table) == list(expected)
            if tok:
                chat = tok.apply_chat_template([dict(role="user",content=parent.prompt(t,True))],
                          tokenize=False,add_generation_prompt=True,enable_thinking=True)
                assert enc(chat) == b["prompt"]
            if reader:
                reader.add([t[s] for s in cfg.STARTS]+[r["text"] for p in b["paths"] for r in p["steps"]])
            for s in cfg.STARTS:
                for d in cfg.draws(part):
                    assert table[s,d,"history"] == expected[s,d,"history"]
                    assert all(len(table[s,d,a]) == 2 for a in cfg.ARMS)
                    for f in ("p","r"):
                        lens = cfg.frame(t,s,d)
                        k = table[s,d,f+"_neutral"][0]["action"]
                        assert info["cues"][k] == old["cues"][f+"."+lens]
            for j in (cfg.CUT,cfg.CUT+1):
                shared, prefixes = {}, {}
                for key,rows in cfg.jobs(b,j):
                    slots += 1
                    (k,s,d), past, a = key
                    r = rows[j-cfg.CUT]
                    assert r["action"] == a and r["seed"] == base.seed(k,s,d,j)
                    assert prefixes.setdefault((s,d,past),r["prefix"]) == r["prefix"]
                    if key in shared:
                        assert shared[key] == r
                        continue
                    shared[key] = r
                    assert len(r["bridge"]) == len(r["H"]) == base.THINK
                    assert not set(info["exclude"]) & set(r["bridge"])
                    assert all(0 <= v <= math.log2(base.core.K)+1e-5 for v in r["H"]+r["answer_H"])
                    tokens = r["tokens"]
                    assert 1 <= len(tokens) <= base.LIMIT and len(tokens) == len(r["answer_H"])
                    stop = tokens[-1] in info["eos"]
                    assert not set(tokens[:-1]) & set(info["eos"]) and (stop or len(tokens)==base.LIMIT)
                    assert r["stop"] == ("eos" if stop else "budget")
                    assert -1 <= r["previous"] <= r["score"] <= 1 and 0 <= r["nearest"] <= j
                    assert list(r["coverage"]) == list(base.BENEFITS)
                    if tok:
                        assert enc(base.history(t,b["native"],s,list(past))) == r["prefix"]
                        assert tok.decode(tokens[:-1] if stop else tokens,skip_special_tokens=False,
                                  clean_up_tokenization_spaces=False) == r["text"]
                    if reader:
                        ref_scores = reader.compare([t[s],*past],r["text"])
                        for m in ("previous","score"):
                            assert abs(ref_scores[m]-r[m]) < 1e-5
                        assert all(abs(v-r["coverage"][w]) < 1e-5 for w,v in ref_scores["coverage"].items())
                if j == cfg.CUT:
                    assert len(prefixes) == 4 and len(shared) == 104
                unique += len(shared)
    assert nt > 0 and (partial or nt == 24) and slots == nt*208
    print("Checked",nt,"questions,",slots,"experimental positions,",unique,"model samples",
          "including tokenizer" if tok else "offline", "and re-embedding" if reader else "")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=cfg.DATA)
    p.add_argument("--partial",action="store_true")
    p.add_argument("--model-dir")
    p.add_argument("--encoder",type=Path)
    args = p.parse_args()
    tok = None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    verify(args.data,tok,Reader(args.encoder) if args.encoder else None,args.partial)
