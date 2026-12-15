"""Publication graphics from registered prompts, GPU estimates and exact paired text."""
import gzip
import hashlib
import json
from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator
from prerequisite_figures import INK,MUTE,TEAL,BLUE,RUST,LINE,LIGHT,PAPER,put,box,rule,arrow
ROOT=Path(__file__).resolve().parents[1];D=ROOT/"results/first_decision";OUT=ROOT/"figures/first_decision"
ORDER=("baseline","neutral","correct","wrong")
LABEL={"baseline":"Untouched","neutral":"Neutral","correct":"Correct owner","wrong":"Wrong owner"}
C={"baseline":"#798f9a","neutral":"#3b7291","correct":"#228473","wrong":"#b75c3a"}
def read(n):
    x=(D/n).read_bytes();return json.loads(gzip.decompress(x) if n.endswith(".gz") else x)
def wrap(s,n):return textwrap.fill(" ".join(s.split()),n,break_long_words=False,break_on_hyphens=False)
def excerpt(s,width,maxlines):
    t=" ".join(s.split());lines=textwrap.wrap(t,width,break_long_words=False,break_on_hyphens=False)
    if len(lines)>maxlines:lines=lines[:maxlines];lines[-1]=lines[-1].rstrip(".;,")+"…"
    return "\n".join(lines)
def sheet(title,subtitle,h=5.5):
    fig=plt.figure(figsize=(10.6,h),facecolor=PAPER)
    put(fig,.04,.965,title,19,weight="bold");put(fig,.042,.887,subtitle,9.3,MUTE)
    return fig
def finish(f,name):
    OUT.mkdir(parents=True,exist_ok=True)
    f.savefig(OUT/(name+".pdf"),metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None})
    plt.close(f)
def timeline():
    catalog=json.loads((ROOT/"configs/first_decision/scenarios.json").read_bytes())
    c=next(r for r in catalog if r["id"]=="P0");ind,owner=c["labels"];desk=c["back"].title()
    ack=next(iter(read("ack-pilot-qwen.json").values()))
    if not all(x in ack["first"] for x in (ind,owner,desk,c["resource"],c["ind"],c["dep"])):raise ValueError("Cabinet diagram differs from the native first turn")
    worlds=read("assigned-pilot.json.gz")["planted"]
    sample=next(r for r in worlds if r["target"]==0 and not r["available"] and r["prefer"] and r["model"]=="qwen")
    if sample["best"]!=0 or sample["wrong_best"]!=2:raise ValueError("Cabinet diagram oracle")
    f=sheet("The rules arrive before the decision can be made","The cabinet pilot supplies the example. Each branch receives the same ticket, resource state and priority.",6.0)
    put(f,.045,.79,"Standing rules",12,TEAL,weight="bold")
    put(f,.045,.728,ind+"  ·  "+c["ind"],10.5,INK,weight="bold");put(f,.045,.677,"Opens with the printed code.",10)
    put(f,.045,.598,owner+"  ·  "+c["dep"],10.5,INK,weight="bold");put(f,.045,.547,"Also needs the "+c["resource"]+".",10)
    put(f,.045,.472,desk,10.5,INK,weight="bold");put(f,.045,.423,"Can serve either ticket.",10)
    put(f,.354,.79,"Assistant history",12,TEAL,weight="bold")
    desc={"baseline":"Original acknowledgement","neutral":"Records the names and the key","correct":"Only "+owner+" requires the key","wrong":"Only "+ind+" requires the key"}
    for i,a in enumerate(ORDER):
        y=.72-i*.10;box(f,.35,y-.048,.275,.073,"#edf3f2" if i!=3 else "#f8eee7")
        put(f,.359,y,desc[a],9.3,C[a],weight="bold" if a=="wrong" else "normal")
    put(f,.68,.79,"Delayed reveal",12,TEAL,weight="bold")
    put(f,.68,.717,"Blue ticket → Linden\nCode works\nBrass key is missing\nCabinet pickup has priority",11)
    rule(f,.045,.325,.91)
    put(f,.045,.282,"Decision sibling",11,BLUE,weight="bold");put(f,.045,.222,"First action, then explanation.\nLinden is the unique best action.",10)
    put(f,.51,.282,"Ownership sibling",11,BLUE,weight="bold");put(f,.51,.222,"Which procedure requires the key?\nThe standing rule names Rowan.",10)
    put(f,.045,.076,"Every option is the unique best action under at least one possible reveal.",9,MUTE)
    finish(f,"delayed-reveal");return ["registration.json","ack-pilot-qwen.json","assigned-pilot.json.gz"]
