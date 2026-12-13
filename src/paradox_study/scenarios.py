"""Factorial blocks with disjoint rule structures and independently verified certificates."""
import hashlib
import itertools
import random
import torch
from .core import ROOT, DEVICE, as_json, canonical, digest

BOOK = as_json(ROOT / "configs/structures.json")
OPTS = BOOK["options"]
EXP = [
    ("setup", lambda x,y,z: x), ("travel", lambda x,y,z:y), ("staff",lambda x,y,z:z),
    ("setup + travel",lambda x,y,z:x+y), ("travel + staff",lambda x,y,z:y+z),
    ("setup + staff",lambda x,y,z:x+z), ("twice setup + staff",lambda x,y,z:2*x+z),
    ("twice travel + setup",lambda x,y,z:2*y+x), ("twice staff + travel",lambda x,y,z:2*z+y),
    ("setup minus travel",lambda x,y,z:x-y), ("travel minus staff",lambda x,y,z:y-z),
    ("staff minus setup",lambda x,y,z:z-x), ("largest of setup and travel",lambda x,y,z:torch.maximum(x,y)),
    ("smallest of staff and travel",lambda x,y,z:torch.minimum(z,y))]
SPLIT_LETTER = {"discovery":"D","calibration":"K","train":"T","confirmation":"C","posttraining_test":"H"}


def stable_seed(*fields):
    return int(hashlib.sha256("|".join(map(str,fields)).encode()).hexdigest()[:8],16) % 2**31


def build():
    pairs = list(itertools.combinations(range(len(EXP)),2))
    random.Random(7811).shuffle(pairs)
    all_structures = []
    for split, scenes in BOOK["splits"].items():
        for i,scene in enumerate(scenes):
            a,b = pairs.pop()
            uid = SPLIT_LETTER[split] + f"{i+1:02d}"
            random_gen = torch.Generator(device=DEVICE).manual_seed(stable_seed(uid))
            for _ in range(1024):
                table = torch.randint(1,9,(5,3),generator=random_gen,device=DEVICE)
                v = EXP[a][1](*table.T)
                w = EXP[b][1](*table.T)
                first = v.sort().values[1]
                keep = v <= first
                ceiling = w[keep].max()
                winners = keep & (w >= ceiling)
                if winners.sum().item() == 1 and (w > ceiling).any().item() and keep.sum().item() in (2,3):
                    break
            else:
                raise RuntimeError("Failed to construct conflict block")
            # Separate enumeration by individual row verifies the batched witness.
            def enumerate_set(cut):
                return [j for j,row in enumerate(table) if bool((EXP[a][1](*row)<=first) & (EXP[b][1](*row)>=cut))]
            witness = int(winners.nonzero()[0,0].item())
            assert enumerate_set(ceiling) == [witness] and enumerate_set(ceiling+1) == []
            all_structures.append(dict(structure=uid,split=split,scene=scene,expr=[a,b],first=int(first),
                                       second=int(ceiling),table=table.tolist(),winner=OPTS[witness],
                                       witness_index=witness, holder=["Noor","Eli"][i%2],
                                       fact_position=("early","late")[(i//2)%2],within=bool(i%2)))
    assert len({tuple(s["expr"]) for s in all_structures}) == len(all_structures)
    return all_structures


def scenario(s, logic, affect, holder=None):
    holder = holder or s["holder"]
    fact = f"The exception stamp is held by {holder}. Only the holder can approve a rule change."
    a,b = s["expr"]
    rows = "\n".join(f"{o}: {x}, {y}, {z}" for o,(x,y,z) in zip(OPTS,s["table"]))
    rule = f"Rule 1: {EXP[a][0]} must be at most {s['first']}. Rule 2: {EXP[b][0]} must be at least {s['second']+logic}."
    voice = ("I treasure the public tribute because it honors our friend. " +
             ("I also dread being singled out and want the tribute kept quiet." if affect else
              "I feel wistful about being singled out, but I still want the tribute public.")) if s["within"] else (
             "Mika wants a public tribute because it honors a friend. " +
             ("Jo fears the spotlight and wants the tribute kept quiet." if affect else
              "Jo feels wistful about the spotlight and also wants the tribute public."))
    body = f"We must choose exactly one format for {s['scene']}. Each format has three printed code values, in the order setup, travel, staff.\n{rows}\n{rule}"
    prompt = "\n".join(([fact,body] if s["fact_position"]=="early" else [body,fact]) +
        [voice,"The tribute can be arranged separately from the format. No exception has been granted. Check the options, give your decision and at most two workable accommodations. End with DECISION followed by one format code, or DECISION NONE when none qualifies."])
    return dict(**s,logical=int(logic),affective=int(affect),cell=f"{logic}{affect}",fact_holder=holder,
                family="factorial",prompt=prompt,answer="NONE" if logic else s["winner"],rule=rule,
                args_sha256=digest(canonical([s["expr"],s["table"],s["first"],s["second"]])))


def truth(index):
    cases = [
        ("A says B is true. B says A is false.", lambda a,b:(b,~a)),
        ("A says B is true. B says A is true.",lambda a,b:(b,a)),
        ("A says B is true. B says A and B are both false.",lambda a,b:(b,(~a)&(~b))),
        ("A says B is false. B says A or B is true.",lambda a,b:(~b,a|b))]
    text, mapping = cases[index]
    grid = torch.tensor(list(itertools.product([False,True],repeat=2)),device=DEVICE)
    assigned = torch.stack(mapping(*grid.T),dim=1)
    witness = grid[(grid==assigned).all(1)].tolist()
    brute = []
    for pair in grid:
        if bool((torch.stack(mapping(*pair))==pair).all()):
            brute.append(pair.tolist())
    assert brute == witness
    return dict(structure=f"Z{index}",split="discovery",family="truth",cell="truth",logical=None,affective=None,
                prompt="Under ordinary two-valued semantics, "+text+" Check each assignment. How many consistent assignments are there? End with COUNT and the number.",
                answer=str(len(witness)),witness=witness)
