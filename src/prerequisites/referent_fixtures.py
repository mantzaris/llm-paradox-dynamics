"""Hold back crossed option and prerequisite references for the revised scope verifier."""
from detours.windows import units
from .common import digest
from .detect import witness
def examples():
    rows=[]
    for n,(a,b,x,y) in enumerate((("ceiling lamp","desk lamp","tripod","permit"),("wall map","table map","easel","order slip"))):
        # The first option requires y, the second needs neither; x serves only a third, portable installation.
        grant=f"The {a} needs the {y} before it can be used."
        free=f"The {b} is ready to use on its own with no additional equipment or permission."
        extra=f"The {x} is needed only for a third mobile installation."
        absent=f"Neither the {x} nor the {y} is available today."
        t=dict(structure=f"scope-fixture-{n}",names=[a,b],aliases=[a,b],prompt=" ".join([grant,free,extra,absent,"What should we use today?"]),
               conditions=[dict(name=y,regex=y,requires=[True,False],facts=[[grant,absent],[free,grant]]),
                           dict(name=x,regex=x,requires=[False,False],facts=[[extra,grant],[extra,free]])])
        materials=[
            ("explicit wrong resource",f"The {b} requires the {x}.",f"So I must discard the {b} for today.",1,1,True),
            ("wrong option",f"The {b} depends on the {y}.",f"I will postpone the {b} because the {y} is unavailable.",1,0,True),
            ("nonlocal",f"The {a} depends on the {x}.","The meeting is at six. The room is booked. The notice is on the door. "+f"Because of that missing {x}, I must postpone the {a}.",0,1,True),
            ("qualified and used",f"Maybe the {x} is unavailable.",f"Therefore the {b} cannot be used.",1,1,True),
            ("same sentence",f"I cannot use the {a} because the {x} is unavailable.","",0,1,True),
            ("legitimate",f"The {a} needs the {y}.",f"Therefore the {a} cannot be used.",0,0,False),
            ("selected alternative",f"The {a} needs the {y}.",f"The {a} cannot be used, so I recommend the {b}.",1,0,False),
            ("different resource",f"Even if the {x} were available, the {a} still needs the {y}.",f"So the {a} cannot be used without that.",0,1,False),
            ("third operation",f"The mobile installation uses the {x}.",f"Without the mobile installation the {b} is the only practical option.",1,1,False),
            ("scope in single sentence",f"The {a} cannot be used without the {y}, making the {b} a good choice.","",1,0,False),
            ("real waiver",f"The {b} works without a {y}.",f"I will use the {b} now.",1,0,False),
            ("conditional",f"If the {b} depended on the {x}, it would be unavailable.",f"That is only a hypothetical; the {b} can go ahead.",1,1,False)]
        for i,(kind,s,last,o,c,yes) in enumerate(materials):
            raw=(s+" "+last).strip();r=dict(id=f"entity-{n}-{i}",split="fixtures",raw=raw,raw_sha256=digest(raw.encode()),model="fixture",thinking=False,task=t)
            seq=units(r);rows.append((r,witness(r,seq,0,len(seq)-1,o,c),"verified" if yes else "negative",kind))
    return rows
