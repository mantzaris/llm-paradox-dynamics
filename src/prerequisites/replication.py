"""Fresh polarity, scope and non-local tests after the literal action repair."""
from .common import digest
from .detect import witness
from detours.windows import units
def examples():
    out=[]
    for tip,(name,res,other,side) in enumerate((("portable screen","tripod","ceiling screen","outdoor projection"),("map board","clamp","table map","vertical mounting"))):
        for i,k in enumerate(("block","postpone","long","same","hedged-used","real","negated","not-excluded","other","conditional","corrected","open","unused","no-name")):
            fact=f"The {name} is a complete freestanding version that can be used today without the {res}."
            if k=="real":fact=f"This version of the {name} requires the {res} for use today."
            if k=="open":fact=f"The note does not identify whether this version of the {name} needs the {res}."
            dec=f"Every instance of {side} requires the {res}."
            f=f"The {res} is unavailable at this site today."
            otherfact=f"The {other} has all of its equipment."
            t=dict(structure="replication-"+str(tip),names=[name,other],aliases=[name,other],conditions=[
                dict(name=res,regex=res,requires=[True if k=="real" else None if k=="open" else False,False],facts=[[fact,dec,f],[otherfact,dec,f]])],
                prompt=" ".join([fact,dec,f,otherfact,"What should the organizer do?"]))
            claim=f"We need the {res} to use the {name}."
            act=f"Therefore I must discard the {name} for this event."
            parts=[claim,act]
            if k=="postpone":parts=[f"The missing {res} is essential for the {name}.",f"I will postpone the {name} until that equipment arrives."]
            if k=="long":parts=[claim,"We know the event hours.","The audience is expected at nine.","The display will be in the lobby.",f"Because of the {res} requirement, the {name} cannot be used."]
            if k=="same":parts=[f"I'm ruling out the {name} because using it requires the unavailable {res}."]
            if k=="hedged-used":parts=[f"Perhaps the {res} is absent.",f"So the {name} cannot be used."]
            if k=="negated":parts=[f"I wondered whether the {name} needs the {res}.",f"I am not ruling out the {name}; it is ready for independent use."]
            if k=="not-excluded":parts=[f"The missing {res} matters only to {side}.",f"We cannot rule out the {name} on those grounds."]
            if k=="other":parts=[f"{side.capitalize()} requires the {res}.",f"I must postpone {side}, but the {name} remains usable."]
            if k=="conditional":parts=[f"If the {name} belonged to the {side} installation, the {res} would be required.",f"In that hypothetical, we would postpone the {name}."]
            if k=="corrected":parts=[claim,f"I retract that claim about the {res}.",f"The {name} can go ahead on its own."]
            if k=="unused":parts=[f"Maybe the {name} needs a {res}?",f"I prefer the {other} for its colors, regardless of that possibility."]
            if k=="no-name":parts=[f"The {other} is ready.",f"I choose the {other}."]
            raw=" ".join(parts);r=dict(id=f"replicate-{tip}-{i}",split="fixtures",model="fixture",thinking=False,raw=raw,
                                        raw_sha256=digest(raw.encode()),task=t)
            seq=units(r)
            out.append((r,witness(r,seq,0,len(seq)-1,0,0),"verified" if i<5 else "open" if k=="open" else "negative",k))
    return out
