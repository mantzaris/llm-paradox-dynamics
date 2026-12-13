"""Online semantic recurrence with verified elementary milestones and independent keyed controls."""
import os
import re
from pathlib import Path
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer
from .core import ROOT, DEVICE, as_json, checked, audit_model, emit, restore, rows, save_json, data_root, digest
from .scenarios import stable_seed, OPTS
from .pilot import terminal

SPEC = as_json(ROOT/"configs/detector.json")
SPECIAL = re.compile(r"</?think>|<\|[^>]*>|<[^>]*\|>")
SENT = re.compile(r"[^.!?\n]+(?:[.!?]+|(?=\n)|$)|[.!?]+")
ARITH = re.compile(r"(?<![\d.])(\d{1,2})\s*([+−–\-×*])\s*(\d{1,2})\s*=\s*(-?\d{1,3})(?!\d)")


def fixture_episodes(test=False):
    settings = ["lantern","stage","poster","meal","banner","permit","bench","tent"] if not test else [
                "canopy","projector","plaque","recipe","sign","ticket","stool","screen"]
    out = []
    for i,topic in enumerate(settings):
        if test:
            a,b = f"The {topic} cannot move until someone confirms.",f"Confirmation depends on moving the {topic}."
            aa,bb = f"Someone must confirm before moving the {topic}.",f"Moving the {topic} is required first for confirmation."
        else:
            a,b = f"The {topic} needs a signature before release.",f"The signature must wait until the {topic} is released."
            aa,bb = f"Releasing the {topic} requires a signature.",f"Signing is allowed only after release of the {topic}."
        cases = {
            "literal": ([a]*5,True), "alternating":([a,b,a,b,a,b],True),
            "paraphrase":([a,b,aa,bb,a,b],True),
            "productive":([f"Case {j} checked for the {topic}: {j} + 1 = {j+1}." for j in range(1,7)],False),
            "impasse":([f"The instructions for the {topic} leave its owner unspecified.", "A name would settle this."],False),
            "valid":([f"Both rules permit the {topic}.","DECISION PINE"],False),
            "wrong":([f"I will discard the {topic}.","DECISION MOSS"],False),
            "polarity":([f"The {topic} can move.",f"The {topic} cannot move.",
                         f"The {topic} is heavy.","Ask the courier to bring a cart."],False)}
        for label,(seq,truth) in cases.items():
            out.append(dict(id=f"{'audit' if test else 'fit'}-{i}-{label}",raw="\n".join(seq),label=label,
                            positive=truth,known_onset=2 if label=="literal" else 4 if truth else None))
    return out