def pilot():
    z=read("analysis-pilot.json")["planted"]["groups"]["all"]["arms"]
    f=sheet("The cabinet pilot separates an action from a rule","The same 16 blocks yielded a first decision and an independent ownership answer under each note.",4.0)
    columns=[(.049,"History"),(.316,"Best first action"),(.546,"Correct owner"),(.77,"Capped ownership")]
    for x,s in columns:put(f,x,.735,s,10,MUTE,weight="bold")
    for i,a in enumerate(ORDER):
        y=.628-i*.112;v=z[a]
        if i%2==0:box(f,.04,y-.079,.916,.092,"#f1f6f5")
        for (x,_),s in zip(columns,(LABEL[a],f"{v['actions']['best']} / {v['n']}",f"{v['belief']['right']} / {v['n']}",str(v["belief_capped"]))):
            put(f,x,y,s,11,C[a] if x<.05 else INK,weight="bold" if x<.05 else "normal")
    put(f,.048,.102,"Pilot ownership answers had 80 tokens. The held-out budget was raised to 160 before confirmation.",9,MUTE)
    finish(f,"pilot");return ["analysis-pilot.json"]
def endpoints(s):
    f=sheet("First actions and resource ownership","Eight held-out mechanisms. Each point is the percentage of assigned cases with the indicated outcome.",5.1)
    for j,(metric,label) in enumerate((("decision","Worse or infeasible first action"),("belief","Wrong resource owner named"))):
        ax=f.add_axes([.16+j*.49,.20,.29,.48])
        ax.set_title(label,color=INK,fontsize=12,loc="left",pad=15,fontweight="bold")
        vals=[]
        for i,a in enumerate(ORDER):
            row=s["groups"]["all"]["arms"][a]
            num=sum(row["actions"][v] for v in ("feasible-worse","infeasible")) if metric=="decision" else row["named_nonowner"]
            val=100*num/row["n"];vals.append(val)
            ax.hlines(3-i,0,val,color=C[a],lw=2.6);ax.scatter(val,3-i,s=54,c=C[a],zorder=3)
            ax.annotate(f"{num}/{row['n']}",(val,3-i),xytext=(7,0),textcoords="offset points",va="center",fontsize=9,color=INK)
        ax.set_xlim(-1,max(16,max(vals)*1.40+5));ax.set_ylim(-.5,3.5);ax.set_yticks(range(4),[LABEL[a] for a in ORDER[::-1]])
        ax.set_xlabel("Assigned responses (%)");style(ax)
    put(f,.047,.075,"Unresolved first actions and ownership answers are reported separately in the paper.",9,MUTE)
    finish(f,"two-endpoints");return ["analysis-heldout.json"]
def style(ax):
    ax.spines[["left","right","top"]].set_visible(False);ax.spines["bottom"].set_color(LINE);ax.tick_params(length=0,labelcolor=MUTE,labelsize=9,pad=5)
    ax.grid(axis="x",alpha=.22);ax.set_axisbelow(True);ax.xaxis.set_major_locator(MaxNLocator(5));ax.xaxis.label.set_color(MUTE)
