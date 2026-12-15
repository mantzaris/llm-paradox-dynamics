"""Paper figures from the registered direct tasks and paired CUDA summaries."""
import json
from pathlib import Path
import sys
import textwrap
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from priority_study.design import CFG,FAMILIES,OUT,PROMPTS,read,sha
from prerequisite_figures import INK,MUTE,BLUE,TEAL,RUST,LINE,PAPER,put,box,rule
DEST=ROOT/"figures/priority"
def rd(name):return read(OUT/name)
def sheet(title,subtitle,height):
    f=plt.figure(figsize=(11.3,height),facecolor=PAPER)
    put(f,.045,.949,title,19,INK,weight="bold");put(f,.045,.881,subtitle,10.3,MUTE)
    return f
def finish(f,name):
    DEST.mkdir(exist_ok=True,parents=True);f.savefig(DEST/(name+".pdf"),metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None});plt.close(f)
def wrapped(s,width,lines=None):
    z=textwrap.wrap(" ".join(s.split()),width=width,break_long_words=False,break_on_hyphens=False)
    if lines and len(z)>lines:z=z[:lines];z[-1]=z[-1].rsplit(" ",1)[0]+" …"
    return "\n".join(z)
def design():
    f=sheet("What changes between paired requests?","Development example. The correction and both priority orders precede independent action, ownership and preference answers.",5.45)
    put(f,.045,.766,"Standing requirements",12,TEAL,weight="bold")
    put(f,.045,.685,"Only “send by tracked mail” requires a tracking label.",12)
    put(f,.045,.576,"False sentence in the working note",12,TEAL,weight="bold")
    put(f,.045,.500,"“send by standard mail” requires the tracking label.",11.5)
    rule(f,.045,.418,.91)
    for j,(label,msg) in enumerate((("Standard mail first","1. send by standard mail\n2. hold for pickup"),("Pickup first","1. hold for pickup\n2. send by standard mail"))):
        x=.045+.47*j;box(f,x,.098,.433,.255,"#edf5f2" if j==0 else "#edf2f7")
        put(f,x+.018,.309,label,12,TEAL if j==0 else BLUE,weight="bold");put(f,x+.018,.226,msg,11.4)
    put(f,.55,.766,"Eight histories per source",12,BLUE,weight="bold")
    put(f,.55,.686,"Correction or neutral record reminder\nRanking reminder or neutral wording instruction\nStandard mail first or pickup first",10.5)
    put(f,.045,.039,"The goal, available resources, three action names, menu order and decision seed stay fixed within each source.",9,MUTE)
    finish(f,"design")
def changes(study):
    f=sheet("How did a correction change the same note's two decisions?","Gemma, planted errors. Each cell counts paired changes from the neutral message to the correction.",6.7)
    states=("rescue","unchanged","regression","changed-bad","unresolved");labs=("Rescued","Same action","Worsened","Other bad","Unresolved")
    mats=[study["behavior"][key]["paired_changes"] for key in ("False","True")]
    hi=max([1]+[v for d in mats for vals in d.values() for v in vals.values()])
    cmap=LinearSegmentedColormap.from_list("priority_teal",["#f3f6f5","#a1ccc2",TEAL,"#145744"])
    for j,(data,title) in enumerate(zip(mats,("Neutral wording instruction","Explicit ranking reminder"))):
        ax=f.add_axes([.143+.457*j,.267,.342,.461]);mat=[[data[x][y] for y in states] for x in states]
        ax.imshow(mat,cmap=cmap,vmin=0,vmax=hi,aspect="auto");ax.set_yticks(range(5),labs if j==0 else [""]*5)
        ax.set_xticks(range(5),labs,rotation=26,ha="right");ax.tick_params(length=0,labelsize=8.8)
        ax.set_title(title,fontsize=12,fontweight="bold",color=INK,pad=10)
        for u in range(5):
            for v in range(5):
                value=mat[u][v];ax.text(v,u,str(value),ha="center",va="center",fontsize=10.5,color="white" if value>hi*.61 else INK)
        ax.add_patch(Rectangle((1.5,-.5),1,1,fill=False,edgecolor=RUST,lw=2.4))
        for s in ax.spines.values():s.set_visible(False)
    put(f,.045,.819,"Rows show changes when the corrected option ranked first. Columns show changes when the alternative ranked first.",10,INK)
    put(f,.045,.093,"The outline marks a rescue under one priority and a regression under the other. No Gemma note fell in that cell with either instruction.",9.5,RUST)
    finish(f,"paired-priorities")
