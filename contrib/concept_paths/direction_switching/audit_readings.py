"""Check annotation coverage and surface possible punctuation / case disagreements."""
import argparse
import json
from pathlib import Path
import re
import unicodedata
import design_direction as cfg
from read_direction import labels


def normalize(s):
    return re.sub(r"[^\w]+"," ",unicodedata.normalize("NFKC",s).casefold()).strip()


def audit(data):
    books=json.loads((cfg.HERE/"readings.json").read_text())
    extra=cfg.HERE/"gain_readings.json"
    add=json.loads(extra.read_text()) if extra.exists() else {}
    ext=cfg.HERE/"request_readings.json"
    extra_books=json.loads(ext.read_text()) if ext.exists() else {}
    total=0
    print(len(books),"answered packets")
    for k,book in books.items():
        b=cfg.read(data/"paths",k)
        look,_=labels(b,book)
        if k in add:
            from analyze_gain import all_labels
            look=all_labels(data,b,book,add[k])
        if k in extra_books:
            from analyze_request import labeled
            look=labeled(data,b["task"])[2]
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
