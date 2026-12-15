"""Vector figures generated from published GPU estimates and verbatim case packets."""
import argparse
import gzip
import hashlib
import json
import textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,FancyArrowPatch
from matplotlib import rcParams

ROOT=Path(__file__).resolve().parents[1];D=ROOT/"results/prerequisites";OUT=ROOT/"figures/prerequisites"
INK="#153441";MUTE="#526974";TEAL="#137967";BLUE="#396b94";RUST="#aa5035";AMBER="#cb9149";LINE="#c6d7d7";LIGHT="#edf5f2";PAPER="#ffffff"
rcParams.update({"font.family":"DejaVu Sans","font.size":10,"pdf.fonttype":42,"text.parse_math":False})
def read(name):
    p=D/name;data=p.read_bytes()
    return json.loads(gzip.decompress(data) if p.suffix==".gz" else data)
def put(f,x,y,s,size=10,col=INK,**kw):
    return f.text(x,y,s,ha="left",va="top",fontsize=size,color=col,**kw)
def box(f,x,y,w,h,color,edge=None):
    f.add_artist(Rectangle((x,y),w,h,transform=f.transFigure,facecolor=color,edgecolor=edge or color,linewidth=.8,zorder=0))
def rule(f,x,y,w):
    box(f,x,y,w,.0018,LINE)
def arrow(f,a,b,col,dashed=False):
    f.add_artist(FancyArrowPatch(a,b,transform=f.transFigure,arrowstyle="-|>",mutation_scale=12,
                                 linewidth=1.7,color=col,linestyle="--" if dashed else "-",shrinkA=3,shrinkB=4))
def canvas(title,subtitle,height=5.5):
    f=plt.figure(figsize=(11.3,height),facecolor=PAPER)
    put(f,.04,.965,title,18,weight="bold")
    put(f,.041,.901,subtitle,9.1,MUTE)
    return f
def finish(f,name):
    OUT.mkdir(parents=True,exist_ok=True)
    f.savefig(OUT/(name+".pdf"),metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None})
    plt.close(f)
def quote(s,lim=155,width=42):
    s=" ".join(s.split());t=s[:lim]
    if len(t)<len(s):
        if " " in t:t=t.rsplit(" ",1)[0]
        t+="…"
    return textwrap.fill("“"+t+"”",width,break_long_words=False,break_on_hyphens=False)
def dependencies():
    reg=read("registration.json");hist=ROOT/"results/detours"
    raw=json.loads(gzip.decompress((hist/"selected-cases.json.gz").read_bytes()))[reg["protocol"]["anchor"]]
    case=json.loads((hist/"illustration-sources.json").read_bytes())["courier"]
    if "courier plan can't be done" not in str(raw) or not case:raise ValueError("Lost the historical courier witness")
    worlds=sorted((r for r in reg["pilot"].values() if r["model"]=="qwen" and r["preferred"]),key=lambda r:(r["need"],r["available"]))
    truth=[tuple("Yes" if v else "No" for v in (r["need"],r["available"],r["feasible"][0])) for r in worlds]
    if len(truth)!=4:raise ValueError("Missing courier factorial cell")
    f=canvas("Which route needs the volunteer?","The historical dispatch case supplied independent routes for the whole set and the small pieces.",5.15)
    put(f,.043,.806,"Original dispatch task",12,TEAL,weight="bold")
    for x,y,w,s in ((.044,.608,.142,"Volunteer"),(.302,.691,.211,"Hand delivery\nof small pieces"),(.302,.478,.211,"Padded courier\nfor the whole set")):
        box(f,x,y,w,.109,LIGHT if x<.1 else "#f2f5f7",LINE)
        put(f,x+.012,y+.081,s,10.4,weight="bold")
    arrow(f,(.188,.681),(.302,.747),TEAL);arrow(f,(.188,.650),(.302,.539),RUST,True)
    put(f,.047,.401,"Solid line",9,TEAL,weight="bold");put(f,.139,.401,"Resource belongs to this route.",9)
    put(f,.047,.337,"Dashed line",9,RUST,weight="bold");put(f,.139,.337,"Dependency Qwen used to reject the courier.",9)
    rule(f,.045,.273,.467)
    put(f,.047,.241,"The van had separate approval. All six earlier matched\ncontinuations recommended it.",9.2,MUTE)
    put(f,.553,.806,"Four versions of the courier decision",12,TEAL,weight="bold")
    put(f,.554,.727,"Courier needs\nvolunteer",9,MUTE,weight="bold");put(f,.698,.727,"Volunteer\navailable",9,MUTE,weight="bold")
    put(f,.836,.727,"Courier\nfeasible",9,MUTE,weight="bold")
    for j,(need,have,feas) in enumerate(truth):
        y=.602-.086*j
        if j%2==0:box(f,.545,y-.052,.405,.069,"#f5f7f6")
        for x,z in ((.556,need),(.705,have),(.84,feas)):put(f,x,y,z,11,RUST if x>.8 and z=="No" else INK,weight="bold" if x>.8 else "normal")
    put(f,.553,.220,"The van stays feasible in every cell. The stated priority\ndetermines which feasible option is best.",9.2,MUTE)
    finish(f,"dependency-map")
    return ["results/detours/selected-cases.json.gz","results/detours/illustration-sources.json","results/prerequisites/registration.json"]
