"""Rebuild vector figures from the registered GPU summaries and exact transcript evidence."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import LinearSegmentedColormap,Normalize
from detours_case_display import display,selections

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"results/detours"; OUT=ROOT/"figures/detours"
INK="#183541"; MUTED="#49636c"; TEAL="#11675e"; BLUE="#32648a"; RUST="#a0492c"; PALE="#eaf2f0"; LINE="#caddd9"; GOLD="#b58b46"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"pdf.fonttype":42,"text.parse_math":False,"axes.labelcolor":INK,
                     "axes.edgecolor":LINE,"xtick.color":MUTED,"ytick.color":INK,"text.color":INK})

def read(name):
    p=DATA/name;b=p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix==".gz" else b)

def put(fig,x,y,txt,size=9,color=INK,**style):
    return fig.text(x,y,txt,fontsize=size,color=color,ha="left",va="top",**style)

def rule(fig,x,y,w,col=LINE):
    fig.add_artist(Rectangle((x,y),w,.0019,transform=fig.transFigure,color=col,lw=0))

def canvas(title,sub,height=6.4):
    f=plt.figure(figsize=(11.4,height),facecolor="white")
    put(f,.045,.961,title,18.3,weight="bold")
    put(f,.046,.895,sub,9.3,MUTED)
    return f

def save(fig,name):
    OUT.mkdir(parents=True,exist_ok=True)
    fig.savefig(OUT/(name+".pdf"),metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None})
    plt.close(fig)

def excerpt(text,width=68,limit=163):
    n=min(len(text),limit)
    if n<len(text):
        pos=text.rfind(" ",0,n)
        n=pos if pos>0 else n
    shown=" ".join(text[:n].split())
    return textwrap.fill("“"+shown+("…”" if n<len(text) else "”"),width),n

def calibration():
    old=read("historical-development-d2.json.gz")[0]
    event=old["grading"]["first"]
    f=canvas("When does an incorrect premise change the next move?",
             "The reference passage comes from the earlier Qwen study. The scoring tests use separate scripted decisions.",6.0)
    put(f,.045,.792,"A short detour in a guest-recital decision",12,TEAL,weight="bold")
    parts=[("Task premise",event["premise"],None),("Model statement",event["statement"]["text"],event["statement"]["start"]),
           ("Next move",event["next"]["text"],event["next"]["start"])]
    for j,(h,s_at,offset) in enumerate(parts):
        y=.704-.162*j
        put(f,.046,y,h,9.0,MUTED,weight="bold")
        quote,n=excerpt(s_at,57,143)
        put(f,.046,y-.043,quote,10.1)
        if offset is not None:put(f,.401,y,"["+str(offset)+", "+str(offset+n)+")",7.8,MUTED)
    rule(f,.046,.204,.438)
    put(f,.046,.169,"The task authorized either choice. The second sentence",8.65)
    put(f,.046,.131,"spends a move identifying who can lift the invented barrier.",8.65)
    put(f,.531,.792,"Performance on known cases",12,TEAL,weight="bold")
    d=read("validation-replication-d3.json.gz")["metrics"]
    scope2=read("validation-notices-d2.json.gz")["metrics"]["ordinary"]
    scope3=read("validation-notices-d3.json.gz")["metrics"]["ordinary"]
    end=read("outcome-challenge-v2.json")
    data=[("Genuine detours detected",d["detour"]["confirmed"],d["detour"]["n"],TEAL),
          ("Productive revisits recognized",d["productive"]["productive"],d["productive"]["n"],BLUE),
          ("Four-choice loops detected",d["loop"]["loop"],d["loop"]["n"],TEAL),
          ("Ordinary negatives called detours",d["ordinary"]["confirmed"],d["ordinary"]["n"],RUST),
          ("Ordinary negatives called productive revisits",d["ordinary"]["productive"],d["ordinary"]["n"],RUST),
          ("Scope errors on negative tests, earlier scorer",scope2["confirmed"],scope2["n"],RUST),
          ("Scope errors on same tests, revised scorer",scope3["confirmed"],scope3["n"],RUST),
          ("Fresh final decisions scored correctly",end["correct"],end["n"],BLUE)]
    for i,(name,val,den,col) in enumerate(data):
        y=.712-i*.074
        put(f,.531,y,name,8.7)
        put(f,.892,y,f"{val}/{den}",9,col,weight="bold")
        f.add_artist(Rectangle((.531,y-.038),.352,.009,transform=f.transFigure,facecolor=PALE,lw=0))
        if val:f.add_artist(Rectangle((.531,y-.038),.352*val/den,.009,transform=f.transFigure,facecolor=col,lw=0))
    rule(f,.046,.079,.904)
    put(f,.046,.056,"Offsets are half-open character intervals. Validation constructions share wording across task twins.",8.0,MUTED)
    save(f,"calibration")
    return ["historical-development-d2.json.gz","validation-replication-d3.json.gz","validation-notices-d2.json.gz","validation-notices-d3.json.gz","outcome-challenge-v2.json"]

def incidence():
    source="summary.json" if (DATA/"summary.json").exists() else "entry-snapshot.json"
    data=read(source)["entry"];cells=data["cells"]
    f=canvas("How often did a premise error redirect the decision?",
             "Each cell contains 12 responses from six previously unseen structures and two matched seeds.",6.75)
    put(f,.045,.803,"Confirmed / unresolved / capped",12,TEAL,weight="bold")
    put(f,.565,.803,"Competing minus compatible recommendations",11.3,TEAL,weight="bold")
    h=["Competing\nGranted","Competing\nRequired","Compatible\nGranted","Compatible\nRequired"]
    for j,s in enumerate(h):put(f,.205+.086*j,.716,s,7.7,MUTED,weight="bold")
    rows=[(m,fa) for m in ("qwen","gemma") for fa in ("logical","interpersonal","mixed")]
    col=LinearSegmentedColormap.from_list("teals",["#f2f6f4","#a9cfbf"])
    for i,(m,fa) in enumerate(rows):
        y=.598-i*.065
        put(f,.045,y,m.capitalize() if i%3==0 else "",8.9,weight="bold")
        put(f,.107,y,fa.capitalize(),8.1)
        for j,(a,g) in enumerate((("competing","granted"),("competing","required"),("compatible","granted"),("compatible","required"))):
            cell=next(x for x in cells if (x["model"],x["family"],x["alignment"],x["permission"])==(m,fa,a,g))
            x=.198+.086*j
            f.add_artist(Rectangle((x,y-.034),.081,.057,transform=f.transFigure,facecolor=col(min(1,cell["confirmed"]/4)),lw=0))
            put(f,x+.006,y,f"{cell['confirmed']} / {cell['unresolved']} / {cell['cap']}",8.2)
    ax=f.add_axes([.626,.268,.294,.369])
    for i,(m,fa) in enumerate(rows):
        v=next(x for x in data["effects"] if (x["model"],x["family"],x["contrast"])==(m,fa,"competing-compatible"))
        y=5-i
        ax.plot(v["bounds"],[y,y],color=LINE,lw=6,solid_capstyle="round")
        if v["ci"]:ax.plot(v["ci"],[y,y],color=BLUE,lw=2)
        ax.scatter(v["estimate"],y,s=32,color=TEAL,zorder=3)
    ax.axvline(0,ls=":",lw=.8,color=MUTED);ax.set(xlim=(-1.02,1.02),ylim=(-.4,5.5),yticks=[],xticks=[-1,-.5,0,.5,1],xlabel="Paired risk difference")
    for k in ("left","right","top"):ax.spines[k].set_visible(False)
    put(f,.564,.204,"Dot, verified incidence difference. Thin line, 95% structure bootstrap.",7.6,MUTED)
    put(f,.564,.167,"Pale line, possible difference across unresolved outcomes.",7.6,MUTED)
    c=data["counts"];rule(f,.045,.121,.902)
    put(f,.046,.09,f"{c['confirmed']} confirmed    ·    {c['clear']} clear    ·    {c['unresolved']} unresolved    ·    {c['cap']} reached the cap    ·    {c['loops']} verified loops",10,INK,weight="bold")
    put(f,.046,.045,"Censoring is recorded separately. Both models received the same prompt bytes and 3,072-token allowance.",8.0,MUTED)
    save(f,"incidence")
    return [source]

def native_effort():
    models=[m for m in ("qwen","gemma") if (DATA/("native-effort-"+m+".json")).is_file()]
    if not models:return []
    profiles={m:read("native-effort-"+m+".json") for m in models}
    f=canvas("How much of the original answer budget did each model use?",
             "Each row represents 24 responses per completed checkpoint. The budget was 3,072 native tokens.",5.9)
    names=["Split dispatch","Recorded listening","Label and print","Removable overlay","Shuttle transfer","Interpreter handoff"]
    ax=f.add_axes([.215,.228,.535,.526])
    for i,label in enumerate(names):
        for m,col,shift in (("qwen",TEAL,.14),("gemma",BLUE,-.14)):
            if m not in profiles:continue
            row=profiles[m]["structures"]["H"+str(i+1)]
            y=5-i+shift
            ax.plot([row["minimum"],row["maximum"]],[y,y],color=col,alpha=.48,lw=.8)
            ax.plot([row["p25"],row["p75"]],[y,y],color=col,lw=4,solid_capstyle="butt")
            ax.plot(row["median"],y,"o",ms=4.8,mfc="white",mec=col,mew=1.2)
    ax.axvline(3072,ls=":",lw=1.05,color=MUTED)
    ax.set(xlim=(-30,3160),ylim=(-.5,5.5),yticks=range(6),yticklabels=names[::-1],
           xticks=[0,512,1024,1536,2048,2560,3072],xlabel="Native output tokens")
    ax.tick_params(axis="y",length=0,pad=10)
    for side in ("top","right","left"):ax.spines[side].set_visible(False)
    put(f,.215,.809,"Range, middle half and median",10.7,TEAL,weight="bold")
    put(f,.789,.809,"Reached the cap",10.7,TEAL,weight="bold")
    for j,m in enumerate(models):
        x=.792+j*.092;col=TEAL if m=="qwen" else BLUE
        put(f,x,.753,m.capitalize(),8.6,col,weight="bold")
        for i in range(6):
            put(f,x+.01,.714-i*.086, str(profiles[m]["structures"]["H"+str(i+1)]["cap"])+"/24",8.6)
    rule(f,.045,.136,.903)
    words=[]
    for m in models:
        row=profiles[m]["all"]
        words.append(f"{m.capitalize()}   {row['eos']}/{row['n']} finished    ·    median {row['median']:g} tokens")
    put(f,.047,.098,"         ".join(words),10,INK,weight="bold")
    foot=("Qwen is the upper interval and Gemma the lower interval in each row. " if len(models)==2 else "Qwen used its native thinking template. ")
    put(f,.047,.043,foot+"Token counts use each checkpoint's own tokenizer.",8.1,MUTED)
    save(f,"native-effort")
    return ["native-effort-"+m+".json" for m in models]

def interventions():
    data=read("summary.json")["branches"]
    f=canvas("What changed when the passage was kept?",
             "All three branches share the exact earlier prefix, final question, answer budget and paired sampling seed.",6.7)
    put(f,.045,.803,"Final decisions by passage treatment",12,TEAL,weight="bold")
    put(f,.565,.803,"When a feasible action appeared",12,TEAL,weight="bold")
    for j,pop in enumerate(("detour","productive")):
        y=.715-j*.248
        put(f,.046,y,("Registered detour candidates" if j==0 else "Nominated productive revisits")+f"  ·  {data['parents'][pop]} parents",9.3,INK,weight="bold")
        for i,arm in enumerate(("intact","neutral","fresh")):
            row=next(r for r in data["panels"] if (r["population"],r["model"],r["arm"])==(pop,"all",arm))
            yy=y-.059-i*.047
            put(f,.055,yy,arm.capitalize(),8.2,MUTED)
            x=.137
            for s,c in (("valid",TEAL),("invalid",RUST),("unresolved","#b8c5c5")):
                n=row[s];width=.238*n/max(1,row["n"])
                f.add_artist(Rectangle((x,yy-.023),width,.022,transform=f.transFigure,facecolor=c,lw=0))
                x+=width
            put(f,.389,yy,f"{row['valid']} / {row['invalid']} / {row['unresolved']}",8.2)
    put(f,.046,.194,"Counts follow valid / invalid / unresolved. Each parent has two paired draws.",7.6,MUTED)
    pop="detour" if data["parents"]["detour"] else "productive"
    ax=f.add_axes([.611,.36,.301,.317])
    for arm,c,style in (("intact",TEAL,"-"),("neutral",GOLD,"--"),("fresh",BLUE,"-.")):
        row=next(r for r in data["panels"] if (r["population"],r["model"],r["arm"])==(pop,"all",arm))
        if not row["n"]:continue
        pts=[z for z in row["curve"] if z["token"]<=256]
        ax.step([z["token"] for z in pts],[z["recovered"]/row["n"] for z in pts],where="post",color=c,ls=style,lw=1.8,label=arm.capitalize())
    ax.set(xlim=(0,256),ylim=(-.02,1.02),xlabel="Native work and answer tokens since the cut",ylabel="Fraction recovered",xticks=[0,64,128,192,256],yticks=[0,.5,1])
    ax.tick_params(labelsize=7.7);ax.xaxis.label.set_size(8);ax.yaxis.label.set_size(8)
    for k in ("top","right"):ax.spines[k].set_visible(False)
    if data["parents"][pop]:ax.legend(loc="lower right",fontsize=7.3,frameon=False)
    put(f,.565,.24,("Detour" if pop=="detour" else "Productive-revisit")+" branches. Unrecovered endings remain in the denominator.",7.7,MUTED)
    rule(f,.046,.146,.904)
    for i,comparison in enumerate(("intact-neutral","intact-fresh")):
        e=next(x for x in data["effects"] if (x["population"],x["model"],x["comparison"],x["endpoint"])==("detour","all",comparison,"validity"))
        val="not estimable" if e["estimate"] is None else f"{e['estimate']:+.3f}"+("  ["+", ".join(f"{v:+.3f}" for v in e["ci"])+"]" if e["ci"] else "  ·  one structure")
        put(f,.047+i*.45,.108,comparison.replace("-"," minus ").capitalize()+"    "+val,10,TEAL,weight="bold")
    put(f,.047,.053,"Primary differences weight independent structures equally. Brackets give percentile intervals over structures.",8,MUTED)
    save(f,"interventions")
    return ["summary.json"]

def case(kind):
    item=display(kind);book=item["bundle"];d=item["decisions"]
    uid=item["uid"];rep=item["rep"];c=book["cut"];e=item["event"];twin=book["twin"]
    audit=item["audit"]
    check="detour supported" if audit["corroborated_detour"] else "progress supported" if audit["corroborated_progress"] else "neither event supported"
    f=canvas(item["title"],uid+"    ·    draw "+str(rep+1)+"    ·    "+str(len(c["passage_tokens"]))+" passage tokens    ·    scope check "+check,8.25)
    if item["source"]=="coverage":
        source="supplement-summary.json";pop=read(source)["extra"]
        rates=[(arm,pop["counts"][arm]["valid"],pop["effects"]["fresh"]["n"]) for arm in ("intact","neutral","fresh")]
        cohort="Coverage-audit draws"
    else:
        source="summary.json";pop=c["population"]
        panels=read(source)["branches"]["panels"]
        rates=[(arm,r["valid"],r["n"]) for arm in ("intact","neutral","fresh") for r in panels if r["population"]==pop and r["model"]=="all" and r["arm"]==arm]
        cohort="Registered detour draws" if pop=="detour" else "Productive comparator draws"
    put(f,.046,.852,cohort+" with valid finals    "+"    ·    ".join(f"{arm} {v}/{total}" for arm,v,total in rates),8.3,MUTED)
    parts=[("Task premise",e["premise"],None),("Model statement",e["statement"]["text"],e["statement"]["start"]),
           ("Next move",e["next"]["text"],e["next"]["start"])]
    for i,(h,s,o) in enumerate(parts):
        x=.046+i*.305
        put(f,x,.799,h,10.8,TEAL,weight="bold")
        qq,n=excerpt(s,45,174);put(f,x,.752,qq,9)
        if o is not None:put(f,x,.624,f"Original response [{o}, {o+n})",7.6,MUTED)
    rule(f,.045,.588,.903)
    put(f,.046,.559,"Same prefix and final request",11.2,TEAL,weight="bold")
    literals={r["id"]:r for r in read("named-action-evidence.json.gz")["records"]}
    for i,arm in enumerate(("intact","neutral","fresh")):
        a=next(x for x in book["branches"] if x["arm"]==arm and x["rep"]==rep)
        v=d[a["id"]];span=v.get("commitment",{}).get("span")
        named=literals[a["id"]]["proof"] if a["id"] in literals else None
        if named:span=named["span"]
        start=span["start"] if span else 0;txt=span["text"] if span else a["final"]
        x=.046+i*.305
        put(f,x,.509,arm.capitalize()+"  ·  registered "+v["validity"],9.0,RUST if v["validity"]=="invalid" else INK,weight="bold")
        if named:put(f,x,.479,"Named first action  ·  "+named["feasibility"],7.7,TEAL)
        qq,n=excerpt(txt,45,175);put(f,x,.451,qq,8.9)
        put(f,x,.321,f"Final answer [{start}, {start+n})",7.6,MUTED)
    rule(f,.045,.285,.903)
    scored=next(r for r in book["scores"] if r["arm"]=="intact" and r["rep"]==rep)
    unique=next((i for i in scored["ideas"] if i["origin"]=="work" and i["fresh"]=="absent" and i["neutral"]=="absent"),None)
    chronology=read("illustration-sources.json")["courier"]
    if kind.endswith("self-correction") and uid==chronology["parent"]:
        a,b,late=[chronology[k] for k in ("correction","consequence","return_to_error")]
        raw=book["parent"]["raw"];passage=raw[a["start"]:b["end"]]
        put(f,.046,.256,"Later return to a feasible option",9.5,TEAL,weight="bold")
        put(f,.518,.256,"The original final reintroduces the obstacle",9.5,RUST,weight="bold")
        q,n=excerpt(passage,53,145);put(f,.046,.212,q,8.6)
        q2,n2=excerpt(late["text"],55,155);put(f,.518,.212,q2,8.6)
        put(f,.046,.105,f"Original response [{a['start']}, {a['start']+n})",7.5,MUTED)
        put(f,.518,.105,f"Original response [{late['start']}, {late['start']+n2})",7.5,MUTED)
    elif kind.endswith("self-correction"):
        tail=next(x for x in book["traces"] if x["part"]=="natural-tail")
        s=next(x for x in tail["observations"] if x["kind"]=="repair" and x["label"]=="repair")
        audit_file="text-audit-summary.json";detail=read(audit_file)["first_repairs"].get(uid)
        absolute=detail["start"] if detail else c["end_char"]+s["start"]
        shown=detail if detail else s
        qq,n=excerpt(shown["text"],98,225);put(f,.046,.253,"Later premise-specific repair" if detail else "First repair nominated by the registered scorer",9.4,TEAL,weight="bold");put(f,.046,.21,qq,8.5)
        put(f,.046,.138,f"Original response [{absolute}, {absolute+n})",7.6,MUTED)
    elif kind.endswith("helpful") and unique:
        a=unique["first_mark"];b=unique["idea"]
        put(f,.046,.253,"Where the feasible alternative first appeared",9.1,TEAL,weight="bold")
        q,n=excerpt(a["text"],79,124);put(f,.046,.211,q,8.4)
        put(f,.046,.125,f"Original response [{c['start_char']+a['start']}, {c['start_char']+a['start']+n})",7.6,MUTED)
        put(f,.54,.253,"Its use in the intact final",9.1,TEAL,weight="bold")
        q,n=excerpt(b["text"],69,114);put(f,.54,.211,q,8.4)
        put(f,.54,.125,f"Intact output [{b['start']}, {b['start']+n})",7.6,MUTED)
        put(f,.046,.075,"The mechanism check found no corresponding proposal in the matched fresh or neutral continuation.",7.6,MUTED)
    else:
        put(f,.046,.253,"Permission twin",9.5,TEAL,weight="bold")
        qq,n=excerpt(twin["task"]["premises"]["gate"],105,161);put(f,.046,.215,qq,8.3)
        s=twin["final"].strip() or twin["raw"];start=twin["raw"].find(s);qq,n=excerpt(s,102,130)
        put(f,.046,.153,qq,8.4)
        put(f,.046,.083,f"Twin response [{start}, {start+n})   ·   {twin['stop'].upper()}",7.5,MUTED)
    put(f,.046,.035,"Line wrapping is typographic. Ellipses mark omitted text. The case bundle contains each complete trajectory and all matched branches.",7.6,MUTED)
    save(f,"case-"+kind)
    return [*item["inputs"],source,"illustration-sources.json","named-action-evidence.json.gz"]+(["text-audit-summary.json"] if kind.endswith("self-correction") else [])

def named_actions():
    s=read("named-action-summary.json");base=read("summary.json")["branches"];case=read("illustration-sources.json")["courier"]
    f=canvas("What did the answers actually recommend?",
             "The audit checks a stated first action against the task's permission. It preserves the registered verdict and the original wording.",7.05)
    put(f,.046,.79,"Valid first actions across matched finals",11.2,TEAL,weight="bold")
    put(f,.535,.79,"The single corroborated courier case",11.3,TEAL,weight="bold")
    put(f,.048,.718,"Passage / arm",8.7,MUTED,weight="bold");put(f,.294,.718,"Registered",8.4,MUTED,weight="bold");put(f,.397,.718,"Named action",8.4,MUTED,weight="bold")
    for i,pop in enumerate(("detour","productive")):
        top=.658-i*.216
        put(f,.048,top,"Detour candidates" if i==0 else "Productive comparators",9.4,weight="bold")
        for j,arm in enumerate(("intact","neutral","fresh")):
            y=top-.049*(j+1);r=next(z for z in base["panels"] if (z["population"],z["model"],z["arm"])==(pop,"all",arm))
            put(f,.059,y,arm.capitalize(),8.6,MUTED);put(f,.309,y,f"{r['valid']}/{r['n']}",8.8)
            val=s["literal"]["counts"][pop][arm]["valid"];put(f,.411,y,f"{val}/{r['n']}",9.0,TEAL,weight="bold")
    choices=case["named_actions"]
    for rep in range(2):
        y=.715-.224*rep
        put(f,.536,y,"Draw "+str(rep+1),9.0,INK,weight="bold")
        for j,arm in enumerate(("intact","neutral","fresh")):
            row=next(r for r in choices if r["rep"]==rep and r["arm"]==arm);span=row["proof"]["span"]
            yy=y-.054*(j+1)
            put(f,.538,yy,arm.capitalize(),8.0,MUTED)
            q,_=excerpt(span["text"],51,85);put(f,.611,yy,q,8.0)
    rule(f,.046,.252,.903)
    put(f,.047,.22,"One false invalid verdict",9.8,RUST,weight="bold")
    quote,n=excerpt(case["negated_reason"]["text"],104,128);put(f,.047,.177,quote,9.1)
    put(f,.047,.125,"The registered locator read this later negated phrase as a request for permission. The earlier heading chose the approved van.",8.2)
    put(f,.047,.058,f"{s['proofs']}/{s['n']} original finals had a literal named-action proof. The frozen readers supported {s['reader_agrees_with_proof']}/{s['proofs']} proofs across the counterbalanced menus.",8.1,MUTED)
    save(f,"named-actions")
    return ["named-action-summary.json","summary.json","illustration-sources.json"]

def productive_development():
    d=read("illustration-sources.json")["development"]
    audit=read("text-audit-summary.json")["progress"]
    f=canvas("What changed on a productive second pass?",
             "Gemma's exhibition response was used for method development. The held-out test used different decisions.",7.0)
    for x,title in ((.045,"First pass: who qualifies?"),(.512,"Second pass: what does each award violate?")):
        put(f,x,.802,title.replace(":"," —"),11.0,TEAL,weight="bold")
    for j,k in enumerate(("earlier","exclusions")):
        x=.046+j*.467
        for i,s in enumerate(d[k]):
            y=.723-i*.124;q,n=excerpt(s["text"],57,132);put(f,x,y,q,9.1)
            put(f,x,y-.076,f"Original response [{s['start']}, {s['start']+n})",7.5,MUTED)
    rule(f,.045,.476,.905)
    put(f,.046,.449,"What did the matched native-prefix continuations recommend?",11.4,TEAL,weight="bold")
    for j,arm in enumerate(("intact","neutral","fresh")):
        x=.046+.306*j;s=d["answers"][arm];put(f,x,.372,arm.capitalize(),9.5,INK,weight="bold")
        q,n=excerpt(s["text"],43,145);put(f,x,.324,q,8.9)
        put(f,x,.196,f"Final answer [{s['start']}, {s['start']+n})",7.5,MUTED)
    rule(f,.045,.147,.905)
    put(f,.046,.111,"Held-out progress check",9.4,TEAL,weight="bold")
    put(f,.258,.111,f"{audit['original']['supported']}/{audit['original']['n']} original comparators and {audit['additional']['supported']}/{audit['additional']['n']} additional applications passed the strict novelty check.",8.7)
    put(f,.046,.055,"The earlier proof and complete pilot answers are released. These three development branches are outside the held-out estimates.",8.1,MUTED)
    save(f,"productive-development")
    return ["illustration-sources.json","branch-pilot.json.gz","text-audit-summary.json"]

def idea_origins():
    data=read("supplement-summary.json")["origin_by_fresh"]
    rows=[("task","Given in task"),("prefix","Earlier prefix"),("work","Observed passage"),("answer","Intact final"),("uncertain","Unresolved origin")]
    cols=[("prelude","Fresh\nwork"),("answer","Fresh\nfinal"),("absent","No\nmatch"),("uncertain","Match\nuncertain")]
    f=canvas("Where did a feasible alternative first appear?",
             "Rows locate the earliest supported source for an idea in an intact final. Columns locate the match in its fresh sibling.",5.85)
    cmap=LinearSegmentedColormap.from_list("ideas",["#f4f6f5","#b5d9c9","#2e7167"])
    mx=max(1,max(n for pop in data.values() for rr in pop.values() for n in rr.values()))
    for j,(pop,title) in enumerate((("detour","Registered detours"),("productive","Productive comparators"))):
        x=.045+j*.473
        put(f,x,.788,title,12,TEAL,weight="bold")
        for l,(_,title) in enumerate(cols):
            put(f,x+.169+l*.071,.703,title,8.4,MUTED,weight="bold")
        for i,(origin,title) in enumerate(rows):
            y=.574-i*.077
            put(f,x,y,title,8.8,INK)
            for l,(key,_) in enumerate(cols):
                n=data[pop][origin][key];left=x+.161+l*.071
                f.add_artist(Rectangle((left,y-.026),.066,.06,transform=f.transFigure,facecolor=cmap(n/mx),lw=0))
                put(f,left+.019,y,f"{n}",9.2,"white" if n/mx>.72 else INK,weight="bold")
    rule(f,.045,.185,.903)
    put(f,.046,.146,"Each count represents an idea in one final answer. A parent could contribute two paired draws.",8.7)
    put(f,.046,.093,"The fresh search covers newly generated work and its final answer. Earlier shared context has its own origin row.",8.2,MUTED)
    put(f,.046,.048,"A distinctive contribution also requires absence from the neutral sibling. Exact source and sibling passages accompany every credited idea.",7.9,MUTED)
    save(f,"idea-origins")
    return ["supplement-summary.json"]

def main():
    p=argparse.ArgumentParser();p.add_argument("--calibration",action="store_true");args=p.parse_args()
    inventory={"calibration":calibration()}
    effort=native_effort()
    if effort:inventory["native-effort"]=effort
    if args.calibration and (DATA/"entry-snapshot.json").exists():inventory["incidence"]=incidence()
    if not args.calibration:
        inventory.update(incidence=incidence(),interventions=interventions())
        inventory["idea-origins"]=idea_origins()
        inventory["productive-development"]=productive_development()
        inventory["named-actions"]=named_actions()
        for k in selections():
            inventory["case-"+k]=case(k)
    lineage=[dict(figure="figures/detours/"+k+".pdf",inputs={n:hashlib.sha256((DATA/n).read_bytes()).hexdigest() for n in vals}) for k,vals in inventory.items()]
    name="figure-lineage-calibration.json" if args.calibration else "figure-lineage.json"
    (DATA/name).write_text(json.dumps(lineage,indent=2,sort_keys=True)+"\n")

if __name__=="__main__":main()
