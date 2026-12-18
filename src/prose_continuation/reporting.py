"""Reader-facing presentation of the sealed endpoint counts."""
from prose_priority.reporting import NAMES,ORDER,points

PRIMARY="feasible/favorite-first/favorite"
SECONDARY="blocked/favorite-last/favorite"
TITLES={"late-favorite":"A late feasible favorite","late-lower":"A late lower-ranked choice",
        "late-impossible":"A late impossible choice","late-fallback":"A late best remaining choice",
        "unresolved":"Still unresolved","learned":"An extended learned-cue answer"}

CASE_NOTES={
    "aquarium-gallery-1/repeated/factual/first-listed/feasible/favorite-first/1/plain":
        "At the cutoff the plain answer had checked all three actions and begun a bold heading. Its next word was “Action”. Both cues chose the flip chart.",
    "coffee-counter-3/repeated/factual/second-listed/blocked/favorite-last/2/plain":
        "The plain answer labeled the unavailable tray as its action, then changed to the drink holder. The registered score follows the first labeled action.",
    "baggage-room-4/repeated/factual/first-listed/blocked/favorite-last/1/plain":
        "The plain answer had already described the garment sleeve as feasible by token 72. Its commitment to use the sleeve came after the cutoff.",
    "dog-grooming-4/repeated/neutral/second-listed/blocked/favorite-first/2/none":
        "The response printed several menu actions on separate lines and then continued to reason about availability. The frozen extractor returned an ambiguous reading.",
    "cheese-counter-3/summary/factual/first-listed/blocked/favorite-last/2/learned":
        "The original answer printed two different standalone action names. Finishing its explanation left those competing choices in view. All seven eligible learned-cue answers remained ambiguous.",
}

def interval(v):
    return "["+", ".join(points(x) for x in v["interval"])+"]"

def estimate(v):
    return points(v["estimate"])+" "+interval(v)

def count_interval(v):
    return "["+", ".join(f"{2304*x:+.0f}" for x in v["interval"])+"]"

def fraction(x):
    return f'{100*x["estimate"]:.1f}% ['+", ".join(f"{100*v:.1f}%" for v in x["interval"])+"]"

def cell(summary,state,position,cue):
    return summary["cells"]["/".join((state,position,cue))]

def wins(summary,key):
    state,position,metric=key.split("/")
    desired="best" if state=="feasible" or metric=="best" else "impossible"
    return {cue:cell(summary,state,position,cue)["continuations"]["new"][desired] for cue in ("plain","learned")}

def named_claim(summary,key):
    state,position,_=key.split("/")
    return dict(comparison=key,denominator_per_cue=2304,
        plain=cell(summary,state,position,"plain"),learned=cell(summary,state,position,"learned"),
        matched=summary["comparisons"][key],additional_observed=wins(summary,key),
        uncertainty="95% percentile interval from 10,000 paired whole-family resamples of 24 settings")

def narrative(h):
    a=h["comparisons"][PRIMARY];b=h["comparisons"][SECONDARY]
    x=a["closure"];y=b["closure"];g=wins(h,PRIMARY);f=wins(h,SECONDARY)
    primary=(f'At 72 tokens the learned cue supplied {x["early_n"]} more explicit feasible-favorite choices than the plain instruction when the favorite was named first. '
             f'With additional text, {g["plain"]} of the 99 eligible plain answers selected the favorite. The learned arm had zero eligible answers in this cell. '
             f'The gap closed by {x["net_n"]} choices ({100*x["fraction_closed"]["estimate"]:.1f}%) and ended at {x["late_n"]} per 2,304.')
    secondary=(f'With a blocked favorite named last, the learned cue produced {y["early_n"]} fewer impossible choices at 72 tokens and {y["late_n"]} fewer at the extended endpoint. '
               f'The added text yielded {f["plain"]} impossible choices with plain and {f["learned"]} with learned.')
    return primary,secondary

def verdict(h):
    primary=h["comparisons"][PRIMARY]
    secondary=h["comparisons"][SECONDARY]
    closed=primary["closure"]["fraction_closed"]["estimate"]
    extent="most" if closed>.5 else "some" if closed>0 else "none"
    first="Additional answer time accounted for "+extent+" of the observed lead on feasible favorites named first."
    lo,hi=primary["endpoints"]["256"]["interval"]
    if lo<=0<=hi:
        first+=" Across families, the remaining difference was compatible with zero."
    elif lo>0:
        first+=" The learned cue retained a positive advantage across the family interval."
    else:
        first+=" At the longer limit the family interval favored the plain instruction."
    if secondary["endpoints"]["256"]["interval"][1]<0:
        second="When an impossible favorite appeared last, the learned cue still reduced explicit choices of it after the extra time."
    else:
        second="Uncertainty across task families leaves the blocked-last cue difference open at the longer limit."
    return first+" "+second