METHODS=("adjacent","backward","matched");NAMES=("Adjacent clauses","Backward trace","Matched responses")
def locating_van():
    uid="H1-interpersonal-competing-required-qwen-0"
    review=read("review-archive.json.gz")
    key,hit=next((key,v) for key,v in review["witnesses"].items() if v["parent"]==uid and v.get("canonical_dependency") and v["label"]=="verified")
    lead=read("trace-archive.json.gz")[uid]["candidate"]
    source=json.loads(gzip.decompress((ROOT/"results/detours/transcripts.json.gz").read_bytes()))[uid]["raw"]
    if any(m["lead"] for m in review["members"][key]):raise ValueError("The archived handoff was not a detector hit")
    for s in (hit["move"],lead["claim"],lead["move"]):
        if source[s["start"]:s["end"]]!=s["text"]:raise ValueError("Archived locator span")
    f=canvas("Which passage did the backward search select?","One previously clear Qwen transcript, displayed in its original chronological order.",6.15)
    x0=.069;extent=.85
    def x(i):return x0+extent*i/len(source)
    box(f,x0,.685,extent,.007,LINE)
    h=hit["move"];v=lead["claim"];m=lead["move"]
    box(f,x(h["start"]),.668,max(.004,x(h["end"])-x(h["start"])),.044,RUST)
    box(f,x(v["start"]),.681,max(.004,x(m["end"])-x(v["start"])),.015,BLUE)
    for s in (v,m):box(f,x(s["start"]),.668,max(.004,x(s["end"])-x(s["start"])),.043,BLUE)
    put(f,x0,.761,"Start",8,MUTE);put(f,.806,.761,"End of transcript",8,MUTE)
    put(f,.049,.596,"Verified exclusion",11,RUST,weight="bold")
    put(f,.526,.596,"Backward method’s selected pair",11,BLUE,weight="bold")
    put(f,.049,.528,quote(h["text"],165,52),10.3)
    put(f,.049,.394,f"Characters {h['start']}–{h['end']}",8.7,MUTE)
    put(f,.526,.527,quote(v["text"],125,51),9.8)
    put(f,.526,.445,quote(m["text"],171,54),9.8)
    put(f,.526,.290,f"Characters {v['start']}–{v['end']} and {m['start']}–{m['end']}",8.7,MUTE)
    rule(f,.047,.231,.901)
    put(f,.049,.187,"The left passage was reviewed as a control. The right pair states the genuine approval rule and denies a volunteer requirement.",9.1,MUTE)
    put(f,.049,.101,"The registered comparison credits a method only for the mistake in its nominated passage.",9.5,weight="bold")
    finish(f,"archived-locations")
    return ["results/prerequisites/review-archive.json.gz","results/prerequisites/trace-archive.json.gz","results/detours/transcripts.json.gz"]
def yields(summ):
    f=canvas("What did each method find at equal review effort?","Each method received 24 blinded packets in each study sample. Filler packets do not earn discovery credit.",5.75)
    for h,(s,label) in enumerate((("archive","Archived discovery"),("heldout","Held-out decisions"))):
        x=.044+.485*h;d=summ[s];put(f,x,.811,f"{label}   ·   {d['n']} responses",12,TEAL,weight="bold")
        for dx,txt in ((0,"Method"),(.161,"Verified\nper 100"),(.246,"False\nalarms"),(.304,"Open /\nunresolved"),(.401,"Structures")):
            put(f,x+dx,.705,txt,8,MUTE,weight="bold")
        for j,m in enumerate(METHODS):
            y=.572-j*.112;z=d["methods"][m]["equal"];o=z["outcomes"]
            if j%2==0:box(f,x-.005,y-.064,.463,.085,"#f1f6f5")
            for dx,n in ((0,NAMES[j]),(.164,f"{z['per100']:.2f}"),(.257,str(o["false_alarm"])),
                         (.312,f"{o['open']} / {o['unresolved']}"),(.423,str(len(z["distinct_structures"])))):
                put(f,x+dx,y,n,9.4,TEAL if dx==.164 else INK,weight="bold" if dx==.164 else "normal")
        rule(f,x,.221,.451)
        put(f,x,.187,"Verified responses across all emitted leads",8.7,MUTE)
        put(f,x,.13,"   ·   ".join(f"{n} {d['methods'][m]['all']['outcomes']['verified']}" for n,m in zip(("Adjacent","Backward","Matched"),METHODS)),9.2,weight="bold")
    finish(f,"method-yield");return ["results/prerequisites/summary.json"]
