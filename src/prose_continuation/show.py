"""Print the original text, appended text and graded first action for one registered ID."""
import argparse
import json
from prose_priority.checks import require
from prose_priority.design import digest, read
from .design import ORIGINAL, RESULTS, prefix_id
from .evidence import dictionary, joined_bytes

def show(trial):
    roster=read(RESULTS/"eligible.json.gz")
    if trial not in roster:raise ValueError("Expected a replay ID from eligible.json.gz")
    scenario=trial.split("/",1)[0]
    family=scenario.rsplit("-",1)[0]
    file=RESULTS/"suffixes"/(family+".json.gz")
    collection=read(RESULTS/"collection.json")
    require(digest(file.read_bytes())==collection["families"][family],"Family record")
    packet=read(file)
    row=packet["records"][trial]
    old_file=ORIGINAL/"decisions"/(scenario+".json.gz")
    require(digest(old_file.read_bytes())==read(ORIGINAL/"headline.json")["shards"][scenario],"Original record")
    original,=[answer for frame in read(old_file) for k,answer in zip(frame["ids"],frame["outputs"]) if k==trial]
    require(row["prefix_sha256"]==prefix_id(original)==roster[trial]["prefix_sha256"],"Prefix binding")
    alphabet=dictionary(ORIGINAL/"token-audit.json.gz","bytes")
    alphabet.update(dictionary(RESULTS/"collection.json","suffix_token_bytes"))
    before,tail,joined=joined_bytes(original,row["tokens"],alphabet,row["stop"]=="eos")
    require(digest(joined.encode())==row["answer_sha256"] and before.decode("utf-8","replace")==original["answer"],"Printed text")
    result=read(RESULTS/"rescored.json.gz")[trial]
    return dict(id=trial,original_72=original["answer"],appended=tail.decode("utf-8","replace"),complete=joined,
                stop=row["stop"],additional_tokens=row["added"],first_reading=result["reading"],grade=result["grade"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("trial")
    print(json.dumps(show(p.parse_args().trial),ensure_ascii=False,indent=2))
