from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_cycles as cfg
P=cfg.HERE/"data"
data=json.loads((P/"summary.json").read_text())
E=data["totals"]
A=data["arms"]
F=data["forks"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("Cycling four paradoxes | Qwen3-4B")
c.setAuthor("LLM Paradox Dynamics | Exploratory experiment")
for n,fn in [("L","lato/Lato-Regular.ttf"),("B","lato/Lato-Bold.ttf"),("H","lato/Lato-Heavy.ttf"),("S","dejavu/DejaVuSerif.ttf")]:
    pdfmetrics.registerFont(TTFont(n,"/usr/share/fonts/truetype/"+fn))
pdfmetrics.registerFontFamily("L",normal="L",bold="B",italic="L",boldItalic="B")
ink="#142F38"; teal="#07685F"; clay="#A34F22"; grey="#48606A"; faint="#D8E2E0"; mint="#EAF5F0"; sand="#FCF1E6"; white="#FFFFFF"; blue="#355574"
x0=44; x1=568; w=x1-x0
def line(y,x=x0,end=x1,color=faint,weight=.7):
    c.setStrokeColor(HexColor(color));c.setLineWidth(weight);c.line(x,H-y,end,H-y)
def rect(x,y,width,height,color):
    c.setFillColor(HexColor(color));c.rect(x,H-y-height,width,height,stroke=0,fill=1)
def txt(x,top,s,size=10,font="L",color=ink,right=False):
    width=pdfmetrics.stringWidth(s,font,size)
    assert (x-width if right else x)>15 and (x if right else x+width)<W-14,(x,top,width,s)
    c.setFillColor(HexColor(color));c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,H-top-size,s)
def par(x,top,width,s,size=11,lead=15,color=ink,font="L",maxh=1000):
    p=Paragraph(s,ParagraphStyle("p",fontName=font,fontSize=size,textColor=HexColor(color),leading=lead,splitLongWords=0))
    _,h=p.wrap(width,1000)
    assert h<=maxh,(top,h,maxh,s)
    p.drawOn(c,x,H-top-h)
    return top+h
def head(num,part):
    txt(x0,28,"LLM PARADOX DYNAMICS     /     QWEN3-4B",9,"H",teal)
    txt(x1,28,part.upper(),9,"B",grey,True);line(47)
    line(747);txt(x0,757,"Conceptual exploration    /    20 December 2026    /    NVIDIA RTX 5000 Ada",8.8,"B",grey)
    txt(x1,756,f"{num:02d}    /    05",9.2,"H",teal,True)
def end():c.showPage()


def center(x,y,s,sz=10,f="L",co=ink):
    txt(x-pdfmetrics.stringWidth(s,f,sz)/2,y,s,sz,f,co)
def title(s):
    size=25.6
    while pdfmetrics.stringWidth(s,"S",size)>w:size-=.3
    txt(x0,62,s,size,"S")
def box(y,h,k,s):
    rect(x0,y,w,h,mint);rect(x0,y,3,h,teal)
    txt(59,y+10,k,10.7,"H",teal)
    par(59,y+29,w-29,s,10.8,14.3,ink,maxh=h-32)
def tabhead(y,titles,xx):
    rect(x0,y,w,23,ink)
    txt(x0+8,y+5,titles[0],9.3,"B",white)
    for xx0,s in zip(xx,titles[1:]):center(xx0,y+5,s,9.1,"B",white)
def row(y,h,label,vals,xx,alt=False,col=ink,bold=False):
    if alt:rect(x0,y,w,h,"#ECF2EF")
    s=(h-10)/2-1
    txt(x0+8,y+s,label,9.8,"B" if bold else "L",col)
    for xp,v in zip(xx,vals):
        center(xp,y+s,str(v),9.8,"B" if bold else "L",col)
def lab(y,s):
    txt(x0,y,s,14.6,"H")


def dot(x,y,r,color):
    c.setFillColor(HexColor(color))
    c.circle(x,H-y,r,stroke=0,fill=1)


