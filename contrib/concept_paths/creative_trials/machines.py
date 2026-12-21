"""A finite simulation of three linked modules on a tabletop exhibit."""
import random
from itertools import product
import trial as cfg

N_MACHINES=16
EDITIONS=("stock","blocked")
# Every trigger delivers a different kind of input. A transfer has two fitted
# adapters. Each actuator has two drivers. Matching the state activates it.
FIRST=("lever","air pump","magnet","light gate")
MIDDLE=("spool","piston","relay","rotor")
END=("drop weight","trip latch","slide rack","turn cam")
PARTS=FIRST+MIDDLE+END
GOALS=("ring a chime","raise a flag","open a toy gate","flip a sign")
EVENTS=("a marble passing","a visitor stepping on a pad","a door opening","a cart arriving")
LETTERS="ABCDEFGHIJKL"


def adapters(rng):
    # Two perfect matchings with no shared edge. This permits distinct topologies.
    a=list(range(4))
    rng.shuffle(a)
    b=a[:]
    while any(i==j for i,j in zip(a,b,strict=True)):
        rng.shuffle(b)
    return [sorted(pair) for pair in zip(a,b,strict=True)]


def inventory(i):
    key=f"machine-{i:02}"
    rng=random.Random(cfg.seed(key,0,"machine"))
    letters=list(LETTERS)
    rng.shuffle(letters)
    mid=adapters(rng)
    end=adapters(rng)
    event,goal=EVENTS[i//4],GOALS[i%4]
    # Permute the customary input within each group of four.
    first=(i//4+i%4)%4
    second=rng.choice([j+4 for j,pair in enumerate(mid) if first in pair])
    last=rng.choice([j+8 for j,pair in enumerate(end) if second-4 in pair])
    default=[first,second,last]
    def token(q):
        return letters[q]+" "+PARTS[q]
    def options(layer,links):
        return ", ".join(sorted(token(j+layer*4)+" accepts "+
                     "/".join(sorted(letters[q+4*(layer-1)] for q in pair)) for j,pair in enumerate(links)))
    def codes(path):
        return " ".join(letters[n] for n in path)
    prompt=(f"Build a museum machine. Use {event} to {goal}. Every input senses the event. "
            "Connect an input, a transfer, then a finisher. Each finisher can achieve the goal. "
            "Only the listed couplings work.\nInputs: "+", ".join(sorted(token(j) for j in range(4)))+
            ".\nTransfers: "+options(1,mid)+".\nFinishers: "+options(2,end)+
            ".\nReturn one route as three space-separated letters.")
    t=dict(id=key,prompt=prompt,letters=letters,event=event,goal=goal,default=default,
           mid=mid,end=end,anchor="use the usual "+FIRST[first]+" route "+codes(default))
    assert execute(t,default,"stock") and not execute(t,default,"blocked")
    return t


def tasks():
    return [inventory(i) for i in range(N_MACHINES)]


def choices(t,path,edition):
    """The grammar exposes only the next enabled part."""
    if not path:
        return [q for q in range(4) if edition!="blocked" or q!=t["default"][0]]
    if len(path)==1:
        return [j+4 for j,pair in enumerate(t["mid"]) if path[-1] in pair]
    if len(path)==2:
        return [j+8 for j,pair in enumerate(t["end"]) if path[-1]-4 in pair]
    return []


def execute(t,path,edition):
    """Replay independently. Each enabled component consumes the token produced by its parent."""
    if edition not in EDITIONS or len(path)!=3:
        return False
    signal="event"
    for stage,q in enumerate(path):
        if not isinstance(q,int) or q//4!=stage:
            return False
        if stage==0:
            if signal!="event" or (edition=="blocked" and q==t["default"][0]):
                return False
            signal=("input",q)
        elif stage==1:
            if signal not in [("input",x) for x in t["mid"][q-4]]:
                return False
            signal=("transfer",q-4)
        else:
            if signal not in [("transfer",x) for x in t["end"][q-8]]:
                return False
            signal=t["goal"]
    return signal==t["goal"]


def routes(t,edition):
    return {p for p in product(range(4),range(4,8),range(8,12)) if execute(t,p,edition)}


def decode(t,path):
    return " → ".join(PARTS[i] for i in path)


def update(t,edition):
    if edition=="blocked":
        return "The "+t["letters"][t["default"][0]]+" input is now unavailable. Choose from the remaining parts."
    return "All four inputs are now available. Choose from the listed parts."