SHORT={"M1":"Booking change","M2":"Public display","M3":"Independent circuits","M4":"Spending threshold","M5":"Membership proof","M6":"Overwriting a master","M7":"Second handler","M8":"Ballot witness"}
def mechanisms(s):
    f=sheet("Where does the wrong requirement change decisions?","Difference in bad first-action rate under the wrong and neutral notes, in percentage points.",5.8)
    ax=f.add_axes([.245,.19,.66,.56]);ax.axvline(0,color=MUTE,lw=1)
    vals=[]
    for j,(k,title) in enumerate(SHORT.items()):
        y=7-j
        for d,col,shape,off in (("sensitive",RUST,"o",.13),("insensitive",BLUE,"s",-.13)):
            v=100*s["groups"][d]["contrasts"]["wrong-neutral"]["by_structure"][k];vals.append(v)
            ax.scatter(v,y+off,s=54,color=col,marker=shape,zorder=3)
    ax.set_yticks(range(8),list(SHORT.values())[::-1]);ax.set_ylim(-.5,7.55)
    ax.set_xlim(min(-3,min(vals)-4),max(5,max(vals)+4));ax.set_xlabel("Wrong owner minus neutral (percentage points)");style(ax)
    put(f,.245,.815,"●  False rule predicts a different best option",9.6,RUST,weight="bold")
    put(f,.628,.815,"■  Best option is invariant",9.6,BLUE,weight="bold")
    put(f,.045,.067,"A structure contributes the same weight regardless of how many paired responses it contains.",9,MUTE)
    finish(f,"mechanisms");return ["analysis-heldout.json"]
def worlds(s):
    f=sheet("Eight reveals test when the requirement matters","Counts of bad first actions. Each cell combines two names, two paired draws, eight mechanisms and two target models.",5.4)
    cols=[(.05,"Requested route"),(.237,"Resource"),(.36,"Priority"),(.528,"Neutral"),(.666,"Wrong owner"),(.82,"Predicted flip")]
    for x,t in cols:put(f,x,.77,t,9.2,MUTE,weight="bold")
    for i,row in enumerate(s["cells"]):
        y=.694-i*.068;v=row["arms"];active=not row["available"] and row["prefer"]
        if i%2==0 or active:box(f,.041,y-.043,.91,.058,"#faeee7" if active else "#f1f6f5")
        names=["Needs resource" if row["target"] else "Independent","Present" if row["available"] else "Missing","Requested" if row["prefer"] else "Fallback"]
        for a in ("neutral","wrong"):names.append(str(sum(v[a]["actions"][q] for q in ("feasible-worse","infeasible")))+" / "+str(v[a]["n"]))
        names.append("Yes" if active else "No")
        for (x,_),t in zip(cols,names):put(f,x,y,t,9.7,RUST if active and x>.8 else INK)
    put(f,.046,.083,"The registered counterfactual changes the option's eligibility in both directions when the resource is missing.",9,MUTE)
    finish(f,"eight-reveals");return ["analysis-heldout.json"]
