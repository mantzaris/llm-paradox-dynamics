"""Assemble both histories for the first requirement line accepted by the action scorer."""
import gzip
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from priority_clause.design import OUT, sources
from priority_study.design import ENDPOINTS, canonical, message, read, reveal, standing, stem, terms

def packet():
    fresh=read(OUT/"endpoints.json.gz")
    audit=read(OUT/"reading-lines.json.gz")
    old=(read(OUT/"contemporaneous.json.gz") if read(OUT/"summary.json")["comparison"]=="contemporaneous"
         else read(ROOT/"results/control_replay/priority-endpoints.json.gz"))
    ids=sorted(k for k,r in fresh.items() if r["endpoint"]=="decision" and r["printed"]["value"] is not None
               and audit.get("clauses/"+k,{}).get("requirement_match"))
    if not ids:return None
    uid=ids[0];src=fresh[uid]["source"];n=sources()[src]
    case=dict(id=src,example=uid,note=n["text"],standing=standing(n),names=terms(n)["names"],focal=n["focal"],
              span=read(OUT/"spans.json.gz")[src],variants={})
    for rank in ("corrected","alternative"):
        for guard in (False,True):
            for cond in ("neutral","correction"):
                key=stem(src,rank,guard,cond)
                rec={}
                for arm,rows in (("untreated",old),("clauses",fresh)):
                    rec[arm]={ep:{f:rows[key+"-"+ep][f] for f in ("final","raw_sha256","stop","printed","n_output")} for ep in ENDPOINTS}
                case["variants"][key]=dict(addendum=message(n,cond,guard),requests={ep:reveal(n,rank,ep) for ep in ENDPOINTS},
                     rank=rank,guard=guard,condition=cond,records=rec)
    return case

if __name__=="__main__":
    (OUT/"reading-case.json.gz").write_bytes(gzip.compress(canonical(packet()),mtime=0))
