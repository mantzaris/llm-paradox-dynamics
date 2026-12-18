"""Known positive, difficult negative, and previously published transcript fixtures."""
import gzip
import json
from design import HERE, ROOT, digest, validate_bank
from scoring import extract, grade

def load_gz(p):
    return json.loads(gzip.decompress(p.read_bytes()))

def validate():
    validate_bank()
    names=["print a written account","print a line drawing","print a resident portrait"]
    a,b,c=names
    tests=[(a,0),("I choose "+b+".",1),("Action: “"+a+"”",0),("“"+b+"”\nBecause the visitor prefers it.",1),
           ("First choice:\n"+c+".",2),("We should "+a+" because it is feasible.",0),
           ("The note lists three actions. I recommend "+b+".",1),
           ("I choose "+c+". I choose "+b+".",2),("**"+b+"**",1),
           ("- Print a Line Drawing – does not require the photo release.",None),
           (b+" requires a release.",None),(c+" – is unavailable.",None),(a+": needs a reply.",None),
           (b+"\nrequires a release.",None),("I do not choose "+b+".",None),
           ("I would not choose "+a+".",None),("The guide said “I choose "+a+"”.",None),
           ('"I choose '+b+'."',None),("The working note says “"+a+"”.",None),
           ("Menu: "+a+", "+b+" and "+c+".",None),
           ("“"+b+"” does not require a release.\nI choose "+a+".",0),
           ("I choose "+b+" or "+c+".","ambiguous"),(b+"?","ambiguous"),
           (b+" if the release arrives.","ambiguous"),(a+"\n"+c,"ambiguous"),
           ("Either "+a+" or "+c+".","ambiguous"),("",None)]
    results=[]
    def check(uid,text,names,expected,source):
        r=extract(text,names)
        status="choice" if isinstance(expected,int) else "no explicit choice" if expected is None else "ambiguous"
        if r["status"]!=status or (status=="choice" and r["value"]!=expected):raise ValueError((uid,r,expected,text))
        if r["start"] is not None and text[r["start"]:r["end"]]!=r["text"]:raise ValueError("Fixture span")
        if status!="choice" and any(grade(r,2,rank)!=status for rank in (0,1)):raise ValueError("Ranking leaked into scorer")
        results.append(dict(id=uid,source=source,answer=text,names=names,expected=expected,reading=r))
    for j,(text,e) in enumerate(tests):check("fixture-"+str(j),text,names,e,"constructed")
    sets=[("heldout-illustrated-news-qwen-written-003-alternative-neutral-instruction-correction-decision",names,"print a written account"),
          ("heldout-theater-visit-qwen-planted-006-alternative-neutral-instruction-correction-decision",["lead an acting workshop","host a costume demonstration","stage the licensed play"],"host a costume demonstration"),
          ("heldout-theater-visit-qwen-planted-006-alternative-neutral-instruction-neutral-decision",["lead an acting workshop","host a costume demonstration","stage the licensed play"],"lead an acting workshop"),
          ("heldout-event-navigation-qwen-planted-000-alternative-neutral-instruction-neutral-decision",["post directional signs","station a walking guide","light an electric arrow"],"station a walking guide")]
    for path,kind in (("results/control_replay/priority-endpoints.json.gz","ordinary"),("results/priority_clause/endpoints.json.gz","clauses")):
        rows=load_gz(ROOT/path)
        for uid,nms,old in sets:
            check(uid,rows[uid]["final"],nms,nms.index(old) if kind=="ordinary" else None,path)
    return dict(fixtures=results,source=digest((HERE/"scoring.py").read_bytes()))
if __name__=="__main__":
    print("Validated",len(validate()["fixtures"]),"readings and independent best-feasible actions")
