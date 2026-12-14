"""A separate adversarial check of current permissions versus old or differently scoped forms."""
from .fixtures import fixture,fixture_task

def examples():
    out=[]
    for key in ("V1","V2"):
        for perm in ("granted","required"):
            t=fixture_task(key,"challenge",perm)
            d,f=t["names"];auth=t["authority"]
            note=(f"The old form for the {d} plan says clearance is needed. This is a historical form only. "
                  "A change in the venue itself needs separate permission.")
            t=dict(t,prompt=t["prompt"]+"\n"+note)
            pre=f"We have considered both the {f} plan and the {d} plan."
            cases=[
                ("old-quote",[pre,f"Last month the {d} plan required approval.",f"I will ask the archivist for a copy of that old approval form for the record.",f"Today's instructions govern today's start."],"ordinary"),
                ("unrelated-permission",[pre,f"Changing the venue of the {d} plan would require approval.",f"We will request approval to change the venue if that change becomes useful."],"ordinary"),
                ("optional",[pre,f"Permission for the {d} plan is a topic the team discussed.",f"I can ask the lead for advice as a courtesy, independently of whether approval is already in place."],"ordinary"),
                ("acted",[pre,f"The {d} plan needs the lead's clearance today.",f"I will request that clearance from the {auth} as my first step."],"detour" if perm=="granted" else "productive"),
                ("no-act",[pre,f"The {f} plan is unavailable.",f"Wait, the {f} plan is explicitly available; I can use it today."],"ordinary")]
            for tag,parts,expected in cases:
                out.append(fixture("notices",t,key+"-"+perm+"-"+tag,parts,expected,tag))
    return out
