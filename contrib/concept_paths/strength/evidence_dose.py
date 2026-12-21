"""Verify matched windows, then group identical passages within task for masked review."""
import argparse
import json
from pathlib import Path
import random
import re
import design_dose as cfg
from design_dose import ARMS, OLD, NEW, HERE, BUDGET, PULSE, DRAWS, pilot


def keyed(b):
    return {(r["arm"],r["draw"]):r for r in b["records"]}


def checked(folder,partial=False,tok=None):
    meta=json.loads((folder/"manifest.json").read_text())
    parents=cfg.parents()
    assert meta["arms"]==list(ARMS) and meta["gain"]==cfg.GAIN
    assert meta["pulse"]==PULSE and meta["budget"]==BUDGET and meta["draws"]==DRAWS
    assert meta["model"]==pilot.REV and meta["weights"]==pilot.WEIGHTS
    for name,h in meta["sources"].items():
        assert pilot.sha((HERE/name).read_bytes())==h, name
    out={}
    for k,parent in parents.items():
        if partial and not (folder/(k+".sha256")).exists():
            continue
        assert meta["parents"][k]==(cfg.PILOT/(k+".sha256")).read_text().strip()
        b=cfg.raw_load(folder,k)
        assert b["task"]==k
        mapping=keyed(b)
        assert len(mapping)==len(b["records"])==len(ARMS)*DRAWS
        old=keyed(parent)
        h=parent["history"]
        assert len(b["inserts"])==len(NEW)*DRAWS
        lengths=set()
        for d in range(DRAWS):
            for a in ARMS:
                r=mapping[a,d]
                ids=r["tokens"]
                assert r["seed"]==cfg.prescribed(k,d)
                assert 0<len(ids)<=BUDGET and len(ids)==len(r["entropy"])
                assert all(0<=v<=4.322 for v in r["entropy"])
                assert not set(ids[:-1]).intersection(meta["eos"])
                assert r["stop"]==("eos" if ids[-1] in meta["eos"] else "budget")
                assert r["stop"]=="eos" or len(ids)==BUDGET
                body=ids[:-1] if r["stop"]=="eos" else ids
                if tok:
                    for seq,field in ((body,"text"),(body[:PULSE],"early"),(body[PULSE:],"late")):
                        assert tok.decode(seq,skip_special_tokens=False,clean_up_tokenization_spaces=False)==r[field]
                if a in OLD:
                    assert ids==old[a,d]["tokens"][:BUDGET]
                    assert r["entropy"]==old[a,d]["entropy"][:BUDGET]
                else:
                    q=b["inserts"][d*len(NEW)+NEW.index(a)]
                    assert (q['arm'],q['draw'])==(a,d)
                    assert cfg.insert(h["task"],a,d)==(q["text"],q["reference"])
                    if a in cfg.COUNTS or a in cfg.GAIN:
                        lengths.add(q["length"])
                        if tok:
                            for text in filter(None,[q["text"],q["reference"]]):
                                assert len(tok.encode(text,add_special_tokens=False))==q["length"]
                    assert len(r["contrast_js"])==(PULSE if a in cfg.GAIN else 0)
                    assert len(set(r["first"]["top20"]))==20
                assert all(r[j]==v for j,v in pilot.repeated(body).items())
        assert len(lengths)==1
        out[k]=b
    return out


def packets(data):
    for k,b in data.items():
        unique={}
        for r in b["records"]:
            unique.setdefault(r["text"],[]).append(r)
        groups=list(unique.values())
        random.Random("blind-concepts-d1/"+k).shuffle(groups)
        for i,rows in enumerate(groups,1):
            yield f"{k}-{i:02d}",k,rows


def clean(s):
    return " ".join(s.replace("</think>"," ").split())


def compact(s):
    """Compress literal repetition for inspection only. Full original text is always saved."""
    s=clean(s)
    for _ in range(2):
        s=re.sub(r"(.{10,270}?)\1{1,}",r"\1[…repeat…]",s)
    return s


def review(folder,data):
    marks=json.loads((folder/"review.json").read_text())
    assert set(marks)=={c for c,k,rr in packets(data)}
    result={}
    for code,k,rr in packets(data):
        item=marks[code]
        assert item["status"] in ("linked","drift","repeat","mixed")
        assert item["level"] in (0,1,2)
        if item["level"]:
            assert item["status"] in ("linked","mixed") and item["concept"]
            assert clean(item["quote"]) and clean(item["quote"]) in clean(rr[0]["text"]), (code,item)
        for r in rr:
            result[k,r["arm"],r["draw"]]=dict(packet=code,**item)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",nargs="?",type=Path,default=HERE/"data")
    parser.add_argument("--task")
    parser.add_argument("--model-dir")
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--full",action="store_true")
    args=parser.parse_args()
    tok=None
    if args.model_dir:
        from transformers import AutoTokenizer
        tok=AutoTokenizer.from_pretrained(args.model_dir,local_files_only=True)
    data=checked(args.folder,partial=bool(args.task),tok=tok)
    if args.task:
        k=args.task
        print(cfg.parents()[k]["history"]["prefix"])
        for c,_,rr in packets({k:data[k]}):
            print(c[-2:],(clean if args.full else compact)(rr[0]["text"]))
    else:
        print(len(data),"tasks",sum(len(b["records"]) for b in data.values()),"rows",
              len(list(packets(data))),"unique passages")
        if args.review:
            print(len(review(args.folder,data)),"masked labels verified")
