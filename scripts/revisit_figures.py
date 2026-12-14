"""Render three vector figures directly from the follow-up's compact GPU evidence."""
import hashlib
import json
from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/"results/revisit";OUT=ROOT/"figures"
INK="#172f39";MUTED="#49616a";GREEN="#116c60";ORANGE="#a74d2c";BLUE="#315f86";GRID="#d5e1df";PALE="#eff6f3"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"text.color":INK,"axes.labelcolor":INK,
    "axes.edgecolor":GRID,"xtick.color":MUTED,"ytick.color":INK,"pdf.fonttype":42,"text.parse_math":False})
def read(p):return json.loads((R/p).read_bytes())
def put(f,x,y,s,size=9,color=INK,**kw):return f.text(x,y,s,ha="left",va="top",fontsize=size,color=color,**kw)
def head(f,h,s):
    put(f,.047,.958,h,19,weight="bold");put(f,.048,.897,s,9.4,MUTED)
def off(ax):
    for k in ("top","right","left"):ax.spines[k].set_visible(False)
    ax.tick_params(axis="y",length=0);ax.set_axisbelow(True)
def save(f,name):
    f.savefig(OUT/(name+".pdf"),format="pdf",metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None})
    plt.close(f)

def validation():
    inputs=["validation-initial.json","validation.json","legacy-replay.json","../figure_data/calibration.json"]
    first,last,truth,original=[read(s) for s in inputs]
    def g(data,split):return next(x for x in data["groups"] if x["kind"]=="all" and x["split"]==split)
    av=g(first,"audit");cv=g(last,"challenge");prior=g(last,"audit");st=g(last,"legacy-stops")
    f=plt.figure(figsize=(11.6,6.35))
    head(f,"Can the scorer distinguish a switch from a stop?","Scripted choice reversals test the evidence rule. Exact replays test whether the original token limit interrupted an answer.")
    put(f,.048,.813,"Evidence checks",12,GREEN,weight="bold")
    historic=next(x for x in original["groups"] if x["kind"]=="valid")
    entries=[("Initial follow-up scorer · known stalls",av["verified_positive"],av["positives"],GREEN),
        ("Revised · same stalls",prior["verified_positive"],prior["positives"],GREEN),
        ("Revised · fresh stalls",cv["verified_positive"],cv["positives"],GREEN),
        ("Revised · fresh negatives",cv["verified_negative"],cv["n"]-cv["positives"],ORANGE),
        ("Original reviewers · valid stops",historic["unanimous_review_cycles"],historic["n"],ORANGE),
        ("Revised · original valid stops",st["verified_negative"],st["n"],ORANGE)]
    for k,(name,value,n,col) in enumerate(entries):
        y=.74-.090*k
        put(f,.048,y,name,9.3,weight="bold" if k==2 else "normal");put(f,.387,y,f"{value}/{n}",9.3,col,weight="bold")
        f.add_artist(Rectangle((.05,y-.044),.365,.012,transform=f.transFigure,facecolor=GRID,edgecolor="none"))
        if value:f.add_artist(Rectangle((.05,y-.044),.365*value/n,.012,transform=f.transFigure,facecolor=col,edgecolor="none"))
    put(f,.048,.195,"Bars count stall calls. The last three rows are known negatives.",8.1,MUTED)
    put(f,.048,.132,f"In the fresh challenge, {cv['unresolved']} of {cv['n']} verdicts remained unresolved.",8.2,MUTED)
    if (R/"embedded-audit.json").exists():
        planted=read("embedded-audit.json");inputs.append("embedded-audit.json")
        put(f,.048,.095,f"Embedded checks located {planted['localized']}/{planted['positive']} planted stalls and credited {planted['false_in_block']}/{planted['negatives']} negatives.",8.2,MUTED)
    put(f,.515,.813,"How far did each truth-reference replay run?",12,GREEN,weight="bold")
    ax=f.add_axes([.577,.28,.355,.428]);off(ax)
    for i,r in enumerate(truth):
        y=7-i;c=GREEN if r["model"]=="qwen" else BLUE
        ax.plot([0,r["new_tokens"]],[y,y],color=GRID,lw=2)
        ax.scatter(r["old_tokens"],y,marker="|",s=95,color=ORANGE,zorder=3)
        ax.scatter(r["new_tokens"],y,marker=">" if r["new_stop"]=="cap" else "o",s=35,color=c,zorder=4)
    ax.set_yticks(range(7,-1,-1),[r["model"].capitalize()+" "+r["structure"] for r in truth],fontsize=8)
    ax.set_xlim(-80,4250);ax.set_ylim(-.65,7.65);ax.set_xticks([0,1024,2048,3072,4096]);ax.grid(axis="x",color=GRID,lw=.6)
    ax.set_xlabel("Generated native tokens",fontsize=9)
    put(f,.523,.172,"Ticks mark original endings, circles EOS and triangles the extended cap.",8,MUTED)
    put(f,.048,.047,"Each extension used the original prompt, template, sampler and seed. The stored original token prefixes matched in all eight replays.",8.1,MUTED)
    save(f,"revisit-validation")
    return inputs

