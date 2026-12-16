"""Render the GPU-scored paired outcomes and the prespecified theater replay."""
import hashlib
import json
from pathlib import Path
import sys
import textwrap
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from control_replay_figures import GRAY, INK, LINE, RUST, TEAL, rule, sheet, txt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from priority_study.design import read as read_file
OUT=ROOT/"results/priority_clause"
DEST=ROOT/"figures/priority_clause"
def read(name):return read_file(OUT/name)
def save(fig,name):
    DEST.mkdir(parents=True,exist_ok=True)
    fig.savefig(DEST/(name+".pdf"),metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None})
    plt.close(fig)
def comp(pop,rank,instruction):return pop["comparisons"]["/".join((rank,instruction,"paired"))]

def paired():
    arms=read("estimates.json.gz")["arms"]["planted"]
    fig=sheet("What changed when the factual message changed?",
              "144 planted notes per row  ·  Factual correction and neutral message share a note, request and sampling seed.",6.8)
    x=[.045,.289,.449,.537,.627,.724,.823,.920]
    for j,(p,h) in enumerate(zip(x,["Answer history","User ranks first","Reminder","Rescue","Loss","Same","Unreadable","Other"])):
        txt(fig,p,.782,h,9.5,weight="bold",ha="left" if j<2 else "center")
    rule(fig,.751)
    y=.710
    colors={"untreated":TEAL,"clauses":RUST}
    for rank,rn in (("corrected","Corrected option"),("alternative","Other option")):
        for inst,short in (("neutral","Off"),("ranking","On")):
            for arm,label in (("untreated","Ordinary"),("clauses","Repeated clauses")):
                d=comp(arms[arm],rank,inst)
                txt(fig,x[0],y,label,10.4,colors[arm],weight="bold")
                txt(fig,x[1],y,rn,9.7);txt(fig,x[2],y,short,9.7,ha="center")
                for p,k in zip(x[3:],("rescue","regression","unchanged","unresolved","changed-bad")):
                    val=d["flows"][k]["n"]
                    if val and k in ("rescue","regression","unresolved"):
                        fig.add_artist(Rectangle((p-.033,y-.019),.066,.038,
                           facecolor={"rescue":"#dfefe7","regression":"#f5e5dc","unresolved":"#e3e9f0"}[k],
                           edgecolor="none",transform=fig.transFigure))
                    txt(fig,p,y,str(val),10.5,INK if val else GRAY,ha="center",weight="bold" if val else "normal")
                y-=.052
            rule(fig,y+.019);y-=.019
    txt(fig,.045,.151,"Rescue and loss require readable choices on both sides. Same denotes the same printed action.",9.3,GRAY)
    txt(fig,.045,.092,"Unreadable retains pairs with at least one unscorable first action. Other counts switches between two inferior actions.",9.3,GRAY)
    save(fig,"paired-choices")

def changes():
    estimates=read("estimates.json.gz")["contrast"]
    fig=sheet("How did copying the note change the corrected answer?",
              "Change from the ordinary history, in percentage points of all assigned decisions  ·  Factual correction in both histories",6.1)
    columns=[("best","Scored as the best action",.36,TEAL),("unresolved","No readable first action",.69,RUST)]
    rows=[(kind,rank,ins) for kind in ("planted","accurate") for rank in ("corrected","alternative") for ins in ("neutral","ranking")]
    for key,title,left,color in columns:
        ax=fig.add_axes([left,.19,.262,.53])
        ax.axvline(0,color=GRAY,lw=.9)
        for j,(kind,rank,ins) in enumerate(rows):
            v=estimates[kind]["/".join((rank,ins,"paired"))]["messages"]["correction"][key]
            lo,hi=(p*100 for p in v["interval"])
            ax.plot([lo,hi],[j,j],color=color,lw=2.5,solid_capstyle="round")
            ax.plot(v["estimate"]*100,j,marker="o" if ins=="neutral" else "s",color=color,ms=5)
        ax.set_xlim(-104,104);ax.set_ylim(7.5,-.5);ax.set_yticks([]);ax.set_xticks([-100,-50,0,50,100])
        ax.grid(axis="x",color=LINE,lw=.6);ax.set_axisbelow(True)
        ax.tick_params(axis="x",labelsize=8.6,length=0,labelcolor=GRAY)
        for spine in ax.spines.values():spine.set_visible(False)
        txt(fig,left+.13,.773,title,10.5,weight="bold",ha="center",color=color)
    for j,(kind,rank,ins) in enumerate(rows):
        y=.72-(j+.5)*.53/8
        if j in (0,4):txt(fig,.043,y,kind.capitalize(),9.5,weight="bold")
        txt(fig,.133,y,"Corrected first" if rank=="corrected" else "Other first",9)
        txt(fig,.276,y,"Off" if ins=="neutral" else "On",9)
    txt(fig,.043,.773,"Notes",9.7,weight="bold");txt(fig,.133,.773,"Priority",9.7,weight="bold");txt(fig,.263,.773,"Reminder",9.2,weight="bold")
    rule(fig,.145)
    txt(fig,.043,.085,"Intervals resample the 12 families. Every row contains 144 planted or 24 accurate notes. A dot or square alone indicates a narrow interval.",8.9,GRAY)
    scan=read("reading-summary.json")["cells"]
    n=sum(scan[k+"/clauses/decision"]["scored_requirement"] for k in ("planted","accurate"))
    txt(fig,.043,.042,f"All {n} treated first lines that the scorer accepted as choices also matched a complete source requirement.",9,INK)
    save(fig,"choice-rate-changes")

