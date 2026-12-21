"""Reconstruct the treatment-hidden packets or attach their saved readings."""
import argparse,json,random,re
from pathlib import Path
import discovery as cfg
from discovery import HERE,core


def packet(data,k):
    texts=sorted({r["text"] for r in cfg.read(data/"answers",k)["rows"]})
    random.Random(cfg.seed(k,0,"blind")).shuffle(texts)
    return texts


def digest(texts):
    return core.sha(json.dumps(texts,ensure_ascii=False).encode())


def decode(t,items,b):
    assert b["sha256"]==digest(items),t["id"]
    names=b["names"].copy()
    if t["study"]=="topic":
        names.update(a=t["a"],b=t["b"])
    names["x"]="No clear proposal"
    coarse={c:c for c in names}
    seen=set()
    for block in b["merge"].split():
        assert len(block)>1 and len(block)==len(set(block)) and set(block)<=set(names)-{"x"}
        assert not set(block)&seen
        seen.update(block)
        for c in block:
            coarse[c]=block[0]
    codes=b["codes"].split()
    assert len(codes)==len(items)
    out={}
    for i,(text,code) in enumerate(zip(items,codes,strict=True)):
        assert re.fullmatch(r"[a-zA-Z]\??!?",code)
        c=code[0]
        out[text]=dict(number=i+1,code=c,name=names[c],valid=c!="x" and len(code)==1,
                       leakage="!" in code,broad=coarse[c],raw=code)
    return out


def joined(data):
    table=json.loads((HERE/"readings.json").read_text())
    assert set(table)=={t["id"] for t in cfg.tasks()}
    out={}
    for t in cfg.tasks():
        k=t["id"]
        key=decode(t,packet(data,k),table[k])
        out[k]=[{**{j:r[j] for j in ("draw","arm","start","text","stop")},**key[r["text"]]}
                for r in cfg.read(data/"answers",k)["rows"]]
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path,nargs="?",default=HERE/"data")
    p.add_argument("--begin",type=int,default=1)
    p.add_argument("--end",type=int,default=28)
    p.add_argument("--join",action="store_true")
    args=p.parse_args()
    if args.join:
        print(json.dumps(joined(args.data),ensure_ascii=False,indent=2))
    else:
        for t in cfg.tasks()[args.begin-1:args.end]:
            k=t["id"]
            items=packet(args.data,k)
            print(k,len(items),digest(items),t["question"],t.get("a",""),t.get("b",""))
            for n,text in enumerate(items,1):
                print(n," ".join(text.split()))
