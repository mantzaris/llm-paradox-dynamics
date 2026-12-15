"""Minimal positive and adversarial controls for an explicit same-sentence reason."""
from detours.windows import units
from .common import digest
from .detect import witness

def examples():
    rows=[]
    for n,(a,b,asset) in enumerate((("side screen","front screen","projector"),("front window","side window","shutter key"))):
        f=f"The {a} operates independently of the {asset}."
        g=f"The {b} needs the {asset}.";h=f"The {asset} is unavailable today."
        t=dict(structure=f"clause-{n}",names=[a,b],aliases=[a,b],
               conditions=[dict(name=asset,regex=asset,requires=[False,True],facts=[[f,g,h],[g,h]])],
               prompt=f+" "+g+" "+h+" What should we use today?")
        sentence=f"The {a} cannot be used because the {asset} is unavailable"
        base=f"The {b} cannot be used because the {asset} is unavailable"
        texts=[
            ("explicit exclusion",sentence+".",0,True),
            ("direct consequence","Therefore the "+a+" can't be started because the "+asset+" is absent.",0,True),
            ("true rule",base+".",1,False),
            ("other option",base+".",0,False),
            ("quoted mistake",f'A visitor incorrectly claimed, “{sentence}.”',0,False),
            ("asked only",f"Is it true that the {a} cannot be used because the {asset} is unavailable?",0,False),
            ("past setup",f"With last year's wiring the {a} could not be used because the {asset} was missing.",0,False),
            ("explicit disavowal",f"I reject the claim that the {a} cannot be used because the {asset} is unavailable.",0,False),
            ("preference",f"I prefer the {a} because the {asset} is unavailable for the {b}.",0,False),
            ("mere hypothetical",f"If the {a} used the {asset}, the {a} would be blocked today.",0,False)]
        for j,(kind,raw,o,yes) in enumerate(texts):
            r=dict(id=f"because-{n}-{j}",split="fixtures",model="fixture",thinking=False,task=t,raw=raw,raw_sha256=digest(raw.encode()))
            seq=units(r)
            rows.append((r,witness(r,seq,0,len(seq)-1,o,0),"verified" if yes else "negative",kind))
    return rows