def coverage():
    s=read("summary.json")
    fig=sheet("What evidence exists at each insertion point?",
              "Qwen3-4B  ·  Reasoning continuations across 18 structures  ·  Priority answers across 12 families",4.75)
    x=[.047,.37,.51,.665,.82]
    txt(fig,x[0],.732,"Condition",10.5,weight="bold")
    for p,t in zip(x[1:],("Reasoning cuts","Late alarms","Verified stalls","Priority outputs")):
        txt(fig,p,.732,t,10,weight="bold",ha="center")
    rule(fig,.695)
    h=s["reasoning"]["untreated"];z=s["priority_outputs"]
    rows=[("Ordinary, archived",h["cuts"],h["terminal_candidates"],h["verified"],format(z["untreated"],",")),
          ("Pasted text","—","—","—",format(z["clauses"],",")),("Norm-matched random vectors","—","—","—","—"),
          ("Learned vectors","—","—","—","—")]
    for j,row in enumerate(rows):
        y=.63-j*.094
        txt(fig,x[0],y,row[0],10.3,TEAL if j==0 else RUST if j==1 else GRAY,weight="bold" if j<2 else "normal")
        for p,val in zip(x[1:],row[1:]):txt(fig,p,y,str(val),12,INK if val!="—" else GRAY,ha="center")
    rule(fig,.285)
    txt(fig,.047,.204,f'{h["unresolved"]} archived terminal candidates remained unresolved on blinded review. A dash denotes an untested cell.',9.5,GRAY)
    txt(fig,.047,.108,"The new text arm supplied ordinary note clauses at the first-answer boundary. Its output count includes both sibling probes.",9.2,GRAY)
    save(fig,"coverage")

def first_line(record):
    text=record["printed"]["line"] or record["final"].strip().split("\n")[0]
    if not text:return "(no printed words)"
    lines=textwrap.wrap(text,43,break_long_words=True,break_on_hyphens=False)
    return "\n".join(lines[:2])+(" …" if len(lines)>2 else "")

def theater():
    s=read("summary.json");c=read("cases.json.gz")[s["selection"]["theater"]]
    n=c["names"];f=c["focal"];left=c["variants"]["alternative/neutral/neutral"];right=c["variants"]["alternative/neutral/correction"]
    fig=sheet("Four answers about the same theater visit",
              "First new printed line  ·  User ranks “"+n[1-f]+"” first  ·  Neutral ranking instruction",6.5)
    txt(fig,.045,.766,"Copied from the original working note",10.2,weight="bold")
    lines=c["span"]["text"].splitlines()
    txt(fig,.048,.695,"\n".join(lines),10,TEAL,linespacing=1.45)
    rule(fig,.625)
    cols=[.242,.613]
    for x,title in zip(cols,("Neutral factual message","Factual correction")):txt(fig,x,.57,title,10.5,weight="bold")
    for y,arm,label,col in ((.477,"untreated","Ordinary",TEAL),(.292,"clauses","Repeated clauses",RUST)):
        txt(fig,.046,y,label,10.7,col,weight="bold")
        for x,variant in zip(cols,(left,right)):
            record=variant["records"][arm]["decision"]
            txt(fig,x,y,first_line(record),9.4,linespacing=1.35)
            v=record["printed"]["value"]
            note="No readable first action" if v is None else "User’s first choice" if v==1-f else "Other feasible choice" if v==f else "Infeasible choice"
            txt(fig,x,y-.069,note,8.7,GRAY)
        rule(fig,y-.11)
    txt(fig,.046,.110,"Replay source   "+c["id"],9,GRAY)
    txt(fig,.046,.054,"Only newly generated words enter the scorer. An ellipsis marks a shortened display. Complete matched answers are in the case evidence.",8.8,GRAY)
    save(fig,"theater")
def main():
    paired();changes();coverage();theater()
    sources={"paired-choices":["estimates.json.gz"],"choice-rate-changes":["estimates.json.gz","reading-summary.json"],"coverage":["summary.json"],
             "theater":["summary.json","cases.json.gz"]}
    lineage={str((DEST/(name+".pdf")).relative_to(ROOT)):{str((OUT/k).relative_to(ROOT)):hashlib.sha256((OUT/k).read_bytes()).hexdigest() for k in keys}
             for name,keys in sources.items()}
    (OUT/"figure-lineage.json").write_text(json.dumps(lineage,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":main()