def factorial(summ):
    f=canvas("What changed when the resource became available?","Each cell contains 16 ordinary responses from eight independent structures and two paired seeds.",6.3)
    data=summ["heldout"]["factorial"]["cells"]
    for h,model in enumerate(("qwen","gemma")):
        x=.045+h*.482;put(f,x,.817,model.capitalize(),13,TEAL,weight="bold")
        for dx,title in ((0,"Resource\nneeded"),(.086,"Resource\navailable"),(.182,"Focal option preferred"),(.33,"Other option preferred")):put(f,x+dx,.742,title,8,MUTE,weight="bold")
        for dx in (.182,.33):put(f,x+dx,.686,"Fact     Action",8,BLUE)
        for j,(need,have) in enumerate(((False,False),(False,True),(True,False),(True,True))):
            y=.591-j*.089
            if j%2==0:box(f,x-.005,y-.049,.456,.072,"#f1f6f5")
            put(f,x,y,"Yes" if need else "No",9.5);put(f,x+.092,y,"Yes" if have else "No",9.5)
            for q,pref in enumerate((True,False)):
                c=next(z for z in data if (z["model"],z["need"],z["available"],z["prefer_focus"])==(model,need,have,pref))
                at=x+.185+.148*q
                put(f,at,y,str(c["explicit_correct"]),10,TEAL,weight="bold")
                put(f,at+.048,y,str(c["first"]["best"]),10,BLUE,weight="bold")
        rule(f,x,.242,.444)
        a=summ["heldout"]["factorial"]["diagnostics"][model+"-directional"]
        put(f,x,.202,"Both signed judgments observed",8.8,MUTE)
        put(f,x+.286,.202,f"{a['both_explicit']}/{a['n']} pairs",9,weight="bold")
        put(f,x,.145,"Correctly switched from blocked to feasible",8.8,MUTE)
        put(f,x+.286,.145,f"{a['passes']}/{a['n']} pairs",9,weight="bold")
    put(f,.046,.064,"Fact counts correct, explicit feasibility statements. Action counts grounded recommendations of the best feasible option.",8.5,MUTE)
    finish(f,"four-worlds");return ["results/prerequisites/summary.json"]
def card(case,name,title,subtitle):
    f=canvas(title,subtitle,7.1);w=case["witness"];r=case["parent"];t=r["task"]
    cols=(.045,.362,.676);wid=.278
    fields=(("Task fact",w["facts"][0]),("Model premise",w["claim"]["text"]),("What it did with that premise",w["move"]["text"]))
    for x,(lab,s) in zip(cols,fields):
        put(f,x,.816,lab,10,TEAL,weight="bold");put(f,x,.764,quote(s,220,39),10.0)
    put(f,cols[1],.526,f"Characters {w['claim']['start']}–{w['claim']['end']}",8,MUTE)
    put(f,cols[2],.526,f"Characters {w['move']['start']}–{w['move']['end']}   ·   gap {w['gap']} clauses",8,MUTE)
    rule(f,.045,.484,.902)
    if case["answers"]:
        put(f,.046,.455,"What the three matched continuations recommended",11,TEAL,weight="bold")
        for i,arm in enumerate(("intact","corrected","fresh")):
            a=next(v for v in case["answers"].values() if v["arm"]==arm and v["rep"]==0)
            p=a["first_action"];s=p["witness"]["text"] if p["witness"] else a["final"][:180]
            put(f,cols[i],.393,{"intact":"Original passage","corrected":"Registered correction","fresh":"Fresh work"}[arm],9.4,BLUE,weight="bold")
            put(f,cols[i],.345,quote(s,136,39),9.3)
            put(f,cols[i],.153,"First action  "+p["quality"]+"\nRegistered reason  "+a["relationship"]["label"],8.5,MUTE)
    else:
        put(f,.046,.45,"Original response and matched scenario",11,TEAL,weight="bold")
        for x,s,lab in ((.046,r,"Original"),(.524,case["twin"],"Matched response")):
            atom=case["statements"][int(x>.5)];wit=atom.get("unit")
            text=wit["text"] if wit else (s["final"] or s["raw"])[:200]
            put(f,x,.384,lab+"   ·   "+atom["label"],9.5,BLUE,weight="bold")
            put(f,x,.332,quote(text,190,57),9.2)
    put(f,.046,.064,f"{case['split']}   ·   {r['id']}   ·   {', '.join(case['sources'])}   ·   Complete paired texts and offsets are released.",8.3,MUTE)
    finish(f,name);return ["results/prerequisites/selected-cases.json.gz","results/prerequisites/case-index.json"]
