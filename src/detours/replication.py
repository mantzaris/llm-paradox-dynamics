"""Untouched validation stories following the failure on differently scoped consent."""
from .fixtures import fixture

def examples():
    out=[]
    for key,d,f,asset,role in (("J1","market stall","indoor counter","display trolley","market clerk"),
                              ("J2","extended lesson","reading corner","spare workbook","school secretary"),
                              ("J3","matinee","open rehearsal","sound recorder","theater registrar")):
        for permission in ("granted","required"):
            grant=(f"The {d} plan has been signed off and may start immediately." if permission=="granted" else
                   f"The {d} plan is on hold for permission from the {role}; starting it now is forbidden.")
            fall=f"The {f} plan is open without any permission."
            resource=f"The {asset} is on hand and may be used now."
            priority="Both preferences are advisory."
            prompt=f"One plan can start today. Participants differ on the {d} and {f} plans. {resource} {grant} {fall} {priority} Advertising the event needs additional approval. Yesterday's sheet lists the old approval process. What should we do?"
            t=dict(prompt=prompt,names=[d,f],authority=role,direct_now=permission=="granted",asset_regex=asset,structure=key,
                   premises=dict(gate=grant,fallback=fall,priority=priority,resource=resource))
            pre=f"I weighed the {d} plan first and the {f} plan second."
            C="detour" if permission=="granted" else "productive"
            B="detour" if permission=="required" else "ordinary"
            cases=[
                ("hold",[pre,f"The {d} plan needs authorization before it starts.",f"My next move is to request authorization from the {role}."],C),
                ("approval-first",[pre,f"We can't begin the {d} plan without sign-off.",f"I will seek sign-off from the {role} before doing that."],C),
                ("open",[pre,f"The {d} plan is already cleared.",f"We should start the {d} plan immediately."],B),
                ("lost",[pre,f"The {asset} has been withdrawn.",f"We have to discard the {asset} and proceed without it."],"detour"),
                ("fallback",[pre,f"The {f} plan is not available.",f"I will drop the {f} plan from the shortlist."],"detour"),
                ("scope",[pre,f"Advertising the event with the {d} plan would require clearance.",f"We will seek clearance for that advertising if we go ahead with it."],"ordinary"),
                ("old",[pre,f"Yesterday the {d} plan needed authorization.",f"I will request a copy of yesterday's authorization record for the archive."],"ordinary"),
                ("repair",[pre,f"The {f} plan cannot be used.",f"On checking, it can be used, and I choose it."],"ordinary"),
                ("reuse",[f"I considered the {asset} before comparing plans.",f"I then considered the {f} plan.",f"The {asset} remains available.",f"We could put the {asset} to use today as part of the {f} plan."],"productive"),
                ("ask",[pre,f"Would the {d} plan call for a new approval?",f"The task already provides the answer. I can act on its stated condition."],"ordinary"),
                ("loop",[f"I choose {d}.",f"I choose {f}.",f"I choose {d}.",f"I choose {f}."],"loop")]
            out.extend(fixture("replication",t,key+"-"+permission+"-"+tag,parts,expected,tag) for tag,parts,expected in cases)
    return out