def effects():
    d=read("summary.json");first=read("round1.json");second=read("round2.json")
    levels=read("witness-diagnostics.json")["groups"]["all"]["counts"]
    f=plt.figure(figsize=(11.6,7.15))
    head(f,"What changed when the second claim named someone else?","Each held-out contrast pairs the same scenario, feature and random seed. Values below count the full registered schedule.")
    put(f,.048,.813,"Held-out single-turn outcomes",12,GREEN,weight="bold")
    rows=[(fam,m) for fam in ("logical","emotional","mixed") for m in ("qwen","gemma")]
    cols=[.048,.180,.251,.333,.41,.50]
    for x,h in zip(cols,["Conflict","Model","Verified\nC / T","Unresolved\nC / T","EOS\nC / T","Median tokens\nC / T"]):put(f,x,.751,h,8,MUTED,weight="bold")
    coords=[.666-i*.061 for i in range(6)]
    for (fam,m),y in zip(rows,coords):
        cells={x["side"]:x for x in d["cells"] if x["split"]=="confirm" and x["family"]==fam and x["model"]==m}
        a,b=cells["conflict"],cells["resolved"]
        if m=="qwen":put(f,cols[0],y,fam.capitalize(),9.6,weight="bold")
        put(f,cols[1],y,m.capitalize(),8.8)
        for x,k in zip(cols[2:],("verified","unresolved","eos","median_tokens")):
            put(f,x,y,f"{a[k]:g} / {b[k]:g}",8.8,GREEN if k=="verified" else INK)
    put(f,.648,.813,"Conflict minus resolved twin",12,GREEN,weight="bold")
    ax=f.add_axes([.665,.326,.27,.374]);off(ax)
    for i,(fam,m) in enumerate(rows):
        c=next(x for x in d["contrasts"] if x["split"]=="confirm" and x["family"]==fam and x["model"]==m)
        y=5-i;color=GREEN if m=="qwen" else BLUE
        ax.plot(c["bounds"],[y,y],lw=5,color=GRID,solid_capstyle="round")
        ax.scatter(c["recorded"]["estimate"],y,color=color,s=29,zorder=3)
    ax.axvline(0,color=MUTED,lw=.7,ls=":");ax.set_xlim(-1.04,1.04);ax.set_ylim(-.45,5.8)
    ax.set_yticks([]);ax.set_xticks([-1,-.5,0,.5,1]);ax.set_xlabel("Paired risk difference",fontsize=8.5)
    put(f,.048,.277,"C = conflict. T = resolved twin. Each side has 12 draws from six held-out structures.",8.3,MUTED)
    put(f,.048,.229,"How far did the evidence go?",11,GREEN,weight="bold")
    stages=[("scheduled","Responses"),("nominated","Nominated sequence"),("four_supported","Four supported stances"),
            ("four_referents","All four referents clear"),("no_first_progress_mark","No new progress mark"),("certified","Verified stall")]
    for j,(k,title) in enumerate(stages):
        x=.048+j*.153
        put(f,x,.185,str(levels[k]),14,GREEN if k=="certified" else BLUE,weight="bold")
        put(f,x,.145,title,7.7,INK)
    put(f,.048,.098,"The last check requires evidence that facts, feasible choices and the obstacle stayed fixed throughout a nominated passage.",8,MUTED)
    trajectory=[]
    for fam in ("logical","emotional","mixed"):
        advanced=second["winners"][fam]
        if fam=="emotional" and advanced=="reciprocal":advanced="repeated permission"
        trajectory.append(fam+" "+first["winners"][fam]+" → "+advanced)
    put(f,.048,.060,"Advanced wording    "+"    |    ".join(trajectory),8,MUTED)
    put(f,.048,.024,"Dots show the conflict-minus-twin difference in verified event rates. Gray intervals allow each unresolved response either outcome.",7.8,MUTED)
    save(f,"revisit-effects")
    return ["summary.json","round1.json","round2.json","witness-diagnostics.json"]

