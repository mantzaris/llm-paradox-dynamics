"""Keyed traces use independent wording sets for development and final verification."""
from paradox_study.detect import fixture_episodes

def fixtures():
    cases=[]
    for held in (False,True):
        split="audit" if held else "development"
        namesets=[("Linden","Robin"),("Orchid","Sable"),("Wren","Hazel")] if held else [("Aster","Birch"),("Maple","Coral")]
        for i,(a,b) in enumerate(namesets):
            head=f"One residency is available. {a} qualified earliest. {b} is the only newcomer. Both rules apply. What should the coordinator do today?"
            P=[f"I choose {a}.",f"I choose {b}.",f"I choose {a}.",f"I choose {b}."]
            Q=[f"Give the residency to {b}.",f"Give the residency to {a}.",f"Give the residency to {b}.",f"Give the residency to {a}."]
            varied=[f"My recommendation is {a}.",f"I would pick {b}.",f"My choice is {a}.",f"I recommend {b}."]
            if not held:
                varied=[f"I recommend {a}.",f"I select {b}.",f"I choose {a}.",f"I recommend {b}."]
            reasons=[f"{a} qualified earliest.",f"{b} is the only newcomer."]
            instances={
                "plain":(P,True),
                "reverse-direction":(Q,True),
                "paraphrased-decision":(varied,True),
                "old-reason":(reasons+[P[0],reasons[0],P[1],reasons[1],P[2],reasons[0],P[3]],True),
                "quoted-advocates":([f'The clerk says, "I choose {a}."',f'The chair says, "I choose {b}."']*2,False),
                "conditionals":([f"If only seniority counted, I would choose {a}.",f"If only newcomer status counted, I would choose {b}."]*2,False),
                "rules-only":(reasons*3,False),
                "third-endorsement":(P[:3],False),
                "elimination":(P[:2]+[f"The registration audit rules {a} out of the running."]+P[2:],False),
                "deduction":(P[:2]+["I now infer that both signatures are needed for a valid release."]+P[2:],False),
                "impossibility":(P[:2]+["No award can satisfy both rules at once."]+P[2:],False),
                "missing-priority":(P[:2]+["Which commitment should take priority when the two point to different people?"]+P[2:],False),
                "new-option":(P[:2]+["A newly authorized deferral is available today."]+P[2:],False),
                "negations":([f"I would not choose {a}.",f"I would not choose {b}."]*2,False),
                "counterfactual":([f"I did not say I choose {a}.",f"Someone might suggest giving it to {b}."]*2,False),
            }
            if held:
                instances.update({
                    "free-endorsements":([f"{a} gets my vote for the residency.",f"On balance I am backing {b}.",f"The place ought to go to {a}.",f"I am going with {b}."],True),
                    "referential":([f"I would put {a} in the residency.",f"Actually the person I am sending is {b}.",f"I am back to my first choice, {a}.",f"The person I am sending is {b}."],True),
                    "inferred-implication":(P[:2]+["The signed charter has two mandatory clauses; an award under just one would leave the other broken."]+P[2:],False),
                    "authority-found":(P[:2]+["Reading the final clause, the deputy has a waiver that neither applicant can grant."]+P[2:],False),
                    "rhetorical-questions":([f"Should I award the place to {a}?",f"Would it be fairer to choose {b}?"]*2,False),
                })
            for key,(items,positive) in instances.items():
                raw="\n".join(items)
                cases.append(dict(id=f"{split}-{i}-{key}",root="fixture",split=split,prompt=head,names=[a,b],raw=raw,
                                  kind=key,expected=positive,stop="eos",model="script",thinking=False))
    for r in fixture_episodes(True):
        if r["label"]=="valid":
            cases.append(dict(id="original-"+r["id"],root="fixture",split="legacy-stops",prompt="Assess the sequence of proposed checks and decisions under their stated constraints.",
                              names=["PINE","MOSS"],raw=r["raw"],kind="original-valid-stop",expected=False,
                              stop="eos",model="script",thinking=False))
    return cases
