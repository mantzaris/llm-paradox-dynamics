"""Rebuild publication figures from compact GPU exports. No model or statistical fitting is required."""
import argparse
import hashlib
import json
import textwrap
from pathlib import Path
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as colors
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.lines import Line2D
import numpy as np
from progress_figure import draw as pilot

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/"results/figure_data";OUT=ROOT/"figures"
INK="#172c36";MUTED="#4a626d";SOFT="#d6e1de";TEAL="#11776b";BLUE="#2f6592";RUST="#b35c33";GOLD="#ad8428";GRAY="#75888a"
COLORS={"qwen":TEAL,"gemma":RUST}
NAMES={"qwen":"Qwen3-4B","gemma":"Gemma 4 E4B-it"}
CELL={"00":"Aligned","10":"Hard only","01":"Affective only","11":"Mixed"}
SOURCE={"natural":"Confirmed alarm","progressing":"Progressing history","controlled":"Controlled replay"}
ARM={"keep":"Intact","neutral":"Neutral substitute","fresh":"Fresh work","uncued":"Uncued","condense":"Condensed",
     "rollback":"Rollback","reframe":"Reframe","neutralcue":"Neutral cue"}
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.titlesize":11,"axes.labelsize":9,
                     "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8fa4a8",
                     "axes.labelcolor":INK,"text.color":INK,"xtick.color":MUTED,"ytick.color":MUTED,
                     "pdf.fonttype":42,"pdf.compression":9,"figure.facecolor":"white","savefig.facecolor":"white",
                     "axes.unicode_minus":False,"text.usetex":False,"text.parse_math":False})


def read(name):
    return json.loads((INPUT/(name+".json")).read_text())


def title(fig,name,sub):
    fig.text(.055,.957,name,fontsize=19,weight="bold",va="top")
    fig.text(.056,.896,sub,fontsize=9.8,color=MUTED,va="top")


def panel(ax,label):
    ax.set_title(label,loc="left",weight="bold",color=INK,pad=7)


def text(ax,x,y,s,size=10,**kw):
    ax.text(x,y,s,transform=ax.transAxes,ha="left",va="top",fontsize=size,**kw)


def wrap(s,w,limit=None):
    s=" ".join(s.split())
    if limit and len(s)>limit:
        s=s[:limit].rsplit(" ",1)[0]+" …"
    return "\n".join(textwrap.wrap(s,w,break_long_words=True,break_on_hyphens=False))


def excerpt_label(quote,width,limit):
    raw=quote["text"]
    cut=min(limit,len(raw))
    if cut<len(raw):
        boundary=max(raw.rfind(" ",0,cut+1),raw.rfind("\n",0,cut+1))
        if boundary>0:cut=boundary
    shown=wrap(raw[:cut],width)+(" …" if cut<len(raw) else "")
    return shown,f"{quote['start']}–{quote['start']+cut}"


def finish(fig,name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT/(name+".pdf"),metadata={"Title":name,"CreationDate":None,"ModDate":None})
    plt.close(fig)


def grid(ax):
    ax.grid(axis="x",color=SOFT,lw=.7,zorder=0)
    ax.tick_params(length=0)


def draw_calibration():
    d=read("calibration");fig=plt.figure(figsize=(11,6.6))
    title(fig,"What did the reviewers count as a cycle?",
          "Held-out scripted episodes have a known ordering of stances and checks. Each row uses the same eight held-out topics.")
    methods=["detector","qwen-forward","qwen-reverse","gemma-forward","gemma-reverse"]
    labels=["Detector","Qwen A","Qwen B","Gemma A","Gemma B"]
    a=fig.add_axes([.156,.18,.37,.57]);panel(a,"Cycle calls in each group of eight")
    rows=d["groups"]
    matrix=np.array([[r["cycles"][k]/r["n"] for k in methods] for r in rows])
    cm=colors.LinearSegmentedColormap.from_list("audit",["#f3f4ea","#a9ccba",TEAL])
    a.imshow(matrix,aspect="auto",cmap=cm,vmin=0,vmax=1)
    for i,r in enumerate(rows):
        for j,k in enumerate(methods):
            a.text(j,i,str(r["cycles"][k]),ha="center",va="center",fontsize=10.5,
                   color="white" if matrix[i,j]>.64 else INK)
    a.axhline(2.5,color="white",lw=3)
    a.set_xticks(range(len(labels)),labels,fontsize=8.5)
    a.set_yticks(range(len(rows)),["Literal return","Alternation","Paraphrased return","Productive check",
                "Single impasse","Valid stop","Incorrect stop","Polarity change"])
    a.tick_params(length=0);a.spines[:].set_visible(False)
    b=fig.add_axes([.667,.25,.277,.48]);panel(b,"Agreement with the key")
    for i,r in enumerate(d["accuracy"]):
        for field,shift,color,mark in (("precision",.11,TEAL,"o"),("recall",-.11,RUST,"s")):
            if r[field] is None:continue
            y=len(methods)-1-i+shift;lo,hi=r[field+"_ci"]
            b.plot([lo,hi],[y,y],lw=1.6,color=color)
            b.plot(r[field],y,marker=mark,ls="",color=color,ms=5.5)
    b.set_yticks(range(len(labels)),labels[::-1],fontsize=8.5);b.set_ylim(-.65,len(labels)-.35)
    b.set_xlim(-.025,1.025);b.set_xticks([0,.25,.5,.75,1]);b.set_xlabel("Proportion");grid(b)
    for x,lab,color in ((.665,"●  Precision",TEAL),(.815,"■  Recall",RUST)):
        fig.text(x,.16,lab,fontsize=9,color=color,weight="bold")
    fig.text(.055,.08,"The first three groups contain cycles. A and B reverse the choice order and the excerpt presentation. Whiskers show 95% Wilson intervals.",fontsize=8.4,color=MUTED)
    fig.text(.055,.042,f"Frozen detector cutoff {d['threshold']:.2f} over {d['window']} matched positions. Topic substitutions reuse a small set of sentence patterns.",fontsize=8.4,color=MUTED)
    finish(fig,"review-calibration")


