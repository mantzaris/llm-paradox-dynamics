"""Rebuild the control comparison, family pairs and verbatim case figure from verified evidence."""
import gzip
import hashlib
import json
from pathlib import Path
import textwrap
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results/control_replay"
DEST=ROOT/"figures/control_replay"
INK="#173045"; GRAY="#536370"; TEAL="#167369"; RUST="#a14f32"; PALE="#e4eeeb"; LINE="#c5d2d5"

def read(n):
    b=(OUT/n).read_bytes()
    return json.loads(gzip.decompress(b) if n.endswith(".gz") else b)

def sheet(title,subtitle,height=5):
    fig=plt.figure(figsize=(10.1,height),facecolor="white")
    fig.text(.04,.95,title,fontsize=16,weight="bold",color=INK,va="top")
    fig.text(.04,.865,subtitle,fontsize=9.7,color=GRAY,va="top")
    return fig
def txt(fig,x,y,s,size=10,color=INK,**kw):
    return fig.text(x,y,s,fontsize=size,color=color,va="center",**kw)
def rule(fig,y):
    fig.add_artist(Line2D([.04,.965],[y,y],transform=fig.transFigure,color=LINE,linewidth=.8))
def finish(fig,name):
    DEST.mkdir(parents=True,exist_ok=True)
    fig.savefig(DEST/(name+".pdf"),metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None})
    plt.close(fig)
def counts():
    z=read("summary.json")["recurrence"];f=z["full"]
    fig=sheet("Ordinary continuations and the terminal alarm","Full Qwen control study  ·  A terminal alarm requires a recurrence signal in the last four moves and a token cutoff.",6.8)
    cols=[.044,.344,.491,.644,.82]
    for x,h in zip(cols,["Continuation","Eligible cuts","Any alarm","Terminal alarm","Verified terminal"]):
        txt(fig,x,.785,h,10,weight="bold")
    rule(fig,.758)
    for j,arm in enumerate(["No intervention","Learned vectors","Random vectors","Pasted passage"]):
        y=.719-j*.052
        txt(fig,cols[0],y,arm,10.8,TEAL if not j else GRAY,weight="bold" if not j else "normal")
        if j==0:
            for x,v in zip(cols[1:],[z["cuts"],f["any_alarm"]["hits"],f["tail_alarm"]["hits"],f["verified_terminal"]["hits"]]):
                txt(fig,x,y,str(v),12,TEAL,weight="bold")
        else:
            txt(fig,cols[1],y,"No observations",9.8,GRAY)
            for x in cols[2:]:txt(fig,x,y,"—",12,GRAY)
    rule(fig,.529)
    txt(fig,.045,.488,"Observed rates",11,weight="bold")
    o=z["original"]
    ax=fig.add_axes([.28,.155,.655,.277])
    keys=["cap","any_alarm","tail_alarm","visible_valid"]
    for delta,c,sym,group in ((.12,TEAL,"o",f),(-.12,RUST,"s",o)):
        for i,k in enumerate(keys):
            val=group[k];lo,hi=(100*q for q in val["interval"]);mid=val["rate"]*100
            ax.plot([lo,hi],[i+delta]*2,color=c,lw=2.4,solid_capstyle="round")
            ax.plot(mid,i+delta,sym,ms=5.5,color=c,clip_on=False)
    ax.set(xlim=(-2,102),ylim=(3.6,-.6),xticks=[0,25,50,75,100],yticks=list(range(4)),
           yticklabels=["Reached token limit","Any recurrence alarm","Limit with late alarm","Correct visible decision"])
    ax.tick_params(length=0,labelsize=9.2,labelcolor=INK,pad=6)
    ax.grid(axis="x",color=LINE,lw=.65);ax.set_axisbelow(True)
    for spine in ax.spines.values():spine.set_visible(False)
    txt(fig,.282,.488,"●  Ordinary continuations",9.5,TEAL)
    txt(fig,.56,.488,"■  Original whole responses",9.5,RUST)
    txt(fig,.045,.085,"Percentage of eligible outputs. Bars show 95% intervals from resampling whole structures.",9,GRAY)
    txt(fig,.045,.043,f'{o["any_alarm"]["n"]} original responses and {z["cuts"]} new continuations had different contexts and budgets. Dashes denote unmeasured conditions.',9,GRAY)
    finish(fig,"recurrence-comparison")
