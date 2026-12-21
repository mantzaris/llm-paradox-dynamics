"""Check annotation coverage and surface possible punctuation / case disagreements."""
import argparse
import json
from pathlib import Path
import re
import unicodedata
import design_adaptive as cfg
from read_adaptive import labels


def normalize(s):
    return re.sub(r"[^\w]+"," ",unicodedata.normalize("NFKC",s).casefold()).strip()


def audit(data):
    books=json.loads((cfg.HERE/"readings.json").read_text())
    import analyze_late as follow
    extra=cfg.HERE/"late_readings.json"
    late_books=json.loads(extra.read_text()) if extra.exists() else {}
    total=0
    print(len(books),"answered packets")
    for k,book in books.items():
        b=cfg.read(data/"paths",k)
        look,_=labels(b,book)
        if k in late_books:
            more=late_books[k]
            spec=dict(more,names={**book["names"],**more["names"]},merge="")
            items=follow.packet(data,b)
            look.update(follow.rd.classify(b["task"],items,spec)[0])
        total+=len(look)
        seen={}
        for answer,v in look.items():
            key=normalize(answer)
            first=seen.setdefault(key,v)
            if v["raw"]!=first["raw"]:
                print(k,first["number"],first["raw"],v["number"],v["raw"],key)
    print("Reviewed texts",total)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path,nargs="?",default=cfg.HERE/"data")
    args=p.parse_args()
    audit(args.data)