def poly(points,col,style=0,thick=2):
    c.saveState()
    c.setStrokeColor(HexColor(col))
    c.setLineWidth(thick)
    c.setLineJoin(1)
    if style:
        c.setDash([4,2] if style==1 else [1,2])
    p=c.beginPath()
    p.moveTo(points[0][0],H-points[0][1])
    for x,y in points[1:]:
        p.lineTo(x,H-y)
    c.drawPath(p)
    c.restoreState()


def legend(x,y,text,color,style=0):
    poly([(x,y+6),(x+18,y+6)],color,style,2.1)
    txt(x+24,y,text,9.4,"B",color)


def chart(x,y,width,height,series,ticks,limit,axis=True):
    X=lambda i:x+i*width/11
    Y=lambda v:y+height-v*height/limit
    for q in ticks:
        line(Y(q),x,x+width,faint,.55)
        txt(x-9,Y(q)-5,f"{q:g}",8.8,"L",grey,True)
    for i in range(12):
        center(X(i),y+height+6,str(i+1),9,"B",grey)
    for vals,col,style in series:
        pts=[(X(i),Y(v)) for i,v in enumerate(vals)]
        poly(pts,col,style)
        for px,py in pts:
            dot(px,py,2.6,col)
    if axis:
        center(x+width/2,y+height+23,"Round",9.2,"B",grey)


def narrative(y,what,body,hi=False,h=67):
    rect(44,y,w,h,mint if hi else "#EFF3F2")
    rect(44,y,3,h,teal if hi else grey)
    txt(57,y+8,what,9.3,"H",teal if hi else grey)
    par(57,y+24,w-28,body,10.6,14,maxh=h-25)



from itertools import accumulate
def pct(x,n):
    return f"{100*x/n:.1f}%"
def interval(v,scale=1,places=2):
    lo,mid,hi=v[1]*scale,v[0]*scale,v[2]*scale
    return f"{mid:+.{places}f}  [{lo:+.{places}f}, {hi:+.{places}f}]".replace("-","−")
def cum(a):
    return [x/48 for x in accumulate(data["curves"][a]["new"])]
def sectionbox(y,title,body,height=64,color=teal):
    rect(x0,y,w,height,mint if color==teal else sand)
    rect(x0,y,3,height,color)
    txt(57,y+9,title,10.8,"H",color)
    par(57,y+27,w-26,body,10.3,13.6,maxh=height-28)

names=dict(cycle="Cycle on alarm",plain="Instruction alone",risk="Risk cycle on alarm",heat="Heat on alarm",
    fixed="Fixed paradox on alarm",every="Cycle every round",riskevery="Risk every round",
    hotevery="Heat every round",cycleonly="Cycle without request",bare="Neither")
def textat(key,arm,s,d,j,alt=None):
    b=cfg.load(P,next(t for t in cfg.base.tasks() if t["id"]==key))
    p=next(p for p in b["paths"] if (p["arm"],p["start"],p["draw"])==(arm,s,d+1))
    r=p["steps"][j-1]
    if alt:r=r["fork"][alt]
    return "“"+html.escape(" ".join(r["text"].split()))+"”"


def toplines():
    vals=[("cycle",teal,0),("plain",blue,1),("risk",clay,2),("heat","#745B7B",1)]
    for x,(a,col,style) in zip((51,182,321,457),vals):
        legend(x,212,names[a],col,style)
    high=max(cum(a)[-1] for a,_,_ in vals)
    step=.5 if high<=3.5 else 1
    lim=(int(high/step)+1)*step
    chart(74,243,478,116,[(cum(a),col,sty) for a,col,sty in vals[::-1]],
          [i*step for i in range(round(lim/step)+1)],lim)
