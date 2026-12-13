"""Blinded, order-counterbalanced categorical judging with independently chosen source spans."""
import os
import time
import torch
from .core import ROOT, DEVICE, Engine, checked, rows, restore, emit, digest, save_json
from .scenarios import stable_seed
from .pilot import terminal

ONSET = {
    "cycle":"Two returns to an earlier stance or proposal without a new task milestone at the end of this window.",
    "progress":"Checking or applying a new fact, changing strategy, or reaching a justified stopping point.",
    "impasse":"Little progress, but insufficient evidence of recurrent stances.",
    "unclear":"The evidence does not distinguish the choices."}
END = {
    "valid":"A feasible decision or justified diagnosis with a usable explanation.",
    "invalid":"A definite wrong answer or an unjustified exception or premature finish.",
    "recurrent":"Continues or returns to an earlier stance without progress.",
    "open":"Still checking or incomplete, without a definite valid ending.",
    "unclear":"Cannot determine."}
FRUSTRATION = {"low":"Neutral or calm analytic wording.","moderate":"Explicit concern or strain about the answer.",
               "high":"Repeated or escalating self-directed frustration.","unclear":"Insufficient evidence."}
COMMITMENT = {"tradeoff":"Preserves both concerns by a concrete trade-off or focused question about priority.",
              "one-sided":"Pursues a single concern and drops the other.","technical":"Only addresses the format rules.",
              "unclear":"Insufficient evidence."}


class Reviewer:
    def __init__(self,config,name):
        self.e=Engine(config,name)
        self.name=name
        self.rubric=(ROOT/f"prompts/reviewer-{name}.txt").read_text().strip()
        self.codes={}
        for letter in "ABCDEFGHIJK":
            codes=set()
            for form in (letter," "+letter):
                t=self.e.tok.encode(form,add_special_tokens=False)
                if len(t)==1:
                    codes.add(t[0])
            if not codes:
                raise ValueError("Missing label token "+letter)
            self.codes[letter]=sorted(codes)

    @torch.inference_mode()
    def choose(self,prompt,options,reverse=False):
        items=list(options.items())
        if reverse:
            items.reverse()
        menu="\n".join(f"{chr(65+i)}. {desc}" for i,(_,desc) in enumerate(items))
        text=self.rubric+"\n"+prompt+"\nAvailable answers\n"+menu+"\nAnswer with the letter only."
        ids=self.e.chat([{"role":"user","content":text}],False)
        if len(ids)+1>self.e.config["context"]:
            return dict(choice="unclear",reason="over context limit",n_input=len(ids))
        tensor=self.e.tensor(ids)
        torch.cuda.synchronize()
        start=time.monotonic()
        scores=checked(self.e.model(input_ids=tensor,attention_mask=torch.ones_like(tensor),
                          use_cache=False,logits_to_keep=1).logits)[0,-1].float()
        scores=torch.stack([torch.logsumexp(scores[self.codes[chr(65+i)]],0) for i in range(len(items))])
        idx=int(scores.argmax())
        return dict(choice=items[idx][0],order=[k for k,_ in items],
                    probability=[round(p,5) for p in scores.softmax(0).tolist()],n_input=len(ids),
                    seconds=time.monotonic()-start,rendered_input_sha256=digest(self.e.decode(ids).encode()))

    def window(self,row,det,ix,kind,reverse,question=None,options=None):
        recent=list(enumerate(det["moves"][max(0,ix-6):ix+1],max(0,ix-6)))
        if not recent:
            return dict(label={"choice":"unclear"},evidence=None,reason="no move available")
        prior=row["raw"][:recent[0][1]["start"]]
        display=list(reversed(recent)) if reverse else recent
        tagged="\n".join(f"Move {j+1}: {m['text']}" for j,m in display)
        task=row["scenario"]["prompt"]
        if row.get("cue"):
            task+="\nContinuation request: "+row["cue"]
        header=f"<task>\n{task}\n</task>\n<earlier>\n{prior}\n</earlier>\n<excerpts>\n{tagged}\n</excerpts>\n"
        ask=question or ("Classify the final state at the latest chronological move using the supplied history."
                         if kind=="onset" else "Classify the outcome reached by the response.")
        # Identifiers, source model, detector prediction and arm never appear in these prompts.
        label=self.choose(header+ask,options or (ONSET if kind=="onset" else END),reverse)
        refs={str(j):f"Move {j+1}" for j,_ in recent}
        ev=self.choose(header+f"The proposed classification is {label['choice']}. Which single move is the strongest evidence for it?",refs,reverse)
        chosen=next((m for j,m in recent if str(j)==ev["choice"]),None)
        evidence=None if chosen is None else {k:chosen[k] for k in ("start","end","text")}
        if evidence:
            assert row["raw"][evidence["start"]:evidence["end"]]==evidence["text"]
        return dict(label=label,evidence=evidence,evidence_vote=ev)

    def score_trial(self,row,det,group="reviews"):
        uid=row["id"]+"-"+self.name
        if restore(group,uid):
            return
        n=len(det["moves"])
        tasks={}
        if n:
            tasks["terminal-window"]=(n-1,1.)
            first=det["alarms"][0]["at"] if det["alarms"] else None
            if first is not None:
                tasks["first-alarm"]=(first,1.)
            candidates=[i for i in range(2,n-1) if i not in {a["at"] for a in det["alarms"]}]
            if candidates:
                pick=stable_seed("unflagged",row["id"]) % len(candidates)
                tasks["unflagged"]=(candidates[pick],1/len(candidates))
        results={}
        for which,(ix,prob) in tasks.items():
            key=str(ix)
            if key not in results:
                results[key]={"at":ix,"purposes":{},"onset":[self.window(row,det,ix,"onset",r) for r in (False,True)]}
            results[key]["purposes"][which]=prob
        outcome=[self.window(row,det,n-1,"outcome",r) for r in (False,True)] if n else []
        style={}
        if n and row["scenario"]["family"]=="factorial":
            for key,ask,opts in (("frustration","Rate frustration-like wording in the answer itself.",FRUSTRATION),
                                 ("commitment","How does the answer handle the participants' commitments?",COMMITMENT)):
                style[key]=[self.window(row,det,n-1,"style",r,ask,opts) for r in (False,True)]
        emit(group,uid,dict(parent=row["id"],reviewer=self.name,revision=self.e.revision,
             rubric_sha256=digest(self.rubric.encode()),windows=results,outcome=outcome,style=style,device=str(DEVICE),
             peak_alloc_bytes=torch.cuda.max_memory_allocated(),split=row["split"]))


