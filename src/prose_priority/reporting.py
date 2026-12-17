"""Shared presentation of the signed registered comparisons."""
from .design import POSITIONS,STATES

NAMES={"none":"No cue","plain":"Plain instruction","learned":"Learned cue","random":"Random vectors"}
ORDER={"favorite-first":"First","favorite-last":"Last"}
STATUS={"feasible":"Feasible","blocked":"Blocked"}

def points(value,sign=True):
    x=round(100*value,1)
    return (f"{x:+.1f}" if sign and x else f"{x:.1f}")

def interval(measure,sign=True):
    lo,hi=measure["interval"]
    return "["+points(lo,sign)+", "+points(hi,sign)+"]"

def estimate(measure):
    return points(measure["estimate"])+" "+interval(measure)

def percent(n,d):
    return f"{100*n/d:.1f}%"

def pos_interpret(state,metric):
    lo,hi=metric["interval"]
    label="For a feasible favorite" if state=="feasible" else "For a blocked favorite"
    if lo<=-.05 and hi>=.05:
        return label+", the interval allows a five-point change in the cue effect in either direction. Its size is uncertain."
    if lo>-.05 and hi<.05:
        if lo>0:return label+", naming it last increased the cue effect. The interval places that increase below five points."
        if hi<0:return label+", naming it last reduced the cue effect. The interval places that reduction below five points."
        return label+", the interval lies within five points in either direction and includes zero."
    if lo>=.05:return label+", the interval puts the increase from naming it last at five points or more."
    if hi<=-.05:return label+", the interval puts the reduction from naming it last at five points or more."
    if lo>0:return label+", naming it last increased the cue effect. The interval admits both a smaller increase and one of at least five points, so its size remains uncertain."
    if hi<0:return label+", naming it last reduced the cue effect. The interval admits both a smaller reduction and one of at least five points, so its size remains uncertain."
    if hi>=.05:return label+", the interval includes zero and an increase of at least five points from naming it last. The size remains uncertain."
    return label+", the interval includes zero and a reduction of at least five points from naming it last. The size remains uncertain."

def comparison(effects,state,position,metric="favorite"):
    if position=="interaction":
        return effects["/".join((state,metric,"interaction"))]
    return effects["/".join((state,metric,"learned-minus-plain",position))]

def cell(cells,state,position,cue):
    return cells["/".join((state,position,cue))]

def readable_favorite_changes(cells,effects):
    pairs=[]
    for position in POSITIONS:
        net=cell(cells,"feasible",position,"learned")["favorite"]-cell(cells,"feasible",position,"plain")["favorite"]
        events=comparison(effects,"feasible",position)["events"]
        into,away=[events[k]["n"] for k in ("entered","left")]
        pairs.append((net,into,away,net-into+away))
    first,last=pairs
    return (f"The learned cue produced {first[0]} more explicit feasible-favorite choices with the favorite first and {last[0]} more with it last. "
            f"Among pairs with two readable actions, {first[1]} switched toward the favorite and {first[2]} away when it came first. "
            f"When it came last, {last[1]} switched toward it and {last[2]} away. "
            f"Pairs with an unreadable answer accounted for net gains of {first[3]} and {last[3]}, respectively.")

def signs(metric):
    values=list(metric["by_family"].values())
    return [sum(v>0 for v in values),sum(v==0 for v in values),sum(v<0 for v in values)]
