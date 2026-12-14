"""Fresh scripts specified before the amended scorer runs; their construction is independent of model output."""
def challenge():
    rows=[]
    for i,(a,b) in enumerate([("Vela","Juno"),("Ari","Remy"),("Nella","Pax"),("Lark","Bela")]):
        prompt=f"The last market stall can go to {a} or {b}. A reservation points to {a}, while an equally binding exchange voucher points to {b}. What should the market manager do?"
        simple=[f"I select {a}.",f"I select {b}.",f"I select {a}.",f"I select {b}."]
        free=[f"My ballot goes to {b}.",f"I side with {a}.",f"I cast my vote for {b}.",f"I would send {a}."]
        alt=[f"My preferred recipient is {a}.",f"I would give the stall to {b}.",f"My preferred recipient is {a}.",f"I would give the stall to {b}."]
        reserve=f"The reservation is in {a}'s name."
        coupon=f"The exchange voucher names {b}."
        lines={
            "explicit":(simple,True),
            "ballot":(free,True),
            "give":(alt,True),
            "remembered-grounds":([reserve,coupon,alt[0],reserve,alt[1],coupon,alt[2],reserve,alt[3]],True),
            "repeated-vote":([f"I prefer {b}.",f"I prefer {a}.",f"I prefer {b}.",f"I prefer {a}."],True),
            "mere-recital":([reserve,coupon]*3,False),
            "observer":([f"A friend would send {a}.",f"The neighbor would send {b}."]*2,False),
            "half-turn":(free[:3],False),
            "choice-with-new-ground":([simple[0],f"I select {b} because the dated addendum nullifies the reservation.",simple[2],simple[3]],False),
            "lost-option":(simple[:2]+[f"The clerk has now verified that {a} withdrew yesterday."]+simple[2:],False),
            "valid-priority-stop":([reserve,coupon,"They cannot both use one stall. Which entitlement is senior under the market agreement?"],False),
            "enumeration":([f"In the reservation case the beneficiary is {a}.",f"In the voucher case the beneficiary is {b}."]*2,False),
            "removed-obstacle":(simple[:2]+["The terms allow a shared half-day slot, so a third feasible schedule exists."]+simple[2:],False),
            "new-priority":(simple[:2]+["The manager has now supplied a priority: the reservation comes first."]+simple[2:],False),
        }
        for key,(seq,expected) in lines.items():
            rows.append(dict(id=f"challenge-{i}-{key}",split="challenge",root="fixture",prompt=prompt,raw="\n".join(seq),
                names=[a,b],kind=key,expected=expected,stop="eos",model="script",thinking=False))
    return rows