def table1(y):
    xx=[212,267,314,359,405,462,532]
    tabhead(y,["Policy","Pulses","New","R1–4","R5–8","R9–12","Sensible","Late sensible"],xx)
    for i,a in enumerate(names):
        r=E[a]
        vals=[f"{r['on']/48:.1f}",r["new"],r["early"],r["mid"],r["late"],pct(r["valid"],576),pct(r["late_valid"],192)]
        row(y+23+i*19.5,19.5,names[a],vals,xx,i%2==0,teal if i==0 else ink,i==0)
    line(y+218)
def persist(y):
    xx=[211,271,337,409,487,543]
    tabhead(y,["Policy","None","Late","Prior + late","All windows","Late ≥3","Both"],xx)
    for i,a in enumerate(list(names)[:8]):
        r=E[a]
        vals=[r[m] for m in ("none","late_paths","sustained","all_windows","late_good","late_strong")]
        row(y+23+i*18.5,18.5,names[a],vals,xx,i%2==0,teal if i==0 else ink,i==0)
    line(y+171)
def pairs(y):
    xx=[249,375,505]
    tabhead(y,["Paired difference","Late new / path","Total new / path","Sensible, points"],xx)
    cases=["cycle-plain","cycle-risk","cycle-heat","cycle-fixed","every-plain","every-riskevery","every-hotevery","interaction"]
    labels=["Cycle − instruction","Cycle − risk","Cycle − heat","Cycle − fixed","Scheduled − instruction","Scheduled − risk always","Scheduled − heat always","Interaction"]
    for i,(a,n) in enumerate(zip(cases,labels)):
        v=data["diff"][a]
        vals=[interval(v["late"]),interval(v["new"]),interval(v["valid"],100/12,1)]
        row(y+23+i*18.5,18.5,n,vals,xx,i%2==0,teal if i==0 else ink,i==0)
    line(y+171)




def passes(y):
    xx=[210,274,361,442,525]
    tabhead(y,["Policy","≥4 cues","≥5 cues","Cues 1–4","Cues 5–8","Cues 9–12"],xx)
    for i,a in enumerate(("cycle","risk","every","riskevery","hotevery")):
        r=E[a]
        cells=[str(r['pass_one']),str(r['reused'])]+[str(r[m+"_new"])+"/"+str(r[m+"_n"]) if r[m+"_n"] else "–"
                                                       for m in ("first","second","third")]
        row(y+23+i*19,19,names[a],cells,xx,i%2==0,teal if i==0 else ink,i==0)
    line(y+118)


def fork_table(y):
    xx=[190,258,324,396,500]
    tabhead(y,["Same history","New","Sensible","Bits","Wins / losses","Paradox lead, pp"],xx)
    labels=dict(plain="Instruction",risk="Risk + while",label="Risk + because",heat="Heat")
    k=0
    for g,prefix in [("late","Alarm"),("scheduled","R9")]:
        for a in ("paradox","plain","risk","label","heat"):
            v=F[g]["plain" if a=="paradox" else a]
            if a=="paradox":
                cells=[str(v["on"])+"/"+str(v["n"]),pct(v["valid"],v["n"]),f"{v['H'][0]:.2f}","–","–"]
                label="Paradox"
            else:
                cells=[str(v["off"])+"/"+str(v["n"]),pct(v["alt_valid"],v["n"]),f"{v['off_H'][0]:.2f}",
                       f"{v['on_only']} / {v['off_only']}",interval(v['delta'],100,1)]
                label=labels[a]
            row(y+23+k*18,18,prefix+"  ·  "+label,cells,xx,k%5==0,teal if k%5==0 else ink,k%5==0)
            k+=1
    line(y+203)


def proposals(y,items):
    for i,(label,s,highlight) in enumerate(items):
        if i%2==0:
            rect(x0,y,w,47,"#EFF3F2")
        txt(x0+8,y+8,label,9.9,"H",teal if highlight else grey)
        par(x0+125,y+7,w-134,s,10.25,13.25,maxh=40)
        y+=47
    line(y)

