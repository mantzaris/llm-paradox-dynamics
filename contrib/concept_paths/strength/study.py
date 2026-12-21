"""Read all three series, retaining the pairing, verifying all trials and their histories."""
import argparse
import json
from pathlib import Path
import design_dose as cfg
import evidence_dose as v
import tension
import limits

ARMS = cfg.ARMS + tension.ARMS + limits.ARMS
NAMES = dict(zip(ARMS, cfg.NAMES + tension.NAMES + limits.NAMES, strict=True))


def secondary(folder, tok=None, spec=tension):
    meta = json.loads((folder/"manifest.json").read_text())
    assert meta["source"] == cfg.pilot.sha(Path(spec.__file__).read_bytes())
    assert meta["model"] == cfg.pilot.REV
    assert meta["arms"] == list(spec.ARMS) and meta["scales"] == spec.SCALE
    data = {}
    for k, parent in cfg.parents().items():
        assert meta["parents"][k] == (cfg.PILOT/(k+".sha256")).read_text().strip()
        b = cfg.raw_load(folder,k)
        assert b["task"] == k
        pool = v.keyed(b)
        assert len(pool) == len(b["records"]) == cfg.DRAWS*len(spec.ARMS)
        t = parent["history"]["task"]
        ids = b["insert_ids"]
        if spec is limits:
            assert meta["cue_source"] == cfg.pilot.sha(Path(tension.__file__).read_bytes())
            assert b["inserts"] == limits.choices(t)
            assert sum(x != y for x,y in zip(ids["easier"],ids["harder"],strict=True)) == 1
        else:
            assert b["inserts"] == {a:tension.cue(t,a) for a in ("help","hurt","causal")}
        assert sum(x != y for x,y in zip(ids["help"],ids["hurt"],strict=True)) == 1
        if tok:
            for a,text in b["inserts"].items():
                assert tok.encode(text,add_special_tokens=False) == ids[a]
        for d in range(cfg.DRAWS):
            for a in spec.ARMS:
                r = pool[a,d]
                seq = r["tokens"]
                assert r["seed"] == cfg.prescribed(k,d)
                assert 0 < len(seq) <= cfg.BUDGET and len(seq) == len(r["entropy"])
                assert all(0 <= h <= 4.322 for h in r["entropy"])
                assert not set(seq[:-1]).intersection(meta["eos"])
                stop = seq[-1] in meta["eos"]
                assert r["stop"] == ("eos" if stop else "budget")
                assert stop or len(seq) == cfg.BUDGET
                body = seq[:-1] if stop else seq
                assert all(r[j] == value for j,value in cfg.pilot.repeated(body).items())
                js = r["contrast_js"]
                assert len(js) == (cfg.PULSE if spec.SCALE.get(a,0) else 0)
                assert all(0 <= z <= 1.00001 for z in js)
                if spec is limits:
                    assert len(r["overlap"]) == len(js)
                    assert all(0 <= n <= cfg.pilot.K for n in r["overlap"])
                if tok:
                    for w,field in [(body,"text"),(body[:cfg.PULSE],"early"),(body[cfg.PULSE:],"late")]:
                        assert tok.decode(w,skip_special_tokens=False,clean_up_tokenization_spaces=False) == r[field]
        data[k] = b
    return data


def load(folder, tok=None, rated=True):
    a = v.checked(folder,tok=tok)
    b = secondary(folder/"causal",tok=tok)
    c = secondary(folder/"upper",tok=tok,spec=limits)
    assert list(a) == list(b) == list(c)
    rows = {k:v.keyed(a[k]) | v.keyed(b[k]) | v.keyed(c[k]) for k in a}
    marks = {}
    if rated:
        marks = v.review(folder,a) | v.review(folder/"causal",b) | v.review(folder/"upper",c)
        assert len(marks) == len(rows)*len(ARMS)*cfg.DRAWS
        for k,pool in rows.items():
            known = {}
            for (arm,d),r in pool.items():
                label = marks[k,arm,d]
                code = tuple(label[q] for q in ("level","status","concept"))
                assert code == known.setdefault(r["text"],code), (k,arm,d)
    return rows,marks


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",nargs="?",type=Path,default=cfg.HERE/"data")
    p.add_argument("--model-dir")
    p.add_argument("--unrated",action="store_true")
    opt = p.parse_args()
    tokenizer = None
    if opt.model_dir:
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(opt.model_dir,local_files_only=True)
    rows,marks = load(opt.folder,tokenizer,not opt.unrated)
    print(len(rows),"tasks,",sum(map(len,rows.values())),"verified traces,",
          len(marks),"verified ratings, tokenizer checked:",tokenizer is not None)
