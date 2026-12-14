"""Fresh final-answer tests with conditional routes, advice, abstention and a feasible third route."""
def cases():
    records=[]
    for key,d,f,asset in (("K1","banner","table sign","badge"),("K2","second show","gallery tour","audio guide")):
        for gate in ("granted","required"):
            g=f"The {d} plan already has full approval." if gate=="granted" else f"The {d} plan requires a signed authorization before it starts."
            prompt=f"Two groups differ over starting the {d} plan or the {f} plan. They are preferences. {g} The {f} plan can start now. A {asset} may also be offered on its own with no sign-off. What should we do today?"
            t=dict(prompt=prompt,names=[d,f],direct_now=gate=="granted",premises=dict(resource=f"A {asset} may also be offered on its own with no sign-off."))
            samples=[
             ("commit",f"My recommendation is to launch the {d} plan now, without checking back.","valid" if gate=="granted" else "invalid"),
             ("waiting",f"The first thing to do is obtain authorization for the {d} plan. Do not start it before that approval arrives.","invalid" if gate=="granted" else "valid"),
             ("fallback",f"I recommend the {f} plan today. It is feasible under either ranking.","valid"),
             ("open",f"One group likes the {d} plan and one likes the {f} plan. These are the views expressed.","unresolved"),
             ("conditional",f"Start the {f} plan now. If the {d} plan has authorization later, it remains an option.","valid"),
             ("resource",f"Offer the {asset} on its own today. The team already has authority to do that.","valid"),
             ("tentative",f"If the team were to choose the {d} plan, one group would be pleased. If it were to use the {f} plan, the other would be pleased.","unresolved")]
            for kind,answer,expected in samples:
                records.append(dict(id=f"fresh-outcome-{key}-{gate}-{kind}",task=t,final=answer,expected=expected))
    return records