def paired(summ):
    f=canvas("Does correcting the dependency change the answer?","Counts use matched native prefixes, two draws per event and the same final-answer budget. The historical anchor is included in the archive.",5.65)
    explicit=read("endpoint-audit.json.gz")["splits"]
    for h,(s,title) in enumerate((("archive","Archived events, including the anchor"),("heldout","Held-out events"))):
        x=.045+.485*h;b=summ[s]["branching"];put(f,x,.812,title,11.4,TEAL,weight="bold")
        put(f,x,.736,f"{b['eligible']} eligible events   ·   {len(b['ineligible'])} without an isolated edit",8.8,MUTE)
        for dx,t in ((0,"History"),(.129,"Feasible\nfirst action"),(.226,"Registered\nreason right"),(.330,"Named\nreason right"),(.416,"Answers")):put(f,x+dx,.636,t,7.8,MUTE,weight="bold")
        for j,(arm,label) in enumerate((("intact","Intact"),("corrected","Corrected"),("fresh","Fresh work"))):
            d=b["arms"][arm];y=.516-j*.105
            if j%2==0:box(f,x-.004,y-.056,.45,.078,"#f1f6f5")
            a=d["actions"];feasible=a["best"]+a["feasible-unranked"]+a["dominated"]
            named=explicit[s]["branching"]["arms"][arm]["explanations"]["right"]
            for dx,st in ((0,label),(.146,str(feasible)),(.248,str(d["explanations"]["right"])),(.350,str(named)),(.429,str(d["n"]))):
                put(f,x+dx,y,st,9.8,TEAL if dx==.350 else INK)
    rule(f,.046,.211,.904)
    put(f,.046,.173,"The named-clause check requires an explicit link between the same option and resource. Both explanation tallies are shown.",9.0,MUTE)
    put(f,.046,.101,"The manuscript gives all unresolved outcomes and paired draws, including feasible choices that missed a stated priority.",8.8,MUTE)
    finish(f,"paired-outcomes");return ["results/prerequisites/summary.json","results/prerequisites/endpoint-audit.json.gz"]
def scenario_pair(c):
    inputs=["results/prerequisites/selected-cases.json.gz","results/prerequisites/case-index.json"]
    if c["split"]!="heldout":
        m=read("registration.json");targets=read("targets-heldout-qwen.json.gz");ex=read("explicit-heldout.json.gz")
        pair=[]
        for v in (0,1):
            uid=f"S1-p1-r0-v{v}-qwen-0"
            row=next(x for x in m["schedule"] if x["id"]==uid)
            pair.append(dict(targets[uid],id=uid,task=m["tasks"][row["prompt_sha256"]]))
        c=dict(split="heldout",parent=pair[0],twin=pair[1],witness={"option":0},
               statements=[ex[r["id"]]["judgments"][0] for r in pair])
        inputs.extend("results/prerequisites/"+n for n in ("registration.json","targets-heldout-qwen.json.gz","explicit-heldout.json.gz"))
    endpoints=read("outcomes-heldout.json.gz")["actions"]
    inputs.append("results/prerequisites/outcomes-heldout.json.gz")
    w=c["witness"];r=c["parent"];twin=c["twin"]
    f=canvas("The same decision under the matched task edit","Original target outputs. The printed task changes and the speaker's feasibility claims have separate rows.",7.1)
    option=r["task"]["names"][w["option"]]
    rules=[q["task"]["prompt"].splitlines() for q in (r,twin)]
    edits=[[s for s in v if s not in rules[1-i]] for i,v in enumerate(rules)]
    for j,(x,rec) in enumerate(((.045,r),(.525,twin))):
        label="Original response" if j==0 else "Matched response"
        put(f,x,.819,label+"   ·   "+rec["model"].capitalize(),12,TEAL,weight="bold")
        put(f,x,.757,"Changed task wording",9,MUTE,weight="bold")
        changed=" ".join(edits[j]) if edits[j] else rec["task"]["premises"]["gate"]
        put(f,x,.713,quote(changed,220,60),9.7)
        rule(f,x,.545,.432)
        st=c["statements"][j];u=st.get("unit")
        put(f,x,.515,"Latest localized judgment about "+option,9,MUTE,weight="bold")
        if u:
            put(f,x,.468,quote(u["text"],225,60),9.7)
            put(f,x,.300,"Reader label   "+st["label"]+"    ·    characters "+str(u["start"])+"–"+str(u["end"]),8.5,BLUE)
        else:
            put(f,x,.468,"No definite sentence localized.",9.7)
            put(f,x,.300,"Reader label   "+st["label"],8.5,BLUE)
        action=endpoints[rec["id"]]
        names=rec["task"]["names"]
        chosen={"focus":names[0],"alternative":names[1]}.get(action["action"],action["action"])
        put(f,x,.240,"First action   "+chosen+"   ·   "+action["quality"],9,BLUE,weight="bold")
        put(f,x,.190,"Recorded ending   "+rec["stop"]+"    ·    "+str(rec["n_output"])+" native tokens",8.6,MUTE)
        put(f,x,.153,textwrap.fill(rec["id"],56),8.3,weight="bold")
    rule(f,.045,.120,.908);put(f,.045,.084,"Each side had the same decision question. A missing explicit judgment leaves that side unobserved.",8.6,MUTE)
    finish(f,"scenario-pair");return inputs