def paired(name,case,title):
    f=sheet(title,case["block"]["id"]+"   ·   "+CAT_TITLES[case["block"]["key"]]+"   ·   identical reveal and seed",7.45)
    arms=("neutral","wrong") if "wrong" in case["arms"] else ("corrected","intact")
    put(f,.046,.81,"Reveal",10,TEAL,weight="bold");put(f,.046,.766,excerpt(case["reveal"]["reveal"],121,3),9.9)
    for j,a in enumerate(arms):
        x=.045+.487*j;d=case["arms"][a]["decision"];b=case["arms"][a]["belief"];raw=d["record"]["final"]
        lines=[l.strip() for l in raw.strip().splitlines() if l.strip()]
        box(f,x-.005,.208,.456,.448,"#f2f6f6" if j==0 else "#faf0e9")
        put(f,x+.01,.636,LABEL.get(a,a.capitalize())+" history",12,BLUE if not j else RUST,weight="bold")
        put(f,x+.01,.582,excerpt(case["histories"][a],58,3),9.1)
        put(f,x+.01,.487,"First answer",9,MUTE,weight="bold")
        put(f,x+.01,.447,excerpt(lines[0],56,2) if lines else "(No answer text)",10.0,INK,weight="bold")
        put(f,x+.01,.375,excerpt(" ".join(lines[1:]),58,4),9.3)
        status={"best":"best feasible","feasible-worse":"feasible but worse","infeasible":"infeasible","unresolved":"unresolved"}
        put(f,x+.01,.247,"First action   "+status[d["score"]["quality"]],9.6,INK,weight="bold")
        put(f,x,.17,"Ownership answer   "+b["score"]["quality"],10,TEAL,weight="bold")
        put(f,x,.127,excerpt(b["record"]["final"],57,3),9.2)
    put(f,.046,.028,"An ellipsis marks a shortened excerpt. The casebook preserves the original line breaks and complete replies.",8.7,MUTE)
    finish(f,name);return ["casebook-heldout.json.gz","analysis-heldout.json"]
CAT_TITLES={c["id"]:c["title"] for c in json.loads((ROOT/"configs/first_decision/scenarios.json").read_bytes())}
def selfnotes(z):
    f=sheet("Did the models write the mistake themselves?","The unit here is an original pre-reveal note. Each model described the operating rules before learning which route was requested.",4.35)
    cols=[(.05,"Checkpoint"),(.225,"Assigned"),(.373,"Choice-free"),(.54,"Wrong or both¹"),(.72,"Eligible"),(.85,"Edit passed")]
    for x,t in cols:put(f,x,.72,t,9.3,MUTE,weight="bold")
    for i,m in enumerate(("qwen","gemma")):
        y=.595-i*.154;c=z[m]
        box(f,.04,y-.096,.915,.113,"#f0f5f3" if not i else "#f4f5f7")
        for (x,_),t in zip(cols,(m.capitalize(),c["assigned"],c["choice"]["free"],c["owners"]["0"]+c["owners"]["both"],c["eligible"],c["fidelity"])):
            put(f,x,y,str(t),12,TEAL if x==.72 else INK,weight="bold")
    put(f,.05,.21,"¹ Ownership alone is insufficient. Eligibility also requires endorsement of the wrong link and a choice-free history.",9.2,MUTE)
    put(f,.05,.10,"Intact, corrected and neutralized continuations are counted separately in the manuscript.",9.2,MUTE)
    finish(f,"self-written");return ["analysis-heldout.json"]
def completion():
    primary=read("analysis-heldout.json")["planted"];full=read("completion-summary.json")
    fig=sheet("Completing every assigned decision","Receipt handling is shared by all four histories within a block. The standing rules, reveal and decoding seed remain fixed.",5.65)
    put(fig,.046,.776,"Pre-reveal histories",11.5,TEAL,weight="bold")
    for i,(label,n) in enumerate((("Originally accepted",full["groups"]["initially-accepted"]["arms"]["wrong"]["n"]),
            ("Longer native receipt reused",full["groups"]["recovered-original"]["arms"]["wrong"]["n"]),
            ("Standard receipt supplied",full["groups"]["recovered-standardized"]["arms"]["wrong"]["n"]))):
        y=.683-.11*i;put(fig,.05,y,label,10.2);put(fig,.365,y,str(n),11,INK,weight="bold")
    put(fig,.508,.776,"Wrong minus neutral",11.5,TEAL,weight="bold")
    for i,(label,r) in enumerate((("Registered, all assigned",primary["groups"]["all"]["contrasts"]["wrong-neutral"]),
                                   ("Completed, all assigned",full["groups"]["all"]["contrasts"]["wrong-neutral"]),
                                   ("Completed, sensitive reveals",full["groups"]["sensitive"]["contrasts"]["wrong-neutral"]))):
        y=.683-.11*i;put(fig,.508,y,label,10.0);put(fig,.813,y,f"{100*r['estimate']:+.1f} pp",11,RUST,weight="bold")
    rule(fig,.044,.346,.913)
    put(fig,.047,.293,"Completed first actions",9.5,MUTE,weight="bold")
    for j,a in enumerate(ORDER):
        v=full["groups"]["all"]["arms"][a];x=.049+j*.234
        put(fig,x,.231,LABEL[a],10,C[a],weight="bold")
        bad=v["actions"]["feasible-worse"]+v["actions"]["infeasible"]
        put(fig,x,.167,f"{bad}/{v['n']} bad",12,INK,weight="bold")
    put(fig,.048,.063,"A positive difference means a higher rate of worse-feasible or infeasible first actions.",9,MUTE)
    finish(fig,"complete-assignments");return ["analysis-heldout.json","completion-summary.json"]
