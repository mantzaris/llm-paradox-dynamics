"""Small GPU checks for replication, censoring bounds and evidence offsets at registration."""
from .outcomes import paired
from .common import as_json, DIR

def run_checks():
    def simulate(positives,open_twins=()):
        rows=[]
        for sid in ("block1","block2","block3"):
            for seed in (0,1):
                for side in ("conflict","resolved"):
                    label="verified" if side=="conflict" and (sid,seed) in positives else "clear"
                    if side=="resolved" and (sid,seed) in open_twins:label="unresolved"
                    rows.append(dict(split="confirm",family="logical",feature="example",model="qwen",structure=sid,
                                     replicate=seed,side=side,label=label,stop="eos"))
        return paired(rows,True)[0]
    one=simulate({("block1",0),("block1",1)})
    two=simulate({("block1",0),("block2",1)})
    single_seed=simulate({("block1",0),("block2",0)})
    missing=simulate({("block1",0),("block2",1)}, {("block1",0),("block2",1)})
    if one["replicated"] or single_seed["replicated"] or not two["identified"] or missing["replicated"]:
        raise ValueError("Replication unit or unresolved-pair check failed")
    verified=0
    for row in as_json(DIR/"validation.json")["cases"]:
        for q in row["verified_spans"]:
            if row["raw"][q["start"]:q["end"]]!=q["text"]:raise ValueError("Validation excerpt offset")
        if row["label"]=="verified":
            if len(row["verified_spans"])!=4:raise ValueError("Validation span count")
            verified+=1
    return dict(one_structure_repeated=False,two_structures_both_seeds=True,one_seed_only=False,
                paired_unknown_controls=False,scripted_positive_offsets_checked=verified)