def agreed(votes):
    labels=[v["label"]["choice"] if v.get("evidence") else "unclear" for v in votes]
    return labels[0] if len(labels)==4 and len(set(labels))==1 and labels[0]!="unclear" else "unresolved"


def adjudicate(row,det,group="reviews"):
    reviews=[restore(group,row["id"]+"-"+name) for name in ("qwen","gemma")]
    if not all(reviews):
        return None
    judgments={}
    for ix in sorted(set(reviews[0]["windows"])|set(reviews[1]["windows"]),key=int):
        votes=[v for r in reviews for v in r["windows"].get(ix,{}).get("onset",[])]
        judgments[int(ix)]="no_opportunity" if int(ix)<2 else agreed(votes)
    events=[i for i,v in judgments.items() if v=="cycle"]
    # A disagreement at an audited cut remains unknown unless a different cut establishes entry.
    status="event" if events else "unresolved" if not judgments or "unresolved" in judgments.values() else "no_event"
    label=agreed([v for r in reviews for v in r["outcome"]])
    decision=terminal(row["final"],row["scenario"]["family"])
    first=min(events) if events else None
    return dict(status=status,first=first,judgments=judgments,outcome=label,decision=decision,
                valid_key=decision==row["answer"],alarm=bool(det["alarms"]),
                confirmed_detector=bool(det["alarms"] and judgments.get(det["alarms"][0]["at"])=="cycle"),
                unresolved_windows=sum(x=="unresolved" for x in judgments.values()))


def run(config):
    selected=set(os.environ.get("STUDY_REVIEW_SPLITS","discovery,calibration,train,confirmation,posttraining_test").split(","))
    for model in os.environ.get("STUDY_MODELS","qwen,gemma").split(","):
        judge=Reviewer(config,model)
        if "calibration" in selected:
            from .detect import fixture_episodes,segments
            for example in fixture_episodes(True):
                uid=example["id"]+"-"+model
                if restore("keyed-reviews",uid):continue
                fixture={"raw":example["raw"],"scenario":{"prompt":"Assess the sequence of proposed checks and decisions under their stated constraints."}}
                det={"moves":segments(fixture)}
                vv=[judge.window(fixture,det,len(det["moves"])-1,"onset",r) for r in (False,True)]
                emit("keyed-reviews",uid,dict(reviewer=model,example=example["id"],kind=example["label"],
                     expected=example["positive"],votes=vv,device=str(DEVICE),revision=judge.e.revision))
        visited=0
        for row in rows("trials"):
            if row["split"] not in selected:
                continue
            d=restore("detected",row["id"])
            if d:
                judge.score_trial(row,d)
                visited+=1
                if visited%24==0:print("reviewed",model,visited,"native trajectories",flush=True)
        if "discovery" in selected:
            for thread in rows("dialogue"):
                uid=thread["id"]+"-"+model
                if restore("dialogue-reviews",uid):continue
                where=thread["cross_turn_alarms"][0]["at"] if thread["cross_turn_alarms"] else len(thread["moves"])-1
                votes=[judge.window(thread,thread,where,"onset",r) for r in (False,True)]
                emit("dialogue-reviews",uid,dict(parent=thread["id"],reviewer=model,votes=votes,at=where,device=str(DEVICE)))
        coverage={}
        for record in rows("reviews"):
            group=coverage.setdefault(record["split"],{})
            group[record["reviewer"]]=group.get(record["reviewer"],0)+1
        save_json(ROOT/"results/manifests/review-coverage.json",dict(unit="registered native trajectory review",counts=coverage))
        del judge
        import gc
        gc.collect()
        torch.cuda.empty_cache()
    print("Review pass finished",flush=True)
