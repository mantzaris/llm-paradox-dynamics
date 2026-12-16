"""Draw the two prose confirmation figures from the published GPU tables."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
from .design import CUES,POSITIONS,RESULTS,ROOT,STATES,digest,read,save,scenarios

DEST=ROOT/"figures/prose_priority"
INK="#203747";GRID="#d6dfe2";GREEN="#177366";RED="#b9442e";GOLD="#dfb775";GRAY="#aeb9c0";PURPLE="#745394"
NAMES={"none":"No cue","plain":"Plain instruction","learned":"Learned cue","random":"Random vectors"}
TITLES={"feasible":"Favorite feasible","blocked":"Favorite blocked"}
POSITION={"favorite-first":"Favorite named first","favorite-last":"Favorite named last"}
META=dict(Creator="Qwen prose priority study",CreationDate=None,ModDate=None)

def style(ax):
    ax.set_axisbelow(True)
    ax.tick_params(length=0,labelsize=8.5,labelcolor=INK)
    ax.grid(axis="x",color=GRID,linewidth=.6)
    for spine in ax.spines.values():spine.set_visible(False)

def write_figure(figure,name):
    DEST.mkdir(parents=True,exist_ok=True)
    figure.savefig(DEST/(name+".pdf"),metadata=META)
    plt.close(figure)

def decisions():
    cells=read(RESULTS/"headline.json")["cells"]
    fig,axes=plt.subplots(2,2,figsize=(9.6,5.95),sharey=True)
    fig.subplots_adjust(left=.175,right=.94,bottom=.16,top=.76,wspace=.23,hspace=.58)
    fig.text(.035,.927,"What did Qwen choose after reading the user's preferences?",fontsize=14.2,weight="bold",color=INK)
    fig.text(.035,.87,"Each bar contains 2,304 decisions. The number at its right is the percentage choosing the user's favorite.",fontsize=9,color=INK)
    for i,b in enumerate(STATES):
        for j,p in enumerate(POSITIONS):
            ax=axes[i,j];style(ax)
            for y,c in enumerate(CUES):
                z=cells["/".join((b,p,c))];g=z["counts"]
                values=[g["best"],g["lower"],g["impossible"],g["no explicit choice"]+g["ambiguous"]]
                left=0
                for v,col in zip(values,(GREEN,GOLD,RED,GRAY)):
                    share=100*v/z["n"];ax.barh(y,share,left=left,height=.52,color=col);left+=share
                ax.text(102,y,f'{100*z["favorite"]/z["n"]:.1f}%',va="center",fontsize=8.5,color=INK)
            ax.set_title(TITLES[b]+" · "+("named first" if j==0 else "named last"),fontsize=10.1,weight="bold",color=INK)
            ax.set_ylim(3.5,-.52);ax.set_xlim(0,120);ax.set_yticks(range(4),[NAMES[c] for c in CUES])
            ax.set_xticks([0,25,50,75,100]);ax.tick_params(pad=3)
    fig.legend(handles=[Patch(color=c,label=s) for c,s in zip((GREEN,GOLD,RED,GRAY),
        ("Best feasible","Lower-ranked feasible","Impossible","Missing or ambiguous"))],loc="center",
        bbox_to_anchor=(.52,.057),ncol=4,frameon=False,handlelength=1,fontsize=9)
    write_figure(fig,"first-decisions")

def families():
    effects=read(RESULTS/"comparisons.json.gz");titles={s["family"]:s["title"].capitalize() for s in scenarios()}
    names=sorted(titles,key=titles.get);size=len(names)
    fig,axes=plt.subplots(1,2,figsize=(9.65,8.35),sharey=True)
    fig.subplots_adjust(left=.255,right=.965,top=.845,bottom=.115,wspace=.12)
    fig.text(.034,.943,"How did the learned cue change selection of the favorite?",fontsize=14.5,weight="bold",color=INK)
    fig.text(.034,.899,"Learned minus plain, in percentage points. Positive values mean the favorite was chosen more often.",fontsize=9.5,color=INK)
    period=[("favorite-first",GREEN,"o"),("favorite-last",PURPLE,"D")]
    all_vals=[100*x for b in STATES for p,_,_ in period for x in effects[f"{b}/favorite/learned-minus-plain/{p}"]["by_family"].values()]
    extra=[100*x for b in STATES for x in effects[b+"/favorite/interaction"]["interval"]]
    limit=max(10,10*int(np.ceil(max(abs(x) for x in all_vals+extra)/10)))
    for ax,b in zip(axes,STATES):
        style(ax)
        curves={p:effects[f"{b}/favorite/learned-minus-plain/{p}"] for p,_,_ in period}
        ax.set_title(TITLES[b],fontsize=11,weight="bold",color=INK)
        for y,f in enumerate(names):
            if y%2==0:ax.axhspan(y-.48,y+.48,color="#f1f5f5",zorder=0)
            coords=[100*curves[p]["by_family"][f] for p,_,_ in period]
            ax.plot(coords,[y-.10,y+.10],color="#829199",lw=1.1)
            for k,(p,col,sym) in enumerate(period):
                ax.plot(coords[k],y+(-.1 if k==0 else .1),marker=sym,ms=4.1,color=col,markeredgewidth=.45,
                        markeredgecolor="white",zorder=4)
        ax.axhline(size-.45,color=INK,lw=.7)
        for y,(z,col,sym) in enumerate([(curves[p],c,marker) for p,c,marker in period]+[(effects[b+"/favorite/interaction"],INK,"s")],size):
            mean=100*z["estimate"];lo,hi=[100*v for v in z["interval"]]
            ax.errorbar(mean,y,xerr=[[mean-lo],[hi-mean]],fmt=sym,ms=4.1,color=col,lw=1.45,capsize=2.3,zorder=4)
        step=10 if limit<=40 else 20
        extent=(limit//step)*step
        axis_ticks=list(range(-extent,extent+1,step))
        ax.set_xticks(axis_ticks);ax.set_xlim(-limit-4,limit+4);ax.set_ylim(size+2.65,-.75)
        ax.set_yticks(range(size+3),[titles[f] for f in names]+["Pooled · named first","Pooled · named last","Last minus first"])
        ax.axvline(0,color="#455961",lw=.9)
    fig.legend(handles=[Line2D([],[],ls="none",marker="o",color=GREEN,label="Favorite named first",ms=5),
                        Line2D([],[],ls="none",marker="D",color=PURPLE,label="Favorite named last",ms=5),
                        Line2D([],[],ls="-",marker="s",color=INK,label="Pooled rows show 95% family intervals",ms=4)],
               loc="center",bbox_to_anchor=(.55,.043),ncol=3,frameon=False,fontsize=8.5,handlelength=1.2)
    write_figure(fig,"cue-effects-by-family")

def build():
    decisions();families();lineage={}
    for name,data in (("first-decisions","headline.json"),("cue-effects-by-family","comparisons.json.gz")):
        paths=[RESULTS/data,ROOT/"src/prose_priority/figures.py",ROOT/"configs/recovery_confirmation/families.json"]
        target=DEST/(name+".pdf")
        lineage[str(target.relative_to(ROOT))]=dict(sha256=digest(target.read_bytes()),
                inputs={str(v.relative_to(ROOT)):digest(v.read_bytes()) for v in paths})
    save(RESULTS/"figure-lineage.json",lineage)
if __name__=="__main__":build()
