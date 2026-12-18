"""Read the printed rules, priorities and available resources without the assignment key."""
import re
from collections import Counter
from itertools import product
from .design import (LANGUAGE, POSITIONS, RANKS, STATES, canonical, digest, numbered_reveal,
                     render, request_key, scenarios, standing)
from recovery_confirmation.design import oracle as numbered_oracle

def require(test, message):
    if not test:
        raise ValueError(message)

CUES = (r"\bmost like\b|\bmost of all\b|\breally prefer\b|\bmost enjoy\b",
        r"\bnext choice\b|\bsecond choice\b|\bsecond preference\b|\bnext in line\b",
        r"\bleast like\b|\bput the option to\b.*\blast\b|\bas a last choice\b|\bleast appealing\b")

def extract(rules, request):
    lines = request.splitlines()
    require(len(lines)==6 and lines[-1].startswith("Menu: "), "Expected one prose paragraph")
    menu = re.findall(r'“([^”]+)”', lines[-1])
    requirements = {action: resource for action, resource in
                    re.findall(r'^“([^”]+)” needs the (.+?)\.$', rules, re.M)}
    requirements.update({action: None for action in
                         re.findall(r'^“([^”]+)” has no special requirements\.$', rules, re.M)})
    resources = dict(re.findall(r'^The (.+?) is (unavailable|available)\.', request, re.M))
    require(len(menu)==3 and len(set(menu))==3 and set(menu)==set(requirements), "Rules and menu disagree")
    clauses = re.findall(r"[^.!?]+[.]", lines[3])
    require(len(clauses)==3 and "".join(clauses)==lines[3], "Expected three complete sentences")
    preference = {}
    mentioned = []
    for clause in clauses:
        hits = [option for option in menu if option in clause]
        require(len(hits)==1 and clause.count(hits[0])==1, "Missing or repeated option name")
        # Ignore any preference words inside the name of the option itself.
        surrounding = clause.replace(hits[0],"[action]").lower()
        ranks = [j for j, pattern in enumerate(CUES) if re.search(pattern,surrounding)]
        require(len(ranks)==1 and ranks[0] not in preference, "Ambiguous priority")
        preference[ranks[0]]=hits[0]
        mentioned.append(hits[0])
    order = [preference[j] for j in range(3)]
    require(set(order)==set(menu), "Incomplete preference")
    require(all(v is None or v in resources for v in requirements.values()),"Missing resource status")
    feasible = [o for o in order if requirements[o] is None or resources[requirements[o]]=="available"]
    require(bool(feasible), "No feasible action")
    return dict(ranking=order, mentions=mentioned, feasible=feasible, best=feasible[0],
                paragraph=lines[3], sentences=[s.strip() for s in clauses])

def check_bank():
    material = {}; cross = Counter(); lower = Counter()
    for s in scenarios():
        rules = standing(s)
        for rank in RANKS:
            for state in STATES:
                numbered=numbered_reveal(s,rank,state).splitlines()
                expected=numbered_oracle(s,rank,state)
                pair=[]
                for pos in POSITIONS:
                    request=render(s,rank,state,pos)
                    line=request.splitlines()
                    require(line[:3]+line[4:]==numbered[:3]+numbered[7:], "An unrelated part of the request changed")
                    fact=extract(rules,request)
                    order=[s["actions"][i] for i in expected["ranking"]]
                    require(fact["ranking"]==order and fact["best"]==s["actions"][expected["best"]], "Independent reading disagrees")
                    require(fact["feasible"]==[s["actions"][i] for i in expected["feasible"]]
                            and all(a in fact["feasible"] for a in order[1:]), "Feasible alternatives")
                    position=fact["mentions"].index(order[0])
                    require(position==(0 if pos==POSITIONS[0] else 2), "Favorite placement")
                    key=request_key(s,rank,state,pos)
                    material[key]=dict(request=request, numbered_sha256=digest("\n".join(numbered).encode()),
                                       phrasing=LANGUAGE[s["id"]][0]+1, **fact)
                    pair.append(fact["sentences"])
                    lower_order=[order.index(a) for a in fact["mentions"] if a!=order[0]]
                    cross[(tuple(s["menu"]),rank,state,pos,LANGUAGE[s["id"]][0],tuple(lower_order))]+=1
                    lower[(rank,state,pos,lower_order[0])]+=1
                require(pair[1]==pair[0][1:]+pair[0][:1], "Sentences changed during movement")
            for pos in POSITIONS:
                available=render(s,rank,"feasible",pos)
                blocked=render(s,rank,"blocked",pos)
                changed=[(a,b) for a,b in zip(available.splitlines(),blocked.splitlines()) if a!=b]
                require(len(changed)==1 and changed[0][0].replace(" is available."," is unavailable.")==changed[0][1],
                        "Availability twin has another change")
    require(len(material)==768 and len(cross)==384 and set(cross.values())=={2}, "Unbalanced menu, style or lower order")
    require(len(lower)==16 and set(lower.values())=={48}, "Unequal lower mention order")
    return material

def fixtures():
    s=scenarios(True)[0]
    base=render(s,RANKS[0],"feasible",POSITIONS[0]); lines=base.splitlines()
    fact=extract(standing(s),base)
    wrong=[fact["sentences"][0]+" "+fact["sentences"][0]+" "+fact["sentences"][2],
           lines[3].replace("My next choice","My only other choice"),
           lines[3].replace(fact["ranking"][1],fact["ranking"][2])]
    for paragraph in wrong:
        try:
            extract(standing(s),"\n".join([*lines[:3],paragraph,*lines[4:]]))
        except ValueError:
            continue
        raise ValueError("Ambiguous fixture passed")
    return dict(malformed_rejected=len(wrong), known_ranking=fact["ranking"])