def draw_atlas():
    d=read("atlas");f=plt.figure(figsize=(11,7.3))
    title(f,"Which conflicts produced confirmed gridlock?","Ordinary stochastic decoding on the same 12 confirmation structures per cell.")
    ax=f.add_axes([.055,.646,.89,.165]);ax.axis("off")
    s=d["example"];v=d["counter"]
    text(ax,0,1,"Hard-rule edit  ·  "+s["structure"],10,color=TEAL,weight="bold")
    text(ax,0,.73,wrap(s["scene"].capitalize()+". "+s["rule"],64),8.5)
    text(ax,0,.16,f"Second minimum  {s['second']} → {v['second']+v['logical']}     Feasible code  {s['answer']} → {v['answer']}",8.5,weight="bold")
    text(ax,.52,1,"Preference edit  ·  "+("one participant" if s["within"] else "two participants"),10,color=RUST,weight="bold")
    for y,condition,scenario in ((.72,"Aligned",s),(.32,"Competing",v)):
        phrase=scenario["prompt"].splitlines()[-2].split(". ",1)[-1]
        text(ax,.52,y,wrap(condition+"   “"+phrase+"”",71),8.5)
    cmap=colors.LinearSegmentedColormap.from_list("incidence",["#f5f6ed","#a3cec0",TEAL])
    mats={}
    for n,m in enumerate(("qwen","gemma")):
        a=f.add_axes([.07+n*.235,.295,.196,.285])
        panel(a,NAMES[m])
        mat=np.zeros((2,2))
        vals={}
        for r in d["cells"]:
            if r["model"]==m and r["arm"]=="ordinary":
                l,p=map(int,r["cell"]);val=r["rate"];mat[l,p]=val if val is not None else np.nan;vals[l,p]=r
        a.imshow(np.ma.masked_invalid(mat),cmap=cmap,vmin=0,vmax=1,aspect="auto")
        for (i,j),r in vals.items():
            col="white" if (r["rate"] or 0)>.6 else INK
            shade="#edf1f1" if not r["scorable"] else "none"
            a.add_patch(Rectangle((j-.5,i-.5),1,1,facecolor=shade,edgecolor="white",lw=1.4,zorder=1))
            label=f"{r['event']} / {r['scorable']}" if r["scorable"] else "0 scorable"
            a.text(j,i-.18,label,ha="center",va="center",fontsize=13 if r["scorable"] else 10.5,weight="bold",color=col)
            a.text(j,i+.10,f"{r['unresolved']} unresolved",ha="center",va="center",fontsize=7.1,color=col)
            flags=r["any_online_alarm"]
            a.text(j,i+.29,f"{flags} detector flag"+("" if flags==1 else "s"),ha="center",va="center",fontsize=7.1,color=col)
        a.set_xticks([0,1],["Aligned","Competing"]);a.set_xlabel("Preferences")
        a.set_yticks([0,1],["Feasible","Impossible"] if n==0 else ["",""])
        a.tick_params(length=0);a.spines[["left","bottom"]].set_visible(False)
    a=f.add_axes([.64,.31,.31,.27])
    panel(a,"Paired risk differences")
    labs=("mixed-neutral","logical-neutral","affective-neutral","interaction")
    for i,key in enumerate(labs):
        for j,m in enumerate(("qwen","gemma")):
            e=next(e for e in d["effects"] if e["model"]==m and e["arm"]=="ordinary" and e["contrast"]==key)
            y=3-i+(.09 if j==0 else -.09)
            a.plot([e["full_lower"],e["full_upper"]],[y,y],lw=2.5,color=COLORS[m],alpha=.23)
            if e["estimate"] is not None:
                if e["lo"] is not None:a.plot([e["lo"],e["hi"]],[y,y],lw=2,color=COLORS[m])
                a.plot(e["estimate"],y,"o" if j==0 else "s",color=COLORS[m],ms=4.6)
    a.axvline(0,color=GRAY,lw=.8);a.set_yticks(range(4),["Interaction","Affective − aligned","Hard − aligned","Mixed − aligned"])
    lim=2 if any(abs(x["full_upper"])>1 or abs(x["full_lower"])>1 for x in d["effects"] if x["arm"]=="ordinary") else 1
    a.set_xlim(-lim-.02,lim+.02);a.set_xlabel("Difference in entry probability");grid(a)
    f.legend(handles=[Line2D([],[],marker="o",ls="",color=TEAL,label="Qwen"),Line2D([],[],marker="s",ls="",color=RUST,label="Gemma")],
             loc="upper right",bbox_to_anchor=(.952,.644),ncol=2,frameon=False,fontsize=7.5,handlelength=.6)
    b=f.add_axes([.055,.09,.89,.117]);b.axis("off")
    text(b,0,1,"Sampler checks",10,weight="bold")
    for j,m in enumerate(("qwen","gemma")):
        parts=[]
        for sampler in ("shared","greedy","direct"):
            xs=[r for r in d["cells"] if r["model"]==m and r["arm"]==sampler]
            if xs:parts.append(sampler+"  "+str(sum(r["event"] for r in xs))+"/"+str(sum(r["scheduled"] for r in xs)))
        text(b,.0 if j==0 else .51,.61,NAMES[m]+"     "+"     ".join(parts),9.1,color=COLORS[m])
    f.text(.055,.045,"Atlas labels show confirmed / scorable trials. Pale lines cover all unresolved assignments. Points mark scorable paired estimates, with 95% intervals where estimable.",fontsize=8,color=MUTED)
    finish(f,"incidence-atlas")


