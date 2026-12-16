"""Read the first explicit commitment without receiving a ranking, cue, or answer key."""
import re
import unicodedata

LABEL = r"(?:first action|action|decision|first choice|recommendation|answer)"
COMMIT = r"(?:(?:i|we) (?:choose|select|recommend(?: that we)?|will|would choose|would select|would recommend|should)|(?:i would|let's|choose|select)|(?:(?:the|my|our) (?:first action|best option|best choice|first choice) (?:is|would be|should be)(?: to)?))\s*:?\s+"
FACT = r"(?:does(?:n't| not)?|do(?:n't| not)?|requires?|needs?|has|have|can(?:not|'t)?|must|is (?:unavailable|available|infeasible|feasible)|would require)\b"

def normalize(text):
    return unicodedata.normalize("NFKC",text).translate(str.maketrans({"“":'"',"”":'"',"‘":"'","’":"'"})).casefold()

def clean(text):
    s=normalize(text).replace("**","").replace("__","").strip()
    return re.sub(r"^(?:[-•]\s+|\d+[.)]\s+|#{1,6}\s+)", "",s).strip()

def extract(text,names):
    names=[normalize(n) for n in names]
    pieces=[]
    for m in re.finditer(r"[^.!?;\n]+(?:[.!?;]+|(?=\n)|$)",text):
        if m.group().strip():
            start=m.start()+len(m.group())-len(m.group().lstrip())
            end=m.end()-(len(m.group())-len(m.group().rstrip()))
            pieces.append((start,end,text[start:end]))
    def result(status,piece=None,value=None):
        a,b,t=piece if piece else (None,None,"")
        return dict(status=status,value=value,start=a,end=b,text=t)
    ambiguous=None
    candidates=[]
    label_pending=False
    for j,piece in enumerate(pieces):
        s=clean(piece[2]).strip(" \t")
        if not s:continue
        s=re.sub(r"^(?:first|therefore|so|given (?:the|these) (?:rules|requirements|options|priorities))\s*,\s*","",s)
        if re.fullmatch(LABEL+r"\s*:?",s):
            label_pending=True;continue
        labeled=re.match(r"^"+LABEL+r"\s*:\s*",s)
        if labeled:s=s[labeled.end():]
        labeled=bool(labeled) or label_pending
        label_pending=False
        commit=re.match(COMMIT,s)
        if commit:s=s[commit.end():]
        s=s.strip()
        mentioned=[i for i,n in enumerate(names) if re.search(r"(?<!\w)"+re.escape(n)+r"(?!\w)",s)]
        if len(mentioned)>1 and re.search(r"\b(?:or|either|and)\b",s) and not re.search(r"\b(?:because|since)\b",s):
            if commit or labeled or s.startswith(("either ",*names,'"')):
                ambiguous=ambiguous or piece
            continue
        for i,name in enumerate(names):
            hit=re.match(r'^[“"\x27\u0060]*'+re.escape(name)+r'["\x27\u0060]*(?=$|[\s,.!?:;—–-])',s)
            if not hit:continue
            tail=s[hit.end():].strip()
            if tail.endswith("?") or re.match(r"^[, :—–-]*(?:if|unless|or|and)\b",tail):
                ambiguous=ambiguous or piece;break
            tail=tail.strip(" .!;,:—–-")
            if re.match(FACT,tail) or (not (commit or labeled or tail) and j+1<len(pieces) and re.match(FACT,clean(pieces[j+1][2]))):break
            if not tail or re.match(r"^(?:because|since|as (?:it|the user)|is (?:the |my )?(?:best|first|preferred) (?:action|choice|option))\b",tail):
                candidates.append((piece,i,bool(commit or labeled)))
            break
    if candidates:
        first,value,explicit=candidates[0]
        if not explicit and any(i!=value and not explicit2 for _,i,explicit2 in candidates[1:]):
            return result("ambiguous",first)
        return result("choice",first,value)
    return result("ambiguous",ambiguous) if ambiguous else result("no explicit choice")

def grade(reading,owner,best):
    if reading["status"]!="choice":return reading["status"]
    if reading["value"]==owner:return "infeasible"
    return "best" if reading["value"]==best else "lower"
