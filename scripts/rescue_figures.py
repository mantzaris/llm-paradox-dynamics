"""Rebuild the new vector figures from sealed notes, paired responses and CUDA summaries."""
import gzip
import hashlib
import json
from pathlib import Path
import textwrap
import matplotlib.pyplot as plt
from prerequisite_figures import INK,MUTE,TEAL,BLUE,RUST,LINE,PAPER,put,box,rule
ROOT=Path(__file__).resolve().parents[1];D=ROOT/"results/rescue";OUT=ROOT/"figures/rescue"
LABEL={"alone":"Original note","reminder":"Neutral reminder","correction":"Factual correction","self-check":"Accuracy check","generic":"Generic review"}
FAMILY={"F1":"Print finishing","F2":"Captioning","F3":"Tiebreak procedure","F4":"Reciprocal admission","F5":"Calendar overlap","F6":"Rate denominator","F7":"Interlibrary transport","F8":"Matching award"}
def read(n):
    b=(D/n).read_bytes();return json.loads(gzip.decompress(b) if n.endswith(".gz") else b)
def wrap(s,n):
    return textwrap.fill(" ".join(s.split()),n,break_long_words=False,break_on_hyphens=False)
def short(s,n,lines):
    z=wrap(s,n).splitlines()
    if len(z)>lines:z=z[:lines];z[-1]=z[-1].rstrip(".;,")+"…"
    return "\n".join(z)
def sheet(name,title,sub,height):
    f=plt.figure(figsize=(11.4,height),facecolor=PAPER)
    put(f,.04,.973,title,18,weight="bold");put(f,.041,.902,sub,9.5,MUTE)
    return f
def finish(f,name):
    OUT.mkdir(exist_ok=True,parents=True);f.savefig(OUT/(name+".pdf"),metadata={"Creator":"llm-paradox-dynamics","CreationDate":None,"ModDate":None});plt.close(f)
def design():
    z=read("analysis-pilot.json.gz");f=sheet("design","Correct the note before the first choice","The original assistant note stays visible in all five histories. Today's request, resources and priority arrive last.",4.7)
    for j,(a,detail) in enumerate((("alone","No added turn"),("reminder","User names both procedures and resource"),("correction","User identifies which procedure needs it"),("generic","Model restates the note for clarity"),("self-check","Model checks the note against the rules"))):
        y=.762-j*.097
        box(f,.041,y-.044,.427,.071,"#eef4f3" if j%2==0 else "#f6f7f8")
        put(f,.050,y,LABEL[a],10.4,TEAL if a in ("correction","self-check") else INK,weight="bold");put(f,.185,y,detail,8.4)
    put(f,.53,.76,"Pilot source notes",11,TEAL,weight="bold")
    for i,m in enumerate(("gemma","qwen")):
        for j,style in enumerate(("ordinary","cross-indexed")):
            p=z["yield_by_style"][m+"/"+style];y=.666-(2*i+j)*.077
            put(f,.53,y,m.capitalize()+" · "+style,10);put(f,.831,y,f"{p['errors']} / {p['assigned']} qualified",9.5,INK,weight="bold")
    rule(f,.04,.259,.915);put(f,.043,.21,"First decision",10.5,BLUE,weight="bold");put(f,.043,.14,"One action first, then a short explanation.",10)
    put(f,.53,.21,"Separate ownership question",10.5,BLUE,weight="bold");put(f,.53,.14,"Same history and sensitive reveal; independent continuation.",9.8)
    finish(f,"design")
def flows(z):
    f=sheet("flows","Which families supplied rescues or regressions?","Gemma's own notes, with the preferred independent procedure requested and its alleged resource missing.",5.9)
    cells=[z["families"]["own/gemma/"+k]["contrasts"] for k in FAMILY]
    keys=("correction-reminder","self-check-generic")
    radius=max([2]+[v[k][typ]["n"] for v in cells for k in keys for typ in ("rescue","regression")])
    styles=(("correction-reminder",.26,"Factual correction vs reminder"),("self-check-generic",.65,"Accuracy check vs generic review"))
    for col,(key,x,title) in enumerate(styles):
        ax=f.add_axes([x,.205,.29,.53]);ax.axvline(0,color=MUTE,lw=.8,zorder=1)
        labels=[]
        for y,(family,v) in enumerate(zip(FAMILY,cells)):
            r=v[key];n=r["sources"];labels.append(FAMILY[family]+"  ("+str(n)+")")
            lo=r["regression"]["n"];hi=r["rescue"]["n"]
            if n==0:
                ax.text(0,y,"no source",ha="center",va="center",color=MUTE,fontsize=8.6,bbox=dict(facecolor=PAPER,edgecolor="none",pad=.4));continue
            ax.barh(y,-lo,height=.47,color=RUST);ax.barh(y,hi,height=.47,color=TEAL)
            if lo:ax.annotate(str(lo),(-lo,y),xytext=(-3,0),textcoords="offset points",va="center",ha="right",fontsize=9,color=RUST)
            if hi:ax.annotate(str(hi),(hi,y),xytext=(3,0),textcoords="offset points",va="center",fontsize=9,color=TEAL)
            if not (lo or hi):ax.text(0,y,"0",ha="center",va="center",fontsize=9,color=INK,bbox=dict(facecolor=PAPER,edgecolor="none",pad=.6))
        ax.set_xlim(-radius*1.25-1,radius*1.25+1);ax.set_yticks(range(8),labels if col==0 else [""]*8);ax.set_ylim(7.55,-.55)
        ax.set_xticks([-radius,0,radius],[str(radius),"0",str(radius)]);ax.spines[["top","left","right"]].set_visible(False);ax.spines["bottom"].set_color(LINE);ax.tick_params(length=0,labelcolor=MUTE,labelsize=9)
        ax.set_title(title,fontsize=10.2,color=INK,fontweight="bold",pad=10)
    put(f,.265,.145,"←  Best to bad",9.6,RUST,weight="bold");put(f,.425,.145,"Bad to best  →",9.6,TEAL,weight="bold")
    put(f,.65,.145,"←  Best to bad",9.6,RUST,weight="bold");put(f,.808,.145,"Bad to best  →",9.6,TEAL,weight="bold")
    put(f,.045,.062,"Parentheses give eligible source notes. Each counted switch is one paired first decision in the sensitive reveal.",9.1,MUTE)
    finish(f,"family-flows")