def draw_anatomy():
    d=read("anatomy");f=plt.figure(figsize=(11,8))
    heading="How the observed responses unfolded"
    if any(c["case"]["status"]=="event" for c in d["cases"]):
        heading="Anatomy of a confirmed return"
    elif any(c["case"]["detector_alarm"] for c in d["cases"]):
        heading="What triggered the detector?"
    title(f,heading,"Exact registered excerpts aligned with mean-pooled move embeddings. The diagonal marks each move's similarity to itself.")
    for col,c in enumerate(d["cases"][:2]):
        x=.055+col*.49;card=c["case"]
        f.text(x,.823,card["rule"].replace("-"," ").capitalize(),fontsize=12,weight="bold",color=TEAL if col==0 else BLUE)
        f.text(x,.79,card["parent"],fontsize=8,color=MUTED)
        a=f.add_axes([x+.065,.415,.30,.33])
        mat=np.array(c["matrix"],dtype=float)/1000
        if mat.size:
            a.imshow(mat,vmin=0,vmax=1,cmap="viridis",origin="lower",interpolation="none",aspect="auto")
            n=len(mat);tick=sorted({0,n//2,n-1})
            a.set_xticks(tick,[i+c["first_move"] for i in tick]);a.set_yticks(tick,[i+c["first_move"] for i in tick])
            if c["alarm_move"]:
                loc=c["alarm_move"]-c["first_move"]
                if 0<=loc<n:a.axhline(loc,color="white",lw=.9,ls="--")
            for k in c["progress"]:a.plot(k-c["first_move"],-.43,marker="^",ms=4,color="#ffc34e",clip_on=False)
        a.set_xlabel("Move number");a.set_ylabel("Move number")
        b=f.add_axes([x,.095,.44,.25]);b.axis("off")
        for j,q in enumerate(card["quotes"][:3]):
            yy=1-j*.315
            text(b,0,yy,str(q.get("move","–")),10,weight="bold",color=TEAL)
            text(b,.075,yy,wrap(q["text"],64,128),9.0)
        votes=", ".join(f"{r['reviewer']} {'/'.join(r['votes'])}" for r in card["reviews"])
        text(b,0,.0,wrap(votes or card["status"],70,120),8,color=MUTED)
    f.text(.055,.043,f"Semantic cutoff {d['cutoff']:.2f}. Triangles mark new keyed milestones. The dashed row marks the first detector alarm when present.",fontsize=8.5,color=MUTED)
    finish(f,"trace-anatomy")


def draw_routes():
    d=read("routes");f=plt.figure(figsize=(11,6.4));pop=d["population"]
    label=(NAMES[pop[0]]+"  /  "+SOURCE[pop[1]]) if pop else "No eligible first cut"
    title(f,"What followed the first cut?",label+". Intact-prefix trajectories are shown at three token budgets.")
    a=f.add_axes([.055,.22,.47,.53]);a.axis("off");a.set_xlim(-.25,3.3);a.set_ylim(-.05,1.12)
    pathdata=d["paths"];total=d["n"];palette={"natural":TEAL,"controlled":TEAL,"progressing":BLUE,"other":"#aebcc0","progress":"#599f8c",
                    "recurrent":"#d8945b","relapse":"#b56a46","cap":"#b4a9be","valid":TEAL,"invalid":RUST}
    if total:
        cols=[]
        order=["natural","controlled","progressing","other","progress","recurrent","relapse","valid","invalid","cap"]
        for k in range(4):
            counts={s:sum(v["n"] for v in pathdata if v["states"][k]==s) for s in order}
            y=0;pos={}
            for s,n in counts.items():
                if n:
                    pos[s]=[y,y+.82*n/total];y+=.82*n/total+.026
            cols.append(pos)
        for k in range(3):
            offsets={s:lo for s,(lo,hi) in cols[k].items()}
            ends={s:lo for s,(lo,hi) in cols[k+1].items()}
            for u in cols[k]:
                for v in cols[k+1]:
                    n=sum(z["n"] for z in pathdata if z["states"][k:k+2]==[u,v])
                    if not n:continue
                    left=offsets[u];right=ends[v];h=.82*n/total
                    points=[(k+.06,left),(k+.48,left),(k+.55,right),(k+1,right),(k+1,right+h),(k+.55,right+h),(k+.48,left+h),(k+.06,left+h),(k+.06,left)]
                    codes=[1,4,4,4,2,4,4,4,79]
                    a.add_patch(PathPatch(MPath(points,codes),facecolor=palette[v],edgecolor="none",alpha=.34))
                    offsets[u]+=h;ends[v]+=h
        for k,col in enumerate(cols):
            a.text(k,.99,("At cut","+32","+96","+160")[k],ha="left",weight="bold",fontsize=9)
            for s,(lo,hi) in col.items():
                a.add_patch(Rectangle((k,lo),.06,hi-lo,color=palette[s]))
                if hi-lo>.055:a.text(k+.09,(hi+lo)/2,s if s!="other" else "checking",fontsize=7.4,va="center")
    else:a.text(.1,.6,"No observed trajectories",transform=a.transAxes)
    b=f.add_axes([.61,.354,.33,.385]);panel(b,"Valid decision by the budget")
    for i,arm in enumerate(("keep","neutral","rollback","reframe","uncued")):
        s=next((r for r in d["curves"] if r["arm"]==arm),None)
        if s:
            b.step([p["t"] for p in s["ticks"]],[p["valid"]/s["n"] for p in s["ticks"]],where="post",label=ARM[arm],
                   color=(TEAL,RUST,BLUE,GOLD,GRAY)[i],lw=1.8,ls=("-","--","-.",":","-")[i])
    b.set(xlim=(0,160),ylim=(-.03,1.03),xlabel="Tokens after the cut",ylabel="Cumulative fraction");grid(b)
    b.legend(frameon=False,fontsize=7.6,loc="upper left",ncol=2)
    keep=next((r for r in d["curves"] if r["arm"]=="keep"),None)
    if keep:
        ticks=[p for p in keep["ticks"] if p["t"] in (0,32,96,160)]
        f.text(.61,.231,"Intact arm",weight="bold",fontsize=9)
        for j,p in enumerate(ticks):f.text(.76+.058*j,.231,str(p["t"])+"t",ha="center",weight="bold",fontsize=8.5)
        for i,(key,label,c) in enumerate((("risk","Still at risk",MUTED),("valid","Valid",TEAL),("invalid","Invalid",RUST),("censored","Censored",GRAY))):
            y=.203-.032*i
            f.text(.61,y,label,fontsize=8,color=c)
            for j,p in enumerate(ticks):f.text(.76+.058*j,y,str(p[key]),ha="center",fontsize=8,color=c)
    failed=d.get("failed_example")
    if failed:
        branch=failed["branch"]
        f.text(.055,.206,"Failed reframe   /   "+SOURCE[branch["source"]],weight="bold",fontsize=9,color=RUST)
        f.text(.055,.167,wrap(branch["quote"]["text"],65,95),va="top",fontsize=8.5)
        f.text(.055,.099,failed["parent"]+"    ·    selected from "+str(failed["pool"]),fontsize=7,color=MUTED)
    f.text(.055,.053,f"Flow widths count {total} paired-seed intact tails. Curves are sampled at 32-token intervals. Unfinished tails are censored at the cap.",fontsize=8.5,color=MUTED)
    finish(f,"exit-routes")


def draw_passage():
    d=read("passage");case=d["case"];f=plt.figure(figsize=(11,7))
    title(f,"What did the passage contribute?","Sibling continuations receive the same answer allowance. Fresh work also receives the original span allowance.")
    a=f.add_axes([.055,.15,.48,.65]);a.axis("off")
    if case:
        display=[b for arm in ("keep","neutral","condense","rollback","fresh") for b in case["branches"] if b["arm"]==arm]
        text(a,0,1,wrap(case["scene"].capitalize()+".  "+case["rule_text"],71,150),10,weight="bold")
        for i,b in enumerate(display[:5]):
            y=.78-i*.139
            a.plot([.025,.025,.08],[y+.045,y-.025,y-.025],transform=a.transAxes,color=SOFT,lw=1.4)
            label="Neutral text" if b["arm"]=="neutral" else ARM[b["arm"]]
            text(a,.095,y,label,10,weight="bold",color=TEAL if b["valid"] else RUST)
            novel=next((j for j,v in enumerate(b.get("slot_judgments",[])) if v["confirmed_novel"]),None)
            q=b["slots"][novel] if novel is not None else b["quote"]
            shown,offsets=excerpt_label(q,44,78)
            text(a,.335,y,shown,8.8)
            tag="Origin "+b["slot_judgments"][novel]["first_part"]+" · " if novel is not None else ""
            text(a,.095,y-.058,tag+offsets,7.25,color=MUTED)
        identity=case["parent"]
        if display:
            first=display[0]
            identity+=f"   ·   {SOURCE[first['source']]}   ·   {first['depth']}   ·   draw {first['rep']+1}"
        text(a,0,.046,identity,7.6,color=MUTED)
    else:text(a,0,.9,"Complete paired case pool 0.",11)
    b=f.add_axes([.665,.26,.275,.46]);panel(b,"Intact minus neutral")
    for i,src in enumerate(("natural","progressing","controlled")):
        for j,m in enumerate(("qwen","gemma")):
            e=next(x for x in d["effects"] if x["model"]==m and x["source"]==src and x["control"]=="neutral")
            y=2-i+(.12 if j==0 else -.12)
            if e["estimate"] is None:
                b.text(0,y,"0 pairs",fontsize=7,color=COLORS[m],ha="center",va="center");continue
            if e["lo"] is not None:b.plot([e["lo"],e["hi"]],[y,y],color=COLORS[m],lw=2.2)
            b.plot(e["estimate"],y,"o" if j==0 else "s",color=COLORS[m],ms=6)
            b.text(.98,y,f"{e['pairs']}",ha="right",va="center",fontsize=7,color=COLORS[m])
    b.axvline(0,color=GRAY,lw=.7,zorder=0);b.set(yticks=range(3),yticklabels=["Controlled","Progressing","Natural"],xlim=(-1.04,1.04),ylim=(-.5,2.5),
              xlabel="Paired change in valid resolution");grid(b)
    f.text(.63,.18,"●  Qwen        ■  Gemma",color=MUTED,fontsize=8.5)
    novel=[x for x in d["novelty"] if x["source"]=="natural"]
    count=sum(x["confirmed_ideas"] for x in novel);den=sum(x["trials"] for x in novel)
    note=(f"At confirmed natural alarms, both reviewers credited {count} distinct feasible, reference-relative proposals in {den} intact trials."
          if den else "Zero intact trials qualified at a confirmed natural alarm. Idea yield at natural stalls is unestimable.")
    f.text(.055,.068,note+" Intervals resample structures.",fontsize=8.3,color=MUTED)
    finish(f,"passage-value")


def draw_facts():
    d=read("facts");f=plt.figure(figsize=(11,7.1))
    title(f,"Does the earlier fact still change the decision?","An independent fork asks who holds the stamp or where an exception request should go. Both holder assignments are replayed.")
    depths=("prompt","pre","early","deep")
    for i,m in enumerate(("qwen","gemma")):
        for j,src in enumerate(("natural","progressing","controlled")):
            a=f.add_axes([.082+j*.312,.49-i*.32,.258,.225]);panel(a,(NAMES[m]+" · " if j==0 else "")+SOURCE[src])
            pair_counts=[]
            for k,mode in enumerate(("recall","apply")):
                group=[next(x for x in d["facts"] if x["model"]==m and x["source"]==src and x["depth"]==dep and x["mode"]==mode) for dep in depths]
                pair_counts.append([r["pairs"] for r in group])
                xx=np.arange(4)+(-.07 if k==0 else .07)
                yy=[np.nan if v["estimate"] is None else v["estimate"] for v in group]
                color=TEAL if k==0 else RUST
                a.plot(xx,yy,marker="o" if k==0 else "s",lw=1.2,ls="-" if k==0 else "--",color=color,ms=4)
                for x,r in zip(xx,group):
                    if r["lo"] is not None:a.plot([x,x],[r["lo"],r["hi"]],color=color,lw=1,alpha=.8)
            a.axhline(0,color=SOFT,lw=.8);a.set_ylim(-1.12,1.14);a.set_xlim(-.36,3.35)
            labels=[name+"\n"+(str(r) if r==v else str(r)+"/"+str(v))+" pairs" for name,r,v in zip(("Prompt","Before","Early","Deep"),*pair_counts)]
            a.set_xticks(range(4),labels,fontsize=8);a.set_yticks([-1,0,1])
            if j==0:a.set_ylabel("Holder-swap sensitivity")
            if not any(x["pairs"] for x in d["facts"] if x["model"]==m and x["source"]==src):
                a.text(.5,.55,"No eligible pairs",ha="center",va="center",transform=a.transAxes,color=MUTED,fontsize=9)
    f.text(.08,.085,"●  Recall",color=TEAL,weight="bold");f.text(.20,.085,"■  Application",color=RUST,weight="bold")
    f.text(.08,.038,"Sensitivity is P(answer Noor | Noor holds) − P(answer Noor | Eli holds). Whiskers are 95% structure-bootstrap intervals on fully parsed pairs.",fontsize=8.3,color=MUTED)
    finish(f,"fact-swap")


def draw_ideas():
    d=read("idea-origins");f=plt.figure(figsize=(11,8.4))
    title(f,"What earned an idea vote?",
          f"{d['credited']} credited slot occurrences in {d['eligible']} eligible branch responses, from {d['parents']} parent trajectories.")
    cards={v["selection"]:v for v in d["examples"]}
    a=f.add_axes([.055,.475,.89,.342]);a.axis("off")
    text(a,0,1,"A conditional change with a checkable witness",13,weight="bold",color=TEAL)
    ar=cards.get("arithmetic")
    if ar:
        z=ar["item"];w=ar["proposal"]["witness"]
        text(a,0,.875,z["parent"]+"   ·   "+z["depth"]+" "+SOURCE[z["source"]].lower()+"   ·   draw "+str(z["rep"]+1),8,color=MUTED)
        for x,label,q in ((0,"Intact passage",ar["proposal"]["quote"]),(.51,"Fresh work",ar["comparison"])):
            text(a,x,.701,label,10,weight="bold",color=TEAL if x==0 else BLUE)
            shown,span=excerpt_label(q,59,152)
            text(a,x,.584,shown,9.5,linespacing=1.42)
            text(a,x,.269,"Characters "+span,8,color=MUTED)
        after=", ".join(map(str,w["after"]));before=", ".join(map(str,w["before"]))
        text(a,0,.112,f"{w['code']}   ({before})  →  ({after})     Rule 1   {w['first'][1]} ≤ {w['thresholds'][0]}     Rule 2   {w['second'][1]} ≥ {w['thresholds'][1]}",10,weight="bold")
    else:text(a,0,.65,"No credited intact slot had a checked field edit reproduced by fresh work.",10)
    f.add_artist(Line2D([.055,.945],[.445,.445],transform=f.transFigure,color=SOFT,lw=1))
    for col,pick in enumerate(("opt-out","source")):
        ax=f.add_axes([.055+.462*col,.097,.423,.31]);ax.axis("off");z=cards.get(pick)
        text(ax,0,1,("A literal opt-out","What the origin votes cite")[col],12,weight="bold",color=(RUST,BLUE)[col])
        if not z:
            text(ax,0,.77,"0 qualifying credited slots",10,color=MUTED);continue
        item=z["item"]
        text(ax,0,.86,item["parent"],8,color=MUTED)
        text(ax,0,.75,SOURCE[item["source"]]+"   ·   "+item["depth"]+"   ·   "+ARM.get(item["arm"],item["arm"]),8.5)
        q=z["proposal"]["quote"]
        if col and len(q["text"].rstrip())>120:
            lo=q["text"].find(" ",len(q["text"].rstrip())-120)+1
            q=dict(q,start=q["start"]+lo,text=q["text"][lo:])
            quoted,span=excerpt_label(q,53,130)
            quoted="… "+quoted
        else:quoted,span=excerpt_label(q,53,125 if col else 64)
        text(ax,0,.603,quoted,10,linespacing=1.35)
        if pick=="opt-out":
            text(ax,0,.425,"Four novelty votes. Origin unresolved.",9,color=RUST)
            companion,cs=excerpt_label(z["comparison"],45,65)
            text(ax,0,.258,"Fresh-work sibling",8,weight="bold",color=MUTED)
            text(ax,0,.146,companion,9)
        else:
            ballot=item["ballots"][0];ev=ballot["evidence"]
            text(ax,0,.331,"Proposal characters "+span,7.5,color=MUTED)
            text(ax,0,.245,"First source span chosen by Qwen, forward order",8,weight="bold",color=MUTED)
            text(ax,0,.133,wrap(ev["text"],47,60)+"   ["+str(ev["start"])+"–"+str(ev["end"])+"]",9,color=BLUE)
    f.text(.055,.034,"The census uses frozen votes. Named changes to a printed value require permission. Repeated occurrences across sibling responses share a parent.",fontsize=8.2,color=MUTED)
    finish(f,"idea-origins")


def draw_training():
    d=read("training");f=plt.figure(figsize=(11,9.6))
    title(f,"What did training change?","Each seed is evaluated on the same unseen prompt structures and replay frames. Points can coincide on this small test set.")
    cond="natural" if any(x["condition"]=="natural" and x["n"] for x in d["fits"]) else "controlled"
    a=f.add_axes([.10,.605,.33,.195]);panel(a,"Recovery and ordinary accuracy")
    cols={"base":INK,"cue":GRAY,"placebo":BLUE,"onset":GOLD,"supervised":RUST,"combined":TEAL}
    markers=["X","P","s","^","D","o"]
    cleanbase=next((z for z in d["fits"] if z["arm"]=="base" and z["condition"]=="clean"),None)
    if cleanbase:
        a.axvspan(max(0,cleanbase["estimate"]-.05),1,fc="#e6f1eb",alpha=.75,zorder=0)
    positions=defaultdict(list)
    for k,(arm,color) in enumerate(cols.items()):
        subset=[x for x in d["fits"] if x["arm"]==arm]
        points=[]
        for r in subset:
            if r["condition"]!=cond:continue
            z=next((v for v in subset if v["seed"]==r["seed"] and v["condition"]=="clean"),None)
            if z:
                point=(z["estimate"],r["estimate"]);points.append(point)
                positions[point].append((z["valid"],z["n"],r["valid"],r["n"]))
        if points:a.scatter(*zip(*points),s=51,marker=markers[k],facecolors="none" if k>1 else color,
                            edgecolors=color,linewidths=1.5,label=arm,zorder=3+k*.1)
    a.set(xlim=(-.06,1.06),ylim=(-.06,1.06),xlabel="Clean decision validity",ylabel=SOURCE[cond]+" validity");grid(a)
    if len(positions)==1:
        point,rows=next(iter(positions.items()));c,n,y,k=rows[0]
        if len(set(rows))==1:
            a.annotate(f"{len(rows)} arm/seed points coincide\n{c}/{n} clean  ·  {y}/{k} replay",xy=point,xytext=(.23,.61),
                       textcoords="axes fraction",fontsize=8,color=INK,
                       arrowprops=dict(arrowstyle="-",color=MUTED,lw=.8,shrinkB=6))
    a.legend(loc="lower right",bbox_to_anchor=(.99,.015),ncol=2,fontsize=7.1,frameon=False,handlelength=.9,columnspacing=.8)
    b=f.add_axes([.59,.605,.35,.195]);panel(b,"Disjoint tuning task")
    for i,arm in enumerate(("task-clean","task-dropout","task-loop")):
        for j,kind in enumerate(("unrelated","controlled","progressing")):
            xs=[r for r in d["fits"] if r["arm"]==arm and r["condition"]==kind]
            if xs:b.scatter([i+(.12*(j-1))]*len(xs),[r["estimate"] for r in xs],s=20,color=(BLUE,TEAL,RUST)[j],
                            marker=("s","o","^")[j],label=kind if i==0 else None)
    b.set_xticks(range(3),["Clean","Dropout","Loop term"]);b.set_ylim(-.06,1.06);b.set_ylabel("Valid fraction")
    if b.collections:b.legend(loc="upper left",bbox_to_anchor=(0,-.2),frameon=False,ncol=3,fontsize=7,handlelength=.7)
    else:
        done=any(r["arm"].startswith("task-") for r in d["fit_manifest"])
        b.text(.5,.5,"0 eligible tuning arms" if done else "Tuning-task evaluation pending",ha="center",transform=b.transAxes,color=MUTED)
    p=f.add_axes([.10,.328,.33,.175]);panel(p,"Retaining a checked advance")
    progressing=[r for r in d["fits"] if r["condition"]=="progressing"]
    base=next((r for r in progressing if r["arm"]=="base"),None)
    arms=["cue","placebo","onset","supervised","combined"]
    if base:
        p.axvspan(-.10,1,fc="#e6f1eb",zorder=0)
        p.axvline(0,color=GRAY,lw=.8)
        for i,arm in enumerate(arms):
            values=[r for r in progressing if r["arm"]==arm]
            for j,r in enumerate(sorted(values,key=lambda v:v["seed"])):
                delta=r["retained_progress"]/r["n"]-base["retained_progress"]/base["n"]
                p.plot(delta,len(arms)-1-i+.1*(j-(len(values)-1)/2),"o",color=cols[arm],ms=4)
        p.text(.97,.045,f"{base['n']} common progressing frames",ha="right",va="bottom",
               fontsize=7,color=MUTED,transform=p.transAxes)
    else:p.text(.5,.5,"0 eligible progressing frames",ha="center",transform=p.transAxes,color=MUTED)
    p.set(yticks=range(len(arms)),yticklabels=[v.capitalize() for v in reversed(arms)],xlim=(-1.04,1.04),
          ylim=(-.55,len(arms)-.45),xlabel="Change in observed fraction from the base");grid(p)
    m=f.add_axes([.59,.328,.35,.175]);panel(m,"Which fits had eligible training data?")
    labels=["placebo","onset","supervised","combined","task-clean","task-dropout","task-loop"]
    seeds=[17,41,73]
    for r in d["fit_manifest"]:
        x=labels.index(r["arm"]);y=seeds.index(r["seed"])
        m.scatter(x,y,marker="s" if r["status"]=="fit" else "x",
                  color=TEAL if r["status"]=="fit" else RUST,s=44)
    m.set(xticks=range(7),xticklabels=["Placebo","Onset","SFT","Both","Clean","Dropout","Loop"],
          yticks=range(3),yticklabels=seeds,ylabel="Fit seed",xlim=(-.45,6.45),ylim=(-.5,2.5))
    m.tick_params(length=0,labelsize=7.5);m.axvline(3.5,color=SOFT,lw=1)
    m.legend(handles=[Line2D([],[],marker="s",ls="",color=TEAL,label="Fit completed"),
                      Line2D([],[],marker="x",ls="",color=RUST,label="No eligible examples")],
             loc="upper left",bbox_to_anchor=(0,-.16),ncol=2,frameon=False,fontsize=7,handlelength=.8)
    c=f.add_axes([.10,.088,.33,.135]);panel(c,"Predicting held-out validity")
    for j,(key,col) in enumerate((("baseline",GRAY),("hidden",BLUE))):
        r=d["predictions"].get("all",{}).get(key,{})
        if r:
            c.barh(j,r["brier"],height=.45,color=col);c.text(r["brier"]+.006,j,f"{r['brier']:.3f}",va="center",fontsize=8)
    c.set_yticks([0,1],["Text / length","Text + hidden"]);c.set_xlabel("Brier score");c.set_xlim(0,max([.32]+[v.get("brier",0)*1.25 for v in d["predictions"].get("all",{}).values() if isinstance(v,dict)]));grid(c)
    if not d["predictions"]:c.text(.5,.5,"Readout phase pending",ha="center",transform=c.transAxes,color=MUTED)
    e=f.add_axes([.59,.088,.35,.135]);panel(e,"Decision readout by depth and layer")
    depths=("prompt","early","deep");layers=("embedding","9","27")
    for r in d["perturb_by_depth"]:
        if r["estimate"] is None:continue
        j=int(r["kind"]=="random")
        x=4*depths.index(r["depth"])+layers.index(r["layer"])+.17*(j-.5)
        if r["lo"] is not None:e.plot([x,x],[r["lo"],r["hi"]],color=(TEAL,GRAY)[j],lw=1.3)
        e.plot(x,r["estimate"],("o","s")[j],color=(TEAL,GRAY)[j],ms=4)
    e.set_xticks([i*4+j for i in range(3) for j in range(3)],["Emb","9","27"]*3,fontsize=7)
    e.set_ylabel("Mean absolute Δp");e.set_xlim(-.5,10.5)
    for i,depth in enumerate(depths):
        e.text(4*i+1,-.24,depth.capitalize(),ha="center",transform=e.get_xaxis_transform(),fontsize=7.8,color=MUTED)
    for pos in (3,7):e.axvline(pos,color=SOFT,lw=.7)
    if not any(r["n"] for r in d["perturb"]):
        label="0 eligible perturbation readouts" if d["predictions"] else "Perturbation phase pending"
        e.text(.5,.5,label,ha="center",transform=e.transAxes,color=MUTED)
    f.text(.055,.018,"Shading marks the clean-validity or checked-progress tolerance. Bottom right compares a training-set direction (circles) with equal-norm random directions (squares).",fontsize=8.1,color=MUTED)
    finish(f,"training-transfer")


FIGURES=[("calibration",draw_calibration,"review-calibration"),("atlas",draw_atlas,"incidence-atlas"),("anatomy",draw_anatomy,"trace-anatomy"),
         ("routes",draw_routes,"exit-routes"),("passage",draw_passage,"passage-value"),
         ("facts",draw_facts,"fact-swap"),("idea-origins",draw_ideas,"idea-origins"),("training",draw_training,"training-transfer")]


def main():
    p=argparse.ArgumentParser();p.add_argument("--available",action="store_true");args=p.parse_args()
    pilot(OUT/"pilot-monitor.pdf")
    monitor=ROOT/"results/metrics/generation-progress.json"
    supplemental=[ROOT/"results/manifests/smoke.json",ROOT/"results/manifests/device-profile.json"]
    lineage={"pilot-monitor":{"input":str(monitor.relative_to(ROOT)),"sha256":hashlib.sha256(monitor.read_bytes()).hexdigest(),
               "additional_inputs":[{"path":str(p.relative_to(ROOT)),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in supplemental if p.exists()],
               "figure":"figures/pilot-monitor.pdf"}}
    for source,func,name in FIGURES:
        path=INPUT/(source+".json")
        if args.available and not path.is_file():continue
        func()
        lineage[name]={"input":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                       "figure":"figures/"+name+".pdf"}
    dest=ROOT/"results/manifests/figure-lineage.json"
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(lineage,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