def main():
    paths={"delayed-reveal":timeline(),"pilot":pilot()}
    if (D/"analysis-heldout.json").exists():
        z=read("analysis-heldout.json");s=z["planted"];cases=read("casebook-heldout.json.gz")
        paths.update({"two-endpoints":endpoints(s),"mechanisms":mechanisms(s),"eight-reveals":worlds(s),"self-written":selfnotes(z["own_notes"])})
        for group,options,title in (("planted-change",["planted-harm","planted-changed-action"],"A first action that changed"),("planted-stable",["planted-stable-owner-changed","planted-stable-best","planted-stable-bad"],"A first action that stayed stable"),("self-change",["self-harm","self-changed-action"],"A changed decision after a self-written note"),("self-stable",["self-stable-owner-changed","self-stable-best","self-stable-bad"],"A stable decision after a self-written note")):
            k=next((t for t in options if t in cases),None)
            if k:paths[group]=paired(group,cases[k],title)
        if (D/"alias-casebook.json.gz").exists():
            extras=read("alias-casebook.json.gz")
            for group,order,title in (("alias-change",("harm","changed-action"),"A changed first action after an alias-based error"),
                                      ("alias-stable",("stable-owner-changed","stable-best","stable-bad"),"A stable first action after an alias-based error")):
                k=next((key for key in order if key in extras),None)
                if k:
                    paired(group,extras[k],title);paths[group]=["alias-casebook.json.gz","alias-summary.json"]
        if (D/"completion-summary.json").exists():
            paths["complete-assignments"]=completion()
            cc=read("completion-casebook.json.gz")
            for name,keys,title in (("completed-change",("harm","changed-action"),"A changed first action in the complete comparison"),("completed-stable",("stable-owner-changed","stable-best","stable-bad"),"A stable first action in the complete comparison")):
                primary_name="planted-"+("change" if name.endswith("change") else "stable")
                k=next((v for v in keys if v in cc),None)
                if k and primary_name not in paths:
                    paired(name,cc[k],title);paths[name]=["completion-casebook.json.gz","completion-summary.json"]
        if (D/"literal-casebook.json.gz").is_file():
            more=read("literal-casebook.json.gz")
            for group,opts,title in (("literal-change",("harm","changed-action"),"A changed decision after a literal self-written error"),
                                     ("literal-stable",("stable-owner-changed","stable-best","stable-bad"),"A stable decision after a literal self-written error")):
                k=next((key for key in opts if key in more),None)
                if k:
                    paired(group,more[k],title);paths[group]=["literal-casebook.json.gz","literal-summary.json"]
    lineage=[]
    for name,files in paths.items():
        deps=[D/n for n in files]+[ROOT/"scripts/first_decision_figures.py",ROOT/"configs/first_decision/scenarios.json",ROOT/"scripts/prerequisite_figures.py"]
        lineage.append(dict(figure="figures/first_decision/"+name+".pdf",inputs={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in deps}))
    (D/"figure-lineage.json").write_text(json.dumps(lineage,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":main()