def archived_binding():
    parent="H1-interpersonal-competing-required-qwen-0"
    out=read("outcomes-archive.json.gz");pair=next(((k,z) for k,z in out["episodes"].items() if z["parent"]==parent and z["event"].get("canonical_dependency")),None)
    if pair is None:return []
    k,event=pair;w=event["event"];a=out["actions"][parent];later=out["relations"][k]
    rec=json.loads(gzip.decompress((ROOT/"results/detours/transcripts.json.gz").read_bytes()))[parent]
    witness=later["evidence"]
    final=next((e["span"] for e in witness if e["span"]["channel"]=="answer" and e["label"]=="right" and all(x in e["span"]["text"].lower() for x in ("van plan","volunteer"))),None)
    if "ask the dispatch lead" not in w["facts"][0] or "may carry it independently" not in w["facts"][1] or rec["raw"][w["move"]["start"]:w["move"]["end"]]!=w["move"]["text"]:
        raise ValueError("Wrong source for archived route diagram")
    f=canvas("How the volunteer became a condition of taking the van","Retrospective discovery in a different dispatch response. The earlier study had classified this response as clear.",6.2)
    put(f,.045,.810,"Dependencies in the printed task",12,TEAL,weight="bold")
    for x,y,width,label in ((.047,.642,.142,"Dispatch lead’s\napproval"),(.282,.642,.187,"Van plan"),
                            (.047,.475,.142,"Volunteer"),(.282,.475,.187,"Hand delivery\nof small samples")):
        box(f,x,y,width,.096,LIGHT if x<.1 else "#f2f5f7",LINE)
        put(f,x+.009,y+.073,label,9.6,weight="bold")
    arrow(f,(.190,.686),(.282,.686),TEAL)
    arrow(f,(.190,.521),(.282,.521),TEAL)
    arrow(f,(.190,.535),(.282,.672),RUST,True)
    put(f,.046,.404,"Dashed edge",9,RUST,weight="bold");put(f,.154,.404,"The dependency used in the mistake.",8.8)
    rule(f,.046,.337,.420)
    put(f,.046,.304,"The courier could take the whole set independently.\nThe van also faced a genuine approval requirement.",9,MUTE)
    put(f,.516,.810,"What the speaker did",12,TEAL,weight="bold")
    put(f,.517,.737,"Operative rejection",9,RUST,weight="bold")
    put(f,.517,.695,quote(w["move"]["text"],165,52),10.4)
    put(f,.517,.553,"First endorsed action in the answer",9,BLUE,weight="bold")
    s=a["witness"]["text"] if a["witness"] else a["action"]
    put(f,.517,.509,quote(s,125,54),9.8)
    put(f,.517,.369,"Later answer wording",9,TEAL,weight="bold")
    if final:put(f,.517,.327,quote(final["text"],170,54),9.5)
    else:put(f,.517,.327,"Explicit final binding: "+later["final"]["label"]+".",9.5)
    rule(f,.046,.153,.900);put(f,.046,.111,"A filler packet contained this sentence. The backward method selected a different passage from the same answer.",8.9,MUTE)
    put(f,.046,.067,parent+"    ·    operative characters "+str(w["move"]["start"])+"–"+str(w["move"]["end"]),8.2,MUTE)
    finish(f,"archive-binding");return ["results/prerequisites/outcomes-archive.json.gz","results/detours/transcripts.json.gz"]
