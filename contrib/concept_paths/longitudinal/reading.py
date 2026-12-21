"""Shuffled reading sets. Check all labels and supporting spans against the transcripts."""
import argparse
import gzip
import json
import random
from pathlib import Path

import plan
import recover
from plan import HERE, pilot
from records import answers, checked, packets, tracking, FINAL_ARMS, TRACK_ARMS


def fixes(data):
    for k,b in data.items():
        group = [p for p in b["paths"] if p["arm"] in FINAL_ARMS]
        random.Random("adjustment-reader-01/"+k).shuffle(group)
        for i,p in enumerate(group, 1):
            yield f"{k}-F{i:02d}", k, p


def recovered(folder, data):
    raw = (folder/"recovery.json.gz").read_bytes()
    assert pilot.sha(raw) == (folder/"recovery.sha256").read_text().strip()
    obj = json.loads(gzip.decompress(raw))
    assert obj["source"] == pilot.sha(Path(recover.__file__).read_bytes())
    assert obj["revision"] == pilot.REV and obj["prompt"] == recover.RECALL
    assert obj["parents"] == {k:(folder/(k+".sha256")).read_text().strip() for k in data}
    table = {(x["task"],x["arm"],x["draw"],x["version"]):x for x in obj["records"]}
    assert len(table) == len(obj["records"])
    assert set(table) == {(k,a,d,v) for k in data for a in TRACK_ARMS
                          for d in range(plan.DRAWS) for v in ("full","anchor")}
    eos = set(plan.manifest(folder)["eos"])
    for x in table.values():
        assert x["text"].strip() and not eos.intersection(x["tokens"][:-1])
        assert len(x["tokens"]) <= 112
        assert x["stop"] == ("eos" if x["tokens"][-1] in eos else "cap")
        assert x["stop"] == "eos" or len(x["tokens"]) == 112
    return table


def eligible(data, traces, table):
    group = []
    for code,k,p,m in tracking(data):
        mark = traces[code]
        if "0" in mark and "5" not in mark:
            for v in ("anchor","full"):
                group.append((code,k,p,m,v,table[k,p["arm"],p["draw"],v]))
    random.Random("retell-01").shuffle(group)
    for i,row in enumerate(group, 1):
        yield (f"X{i:03d}", *row)


def cited(phrase, passage):
    assert isinstance(phrase,str) and phrase.strip() and phrase in passage.replace("\n"," "), phrase


def labels(folder, data, pending=False):
    get = lambda name: json.loads((folder/(name+".json")).read_text())
    final, trace, fix = get("final_reading"), get("tracking"), get("adjustment")
    assert set(final) == {c for c,_,_ in packets(data)}
    assert set(trace) == {c for c,_,_,_ in tracking(data)}
    assert set(fix) == {c for c,_,_ in fixes(data)}
    for code,k,p in packets(data):
        row = final[code]
        for key,value in row["methods"].items():
            assert key.strip()
            cited(value,answers(p)[5])
        if row["flag"]:
            flag,quote = row["flag"]
            assert flag in ("off","tension","risk")
            cited(quote,answers(p)[5])
    for code,k,p,m in tracking(data):
        for t,quote in trace[code].items():
            assert t in list("012345")
            cited(quote,answers(p)[int(t)])
    for code,k,p in fixes(data):
        assert fix[code].strip() and len(fix[code]) < 70
    if pending:
        return final,trace,fix
    recall = get("recall_reading")
    table = recovered(folder, data)
    block = list(eligible(data,trace,table))
    assert set(recall) == {r[0] for r in block}
    for h,code,k,p,m,v,r in block:
        if recall[h] is not None:
            cited(recall[h],r["text"])
    return final,trace,fix,recall


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=HERE/"data")
    parser.add_argument("--show",choices=["fix","recall","check"],default="check")
    parser.add_argument("--task")
    args = parser.parse_args()
    data = checked(args.folder, partial=bool(args.task))
    if args.show == "fix":
        for c,k,p in fixes(data):
            if not args.task or args.task==k:
                print(c, *(s.replace("\n"," ").replace(" (45 words)","") for s in answers(p)[2:4]),sep=" | ")
    elif args.show == "recall":
        _,tr,_ = labels(args.folder,data,pending=True)
        for h,code,k,p,m,v,row in eligible(data,tr,recovered(args.folder,data)):
            print(h,k,m["method"],"|",tr[code]["0"],"|",row["text"].replace("\n"," "))
    else:
        print("Verified", [len(x) for x in labels(args.folder,data)])
