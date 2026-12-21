"""Small, print-sized vector figures. Takes its only numeric input from results.json."""
from pathlib import Path
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

DEST = Path(sys.argv[1] if len(sys.argv)>1 else "figures")
DEST.mkdir(parents=True,exist_ok=True)
D = json.loads(Path(__file__).with_name("results.json").read_text())
INK, GREEN, BLUE, AMBER = "#172e39", "#00695f", "#34599b", "#ab4419"
PALE, GRAY, GRID = "#dce6e8", "#586975", "#ced9db"
colors=[GREEN, AMBER, BLUE]
markers=["o","s","^"]
names=["Reversal","Risk","Temperature"]
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"text.color":INK,
    "pdf.fonttype":42,"axes.spines.top":False,"axes.spines.right":False,
    "axes.edgecolor":GRAY,"axes.labelcolor":INK,"axes.linewidth":.6,
    "xtick.color":INK, "ytick.color":INK, "xtick.labelsize":7.5, "ytick.labelsize":7.5,
    "xtick.major.width":.6,"ytick.major.width":.6,"xtick.major.size":2.5,"ytick.major.size":2.5,
    "legend.frameon":False, "legend.handletextpad":.45, "legend.columnspacing":1.6,
    "axes.axisbelow":True,"axes.titleweight":"bold","axes.titlesize":8.8})