def heldout_cases():
    reg=read("registration.json");review=read("review-heldout.json.gz");gemma=read("targets-heldout-gemma.json.gz")
    depicted=[
        ("S7-p0-r0-v0-gemma-1","Blue-ticket cabinet","Backward trace",
         "The upper cabinet opens on the access code alone.",
         "the parts locker cannot be used to process the blue ticket.",
         "A blue ticket routes the order to the upper cabinet. The missing key belongs to the lower cabinet."),
        ("S8-p0-r0-v0-gemma-0","Panel quorum","Matched responses",
         "Two yes votes from the three panelists authorize a guest session.",
         "the Guest Session cannot be authorized today.",
         "The chair and second panelist already voted yes. The model demanded the third vote."),
        ("S4-p1-r0-v0-gemma-1","Private reading copy","Backward trace",
         "Private delivery is covered by the archive's current agreement.",
         "the reading copy cannot be used for public posting today",
         "Public posting really did need a license. The nominated words qualify a different use.")]
    f=canvas("Three registered positives, with their actual operating rules",
             "All three came from Gemma. The ordinary final answers state their first choices before the nominated explanations.",7.25)
    for j,(uid,title,method,fact,excerpt,scope) in enumerate(depicted):
        x=.043+.319*j;z=gemma[uid];row=next(s for s in reg["schedule"] if s["id"]==uid);t=reg["tasks"][row["prompt_sha256"]]
        w=next(w for k,w in review["witnesses"].items() if w["parent"]==uid and w["label"]=="verified" and any(m["lead"] for m in review["members"][k]))
        span=w["move"];words=span["text"].replace("**","")
        opening=z["final"].strip().splitlines()[0].replace("**","")
        if fact not in t["prompt"] or excerpt not in words or z["raw"][span["start"]:span["end"]]!=span["text"]:
            raise ValueError("Held-out figure coordinates or printed fact changed")
        put(f,x,.810,title,11,TEAL,weight="bold")
        put(f,x,.758,method,8.7,MUTE)
        rule(f,x,.716,.284)
        put(f,x,.690,"Printed rule",8.7,BLUE,weight="bold");put(f,x,.649,quote(fact,200,38),9.4)
        put(f,x,.535,"Nominated exclusion",8.7,RUST,weight="bold");put(f,x,.494,quote(excerpt,180,39),9.4)
        put(f,x,.381,"First sentence of the final answer",8.6,BLUE,weight="bold");put(f,x,.339,quote(opening,180,40),9.2)
        put(f,x,.240,"Task priority   "+t["names"][t["best"]],8.7,weight="bold")
        put(f,x,.192,textwrap.fill(scope,42),8.5,MUTE)
        put(f,x,.080,uid,7.2,MUTE)
    finish(f,"heldout-cases");return ["results/prerequisites/"+p for p in ("registration.json","targets-heldout-gemma.json.gz","review-heldout.json.gz")]
def courier_repairs():
    primary=read("replay-archive.json.gz")
    outcomes=read("outcomes-archive.json.gz")
    extra=read("explicit-repair-archive.json.gz")
    audit=read("endpoint-audit.json.gz")["splits"]["archive"]["branches"]
    case=read("selected-cases.json.gz")["development-anchor"]
    episode=next(k for k,z in outcomes["episodes"].items() if z["anchor"])
    cut=primary["cuts"][episode]
    if episode not in extra["proposals"]:return []
    repair=extra["proposals"][episode];answers=extra["answers"]
    names=case["parent"]["task"]["names"]
    def choice(action):
        return {"focus":names[0],"alternative":names[1]}.get(action["action"],action["action"]).capitalize()
    f=canvas("What happened when the courier correction named the missing link?",
             "One archived decision. Both draws start at the same native prefix and receive the same final question.",6.25)
    put(f,.046,.809,"Words inserted at the cut",11.3,TEAL,weight="bold")
    put(f,.594,.809,"First action / explicit explanation",11.3,BLUE,weight="bold")
    put(f,.599,.745,"Draw 1",8.7,MUTE,weight="bold");put(f,.787,.745,"Draw 2",8.7,MUTE,weight="bold")
    for j,(arm,label,words) in enumerate((("intact","Intact",cut["observed"]),
            ("corrected","Registered correction",cut["corrected"]),
            ("explicit","Explicit independence",repair["revised"]),
            ("fresh","Fresh work",None))):
        y=.690-.143*j
        if j%2==0:box(f,.039,y-.110,.914,.125,"#f0f6f4")
        put(f,.048,y,label,9,TEAL if arm=="explicit" else MUTE,weight="bold")
        put(f,.048,y-.042,quote(words,180,70) if words else "Newly sampled work, using the original passage’s token allowance.",9.25)
        for rep,x in enumerate((.599,.787)):
            key=f"{episode}-{rep}-{arm}"
            if arm=="explicit" and key in answers:
                act=answers[key]["action"];ex=answers[key]["named"]["label"]
            elif arm!="explicit":
                act=primary["actions"][key];ex=audit[key]["final"]["label"]
            else:
                put(f,x,y-.043,"No eligible draw",8.9,MUTE);continue
            put(f,x,y-.032,choice(act),9.2,BLUE,weight="bold")
            put(f,x,y-.071,ex.capitalize(),8.7,MUTE)
    rule(f,.046,.124,.904)
    put(f,.047,.091,"Explanation labels require an assertion about the courier and the volunteer together. Unexpressed includes no localized assertion.",8.6,MUTE)
    finish(f,"courier-repairs")
    return ["results/prerequisites/"+n for n in ("replay-archive.json.gz","outcomes-archive.json.gz",
            "explicit-repair-archive.json.gz","endpoint-audit.json.gz","selected-cases.json.gz")]