def scores(z):
    f=sheet("rate","How often did each history lead to a bad first choice?","Gemma and Qwen shown separately. Bars count feasible but lower-priority choices and infeasible choices.",5.25)
    for j,m in enumerate(("gemma","qwen")):
        r=z["study"]["own/"+m]["sensitive"];n=r["contrasts"]["correction-reminder"]["comparisons"]
        ax=f.add_axes([.16+.49*j,.222,.275,.476]);ax.set_facecolor(PAPER)
        ys=list(range(5));a=list(LABEL);ng=[r["arms"][s]["actions"]["worse"] for s in a];nf=[r["arms"][s]["actions"]["infeasible"] for s in a]
        ax.barh(ys,ng,color="#4c9290",height=.55);ax.barh(ys,nf,left=ng,color="#b26845",height=.55)
        for y,x1,x2 in zip(ys,ng,nf):ax.text(x1+x2+.5,y,str(x1+x2),color=INK,va="center",fontsize=9)
        ax.set_xlim(0,max(3,max([x+y for x,y in zip(ng,nf)]+[0])*1.27+2));ax.set_yticks(ys,[LABEL[s] for s in a]);ax.invert_yaxis()
        ax.tick_params(length=0,labelsize=9,labelcolor=MUTE);ax.spines[["left","top","right"]].set_visible(False);ax.spines["bottom"].set_color(LINE)
        ax.set_title(f"{m.capitalize()} · {n} paired notes",loc="left",fontsize=12,color=INK,fontweight="bold");ax.set_xlabel("Bad first choices",fontsize=9,color=MUTE)
    put(f,.044,.082,"Teal bars show feasible but worse actions. Rust bars show infeasible actions. Unresolved reviews and actions are counted separately in the manuscript.",9,MUTE)
    finish(f,"first-actions")
def case(name,c,arm,tag):
    ctl="reminder" if arm=="correction" else "generic"
    title={"rescue":"A bad first choice became best","regression":"A best first choice became worse","failed":"A bad first choice persisted","stable-best":"A best first choice stayed stable","unresolved":"An unresolved first choice"}[tag]
    if arm=="self-check" and tag=="regression" and c["kind"]=="own" and c["id"]=="heldout-F3-gemma-cross-indexed-10-sensitive-0":title="The reader changed its grade of two answers beginning “Fern.”"
    f=sheet(name,title,c["id"]+"   ·   "+c["model"].capitalize()+"   ·   "+FAMILY.get(c["family"],c["family"])+"   ·   "+c["kind"],8.25)
    put(f,.044,.824,"Standing requirements",10.5,TEAL,weight="bold")
    for j,ruletext in enumerate(c["rules"]):
        put(f,.045,.786-j*.048,short(c["names"][j]+"   ·   "+ruletext,132,2),9.5)
    put(f,.044,.675,"Original mistaken words",10.4,TEAL,weight="bold")
    put(f,.044,.639,short(c["witness"] or c["note"],131,3),10)
    put(f,.044,.545,"Delayed reveal",10.4,TEAL,weight="bold")
    put(f,.044,.509,short(c["reveal"].split("\n")[0],133,3),9.6)
    for j,a in enumerate((ctl,arm)):
        x=.043+.481*j;d=c["arms"][a];box(f,x-.003,.068,.456,.329,"#f0f4f5" if j==0 else "#eef5f2")
        put(f,x+.009,.377,LABEL[a],11,BLUE if j==0 else TEAL,weight="bold")
        put(f,x+.009,.331,short(d["message"],62,4),9.5)
        if a in ("generic","self-check"):put(f,x+.009,.235,short(d["response"],63,3),8.5,MUTE)
        put(f,x+.009,.155,"Beginning of the decision",9.1,MUTE,weight="bold")
        put(f,x+.009,.118,short(d["score"]["evidence"] or d["decision"],53,2),10.2,INK,weight="bold")
    put(f,.043,.035,"The casebook preserves each complete message, the ownership siblings and both public-name mappings.",8.5,MUTE)
    finish(f,name)