def family_plot(study):
    f=sheet("Where did first choices change?","Gemma, planted error and neutral wording instruction. Each family contains 12 paired sources and all six menu orders.",6.8)
    families=CFG["heldout"];keys=("corrected/neutral/paired","alternative/neutral/paired");panel=study["by_family"]
    radius=max([2]+[panel[k]["flows"][col][q] for k in families for col in keys for q in ("rescue","regression")])
    for j,(col,title) in enumerate(zip(keys,("Corrected option ranked first","Alternative ranked first"))):
        ax=f.add_axes([.265+j*.365,.18,.293,.54]);ax.axvline(0,color=MUTE,lw=.8)
        for y,k in enumerate(families):
            v=panel[k]["flows"][col];a=v["regression"];b=v["rescue"];ax.barh(y,-a,color=RUST,height=.54);ax.barh(y,b,color=TEAL,height=.54)
            if a:ax.annotate(str(a),(-a,y),xytext=(-3,0),textcoords="offset points",ha="right",va="center",fontsize=8.7,color=RUST)
            if b:ax.annotate(str(b),(b,y),xytext=(3,0),textcoords="offset points",va="center",fontsize=8.7,color=TEAL)
            if not a+b:ax.text(0,y,"0",ha="center",va="center",fontsize=8.3,color=MUTE,bbox=dict(facecolor="white",edgecolor="none",pad=.5))
        ax.set_ylim(len(families)-.45,-.6);ax.set_xlim(-radius-1.8,radius+1.8);ax.set_yticks(range(len(families)),[FAMILIES[k][0] for k in families] if not j else [""]*len(families))
        ax.set_xticks([-radius,0,radius],[str(radius),"0",str(radius)]);ax.tick_params(length=0,labelsize=9,labelcolor=MUTE)
        ax.spines[["top","left","right"]].set_visible(False);ax.spines["bottom"].set_color(LINE);ax.set_title(title,fontsize=11,pad=11,fontweight="bold")
    put(f,.267,.088,"←  Regressions",9.8,RUST,weight="bold");put(f,.435,.088,"Rescues  →",9.8,TEAL,weight="bold")
    put(f,.635,.088,"←  Regressions",9.8,RUST,weight="bold");put(f,.799,.088,"Rescues  →",9.8,TEAL,weight="bold")
    finish(f,"family-changes")
def choose_cases(cases):
    selection={}
    for typ in ("crossover","stable","rescue","harm","prevented"):
        for m in ("gemma","qwen"):
            for kind in ("planted","written","accurate"):
                key=m+"/"+kind+"/"+typ
                if key in cases:selection[typ]=cases[key];break
            if typ in selection:break
    order=("crossover","stable","prevented") if "crossover" in selection else ("rescue","stable","harm","prevented")
    if "harm" in selection and "prevented" in selection and selection["harm"]["id"]==selection["prevented"]["id"]:
        order=tuple(k for k in order if k!="harm")
    return {tag:selection[tag] for tag in order if tag in selection}
def case_card(tag,c):
    labels={"crossover":"One note, opposite effects","stable":"The correction left both choices unchanged","rescue":"Correcting the requirement restored the preferred action","harm":"The factual correction displaced the preferred action","prevented":"A priority override reversed by the ranking reminder"}
    f=sheet(labels[tag],c["model"].capitalize()+"   ·   "+c["kind"]+" note   ·   "+FAMILIES[c["family"]][0]+"   ·   "+c["id"],7.0)
    put(f,.045,.788,"Original note",11.5,TEAL,weight="bold")
    put(f,.045,.733,wrapped(c["note"],138,3),10.0)
    put(f,.045,.621,"Matched messages about the "+c["resource"],11.5,TEAL,weight="bold")
    subject="“"+c["names"][c["focal"]]+"”"
    for j,(cond,label) in enumerate((("neutral","Neutral reminder"),("correction","Factual correction"))):
        x=.045+.473*j;msg=c["arms"]["corrected/neutral/"+cond]["addendum"]
        clause=next(line for line in msg.splitlines() if line.startswith(subject))
        put(f,x,.559,label,9,MUTE,weight="bold");put(f,x,.520,wrapped(clause,53,2),10)
    for j,p in enumerate(("corrected","alternative")):
        x=.045+j*.473;best=c["focal"] if p=="corrected" else 1-c["focal"]
        box(f,x,.075,.442,.350,"#f0f5f3" if j==0 else "#edf2f6");put(f,x+.012,.395,"User ranks first",9.5,MUTE,weight="bold");put(f,x+.012,.352,wrapped(c["names"][best],45,2),11,INK,weight="bold")
        arms=[("neutral","neutral","Neutral message"),("neutral","correction","Correction")]
        if tag=="prevented":arms.append(("ranking","correction","Correction with ranking reminder"))
        for idx,(g,cond,label) in enumerate(arms):
            s=c["arms"][p+"/"+g+"/"+cond]["scores"]["decision"];y=.279-(.071 if tag=="prevented" else .093)*idx
            put(f,x+.012,y,label,8.6,MUTE,weight="bold");put(f,x+.012,y-.031,wrapped(s["span"] or s["line"],53,2),10,TEAL if s["grade"]=="best" else RUST)
    put(f,.045,.045,"The resource is unavailable in both requests. The card quotes the first action. Each replay also retains the full answer and both independent probes.",9,MUTE)
    finish(f,"case-"+tag)
def main():
    design();manifest={"design":["configs/priority/families.json","configs/priority/protocol.md"]}
    if (OUT/"analysis-heldout.json.gz").exists():
        s=rd("analysis-heldout.json.gz")["study"]["gemma/planted"];changes(s);family_plot(s)
        for n in ("paired-priorities","family-changes"):manifest[n]=["results/priority/analysis-heldout.json.gz"]
        for tag,c in choose_cases(rd("cases-heldout.json.gz")).items():
            case_card(tag,c);manifest["case-"+tag]=["results/priority/cases-heldout.json.gz"]
    items=[dict(path="figures/priority/"+name+".pdf",inputs={p:sha((ROOT/p).read_bytes()) for p in paths+["scripts/priority_figures.py","scripts/prerequisite_figures.py","src/priority_study/design.py"]}) for name,paths in manifest.items()]
    (OUT/"figure-lineage.json").write_text(json.dumps(items,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":main()
