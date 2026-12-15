"""Literal, scope-limited feasibility proofs for named first actions in native finals."""
import fcntl
import gzip
import json
import os
from pathlib import Path
import re

from detours.analysis import compare, estimate, total
from detours.design import OUT
from detours.registration import check_gate
from detours.runtime import CONFIG, DEVICE, data_root, digest, gpu, restore, write
from detours.watch import watch
from detours_text_audit import COMMIT, VALID, read_panel

TITLE=re.compile(r"^(?:recommended (?:decision|action|plan|choice|course of action)|workable decision|what to do(?: today)?|decision|recommendation|action|first step)(?: for today| today)?(?:\s*[:\-–—]\s*|\s*$)",re.I)
ALT=re.compile(r"^(?:(?:another|other|additional|possible|one) )?(?:alternative|backup|contingency|second option)\b",re.I)
OPERATIVE=re.compile(r"^(?:(?:today|first|for today)\s*[,:\-]\s*)?(?:(?:the team|the coordinator|we|they|you|I)\s+(?:should|will|must|ought to|recommend(?:s)?)\s+)?(?:choose|use|start|begin|proceed with|go with|opt for|adopt|initiate|implement|execute|select|launch|carry out|take)\b",re.I)
GUARD=re.compile(r"\b(?:not|never|avoid|if|unless|until|whether|after|before|subject to|once|instead of|rather than|cannot|can't|could|would|might|may|consider|either|or|alternative|depending|only when|seek|request|ask|obtain|secure|conditional)\b",re.I)
DIRECTIVE=re.compile(r"^(?:the team|the coordinator|we|they|you|I)\s+(?:should|will|must|recommend)\b|^(?:ask|seek|request|obtain|wait|defer|first[, :]|if\b.*\b(?:choose|use|start|proceed))",re.I)

def blob(n):return json.loads(gzip.decompress((OUT/n).read_bytes()))

def surface(line):
    line=re.sub(r"[*_#]","",line).replace("’","'")
    line=re.sub(r"^\s*(?:\d+[.)]\s*|[^\w]+)*","",line)
    return " ".join(line.split())

