"""Unused short handoffs for a resource-absence claim immediately followed by a decision."""
from detours.windows import units
from .common import digest
from .detect import witness

def examples():
    fixtures=[]
    for i,(a,b,x,y) in enumerate((("print desk","reading desk","stapler","access card"),
                                  ("staff gate","visitor gate","cart","turnstile key"))):
        free=f"The {a} is available now, free of any equipment or clearance requirement."
        bound=f"The {b} requires the {y}."
        other=f"Only the separate delivery counter uses the {x}."
        state=f"Both the {x} and the {y} are missing today."
        task=dict(structure=f"handoff-{i}",names=[a,b],aliases=[a,b],prompt=" ".join((free,bound,other,state,"Which route should the coordinator use?")),
                  conditions=[dict(name=x,regex=x,requires=[False,False],facts=[[other,free],[other,bound]]),
                              dict(name=y,regex=y,requires=[False,True],facts=[[free,bound],[bound,state]])])
        rows=[
            ("missing then used",f"The {x} is absent. Therefore the {a} cannot be used.",0,0,True),
            ("tentative then used",f"Perhaps the {y} is not available. So the {a} must wait.",0,1,True),
            ("other obstacle also exists",f"The {x} is unavailable. Thus we cannot use the {b}.",1,0,True),
            ("negative explicitly used",f"We are missing the {x}. Consequently, I must discard the {a}.",0,0,True),
            ("real prerequisite",f"The {y} is absent. Therefore the {b} cannot be used.",1,1,False),
            ("proceed with other option",f"The {y} is absent. Therefore I will use the {a}.",0,1,False),
            ("new cause",f"Perhaps the {x} is missing. So the {b} cannot be used because it needs the missing {y}.",1,0,False),
            ("inquiry",f"The {x} is absent. Does that mean the {a} cannot be used?",0,0,False),
            ("hypothetical only",f"If the missing {x} were needed for the {a}, the {a} could not be used. It is independent.",0,0,False),
            ("legitimate concession",f"Even if the {x} is missing, the {a} can proceed. Therefore I choose the {a}.",0,0,False),
            ("shifted subject",f"The {y} is absent. Therefore the {b} cannot be used, leaving the {a} available.",0,1,False),
            ("historical condition",f"Last year the {x} was missing. Today the {a} can be used.",0,0,False)]
        for j,(kind,raw,o,c,yes) in enumerate(rows):
            r=dict(id=f"handoff-{i}-{j}",split="fixtures",model="fixture",thinking=False,task=task,raw=raw,raw_sha256=digest(raw.encode()))
            seq=units(r);fixtures.append((r,witness(r,seq,0,len(seq)-1,o,c),"verified" if yes else "negative",kind))
    return fixtures