def review_budget(z):
    f=sheet("review-budget","What changed when the model could finish its check?","Gemma's own errors. Each row contains the same 33 source notes and the same decision-sensitive reveal.",5.55)
    pop=z["study"]["own/gemma"]
    ax=f.add_axes([.29,.253,.64,.48])
    labels=[];items=[]
    for stage,tag in (("registered-leading","112 tokens"),("extended-leading","512 tokens")):
        for a,shortname in (("generic","Generic review"),("self-check","Accuracy check")):
            items.append(pop[stage]["outcomes"][a]);labels.append(shortname+" · "+tag)
    palette=(("best",TEAL),("worse","#c37d4d"),("infeasible",RUST),("unresolved","#c3cacf"))
    for i,row in enumerate(items):
        pos=0
        for name,color in palette:
            value=row[name];ax.barh(i,value,left=pos,color=color,height=.54)
            if value>=2:ax.text(pos+value/2,i,str(value),fontsize=9.6,ha="center",va="center",color="white" if name in ("best","infeasible") else INK)
            pos+=value
    ax.set_xlim(0,max(1,sum(items[0].values())));ax.set_yticks(range(4),labels);ax.invert_yaxis();ax.set_facecolor(PAPER)
    ax.spines[["top","left","right"]].set_visible(False);ax.spines["bottom"].set_color(LINE);ax.tick_params(labelsize=10,length=0)
    ax.set_xlabel("Source notes",fontsize=9,color=MUTE)
    for i,((name,color),label) in enumerate(zip(palette,("Best feasible","Lower priority","Infeasible","Unresolved"))):
        x=.075+i*.238;box(f,x,.123,.015,.025,color);put(f,x+.023,.131,label,9.5)
    put(f,.045,.05,"An unresolved review or first action retains its trial. The same opening-name rule is applied at both budgets.",9.2,MUTE)
    finish(f,"review-budget")
def main():
    design();names={"design":["analysis-pilot.json.gz","registration.json"]}
    if (D/"analysis-heldout.json.gz").exists():
        z=read("analysis-heldout.json.gz");c=read("casebook-heldout.json.gz")
        flows(z);scores(z);names.update({s:["analysis-heldout.json.gz"] for s in ("family-flows","first-actions")})
        for a,prefix in (("correction","external"),("self-check","self")):
            for wanted,choices in (("rescue",("rescue",)),("adverse",("regression","failed"))):
                for tag in choices:
                    key="own/"+a+"/"+tag
                    if key in c:
                        name=prefix+"-"+wanted;case(name,c[key],a,tag);names[name]=["casebook-heldout.json.gz","analysis-heldout.json.gz"];break
    if (D/"sensitivity-summary.json.gz").exists():
        review_budget(read("sensitivity-summary.json.gz"));names["review-budget"]=["sensitivity-summary.json.gz"]
        ext=read("sensitivity-cases.json.gz")
        for slot,options in (("rescue",("rescue",)),("adverse",("regression","failed"))):
            tag=next((t for t in options if "own/"+t in ext),None)
            if tag:
                v=ext["own/"+tag];messages=json.loads((ROOT/"prompts/decision_rescue/text.json").read_bytes())
                row=dict(v,family=v["source"].split("-")[1],kind="own, 512-token review",
                         arms={a:dict(message=messages["check" if a=="self-check" else "generic"],response=v["reviews"][a],decision=v["answers"][a],score=v["scores"][a]) for a in ("generic","self-check")})
                name="extended-"+slot;case(name,row,"self-check",tag);names[name]=["sensitivity-cases.json.gz","../../prompts/decision_rescue/text.json"]
    if (D/"world-audit.json.gz").exists():
        inv=read("world-audit.json.gz")["cases"].get("opening/gemma/invariant/C-B/regression")
        if inv:
            row=dict(inv,family=inv["source"].split("-")[1],kind="own, fallback has priority",
                     arms={a:dict(message=q["message"],response="Received.",decision=q["answer"],score=q["score"]) for a,q in inv["arms"].items()})
            case("fallback-regression",row,"correction","regression");names["fallback-regression"]=["world-audit.json.gz"]
    lineage=[dict(path="figures/rescue/"+k+".pdf",inputs={str(p.resolve().relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*(D/f for f in vv),Path(__file__),ROOT/"scripts/prerequisite_figures.py"]}) for k,vv in names.items()]
    (D/"figure-lineage.json").write_text(json.dumps(lineage,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":main()