def families():
    z=read("priority-analysis.json.gz")["planted"]; fam=z["by_family"]
    fig=sheet("When did correction change the first action?","Qwen  ·  Planted working notes  ·  Each cell pairs a factual correction with its matched neutral message.",7.4)
    xs=[.375,.52,.705,.85]
    txt(fig,.449,.785,"Corrected option first",11.5,weight="bold",ha="center")
    txt(fig,.776,.785,"Alternative first",11.5,weight="bold",ha="center")
    for x,label in zip(xs,["Neutral instruction","Ranking reminder"]*2):txt(fig,x,.741,label,9,ha="center",color=GRAY)
    ys=[.679-i*.040 for i in range(len(fam))]
    for y,(k,values) in zip(ys,sorted(fam.items())):
        txt(fig,.045,y,k.replace("-"," ").capitalize(),9.6)
        for x,cond in zip(xs,["corrected/neutral/paired","corrected/ranking/paired","alternative/neutral/paired","alternative/ranking/paired"]):
            d=values[cond];n=sum(d.values())
            st=", ".join(str(d[q])+" "+label for q,label in [("rescue","rescue"),("regression","loss"),("unresolved","unreadable"),("changed-bad","other")] if d[q])
            label=(st+" / "+str(n)) if st else str(d["unchanged"])+"/"+str(n)+" same"
            bg="#faebe4" if d["regression"] else PALE if d["rescue"] else "#f0f3f5"
            fig.add_artist(Rectangle((x-.069,y-.016),.138,.032,facecolor=bg,edgecolor="none",transform=fig.transFigure))
            txt(fig,x,y,label,8.5,RUST if d["regression"] else INK,ha="center")
    rule(fig,.199)
    txt(fig,.045,.15,"Same = identical printed first action. A loss is a best-to-worse switch. Unreadable pairs are retained.",9.4,GRAY)
    txt(fig,.045,.093,"The 24 accurate-note controls and independent resource and preference probes are reported separately in the paper.",9,GRAY)
    finish(fig,"paired-priorities")
def wrap(s,w):return "\n".join(textwrap.wrap(" ".join(s.split()),w,break_long_words=False,break_on_hyphens=False))
def cases():
    z=read("priority-cases.json.gz");fig=sheet("Two notes, replayed under the alternative-first ranking","First printed lines from fresh Qwen generations. The full answers and exact replay IDs appear in the paper and casebook.",6.1)
    for tag,y in (("theater",.74),("stable",.39)):
        if tag not in z:continue
        c=z[tag];txt(fig,.045,y,c["family"].replace("-"," ").capitalize(),12,weight="bold")
        txt(fig,.964,y,c["id"],8.1,GRAY,ha="right")
        txt(fig,.045,y-.052,"The user ranked “"+c["names"][1-c["focal"]]+"” first.",10,GRAY)
        for x,label,k in ((.045,"Neutral message","alternative/neutral/neutral"),(.376,"Factual correction","alternative/neutral/correction"),(.698,"Correction + ranking reminder","alternative/ranking/correction")):
            e=c["arms"][k]["endpoints"]["decision"];txt(fig,x,y-.122,label,9.1,TEAL,weight="bold")
            lower=e["printed"]["value"]==c["focal"]
            txt(fig,x,y-.203,wrap(e["printed"]["line"],36),10,RUST if lower else INK,
                weight="bold" if lower else "normal")
        rule(fig,y-.256)
    txt(fig,.045,.064,"Each column shares the same original note, user ranking and decoding seed within a row.",9.3,GRAY)
    finish(fig,"paired-excerpts")
def main():
    counts();families();cases()
    deps={"recurrence-comparison":["summary.json"],"paired-priorities":["priority-analysis.json.gz"],"paired-excerpts":["priority-cases.json.gz"]}
    lineage={}
    for fig,files in deps.items():
        inputs=["scripts/control_replay_figures.py"]+["results/control_replay/"+f for f in files]
        lineage["figures/control_replay/"+fig+".pdf"]={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in inputs}
    (OUT/"figure-lineage.json").write_text(json.dumps(lineage,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":main()