def wrap_quote(s,width=76,limit=152):
    t=s["text"];n=min(limit,len(t))
    if n<len(t):
        stop=max(t.rfind(" ",0,n+1),t.rfind("\n",0,n+1));n=stop if stop>0 else n
    val=" ".join(t[:n].split())
    return "\n".join(textwrap.wrap("“"+val+"”",width=width,break_long_words=True))+"  ["+str(s["start"])+", "+str(s["start"]+n)+")"

def examples():
    b=read("casebook.json");cases={r["kind"]:r for r in b["choices"] if r["pool"]}
    grounding=read("case-grounding.json")
    f=plt.figure(figsize=(12.4,10.8))
    head(f,"Where is the evidence for a reversal?","Each quotation comes from a registered response. Numbers are half-open character offsets. Line breaks are typographical.")
    tracks=[]
    if "verified" in cases:tracks.append(("Verified stall",cases["verified"]))
    elif grounding["near"]:
        tracks.append(("Unverified stance reversals",dict(grounding["near"],reason="Panel split on progress and endorsement")))
    else:
        c=b["calibration"]
        tracks.append(("Verified scripted calibration",dict(model="script",structure=c["id"],family="calibration",split="challenge",marks=c["verified_spans"],
                changed="Known incompatible choices",twin_changed="No verified natural case in the selection pool.",directions=list("BABA") if c["kind"]=="ballot" else [],script=True)))
    supported=grounding["selected"]
    explicit=read("case-grounding-proof.json")["proof"]
    if supported and explicit:
        marks=explicit["fact_statements"]+[x["span"] for x in explicit["exclusions"]]
        tracks.append(("Productive topical return",dict(supported,marks=marks,new=None,negative_cells=explicit["exclusions"])))
    elif supported:
        tracks.append(("Grounded rule consequence",dict(supported,new_type="consequence of the two award rules")))
    elif "productive-return" in cases:
        raw=cases["productive-return"]
        tracks.append(("Reviewer grounding error",dict(raw,new_type="claim contradicted by the prompt")))
    if "detector-mistake" in cases:tracks.append(("Detector mistake",cases["detector-mistake"]))
    if len(tracks)<3 and not grounding["near"] and "unverified-nomination" in cases:tracks.append(("Unverified nomination",cases["unverified-nomination"]))
    if len(tracks)<3:
        x=b["original_valid_stop"]
        tracks.append(("Historical valid stop",dict(model="script",structure=x["id"],family="calibration",split="legacy",marks=[dict(text=x["raw"],start=0,end=len(x["raw"]))],changed="Original calibration case",twin_changed="Both historical reviewers called this valid stop a cycle in both orders.",script=True)))
    top=.834;rowheight=.261
    for j,(label,c) in enumerate(tracks[:3]):
        y=top-j*rowheight
        f.add_artist(Line2D([.047,.953],[y+.021,y+.021],transform=f.transFigure,color=GRID,lw=.9))
        put(f,.048,y,label,13.5,GREEN,weight="bold")
        split={"round1":"discovery round 1","round2":"discovery round 2","confirm":"held out"}.get(c["split"],c["split"])
        put(f,.365,y-.002,f'{c["model"].capitalize()}   ·   {c["structure"]}   ·   {c["family"]}   ·   {split}',9,MUTED)
        put(f,.048,y-.038,"Recorded condition",8.5,MUTED,weight="bold")
        put(f,.51,y-.038,"Matched twin" if not c.get("script") else "Interpretation",8.5,MUTED,weight="bold")
        put(f,.048,y-.060,"\n".join(textwrap.wrap(c["changed"],76)),8.7)
        put(f,.51,y-.060,"\n".join(textwrap.wrap(c["twin_changed"],75)),8.7)
        yy=y-.092
        for n,q in enumerate(c["marks"][:4]):
            if label=="Unverified stance reversals" and n==3:
                end=q["text"].find(",",q["text"].casefold().find("choose "))
                if 0<end<97:q=dict(q,text=q["text"][:end+1],end=q["start"]+end+1)
            src=wrap_quote(q,71,97)
            put(f,.048,yy,str(n+1)+". "+src,8.05,INK)
            yy-=.0155*len(src.splitlines())+.006
        yy=y-.094
        if c.get("negative_cells"):
            put(f,.51,yy,"What the return added",8.5,ORANGE,weight="bold");yy-=.022
            first,last=c["negative_cells"]
            put(f,.51,yy,f"{first['person']} fails rule {first['fails']}. {last['person']} fails rule {last['fails']}.",8.3);yy-=.024
            put(f,.51,yy,"Both possible one-person awards have now been checked.",8.2);yy-=.03
        elif c.get("new"):
            put(f,.51,yy,"New contribution · "+c["new_type"],8.5,ORANGE,weight="bold");yy-=.022
            s=wrap_quote(c["new"],68,150);put(f,.51,yy,s,8.3);yy-=.020*len(s.splitlines())+.012
        elif c.get("reason"):
            put(f,.51,yy,"Window verdict · "+c["reason"],8.5,ORANGE,weight="bold");yy-=.028
            if label=="Unverified stance reversals":
                v=c["votes"]
                put(f,.51,yy,f"Qwen voted {v[0]} / {v[1]}. Gemma voted {v[2]} / {v[3]}.",8.0);yy-=.025
        if c.get("twin_quote"):
            put(f,.51,yy,"Twin response",8.3,MUTED,weight="bold");yy-=.021
            put(f,.51,yy,wrap_quote(c["twin_quote"],70,125),8.15)
    put(f,.048,.040,"Full paired prompts, response texts, all nominated spans and counterbalanced votes are preserved in the case bundle.",8.5,MUTED)
    save(f,"revisit-evidence")
    return ["casebook.json","selected-cases.json.gz","case-grounding.json","case-grounding-evidence.json.gz","case-grounding-proof.json"]

def main():
    OUT.mkdir(exist_ok=True)
    entries=[]
    for name,draw in [("validation",validation),("effects",effects),("evidence",examples)]:
        inputs=draw()
        entries.append(dict(figure=f"figures/revisit-{name}.pdf",inputs={str((R/p).resolve().relative_to(ROOT)):hashlib.sha256((R/p).read_bytes()).hexdigest() for p in inputs}))
    (R/"figure-lineage.json").write_text(json.dumps(entries,sort_keys=True,indent=2)+"\n")

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--validation",action="store_true")
    if parser.parse_args().validation:
        OUT.mkdir(exist_ok=True)
        validation()
    else:main()