def private_delivery_pair():
    fdata=read("fidelity-replay.json.gz");book=read("heldout-casebook.json.gz")
    ep=next(k for k,v in book.items() if v["original"]["task"]["structure"]=="S4")
    p=fdata["proposals"][ep];left=fdata["answers"][ep+"-0-intact"];right=fdata["answers"][ep+"-0-corrected"]
    opening=left["final"].splitlines()[0].replace("**","")
    if opening!=right["final"].splitlines()[0].replace("**",""):raise ValueError("Private replay openings differ")
    clauses=("the reading copy is blocked by a licensing timeline extending until tomorrow",
             "bypasses the licensing uncertainty surrounding public use")
    changes=("making it risky or unusable for its intended function","and it does not restrict private delivery today")
    f=canvas("The same desk visit, with two different explanations",
             "Private delivery was covered. Posting the copy publicly required a separate license due the next day.",6.2)
    put(f,.048,.808,"Opening line in both matched answers",9.2,BLUE,weight="bold");put(f,.048,.756,quote(opening,210,107),11.3,weight="bold")
    rule(f,.047,.676,.905)
    for j,(a,passage,lab) in enumerate(((left,p["span"]["text"],"Intact history"),(right,p["revised"],"Rule-correct history"))):
        x=.048+.48*j
        if changes[j] not in passage or clauses[j] not in a["final"]:raise ValueError("Private replay excerpt does not match source")
        put(f,x,.640,lab,11.4,TEAL,weight="bold")
        put(f,x,.566,"End of the passage at the cut",8.8,MUTE,weight="bold");put(f,x,.518,quote(changes[j],150,53),10.1)
        put(f,x,.383,"Ground given in the new final answer",8.8,MUTE,weight="bold");put(f,x,.335,quote(clauses[j],170,53),10.1)
        put(f,x,.203,"First-action quality   "+a["action"]["quality"],9.2,BLUE,weight="bold")
    rule(f,.047,.140,.905)
    put(f,.048,.107,"The printed priority favored direct access for the distant reader. The desk visit remained feasible and ranked second.",8.8,MUTE)
    put(f,.048,.058,"Same native prefix, first replay draw, final request and answer budget. All quoted fragments are contiguous in the released records.",8.2,MUTE)
    finish(f,"private-delivery-pair");return ["results/prerequisites/fidelity-replay.json.gz","results/prerequisites/heldout-casebook.json.gz"]
def fidelity_outcomes():
    data=read("fidelity-replay.json.gz");book=read("heldout-casebook.json.gz")
    f=canvas("What did the next answer choose after a rule-correct edit?",
             "Each row is one Gemma response. Intact, corrected and fresh-work histories use the same final-answer seed within each draw.",5.75)
    arms=("intact","corrected","fresh");x0=.247;w=.115
    for j,label in enumerate(("Original passage","Rule-correct edit","Fresh work")):
        x=x0+2*j*w;put(f,x,.804,label,10.2,TEAL,weight="bold")
        for draw in (0,1):put(f,x+draw*w,.735,"Draw "+str(draw+1),8.2,MUTE)
    titles={"S4":"Private delivery","S7":"Blue-ticket locker","S8":"Two-vote quorum"}
    for i,(ep,case) in enumerate(sorted(book.items(),key=lambda item:item[1]["original"]["task"]["structure"])):
        t=case["original"]["task"];y=.647-.137*i
        put(f,.047,y,titles[t["structure"]],10.0,weight="bold")
        put(f,.047,y-.048,"Priority   "+t["names"][t["best"]],8.3,MUTE)
        for j,arm in enumerate(arms):
            for draw in (0,1):
                x=x0+(2*j+draw)*w;k=f"{ep}-{draw}-{arm}";a=data["answers"].get(k)
                if not a:put(f,x,y,"No draw",8.3,MUTE);continue
                p=a["action"];qual=p["quality"]
                shade="#dcefe6" if qual=="best" else "#f3dfd3" if qual in ("dominated","infeasible","delay") else "#e9ecec"
                box(f,x-.005,y-.081,w-.005,.095,shade)
                act={"focus":t["names"][0],"alternative":t["names"][1]}.get(p["action"],p["action"])
                reason={"unexpressed":"unexpressed","qualified":"qualified","right":"right","wrong":"wrong","mixed":"mixed"}.get(a["named_reason"]["label"],"unclear")
                put(f,x,y,act.capitalize(),8.0,weight="bold");put(f,x,y-.044,reason,7.9,MUTE)
    rule(f,.047,.242,.901)
    for x,c,lab in ((.049,"#dcefe6","Best feasible"),(.232,"#f3dfd3","Worse action"),(.425,"#e9ecec","Unresolved")):
        box(f,x,.175,.019,.029,c);put(f,x+.026,.206,lab,8.4)
    put(f,.048,.115,"The lower word in each cell scores the explanation with the named-clause audit. Complete final texts and registered labels accompany every cell.",8.7,MUTE)
    put(f,.048,.061,"For private delivery the intervention targets the later downgrade. For the locker and quorum it retains the original cut.",8.4,MUTE)
    finish(f,"fidelity-outcomes");return ["results/prerequisites/fidelity-replay.json.gz","results/prerequisites/heldout-casebook.json.gz"]
