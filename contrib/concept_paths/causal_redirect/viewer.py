"""Build a local transition explorer. It never renders the sampled private scratch tokens."""
import argparse,json
from pathlib import Path
import analyze
import design_redirect as cfg
import audit,validate


def build(data):
    ans=validate.load(data)
    votes=validate.votes(data,ans)
    reviews=audit.join(data)
    result=dict(arms=cfg.NAMES,primary=list(audit.PRIMARY),starts=list(cfg.STARTS),names=cfg.MEANING,items={})
    for k,b in ans.items():
        t=b["task"]
        item={key:t[key] for key in ["family","question","unit","volume","action"]}
        item["rows"]={s:[{} for _ in range(cfg.DRAWS)] for s in cfg.STARTS}
        labels={(r["start"],r["draw"],r["arm"]):r for r in reviews[k]}
        for r in b["rows"]:
            start,d,a=r["start"],r["draw"],r["arm"]
            votes_here=votes[k][r["text"]]
            q=labels.get((start,d,a))
            item["rows"][start][d][a]=dict(text=r["text"],code=votes_here[0],
                split=votes_here[1]!=votes_here[2],audit=None if q is None else q["label"],
                measure=None if q is None else q["measure"],induced=None if q is None else q["induced"])
        result["items"][k]=item
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--data",type=Path,default=cfg.HERE/"data")
    args=p.parse_args()
    data=json.dumps(build(args.data),separators=(",",":"),ensure_ascii=False).replace("<",r"\u003c")
    args.output.write_text((cfg.HERE/"reader.html").read_text().replace("__DATA__",data))