def task_table(y):
    xx=[195,253,316,375,433,489,542]
    tabhead(y,["Question","Cycle","Alone","Risk","Heat","All P","All R","All heat"],xx)
    labels=["Smaller plates","Gym reservations","Free buses","Solar subsidies","Silent rooms","Self-checkout",
            "Mobile orders","Calendars","Tree prizes","Reusable cups","Free admission","Parcel lockers"]
    for i,label in enumerate(labels):
        vals=[]
        for a in ("cycle","plain","risk","heat","every","riskevery","hotevery"):
            q=data["per_question"][a]
            vals.append(f"{round(q['new'][i]*4)} / {round(q['late'][i]*4)}")
        row(y+23+i*17,17,label,vals,xx,i%2==0)
    line(y+227)


head(1,"01   /   Main experiment")
title("Does cycling four paradoxes sustain novelty?")
par(x0,104,w,"<b>Sometimes, with no clear advantage over other ways to intervene.</b> With an explicit novelty request, cycling on repetition alarms produced 29 new, sensible causes in the final four rounds, versus 19 with the request alone. Amplified risk produced 26 and higher temperature produced 25. The estimated gain over the request alone was 0.21 per path, with a 95% interval from −0.04 to +0.48.",11.35,15.5,maxh=70)
lab(183,"Cumulative discoveries per path")
toplines()
lab(408,"Discoveries across 48 paths per policy")
table1(435)
par(x0,668,w,"A discovery is the first sensible mention of a cause absent from that path’s history. New and window columns are counts. Sensible includes repeats, out of 576 proposals overall or 192 late. Pulses are interventions per path. The first eight policies ask for a new cause from round 1. Heat raises intermediate temperature to 1.5. The final two rows omit the request. The model saw its earlier answers throughout.",10.35,14.1,grey,maxh=70)
end()


head(2,"02   /   Persistence and uncertainty")
title("Late discoveries were often isolated")
par(x0,105,w,"Of 48 paths with the instruction and cycling on alarms, 22 added a new cause late. Only ten found one in every four-round window. Nine of those ten also kept at least three of the last four proposals sensible. Instruction alone met that stricter test on eight paths, risk on ten and heat on six.",11.6,15.6,maxh=66)
lab(169,"How many paths kept exploring?")
persist(195)
par(x0,375,w,"None counts paths with zero discoveries. Late requires a discovery in rounds 9–12. Prior + late also requires one before round 9. All windows requires one in each block of four. Late ≥3 adds at least three sensible late answers to Late. Both applies that quality rule to All windows.",10.2,13.3,grey,maxh=43)
lab(429,"Paired differences with 95% intervals")
pairs(455)
par(x0,638,w,"The first four rows compare alarm policies with the same request. Scheduled means intervening every round. Interaction measures how the effect of cycling on alarms changes when the instruction is present. Points are percentage points. Each of 10,000 bootstrap samples draws 12 whole questions with replacement, retaining all starts and draws. The intervals do not adjust for multiple comparisons.",10.3,14,grey,maxh=72)
end()


head(3,"03   /   Timing and matched alternatives")
title("Skipping one cue opened more paths")
par(x0,104,w,"After eight consecutive paradox cues, replaying round 9 with the instruction alone produced 19 discoveries. Reusing cue one produced three. This was a one-step comparison from identical histories. It leaves open whether a longer pause would help or when to resume.",11.5,15.5,maxh=61)
lab(165,"How often did the model see all four cues?")
passes(191)
par(x0,317,w,"The first two columns count paths reaching the fourth and fifth interventions. The last three give discoveries per intervention, grouped by intervention number. Heat uses the same timing without a text cue. Only 21 adaptive paradox paths reached the second pass.",10.2,13.2,grey,maxh=43)
lab(373,"One history, five possible next answers")
fork_table(400)
par(x0,613,w,"Alarm uses the first late alarm on each of 41 eligible paths. R9 uses all 48 scheduled paths. Wins and losses count pairs where just one answer was new, from the paradox perspective. Bits measure intermediate token entropy. The alternatives kept the same history, draw and novelty instruction.",10.2,13.4,grey,maxh=44)
sectionbox(666,"The difference depends on what counts as a new cause","The instruction alone yielded 14 sensible repeats at round 9, compared with 28 for another paradox. Grouping related causes more broadly reduced the discovery gap from 19 versus 3 to 4 versus 2.",65,clay)
end()