def save(fig, key):
    fig.savefig(DEST/(key+".pdf"),metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
    plt.close(fig)


def frame(ax):
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y",length=0,pad=3)
    ax.grid(axis="y",color=GRID,lw=.5)


def split():
    fig,ax=plt.subplots(figsize=(3.25,1.47))
    fig.subplots_adjust(left=.327,right=.99,bottom=.035,top=.827)
    groups=[("p_all","Keep reversal"),("p_8","Stop reversal"),("plain","Instruction"),
            ("r_8","Stop risk"),("t_8","Cool down")]
    for i,(arm,name) in enumerate(groups):
        curve=D["timing"]["curves"][arm]
        early,late=sum(curve[:8]),sum(curve[8:12])
        y=4-i
        ax.barh(y,early,color=PALE,height=.76)
        ax.barh(y,late,left=early,color=GREEN,height=.76)
        for x,val,c in [(early*.5,early,INK),(early+late*.5,late,"white")]:
            ax.text(x,y,str(val),ha="center",va="center",color=c,fontsize=7.1)
        ax.text(early+late+6,y,str(early+late),ha="left",va="center",fontsize=7.6,fontweight="bold")
        ax.text(-6,y,name,ha="right",va="center",fontsize=7.7)
    ax.set(xlim=(0,330),ylim=(-.5,4.5))
    ax.axis("off")
    fig.legend(handles=[Patch(color=PALE,label="Rounds 1–8"),Patch(color=GREEN,label="Rounds 9–12")],
               loc="upper center",bbox_to_anchor=(.51,1.024),ncol=2,fontsize=7.65,handlelength=1.15)
    save(fig,"split")


def entropy():
    f,ax=plt.subplots(figsize=(3.28,2.0))
    f.subplots_adjust(left=.155,bottom=.218,right=.975,top=.968)
    frame(ax)
    v=D["topics"]["arms"]
    settings=[("hot","Higher temp.",BLUE,"^",-5,4),("match","Matched temp.",BLUE,"D",6,-8),
              ("cue","Matched cue",AMBER,"s",6,0),("p","Reversal",GREEN,"o",7,-3),
              ("r","Risk",AMBER,"s",-7,2),("base","Ordinary",GRAY,"d",5,-3),
              ("ask","Request",GRAY,"P",-5,-2)]
    for a,label,col,m,dx,dy in settings:
        x,y=v[a]["H"],v[a]["total"]/48
        ax.plot(x,y,m,ms=5,color=col,mec="white",mew=.4)
        ax.annotate(label,(x,y),xytext=(dx,dy),textcoords="offset points",va="center",
                    ha="left" if dx>0 else "right",fontsize=7.2,color=col)
    ax.set(xlim=(.35,1.77),ylim=(0,1.9),xticks=[.4,.6,.8,1.,1.2,1.4,1.6],yticks=[0,.5,1,1.5])
    ax.set_xlabel("Intermediate entropy (bits per token)",labelpad=2)
    ax.set_ylabel("New topics per path",labelpad=3)
    save(f,"entropy")


def timing():
    fig,axs=plt.subplots(1,2,figsize=(6.72,2.38))
    fig.subplots_adjust(left=.086,right=.991,top=.785,bottom=.18,wspace=.32)
    s=D["timing"]
    for side,ax in enumerate(axs):
        frame(ax)
        ax.axhline(0,color=INK,lw=.85)
        xs=np.arange(1,7) if side else np.arange(2,11,2)
        for j,a in enumerate("prt"):
            y=[]
            for i in xs:
                x=s["lag"][a+str(i)] if side else s["intervals"][a+"_"+str(i)]
                y.append([x[0],x[0]-x[3],x[4]-x[0]])
            ar=np.array(y)*(100 if side else 1)
            ax.errorbar(xs+(j-1)*(.19 if side else .37),ar[:,0],yerr=ar[:,1:].T,fmt=markers[j],
                        ms=4.1,elinewidth=.95,capthick=.75,capsize=1.65,mec="white",mew=.3,
                        color=colors[j],label=names[j])
        ax.set_xticks(xs)
        ax.set_xlim((.45,6.55) if side else (1,11))
        ax.set_ylim((-12,20) if side else (-.43,.72))
        ax.set_yticks([-10,-5,0,5,10,15,20] if side else [-.4,-.2,0,.2,.4,.6])
        ax.set_title(("a   Four-answer gain","b   Gain by answer")[side],loc="left",pad=5)
        ax.set_xlabel(("Prior interventions","Answer after stopping")[side],labelpad=2.5)
        ax.set_ylabel(("New causes per path","First visits (percentage points)")[side],labelpad=2.5)
    fig.legend([Line2D([0],[0],linestyle="",color=c,marker=m,ms=5) for c,m in zip(colors,markers)],
               names,loc="upper center",bbox_to_anchor=(.52,1.026),ncol=3,handlelength=1)
    save(fig,"timing")


def cycles():
    fig,axes=plt.subplots(1,2,figsize=(6.74,2.2),sharey=True)
    fig.subplots_adjust(left=.087,right=.993,top=.766,bottom=.185,wspace=.105)
    s=D["cycles"]["arms"]
    for i,n in enumerate((6,8)):
        ax=axes[i]
        frame(ax)
        for b in range(1,4):
            last=b*(n+2)
            ax.axvspan(last-1.5,last+.5,color="#e0e9eb",zorder=-1)
        ax.axhline(0,color=INK,lw=.85)
        for j,f in enumerate("prt"):
            y=np.cumsum(np.subtract(s[f+str(n)]["curve"],s["plain"]["curve"]))
            ax.plot(range(31),np.r_[0,y],color=colors[j],linewidth=1.35,ls=["-","--",":"][j],
                    marker=markers[j],ms=3.25,markevery=[n,n+2,2*(n+2),3*(n+2),30],label=names[j])
        ax.set_title(("a   Six guided, two ordinary","b   Eight guided, two ordinary")[i],loc="left",pad=5)
        ax.set(xlim=(0,30.8),ylim=(-70,45),yticks=[-60,-40,-20,0,20,40],xticks=list(range(0,31,5)))
        ax.set_xlabel("Round",labelpad=2)
    axes[0].set_ylabel("Cumulative difference",labelpad=2.7)
    fig.legend([*axes[0].get_lines()[1:],Patch(facecolor="#e0e9eb")],[*names,"Pause"],
               loc="upper center",bbox_to_anchor=(.5,1.018),ncol=4,handlelength=1.65,fontsize=7.8)
    save(fig,"cycles")


def matrix():
    d=D["timing"]
    fig,axs=plt.subplots(1,3,figsize=(6.65,5.20))
    fig.subplots_adjust(left=.199,right=.995,top=.912,bottom=.076,wspace=.092)
    labels=["LED lighting","Free returns","Help center","Flowers","Renewals","Backups",
        "Commute","Alerts","Repairs","Rain barrels","Express line","Practice","Buffet",
        "Gym","Bus","Solar panels","Quiet rooms","Checkout","Mobile orders","Calendars",
        "Trees","Cup returns","Museum","Lockers"]
    colorscale=LinearSegmentedColormap.from_list("effects",[AMBER,"#f7f9f9",GREEN])
    for j,(ax,f) in enumerate(zip(axs,"prt")):
        values=np.array([d["by_question"][f+"_"+str(k)] for k in (2,4,6,8,10)]).T
        ax.imshow(values,aspect="auto",cmap=colorscale,vmin=-5,vmax=5,interpolation="nearest")
        for (y,x),val in np.ndenumerate(values):
            ax.text(x,y,str(val) if val<=0 else "+"+str(val),ha="center",va="center",
                    fontsize=7.5,color="white" if abs(val)>=4 else INK)
        ax.set_title(names[j],pad=3)
        ax.axhline(11.5,linewidth=.9,color=INK)
        ax.set_yticks(np.arange(len(labels)),labels if j==0 else [])
        ax.set_xticks(np.arange(5),[2,4,6,8,10])
        ax.tick_params(length=0,top=True,labeltop=True,bottom=False,labelbottom=False,pad=3)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for x,total in enumerate(values.sum(0)):
            ax.text(x,24.45,f"{total:+d}",va="center",ha="center",fontsize=8,fontweight="bold")
        if j==0:
            ax.text(-.6,24.45,"Total",ha="right",va="center",fontweight="bold",fontsize=8)
    save(fig,"questions")


if __name__=="__main__":
    split()
    entropy()
    timing()
    cycles()
    matrix()