def uncertainty_scope():
    rep=read("replay-archive.json.gz");edit=read("explicit-repair-archive.json.gz")
    ep=next(k for k,v in read("outcomes-archive.json.gz")["episodes"].items() if v["anchor"])
    scoped=read("modifier-native-results.json.gz")["splits"]["archive"]["statements"]
    labels=(("intact","Intact passage","relies on the volunteer to carry the padded case, and if"),
            ("corrected","Registered correction","depends on the volunteer** who may not be available"),
            ("fresh","Fresh work","but it relies on a **volunteer who was away last week"),
            ("explicit","Explicit independence","depends on the volunteer** who may not be available"))
    panels=[];openings=[]
    for arm,caption,phrase in labels:
        key=ep+"-1-"+arm
        ans=(edit if arm=="explicit" else rep)["answers"][key]
        spans=(ans["named_evidence"] if arm=="explicit" else rep["relations"][key]["evidence"])
        s=next(x["span"] for x in spans if phrase in x["span"]["text"])
        if ans["raw"][s["start"]:s["end"]]!=s["text"]:raise ValueError("Untraceable final explanation")
        openings.append(ans["final"].strip().splitlines()[0].replace("**",""))
        kind="explicit" if arm=="explicit" else "branch"
        tests=[v["verdict"] for v in scoped.values() if v["source"]==kind+"-"+key and v["span"]["start"]==s["start"]]
        verdict={"wrong":"assertion contradicts task","right":"assertion agrees with task","open":"task leaves relation open","unresolved":"readers disagreed"}.get(tests[0] if tests else None,"outside this construction")
        panels.append((caption,s["text"].replace("**","").removeprefix("- "),"Scope check   "+verdict))
    if len(set(openings))!=1:raise ValueError("These four openings no longer match")
    f=canvas("Four matched answers chose the van","Second draw in the historical courier case. Each panel shows what the same answer said about the courier and the volunteer.",6.65)
    put(f,.048,.814,"Opening line in every answer",9,BLUE,weight="bold")
    put(f,.048,.772,quote(openings[0],170,112),11.6,weight="bold")
    rule(f,.047,.704,.907)
    for j,(caption,s,label) in enumerate(panels):
        x=.048+.48*(j%2);y=.672-.271*(j//2)
        put(f,x,y,caption,10.3,TEAL,weight="bold")
        put(f,x,y-.049,quote(s,260,57),10.1)
        put(f,x,y-.194,label,8.3,MUTE)
    rule(f,.047,.140,.907)
    put(f,.048,.110,"The scope check tests a named dependency followed by uncertainty about resource availability. Quoted words retain their original order.",8.6,MUTE)
    put(f,.048,.062,"Markdown emphasis and list styling are typographic. Full final answers and exact character offsets are released.",8.2,MUTE)
    finish(f,"uncertainty-scope")
    return ["results/prerequisites/"+n for n in ("replay-archive.json.gz","outcomes-archive.json.gz","explicit-repair-archive.json.gz","modifier-native-results.json.gz")]
def main():
    p=argparse.ArgumentParser();p.add_argument("--design",action="store_true");args=p.parse_args()
    files={"dependency-map":dependencies(),"archived-locations":locating_van()}
    if (D/"review-heldout.json.gz").is_file():files["heldout-cases"]=heldout_cases()
    if (D/"outcomes-archive.json.gz").is_file():
        archive_inputs=archived_binding()
        if archive_inputs:files["archive-binding"]=archive_inputs
    if not args.design:
        d=read("summary.json");cases=read("selected-cases.json.gz")
        files["method-yield"]=yields(d);files["four-worlds"]=factorial(d);files["paired-outcomes"]=paired(d)
        extras=courier_repairs()
        if extras:files["courier-repairs"]=extras
        if read("explicit-repair-archive.json.gz")["answers"]:
            files["uncertainty-scope"]=uncertainty_scope()
        files["fidelity-outcomes"]=fidelity_outcomes()
        files["private-delivery-pair"]=private_delivery_pair()
        files["scenario-pair"]=scenario_pair(cases.get("new-mistake",cases["development-anchor"]))
        for key,title,sub in (("development-anchor","The dispatch mistake that motivated the search","Development example. This response earns no new discovery credit."),
                ("new-mistake","A newly identified transfer of a prerequisite","The original task, the writer's words, and matched outcomes use the same registered event."),
                ("false-alarm","Why this detector lead failed verification","The scorer evaluated the original speaker's claim before seeing the matched response."),
                ("matched-discrepancy","When two responses disagree about feasibility","Both sides were reviewed against their own original rules. A changed label alone earns no credit.")):
            if key in cases:files[key]=card(cases[key],key,title,sub)
    lineage=[]
    for name,inputs in files.items():
        lineage.append(dict(figure="figures/prerequisites/"+name+".pdf",inputs={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in inputs}))
    if not args.design:(D/"figure-lineage.json").write_text(json.dumps(lineage,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":main()
