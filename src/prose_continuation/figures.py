"""Rebuild both continuation figures and their numerical provenance."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from prose_priority.design import CUES,POSITIONS,STATES,digest,read,save
from prose_priority.figures import GRID,INK,GREEN,GOLD,RED,GRAY,PURPLE,META
from .design import RESULTS,ROOT
from .reporting import NAMES,PRIMARY,SECONDARY,cell,named_claim

DEST=ROOT/"figures/prose_continuation"

def save_figure(fig,name):
    DEST.mkdir(parents=True,exist_ok=True)
    fig.savefig(DEST/(name+".pdf"),metadata={**META,"Creator":"Qwen continuation study"})
    plt.close(fig)

def endpoints(h):
    fig=plt.figure(figsize=(10.2,5.45))
    fig.text(.035,.925,"What changed when an unscored answer could continue?",fontsize=15,weight="bold",color=INK)
    fig.text(.035,.867,"Each cue has 2,304 decisions per row. Whiskers show 95% intervals from resampling 24 whole task families.",fontsize=10,color=INK)
    left=fig.add_axes([.032,.14,.545,.61]);right=fig.add_axes([.61,.14,.355,.61],sharey=left)
    left.set_xlim(0,1);left.set_ylim(8.2,-.65);left.axis("off")
    for x,label in ((0,"Favorite"),(.385,"Limit"),(.52,"Plain"),(.765,"Learned")):
        left.text(x,1.039,label,transform=left.transAxes,fontsize=9,weight="bold",color=INK)
    right.set_title("Learned minus plain, percentage points",fontsize=9.5,color=INK,fontweight="bold",pad=12)
    right.axvline(0,color=INK,lw=1)
    right.grid(axis="x",color=GRID,lw=.65);right.set_axisbelow(True);right.set_yticks([])
    for s in right.spines.values():s.set_visible(False)
    right.tick_params(axis="x",length=0,labelsize=8.5,colors=INK)
    ci=[]
    for j,(b,p) in enumerate((b,p) for b in STATES for p in POSITIONS):
        title=("Feasible" if b=="feasible" else "Blocked")+", named "+("first" if p==POSITIONS[0] else "last")
        for i,t in enumerate(("72","256")):
            y=2.18*j+.7*i
            if i==0:left.text(0,y,title,va="center",fontsize=9,color=INK,fontweight="bold")
            tone=PURPLE if i==0 else GREEN
            left.text(.39,y,t,va="center",fontsize=9,color=tone)
            for x,c in ((.52,"plain"),(.765,"learned")):
                z=cell(h,b,p,c)[t];n=z["favorite"]
                left.text(x,y,f'{n:,} ({100*n/2304:.1f}%)',va="center",fontsize=9,color=INK)
            e=h["comparisons"][b+"/"+p+"/favorite"]["endpoints"][t]
            mean=100*e["estimate"];lo,hi=[100*x for x in e["interval"]];ci.extend([lo,hi])
            right.errorbar(mean,y,xerr=[[mean-lo],[hi-mean]],fmt="o" if i==0 else "s",color=tone,ms=5,capsize=3,lw=1.6)
        for ax in (left,right):ax.axhline(2.18*j+1.38,color=GRID,lw=.65)
    right.set_xlim(min(ci)-1.7,max(ci)+1.7)
    fig.text(.035,.055,"With a blocked favorite, choosing it is an error. The longer allowance applies to 731 registered answers.",fontsize=9,color=INK)
    save_figure(fig,"learned-and-plain-at-both-limits")

def yields(h):
    fig=plt.figure(figsize=(10,4.8))
    fig.text(.035,.923,"What did the 731 cutoff responses become?",fontsize=15,weight="bold",color=INK)
    fig.text(.035,.854,"The bar shows the share of eligible responses. The table gives the number of responses in each outcome.",fontsize=9.6,color=INK)
    ax=fig.add_axes([.205,.22,.36,.53]);nums=fig.add_axes([.594,.22,.39,.53],sharey=ax)
    ax.set_xlim(0,100);ax.set_ylim(4.5,-.65);ax.set_axisbelow(True);ax.grid(axis="x",color=GRID,lw=.65)
    ax.set_xticks([0,25,50,75,100],[f"{v}%" for v in (0,25,50,75,100)])
    nums.set_xlim(0,1);nums.axis("off");ax.tick_params(length=0,labelsize=9,colors=INK)
    for spine in ax.spines.values():spine.set_visible(False)
    columns=((.02,"Best"),(.26,"Lower"),(.52,"Impossible"),(.82,"Unresolved"))
    for x,label in columns:nums.text(x,1.04,label,transform=nums.transAxes,fontsize=9,weight="bold",color=INK,ha="center")
    allvals=[];labels=[]
    for j,c in enumerate((*CUES,"all")):
        if c=="all":v=[sum(col) for col in zip(*allvals)]
        else:
            row=h["by_cue"][c]["new"]
            v=[row["best"],row["lower"],row["impossible"],row["no explicit choice"]+row["ambiguous"]];allvals.append(v)
        n=sum(v);labels.append((NAMES.get(c,"All four cues"))+f"  (n={n})")
        start=0
        for count,col,(x,label) in zip(v,(GREEN,GOLD,RED,GRAY),columns):
            share=100*count/n
            ax.barh(j,share,left=start,height=.52,color=col)
            nums.text(x,j,str(count),ha="center",va="center",fontsize=10,color=INK,fontweight="bold" if c=="all" else "normal")
            start+=share
    ax.set_yticks(range(5),labels)
    fig.legend(handles=[Patch(color=c,label=s) for c,s in zip((GREEN,GOLD,RED,GRAY),("Best feasible","Lower feasible","Impossible","Unresolved"))],
               loc="center",bbox_to_anchor=(.53,.075),ncol=4,frameon=False,fontsize=9.5)
    save_figure(fig,"outcomes-of-731-continuations")

def build():
    h=read(RESULTS/"summary.json");endpoints(h);yields(h)
    for filename,key in (("primary-gap.json",PRIMARY),("blocked-last.json",SECONDARY)):
        save(RESULTS/filename,named_claim(h,key))
    inputs=[RESULTS/"summary.json",ROOT/"src/prose_continuation/figures.py",ROOT/"src/prose_continuation/reporting.py",
            ROOT/"src/prose_priority/figures.py"]
    meta={}
    for p in sorted(DEST.glob("*.pdf")):
        meta[str(p.relative_to(ROOT))]=dict(sha256=digest(p.read_bytes()),inputs={str(x.relative_to(ROOT)):digest(x.read_bytes()) for x in inputs})
    save(RESULTS/"figure-lineage.json",meta)
if __name__=="__main__":build()