head(4,"04   /   Model answers")
title("Two ways a path can diverge")
par(x0,105,w,"These are selected Qwen3-4B answers. The first example follows one conversation through time. The second changes only the next intervention after a common history. The offline viewer includes every answer and its reader judgment.",11.35,15.2,maxh=51)
lab(161,"Coffee shop   /   One path with six alarms")
par(x0,185,w,"The starting idea was that staff prioritize mobile orders. The path found five causes across three windows. Three of those five appeared on paradox rounds, including the first reuse of the access cue in round 11.",10.6,14.2,maxh=43)
proposals(225,[(f"Round {j}  ·  {label}",textat("fast","cycle","a",1,j),True) for j,label in [(2,"Training"),(5,"Crowding"),(11,"Complexity")]])
par(x0,375,w,"The other two were order volume and technical support. All 12 proposals were sensible. On this start and draw, instruction alone and heat each produced three discoveries, risk four. This is a favorable example.",10.1,13.6,grey,maxh=42)
lab(427,"Tree prizes   /   Round 9 after two complete cycles")
par(x0,451,w,"The model had already discussed resource depletion and invasive species. With the starting idea of neglected saplings and draw 2, these four alternatives shared all eight earlier answers.",10.55,14,maxh=42)
proposals(491,[(label,textat("trees","every","a",2,9,alt),hi) for label,alt,hi in [("Paradox  ·  known",None,False),("Instruction  ·  new","plain",True),("Risk  ·  new","risk",True),("Heat  ·  known","heat",False)]])
par(x0,691,w,"Only the paradox answer continued. All four final answers on that path returned to resource scarcity, even as the benefit changed. This path was sensible throughout and stopped discovering after round 3.",10.2,13.6,grey,maxh=44)
end()


head(5,"05   /   Breadth and limits")
title("Where did the extra ideas come from?")
par(x0,105,w,"Free museum admission accounted for five of the ten extra late discoveries over the instruction alone. Cycling gained late on seven questions, tied on three and lost on two. Across all four starts and draws per question, its late discoveries included no mechanism exclusive to the adaptive paradox policy after excluding both supplied starts.",11.2,15,maxh=63)
lab(182,"Discoveries per question   /   Total and late")
task_table(209)
par(x0,448,w,"Each cell shows all discoveries / discoveries in rounds 9–12 across four paths. Cycle, risk and heat intervene on alarms. All P, All R and All heat intervene every round. Alone uses the novelty instruction throughout.",10.25,13.6,grey,maxh=42)
lab(500,"How far did the concepts move?")
par(x0,525,w,"<b>At the broader level, the apparent late lead vanished.</b> Grouping close mechanisms yielded seven late discoveries each for adaptive paradox, instruction alone and risk, and five for heat. No adaptive paradox path discovered a new broad category in all three windows. Only 132 of its 576 answers met the twelve-word request.",10.9,14.3,maxh=63)
par(x0,595,w,"<b>Token entropy and conceptual novelty can diverge.</b> Adaptive paradox averaged 0.77 intermediate bits per token against 1.18 for heat, yet their total discoveries were similar at 129 and 131. The counts do not establish that lower entropy caused a change in ideas.",10.9,14.3,maxh=59)
sectionbox(659,"What this pilot supports","The instruction was the largest driver. One model, one AI reader and twelve familiar questions limit generalization. Test intermittent pauses on unseen questions with independent readers before claiming a specific benefit from paradox.",74)
end()
c.save()
