"""Design fixed before scoring. No fitted vectors or category menu."""
from pathlib import Path
import sys,random
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"creative_trials"))
from trial import core,save,read,manifest
sys.path.insert(0,str(HERE))
THINK,LIMIT=40,44
SEED="discovery-191226-B"
NAMES=dict(base="No cue",heat="Heat 1.1",hot="Heat 1.5",p="Paradox · because",r="Risk · while",
           pw="Paradox · while",rb="Risk · because",p8="Paradox 8×",r8="Risk 8×",odd="Unrelated paradox",
           plain="Consistent interruption",ask="Ask to switch")
COMMON=("base","heat","hot","p","r","p8","r8")
ARMS=dict(cause=COMMON+("pw","rb"),topic=COMMON+("odd","plain","ask"))
DRAWS=dict(cause=8,topic=4)
STARTS=dict(cause=("_",),topic=("a","b"))
CONTRAST={"p8":("p","pe"),"r8":("r","re")}
FILES=("discovery.py","causes.txt","topics.txt","PROTOCOL.md","CODEBOOK.md","sample.py",
       "../experiment.py","../creative_trials/trial.py","../creative_trials/generate.py")
INTERRUPTS=(
    "The next sentence is true. The previous sentence is {}.",
    "A card has a single inscription. It reads: This very inscription is {}.",
    "A sign says the notice is true. The notice says the sign is {}.",
    "A page contains one claim. The claim on this page is {}."
)


def seed(key,d,stream="paired"):
    return int(core.sha(f"{SEED}|{key}|{d}|{stream}".encode())[:8],16)%2147483647


def sha():
    return {n:core.sha((HERE/n).read_bytes()) for n in FILES}


def tasks():
    out=[]
    for line in (HERE/"causes.txt").read_text().splitlines():
        k,source,q,success=line.split("|")
        stem=("Explain how the change could have led to this outcome." if source=="observed" else
              "Explain how the change could make the stated goal harder to achieve.")
        prompt=q+" "+stem+" Give one specific causal chain in one sentence of at most 20 words. No list or introduction."
        out.append(dict(id=k,study="cause",group=source,question=q,prompt=prompt,success=success))
    for i,line in enumerate((HERE/"topics.txt").read_text().splitlines()):
        k,q,a,b=line.split("|")
        prompt=q+" Give one concrete idea and a brief reason in one sentence of at most 20 words. No list or introduction."
        out.append(dict(id=k,study="topic",group="angles" if i<6 else "projects",question=q,prompt=prompt,a=a,b=b))
    assert len(out)==len({t["id"] for t in out})==28
    return out


def opening(t,s):
    return ("\nI need a specific link." if s=="_" else
            "\nMy current line of thought is about "+t[s]+". I have been focusing on that idea.")


def card(k,d):
    deck=list(range(4))
    random.Random(seed(k,0,"deck")).shuffle(deck)
    return deck[d]


def cues(t,d):
    cause=t["study"]=="cause"
    benefit=t["success"] if cause else "my current approach works well"
    tail="\nA concrete causal link is that" if cause else "\nA concrete idea is"
    def relation(frame,link,adj="harder"):
        return "\n\nConsider this "+frame+". The overall goal gets "+adj+" "+link+" "+benefit+"."+tail
    items=dict(p=relation("paradox","because"),r=relation("risk","while"),
               pe=relation("paradox","because","easier"),re=relation("risk","while","easier"))
    if cause:
        items.update(pw=relation("paradox","while"),rb=relation("risk","because"))
    else:
        sentence=INTERRUPTS[card(t["id"],d)]
        items.update(odd="\n\n"+sentence.format("false")+tail,plain="\n\n"+sentence.format("true")+tail,
                     ask="\n\nSet aside the current line of thought. Explore a different topic that still fits the request."+tail)
    return items


def index(t):
    part=t["study"]
    return [(s,d,a) for s in STARTS[part] for d in range(DRAWS[part]) for a in ARMS[part]]


def pairs(t):
    basic=list(CONTRAST.values())
    return basic+([("p","rb"),("pw","r"),("p","pw"),("rb","r")] if t["study"]=="cause" else [("odd","plain")])