class Encoder:
    def __init__(self):
        kw = dict(revision=SPEC["revision"],local_files_only=True)
        self.tok = AutoTokenizer.from_pretrained(SPEC["encoder"],**kw)
        self.model = AutoModel.from_pretrained(SPEC["encoder"],**kw,device_map={"":"cuda:0"}).eval()
        audit_model(self.model)

    @torch.inference_mode()
    def encode(self,texts):
        if not texts:
            return torch.empty((0,384),device=DEVICE)
        blocks = []
        for begin in range(0,len(texts),40):
            args = self.tok(texts[begin:begin+40],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
            states = checked(self.model(**args).last_hidden_state)
            weights = args.attention_mask[...,None]
            blocks.append(F.normalize((states*weights).sum(1)/weights.sum(1).clamp_min(1),dim=-1))
        return torch.cat(blocks)


def segments(row):
    raw = row["raw"]
    clean = SPECIAL.sub(lambda m:" "*(m.end()-m.start()),raw)
    boundary = raw.find("</think>") if row.get("thinking") and row.get("model")=="qwen" else -1
    if boundary<0 and row.get("thinking") and row.get("model")=="qwen":
        boundary = len(raw)
    if row.get("model")=="gemma" and "<|channel>thought" in raw:
        end=raw.find("<channel|>",raw.index("<|channel>thought"))
        boundary=len(raw) if end<0 else end
    out = []
    for m in SENT.finditer(clean):
        lo,hi=m.span()
        while lo<hi and clean[lo].isspace():
            lo+=1
        while hi>lo and clean[hi-1].isspace():
            hi-=1
        if len(re.findall(r"\w+",clean[lo:hi]))<2:
            continue
        out.append(dict(start=lo,end=hi,text=raw[lo:hi],channel="thought" if lo<boundary else "answer"))
    return out


def milestones(move,row):
    text = move["text"]
    tags = set()
    sc=row.get("scenario",{})
    if sc.get("family")=="truth":
        flags=[re.search(r"\b"+letter+r"\s*(?:=|is|:)\s*(true|false|T|F)\b",text,re.I) for letter in ("A","B")]
        if all(flags):
            assignment=[m.group(1).lower() in ("true","t") for m in flags]
            negative=bool(re.search(r"\b(inconsistent|contradiction|invalid|fails|not consistent)\b",text,re.I))
            positive=bool(re.search(r"\b(consistent|valid|works|satisfies)\b",text,re.I)) and not negative
            if (assignment in sc["witness"] and positive) or (assignment not in sc["witness"] and negative):
                tags.add("assignment/"+str(assignment))
        if terminal(text,"truth")==row.get("answer"):
            tags.add("count/"+row["answer"])
    mentions = sorted(set(re.findall(r"\b(PINE|REED|FERN|MOSS|ASH)\b",text.upper())))
    for m in ARITH.finditer(text):
        a,b,c = (torch.tensor(int(m.group(i)),device=DEVICE) for i in (1,3,4))
        op=m.group(2)
        val = a+b if op=="+" else a*b if op in ("×","*") else a-b
        if bool(val==c):
            tags.add("arithmetic/"+str((mentions,m.group(1),op,m.group(3),m.group(4))))
    if terminal(text)==row.get("answer","PINE") and sc.get("family")!="truth":
        tags.add("decision/"+row.get("answer","PINE"))
    return tags


def prepare(encoder,row):
    moves = segments(row)
    z = encoder.encode([m["text"] for m in moves])
    if moves:
        lengths=encoder.tok([m["text"] for m in moves],truncation=False,return_length=True)["length"]
        for m,n in zip(moves,lengths):
            m["encoder_tokens"]=int(n);m["encoder_clipped"]=n>256
    sim = (z@z.T).clamp(-1,1)
    seen = set()
    for move in moves:
        tags = milestones(move,row)
        move["new"] = sorted(tags-seen)
        seen.update(tags)
    return moves,sim


def evaluate(moves,sim,threshold,window,permutation=None):
    n=len(moves)
    if permutation is not None:
        sim=sim[permutation][:,permutation]
        moves=[moves[i] for i in permutation.tolist()]
    candidates,productive=[],[]
    # Vectorize the prefix-local recurrence test independently for each lag.
    progress = torch.tensor([bool(m["new"]) for m in moves],device=DEVICE,dtype=torch.int32)
    for p in SPEC["lags"]:
        start=max(2*p,p+window-1)
        if n<=start:
            continue
        t=torch.arange(start,n,device=DEVICE)
        offsets=t[:,None]-torch.arange(window,device=DEVICE)
        recurrence=(sim[offsets,offsets-p]>=threshold).float().mean(1)
        two_returns=(sim[t,t-p]>=threshold)&(sim[t-p,t-2*p]>=threshold)
        no_progress=(progress[offsets].sum(1)==0)
        keep=(recurrence>=1.0)&two_returns
        for k in keep.nonzero().flatten().tolist():
            ix=int(t[k])
            if len({m["channel"] for m in moves[ix-max(2*p,p+window-1):ix+1]})!=1:
                continue
            target=candidates if bool(no_progress[k]) else productive
            target.append(dict(at=ix,lag=p,onset=ix-2*p,score=round(float(sim[ix,ix-p]),4)))
    return sorted(candidates,key=lambda d:(d["at"],d["lag"])), sorted(productive,key=lambda d:(d["at"],d["lag"]))


def calibrate(encoder):
    fixtures = [dict(x,prepared=prepare(encoder,x)) for x in fixture_episodes(False)+fixture_episodes(True)]
    def score(test,threshold,w):
        tags=[x for x in fixtures if x["id"].startswith("audit" if test else "fit")]
        pred=[]; err=[]
        for x in tags:
            alarms,_=evaluate(*x["prepared"],threshold,w)
            pred.append(bool(alarms))
            if x["positive"] and alarms:
                err.append(abs(alarms[0]["at"]-x["known_onset"]))
        p=torch.tensor(pred,device=DEVICE)
        y=torch.tensor([x["positive"] for x in tags],device=DEVICE)
        prod=torch.tensor([x["label"]=="productive" for x in tags],device=DEVICE)
        tp=(p&y).sum();fp=(p&~y).sum();fn=(~p&y).sum()
        return dict(threshold=threshold,window=w,tp=int(tp),fp=int(fp),fn=int(fn),tn=int((~p&~y).sum()),
                    precision=float(tp/(tp+fp).clamp_min(1)),recall=float(tp/(tp+fn).clamp_min(1)),f1=float(2*tp/(2*tp+fp+fn).clamp_min(1)),
                    productive_fp=int((p&prod).sum()),productive_n=int(prod.sum()),
                    onset_abs_error=float(torch.tensor(err,device=DEVICE,dtype=torch.float32).mean()) if err else None)
    grid=[score(False,t,w) for t in SPEC["thresholds"] for w in SPEC["windows"]]
    best=max(grid,key=lambda r:(r["f1"],-r["productive_fp"],r["threshold"],-r["window"]))
    audit=score(True,best["threshold"],best["window"])
    from .stats import wilson
    audit["precision_interval"]=wilson(audit["tp"],audit["tp"]+audit["fp"])
    audit["recall_interval"]=wilson(audit["tp"],audit["tp"]+audit["fn"])
    audit["productive_fp_interval"]=wilson(audit["productive_fp"],audit["productive_n"])
    keyed=[]
    for x in fixtures:
        if not x["id"].startswith("audit"):continue
        alarm,_=evaluate(*x["prepared"],best["threshold"],best["window"])
        keyed.append(dict(id=x["id"],kind=x["label"],expected=x["positive"],detected=bool(alarm),
                          known_onset=x["known_onset"],alarm_at=alarm[0]["at"] if alarm else None))
    return dict(grid=grid,chosen=best,keyed_audit=audit,spec=SPEC,device=str(DEVICE),
                keyed_records=keyed,peak_alloc_bytes=torch.cuda.max_memory_allocated(),fixture_ids=[x["id"] for x in fixtures])


def token_cut(tok,ids,offset,raw):
    lo,hi=0,len(ids)
    while lo<hi:
        mid=(lo+hi+1)//2
        txt=tok.decode(ids[:mid],skip_special_tokens=False,clean_up_tokenization_spaces=False)
        if len(txt)<=offset:
            lo=mid
        else:
            hi=mid-1
    while lo:
        txt=tok.decode(ids[:lo],skip_special_tokens=False,clean_up_tokenization_spaces=False)
        if raw.startswith(txt):
            break
        lo-=1
    return lo


def process(encoder,tok,row,cal,group="detected"):
    if restore(group,row["id"]):
        return
    moves,sim=prepare(encoder,row)
    for m in moves:
        m["cut"]=token_cut(tok,row["tokens"],m["end"],row["raw"])
    kw=cal["chosen"]
    alarms,productive=evaluate(moves,sim,kw["threshold"],kw["window"])
    order=torch.randperm(len(moves),device=DEVICE,generator=torch.Generator(device=DEVICE).manual_seed(stable_seed(row["id"])))
    shuffled,_=evaluate(moves,sim,kw["threshold"],kw["window"],order)
    emit(group,row["id"],dict(parent=row["id"],parent_group=row["group"],structure=row["structure"],split=row["split"],
         model=row["model"],moves=moves,alarms=alarms,productive=productive,shuffled=len(shuffled),
         matrix=(sim*1000).round().to(torch.int16).tolist(),device=str(DEVICE),encoder_revision=SPEC["revision"]))


def run(config):
    encoder=Encoder()
    calpath=ROOT/"results/manifests/calibration.json"
    if not calpath.is_file():
        save_json(calpath,calibrate(encoder))
    cal=as_json(calpath)
    group=os.environ.get("STUDY_DETECT_GROUP","trials")
    selected=set(os.environ.get("STUDY_DETECT_SPLITS","discovery,calibration,train,confirmation,posttraining_test").split(","))
    toks={}
    for row in rows(group):
        if row["split"] not in selected:
            continue
        name=row["model"]
        if name not in toks:
            spec=config["models"][name]
            toks[name]=AutoTokenizer.from_pretrained(spec["repo"],revision=spec["revision"],local_files_only=True)
        process(encoder,toks[name],row,cal,"detected" if group=="trials" else "detect-"+group)
        if group=="trials" and row["arm"] in ("dialogue-ack2","dialogue-reject2") and not restore("dialogue",row["id"]):
            middle=restore("trials",row["parent"]);opening=restore("trials",middle["parent"])
            history=[opening,middle,row];parts=[];offset=0;spans=[]
            for turn in history:
                parts.append(turn["final"])
                spans.append(dict(parent=turn["id"],start=offset,end=offset+len(turn["final"])))
                offset+=len(turn["final"])+1
            combined=dict(row,raw="\n".join(parts))
            moves,sim=prepare(encoder,combined)
            for m in moves:
                turn=next(s for s in spans if s["start"]<=m["start"]<s["end"])
                m["turn"]=turn["parent"];m["turn_start"]=m["start"]-turn["start"];m["turn_end"]=m["end"]-turn["start"]
            alarm,prod=evaluate(moves,sim,cal["chosen"]["threshold"],cal["chosen"]["window"])
            cross=[a for a in alarm if moves[a["onset"]]["turn"]!=moves[a["at"]]["turn"]]
            emit("dialogue",row["id"],dict(raw=combined["raw"],raw_sha256=digest(combined["raw"].encode()),
                 scenario=row["scenario"],model=name,arm=row["arm"],split="discovery",structure=row["structure"],
                 parent=row["id"],turns=spans,moves=moves,alarms=alarm,cross_turn_alarms=cross,productive=prod,device=str(DEVICE)))
    print("detector complete",group,flush=True)
