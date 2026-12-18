"""Draw confirmation plots from the published GPU tables."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from .design import CUES,RESULTS,ROOT,STATES,digest,read,save as save_json,scenarios

DEST=ROOT/"figures/recovery_confirmation"
TEAL="#177465";RUST="#b84d32";NAVY="#203c4d";MUTED="#576770";GRID="#d9e2e2"
NAMES=dict(none="No cue",plain="Plain instruction",learned="Learned cue",random="Random vectors")
LABELS={s["family"]:s["title"].capitalize() for s in scenarios()}
META=dict(Creator="Qwen decision recovery confirmation",CreationDate=None,ModDate=None)
def save(fig,name):
    DEST.mkdir(parents=True,exist_ok=True)
    fig.savefig(DEST/(name+".pdf"),metadata=META)
    plt.close(fig)
def styles(ax):
    ax.tick_params(length=0,labelcolor=NAVY,labelsize=9)
    ax.grid(axis="x",color=GRID,lw=.55);ax.set_axisbelow(True)
    for spine in ax.spines.values():spine.set_visible(False)
def arms():
    totals=read(RESULTS/"summary.json")["counts"]
    fig,axes=plt.subplots(1,2,figsize=(9,3.5),sharey=True)
    fig.subplots_adjust(left=.19,right=.935,bottom=.27,top=.71,wspace=.25)
    colors=[TEAL,"#e7bc78",RUST,"#aebbc1"]
    for ax,state,title in zip(axes,STATES,("First preference feasible","First preference blocked")):
        for j,c in enumerate(CUES):
            cell=totals[c+"/"+state];g=cell["grades"]
            start=0.
            for n,color in zip([g["best"],g["lower"],g["infeasible"],g["no explicit choice"]+g["ambiguous"]],colors):
                frac=100*n/cell["n"];ax.barh(j,frac,left=start,height=.51,color=color);start+=frac
            ax.text(102,j,f'{100*g["best"]/cell["n"]:.1f}%',va="center",fontsize=8.2,color=NAVY)
        ax.set_xlim(0,120);ax.set_xticks([0,25,50,75,100]);ax.set_ylim(3.52,-.68)
        ax.set_yticks(range(4),[NAMES[c] for c in CUES]);ax.set_title(title,fontsize=11,color=NAVY,weight="bold")
        styles(ax)
    fig.text(.042,.873,"What did Qwen choose first?",fontsize=15,weight="bold",color=NAVY)
    fig.text(.042,.786,"2,304 decisions per cue in each condition. Labels give the percentage choosing the best feasible action.",fontsize=9.1,color=MUTED)
    fig.legend(handles=[Patch(color=v,label=k) for v,k in zip(colors,("Best feasible","Lower-ranked feasible","Infeasible","Missing or ambiguous"))],
               loc="center",bbox_to_anchor=(.52,.105),ncol=4,frameon=False,fontsize=9,handlelength=1)
    save(fig,"first-actions")
def families():
    cells=read(RESULTS/"family-effects.json.gz")["cells"];names=sorted(LABELS,key=lambda x:LABELS[x])
    fig,axes=plt.subplots(1,2,figsize=(9.1,8.1),sharey=True)
    fig.subplots_adjust(left=.254,right=.955,top=.86,bottom=.105,wspace=.10)
    peak=max(x["events"][k] for x in cells.values() for k in ("gain","loss"))
    lim=max(5,((peak+4)//5)*5)
    for ax,b,title in zip(axes,STATES,("First preference feasible","First preference blocked")):
        for j,fam in enumerate(names):
            ev=cells[fam+"/"+b]["events"];left=ev["loss"];right=ev["gain"]
            if j%2==0:ax.axhspan(j-.49,j+.49,color="#f3f6f6",zorder=0)
            ax.barh(j,-left,height=.43,color=RUST);ax.barh(j,right,height=.43,color=TEAL)
            if left:ax.text(-left-lim*.023,j,str(left),ha="right",va="center",fontsize=7.3,color=RUST)
            if right:ax.text(right+lim*.023,j,str(right),ha="left",va="center",fontsize=7.3,color=TEAL)
            if not left and not right:ax.plot(0,j,"o",ms=3,color=MUTED)
        ax.axvline(0,color=MUTED,lw=.7,zorder=1);ax.set_xlim(-lim*1.19,lim*1.19)
        ax.set_ylim(len(names)-.4,-.65);ax.set_yticks(range(len(names)),[LABELS[f] for f in names])
        ticks=[-lim,-(lim//2),0,lim//2,lim];ax.set_xticks(ticks,[str(abs(v)) for v in ticks])
        ax.set_title(title,color=NAVY,weight="bold",fontsize=11);styles(ax)
    fig.text(.043,.936,"Where did the learned cue gain or lose a best choice?",fontsize=15,weight="bold",color=NAVY)
    fig.text(.043,.895,"Learned versus plain on the same request and seed. Each family supplies 96 pairs per panel.",fontsize=9.7,color=MUTED)
    handles=[Patch(color=RUST,label="Best choice lost (left)"),Patch(color=TEAL,label="Best choice gained (right)"),
             Line2D([],[],ls="none",marker="o",ms=3.4,color=MUTED,label="Neither event")]
    fig.legend(handles=handles,loc="center",bbox_to_anchor=(.54,.044),ncol=3,frameon=False,fontsize=9,handlelength=1)
    save(fig,"family-gains-and-losses")
if __name__=="__main__":
    arms();families()
    provenance={}
    for name,inputs in (("first-actions",("summary.json",)),("family-gains-and-losses",("family-effects.json.gz",))):
        out=DEST/(name+".pdf")
        paths=[RESULTS/f for f in inputs]
        paths.extend((ROOT/"src/recovery_confirmation/figures.py",ROOT/"configs/recovery_confirmation/families.json"))
        provenance[str(out.relative_to(ROOT))]=dict(sha256=digest(out.read_bytes()),inputs={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths})
    save_json(RESULTS/"figure-lineage.json",provenance)