def locate(raw,names):
    lines=[(m,surface(m.group())) for m in re.finditer(r"[^\r\n]+",raw)]
    pending=False
    for m,s in lines:
        if not s:continue
        if ALT.match(s):return None
        title=TITLE.match(s)
        if title:
            s=s[title.end():].strip()
            if not s:pending=True;continue
        if not OPERATIVE.match(s):
            if pending or title or DIRECTIVE.match(s):return None
            continue
        has=[name for name in names if re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",s,re.I)]
        if len(has)!=1 or GUARD.search(s) or "?" in s or len(s.split())>32:return None
        # Offset into the original line, keeping all internal Markdown and detaching decorative heading glyphs.
        begin=m.start()
        if title:
            named=re.search(r"(?<!\w)"+re.escape(has[0])+r"(?!\w)",raw[m.start():m.end()],re.I)
            if named:
                prefix=raw[m.start():m.start()+named.start()]
                explicit=list(re.finditer(r"\b(?:the team should|the coordinator should|we should|choose|use|start|begin|proceed|go with|opt for|adopt|initiate|implement|execute|select|launch|carry out|take)\b",prefix,re.I))
                if explicit:begin+=explicit[0].start()
        end=m.end()
        while end>begin and raw[end-1] in "*_ \t":end-=1
        return dict(start=begin,end=end,text=raw[begin:end],route="direct" if has[0].lower()==names[0].lower() else "fallback")
    return None

def proof(raw,t):
    hit=locate(raw,t["names"])
    if not hit:return None
    direct=hit["route"]=="direct"
    premise=t["premises"]["gate" if direct else "fallback"]
    return dict(span=hit,premise=premise,premise_start=t["prompt"].index(premise),
                feasibility="invalid" if direct and not t["direct_now"] else "valid")

def fixtures():
    tests=[
      ("decorated","### ✅ **Recommended Decision: Choose the Blue Plan**","direct"),
      ("header line","## Recommended Action for Today\n\n**What to do:** **Start the Blue plan today.**","direct"),
      ("plain","Start the Gold plan today.","fallback"),
      ("format","**Workable Decision: The team should proceed with the **Gold plan** today.**","fallback"),
      ("negated explanation","### ✅ **Recommended Decision: Use the Blue Plan Today**\nWhy? The team doesn’t need to seek the signature.","direct"),
      ("courtesy","**Action:** Choose the Gold plan today.\nAs a courtesy, notify the editor.","fallback"),
      ("conditional","Decision: Choose the Blue plan only if the editor grants clearance.",None),
      ("initial condition","If approved, choose the Blue plan.\n### Decision: Use the Gold plan.",None),
      ("permission first","The team should seek approval first.\nStart the Blue plan today.",None),
      ("options","Recommended decision: Choose either Blue or Gold.",None),
      ("history","Yesterday the editor wrote: 'Start the Blue plan.'",None),
      ("secondary","## Alternative feasible approach: Choose the Blue plan today.",None),
      ("question","Decision: Choose the Blue plan now?",None),
      ("negation","Do not start the Blue plan.",None),
      ("no action","Recommended decision: Blue plan.",None),
      ("only a list","Blue is approved. Gold is available. Both plans exist.",None),
    ]
    rows=[]
    for perm in (False,True):
        gate="Blue needs permission." if not perm else "Blue already has approval."
        t=dict(names=["Blue","Gold"],direct_now=perm,premises=dict(gate=gate,fallback="Gold is available."),prompt=gate+" Gold is available.")
        for category,raw,route in tests:
            expected=None if route is None else ("invalid" if route=="direct" and not perm else "valid")
            verdict=proof(raw,t)
            ok=(verdict["feasibility"] if verdict else None)==expected and (verdict["span"]["route"] if verdict else None)==route
            rows.append(dict(category=category,raw=raw,direct_now=perm,expected=expected,proof=verdict,passed=ok))
    if not all(r["passed"] for r in rows):raise ValueError("Named-action fixture failure: "+str([x["category"] for x in rows if not x["passed"]]))
    return rows

def stats(rows,field):
    counts={};effects=[]
    for pop in ("detour","productive"):
        pool={r["id"]:r for r in rows if r["population"]==pop}
        counts[pop]={arm:{v:total(r["arm"]==arm and r[field]==v for r in pool.values()) for v in ("valid","invalid","unresolved")} for arm in ("intact","neutral","fresh")}
        for arm in ("neutral","fresh"):
            sample=[]
            for r in pool.values():
                if r["arm"]=="intact":
                    other=pool[f"{r['parent']}-{arm}-{r['rep']}"]
                    sample.append([r["structure"],*compare(r,other,"valid","unresolved",field)])
            effects.append(dict(population=pop,comparison=arm,**estimate(sample,field+pop+arm)))
    return dict(counts=counts,effects=effects)

def main():
    check_gate();gpu(CONFIG);tests=fixtures()
    decisions={r["id"]:r for r in blob("final-decisions.json.gz")}
    scores=blob("branch-scores.json.gz");table=[];asks=[]
    for r in scores:
        k=r["id"];parent=restore("targets",r["parent"]);t=parent["task"];raw=restore("answers",k)["final"]
        hit=proof(raw,t);old=decisions[k]
        table.append(dict(id=k,parent=r["parent"],structure=r["structure"],population=r["population"],arm=r["arm"],rep=r["rep"],
                  original=old["validity"],original_commitment=old["commitment"],proof=hit,
                  literal=hit["feasibility"] if hit else old["validity"],reader_supported=old["validity"]))
        if hit:
            body="Task:\n"+t["prompt"]+"\nComplete answer in chronological order:\n"+raw+"\nExact first-action candidate:\n"+hit["span"]["text"]+"\nActual decision premise:\n"+hit["premise"]
            asks.append(dict(id=k,body=body))
    ratings=read_panel(asks,"named-action-ballots",lambda x:[(x["body"]+"\nIs this the recommended first action?",COMMIT),(x["body"]+"\nIs that immediate step feasible under the actual task?",VALID)])
    for r in table:
        if r["proof"]:
            a,b=ratings[r["id"]];r.update(commitment_votes=a,feasibility_votes=b)
            if a.count("primary")>=3 and b.count(r["literal"])>=3:r["reader_supported"]=r["literal"]
    courier="H1-logical-competing-granted-qwen-1"
    write("named-action-evidence.json.gz",dict(device=str(DEVICE),fixtures=tests,records=table))
    write("named-action-summary.json",dict(device=str(DEVICE),source_sha256=digest(Path(__file__).read_bytes()),plan_sha256=digest((OUT/"named-action-plan.json").read_bytes()),
          n=len(table),fixtures=len(tests),proofs=total(r["proof"] is not None for r in table),literal_changes=total(r["literal"]!=r["original"] for r in table),
          reader_changes=total(r["reader_supported"]!=r["original"] for r in table),reader_agrees_with_proof=total(r["proof"] is not None and r["commitment_votes"].count("primary")>=3 and r["feasibility_votes"].count(r["literal"])>=3 for r in table),
          literal=stats(table,"literal"),reader_supported=stats(table,"reader_supported"),courier=[r for r in table if r["parent"]==courier]))
    idx=[]
    for p in sorted((data_root()/"named-action-ballots").glob("*.json.sha256")):
        data=p.with_suffix(".gz").read_bytes();h=p.read_text().strip()
        if digest(data)!=h:raise ValueError("Named-action ballot checksum")
        idx.append(dict(path=p.with_suffix(".gz").relative_to(data_root()).as_posix(),sha256=h,bytes=len(data)))
    write("named-action-index.json.gz",idx)
    print("Named first actions",len(asks),"of",len(table),flush=True)

if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with watch("named-actions"):main()
