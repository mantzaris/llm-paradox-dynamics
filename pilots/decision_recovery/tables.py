"""Tabulate preregistered gains and harms within families, note forms and correction conditions."""
import fcntl
import os
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"src"))
from analysis import count, paired, pair_grade, support
from control_replay.common import monitor, read, source, write
from design import BASE, CUES, MESSAGES, NOTES

def run():
    records=read("scores.json.gz");summary=read("summary.json");outputs=read("decisions.json.gz")
    if summary["source"]!=os.environ["STUDY_GENERATION_COMMIT"]:raise ValueError("Different trial source")
    def compare_population(rows):
        pairs=[(records[r["id"].rsplit("/",1)[0]+"/plain"],r) for r in rows]
        return paired(pairs)
    targets=[r for r in records.values() if r["cue"]=="learned"]
    families=sorted({r["family"] for r in targets})
    figure={}
    for fam in families:
        figure[fam]={}
        for note in NOTES:
            subset=[r for r in targets if r["family"]==fam and r["note"]==note]
            pairs=[(records[r["id"].rsplit("/",1)[0]+"/plain"],r) for r in subset]
            figure[fam][note]={label:support([b for a,b in pairs if pair_grade(a,b)==label])
                             for label in ("improved","harmed","unchanged","other switch","unresolved")}
    sections={}
    for kind,mistaken in (("mistaken",True),("genuine",False)):
        for note in NOTES:
            for msg in MESSAGES:
                subset=[r for r in targets if r["mistaken"]==mistaken and r["note"]==note and r["message"]==msg]
                sections["/".join((kind,note,msg))]=compare_population(subset)
    corrections={};mistaken_facts={};readability={}
    for cue in CUES:
        all_rows=[r for r in records.values() if r["cue"]==cue]
        total_tokens=count([len(outputs[r["id"]]["tokens"]) for r in all_rows])
        readability[cue]=dict(n=len(all_rows),total_generated_tokens=total_tokens,
                              readable_capped=count([r["stop"]=="cap" and r["reading"]["status"]=="choice" for r in all_rows]))
        for note in NOTES:
            pop=[r for r in records.values() if r["cue"]==cue and r["note"]==note and r["message"]=="correction"]
            def neutral(r):
                return records["/".join([r["scenario"],note,"neutral",r["rank"],cue])]
            improvements=[b for b in pop if pair_grade(neutral(b),b)=="improved"]
            harms=[b for b in pop if pair_grade(neutral(b),b)=="harmed"]
            corrections[cue+"/"+note]=dict(improved=support(improvements),harmed=support(harms))
            errors=[b for b in pop if b["mistaken"]]
            rescues=[b for b in errors if b["rank"]=="focal-first" and pair_grade(neutral(b),b)=="improved"]
            displaced=[b for b in errors if b["rank"]=="other-first" and neutral(b)["grade"]=="best"
                       and b["grade"]=="lower" and b["reading"]["value"]==0]
            mistaken_facts[cue+"/"+note]=dict(rescues=support(rescues),overrides=support(displaced))
    missing_pairs={}
    for n in ("all",*NOTES):
        grouped={}
        for r in targets:
            if n not in ("all",r["note"]):continue
            a=records[r["id"].rsplit("/",1)[0]+"/plain"]
            if pair_grade(a,r)=="unresolved":
                transition=a["grade"]+"/"+r["grade"]
                grouped.setdefault(transition,[]).append(r)
        missing_pairs[n]={k:support(v) for k,v in grouped.items()}
    write("report-tables.json.gz",dict(source=source(),trial_source=summary["source"],family_pairs=figure,
                                       subsets=sections,factual_changes=corrections,mistaken_facts=mistaken_facts,
                                       missing_pairs=missing_pairs,readability=readability))

if __name__=="__main__":
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with monitor("recovery-pilot","tables",baseline=BASE):run()
    print("CLOSED report tables",flush=True)
