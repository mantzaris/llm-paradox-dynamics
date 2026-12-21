from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_rhythm as cfg
P=cfg.HERE/"data"
study=json.loads((P/"summary.json").read_text())
data=study["pooled"]
E=data["totals"]
A=data["forks"]
U=json.loads((P/"sensitivity.json").read_text())["pooled"]
Z=json.loads((P/"overlap.json").read_text())["pooled"]
old=study["prior"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("Repeated pauses | Thirty rounds of conceptual exploration")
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


def pct(x,n):
    return f"{100*x/n:.1f}%"
def interval(v,scale=1,places=2):
    lo,mid,hi=v[1]*scale,v[0]*scale,v[2]*scale
    return f"{mid:+.{places}f}  [{lo:+.{places}f}, {hi:+.{places}f}]".replace("-","−")
def sectionbox(y,title,body,height=64,color=teal):
    rect(x0,y,w,height,mint if color==teal else sand)
    rect(x0,y,3,height,color)
    txt(57,y+9,title,10.8,"H",color)
    par(57,y+27,w-26,body,10.3,13.6,maxh=height-28)

def textat(key,arm,s,d,j,part="fresh"):
    b=cfg.base.read(P/part,key)
    p=next(p for p in b["paths"] if (p["arm"],p["start"],p["draw"]%2)==(arm,s,d-1))
    r=p["steps"][j-1]
    return "“"+html.escape(" ".join(r["text"].split()))+"”"

families=["p","r","t"]
labels=["Paradox","Amplified risk","Higher temperature"]
def caption(y,text,mh=36):
    par(x0,y,w,text,9.3,12.1,grey,maxh=mh)
def text(y,text,mh=60):
    par(x0,y,w,text,11.1,15.0,maxh=mh)
def sign(n):
    return ("+" if n>0 else "")+str(n).replace("-","−")
def ci(v,i=1,places=2):
    return f"[{v[i]:+.{places}f}, {v[i+1]:+.{places}f}]".replace("-","−")
def signed(x,p=2):return f"{x:+.{p}f}".replace("-","−")
names={"plain":"Instruction alone","p6":"Paradox 6+2","p8":"Paradox 8+2","r6":"Risk 6+2","r8":"Risk 8+2","t6":"Temperature 6+2","t8":"Temperature 8+2"}
def shade(v):
    if v==0:return "#F2F5F3"
    target=(50,150,135) if v>0 else (229,137,73)
    ratio=.12+min(.68,abs(v)/30)
    return "#"+"".join(f"{round((1-ratio)*255+ratio*x):02x}" for x in target)
def pause(a,i):
    t=A[a+"_"+str(i)]
    lo,hi=t["continued"]["new"],t["paused"]["new"]
    return f"{lo} → {hi}  ({sign(hi-lo)})"
def at(id,s,d,a,j):
    part=next(p for p,ts in cfg.GROUPS.items() if id in [t["id"] for t in ts])
    b=cfg.base.read(P/part,id)
    p=next(p for p in b["paths"] if (p["arm"],p["start"],p["draw"]%2)==(a,s,d-1))
    r=p["steps"][j-1-cfg.start(a)]
    return "“"+html.escape(" ".join(r["text"].split()))+"”"


head(1,"01   /   Thirty-round comparison")
title("Do repeated pauses sustain novelty?")
par(x0,104,w,"<b>The novelty instruction alone led in the final ten rounds.</b> It yielded 57 new, plausible explanations, compared with 39 after cycling six paradox cues and 34 after cycling eight. Matched risk and temperature schedules finished within two discoveries of paradox.",12.2,16.5,maxh=51)
lab(173,"How many plausible causes appeared for the first time?")
caption(196,"Each row covers 96 paths on 24 questions. The last ten rounds are the primary comparison. A cause earns credit only on its first mention per path, including the original starting idea in the history.",29)
xx=[236,307,379,453,528]
tabhead(234,["Schedule","1–10","11–20","21–30","All 30","All blocks¹"],xx)
for i,a in enumerate(cfg.MAIN):
    row(257+i*23,23,names[a],[E[a][k] for k in ("early","middle","late","full","all_blocks")],
        xx,i%2==0,teal if a in ("p6","p8") else ink,a in ("p6","p8"))
line(418)
caption(427,"¹ The final column counts paths with at least one discovery in each ten-round block. Other columns count discoveries. Risk uses the same four benefits and amplification as paradox.",29)
lab(476,"Same number of interventions, different spacing")
for i,g in enumerate((6,8)):
    y=522+29*i
    txt(44,y+1,str(g)+" + 2",10,"B")
    for j in range(30):
        off=j%(g+2)>=g
        x=90+j*15.98
        rect(x,y,14.8,19,teal if off else "#DFE8E9")
        center(x+7.4,y+4,str(j+1),8,"B",white if off else ink)
caption(587,"Dark cells are ordinary rounds. The novelty instruction and the complete list of earlier proposals remain in place. Each cycle schedule uses 24 interventions and three two-round pauses.",31)
sectionbox(640,"A useful pause can still be part of a weaker schedule","After eight injections, pausing sometimes helped the model find a cause it had missed. Yet only one of 96 paths found a new cause at both later breaks. Most of the plausible answers in rounds 21–30 returned to familiar explanations.",86)
end()
head(2,"02   /   The value of each break")
title("A third pause can still help")
text(104,"At the last 8+2 break, pausing produced 13 discoveries versus five when guidance continued. The corresponding 6+2 comparison was a tie. Each break tests just the next two answers, keeping the starting idea and all earlier proposals fixed.",51)
lab(171,"Pause or continue from exactly the same history?")
caption(194,"Each cell reads continued → paused (change) for the next two proposals on 96 paths. Only the first break was previously observed. Each later comparison includes the model’s earlier pauses.",30)
xx=[243,370,497]
tabhead(232,["Schedule","First pause","Second pause","Third pause"],xx)
for i,a in enumerate(cfg.CYCLING):
    row(255+25*i,25,names[a],[pause(a,j) for j in (1,2,3)],xx,i%2==0,teal if i<2 else ink,i<2)
line(405)
lab(426,"What did the second and third pauses add on average?")
caption(450,"Extra discoveries per path per two-answer pause. The thicker bars show individual 95% intervals. Thin bars account for all six schedules together. Values to the right use the individual intervals.",30)
bound=max(abs(x) for v in data["later"].values() for x in v)
import math
extent=math.ceil(bound*10)/10 or .1
left,right=165,410
X=lambda v:left+(v+extent)/(2*extent)*(right-left)
for v in (-extent,0,extent):
    x=X(v)
    poly([(x,491),(x,615)],grey if not v else faint,0,1 if not v else .6)
    center(x,618,"0" if not v else signed(v,1),8.8,"L",grey)
for i,a in enumerate(cfg.CYCLING):
    y=500+21*i
    v=data["later"][a]
    txt(44,y-6,names[a],9.7,"B")
    line(y,X(v[3]),X(v[4]),grey,1)
    line(y,X(v[1]),X(v[2]),teal,3.3)
    dot(X(v[0]),y,4.6,white)
    dot(X(v[0]),y,3.7,teal)
    center(497,y-6,interval(v),9.7,"B",teal)
sectionbox(649,"How strong is the evidence for 8+2?","Across 192 later breaks, pausing after eight paradox cues yielded 30 discoveries versus 12 with continued guidance. The adjusted 95% interval was +0.005 to +0.182 per break. Comparisons with the pause effects for risk and temperature remained uncertain.",80,clay)
end()
head(3,"03   /   Timing and overlap")
title("Paradox lost ground between pauses")
text(104,"With paradox 8+2, the model found 31 more causes on the pause rounds than instruction alone found at the same times. It also found 79 fewer on the guided rounds. The loss over 30 rounds was 48. These comparisons include the effects of different earlier histories.",51)
lab(174,"Where did the discoveries occur?")
caption(198,"Each entry compares the same absolute rounds with the instruction alone. The six pause rounds are ordinary generation. The other 24 have paradox, risk or increased intermediate temperature.",29)
xx=[213,287,380,477,535]
tabhead(237,["Schedule","On¹","Δ on","Pause¹","Δ pause","Net"],xx)
for i,a in enumerate(cfg.CYCLING):
    b=Z[a[1]]["counts"]
    v,u=b[a],b["plain"]
    a1=v["full_on"]-u["full_on"]
    b1=v["full_off"]-u["full_off"]
    row(260+i*23,23,names[a],[v["full_on"],sign(a1),v["full_off"],sign(b1),sign(a1+b1)],xx,i%2==0)
line(398)
caption(407,"¹ On and Pause are actual counts. The changes subtract discoveries with instruction alone in those same rounds. Net is the difference over 30 rounds.",30)
lab(455,"Did any late causes appear only on one path?")
caption(479,"For each draw, exclude both starting ideas and anything mentioned, even weakly, by any of the other three schedules through round 30. Each cell counts the late discoveries that remain.",30)
xx=[224,334,431,527]
tabhead(519,["Calendar","Instruction","Paradox","Risk","Temperature"],xx)
for i,g in enumerate(("6","8")):
    b=Z[g]["counts"]
    row(542+25*i,25,g+" on, 2 off",[b[a]["late_absent"] for a in ["plain","p"+g,"r"+g,"t"+g]],xx,i%2==0)
line(592)
caption(600,"The reference is the same instruction-only path for both rows. The three paths used to judge overlap change with the calendar. Absence here is specific to this sample.",30)
sectionbox(649,"The two stages of generation showed opposite changes in entropy","At the two later 8+2 paradox breaks, pausing cut repeated wording from 138 to 76 out of 384 answers. Only 18 more new causes appeared. Intermediate entropy fell from 0.862 to 0.729 bits per token while final-answer entropy rose from 0.595 to 0.727.",80)
end()
head(4,"04   /   Matched proposals")
title("When a pause changes the explanation")
text(104,"These examples show the first answer after a fork. Each side starts with the same earlier proposals. We selected both examples after grading. The complete set of 1,728 comparisons is available in the offline viewer.",50)
def example(top,id,s,d,arm,pause_no,lag,heading,context,why):
    j=cfg.cut(arm,pause_no)+lag
    txt(44,top,heading,13.4,"H")
    txt(568,top+3,f"{names[arm]}   /   Pause {pause_no}   /   Round {j}",9.4,"H",grey,True)
    par(44,top+23,524,context,10.5,13.7,maxh=29)
    y=top+58
    for i,a in enumerate([arm,arm+"_"+str(pause_no)]):
        x=44+267*i
        rect(x,y,257,104,mint if i==0 else "#EFF3F2")
        txt(x+12,y+9,"PAUSE" if i==0 else "CONTINUE",8.7,"H",teal if i==0 else grey)
        par(x+12,y+27,233,at(id,s,d,a,j),10.7,14,maxh=72)
    par(44,top+171,524,why,10.5,13.8,maxh=43)
example(166,"faq","b",1,"p8",3,1,"Why did support calls rise?", "By round 28 the model had already cited fatigue, delays and technical errors. Twelve rounds had passed without a new cause. The two alternatives below start from that point.", "Pausing shifted the explanation to language access. Continuing repeated round 7. None of the matched instruction, risk or temperature paths mentioned translation. The next paused answer returned to technical problems.")
example(396,"delivery","b",2,"p6",3,1,"Why did delivery vans travel farther?", "The model had already suggested that full lockers forced return visits and that drivers extended routes. Here, the new idea appeared when paradox guidance continued.", "The continued answer suggests overlap between routes. The paused answer repeats the longer-route explanation. Both count as the same family under a broader definition, so this distinction depends on how finely we classify causes.")
sectionbox(636,"What did repeated discovery look like on one path?","In round 16 a 6+2 pause brought up bicycle modifications that create new stress points. The next pause suggested that waiting for service allowed wear to accumulate. This was the only 6+2 paradox path with a discovery at both later breaks.",88)
end()
head(5,"05   /   Robustness and limits")
title("Most sensible answers revisited an idea")
text(104,"In rounds 21–30, 624 of 663 sensible answers under paradox 6+2 repeated a known cause. With 8+2, 607 of 641 did. Grading the same proposals in different ways changed how much novelty we counted. Neither paradox schedule showed a consistent late advantage.",50)
lab(171,"How much do the grades matter?")
caption(195,"New plausible causes in rounds 21–30. Main uses inherited grades and assisted review. Broad merges related mechanisms. Uniform labels every proposal with one text classifier per question.",30)
xx=[224,315,420,525]
tabhead(231,["Schedule","Main","Broad","Uniform","Sensible¹"],xx)
for i,a in enumerate(cfg.MAIN):
    row(254+21*i,21,names[a],[E[a]["late"],E[a]["broad_late"],U["uniform"]["totals"][a]["late"],
        pct(E[a]["valid_late"],960)],xx,i%2==0)
line(401)
caption(410,"¹ Sensible includes repetitions, with 960 opportunities per schedule. The uniform check removes every tested wording from its labeled training set. Both readings depend on prior judgments.",30)
lab(455,"What the model was asked to do")
rect(44,482,w,48,mint)
par(56,491,502,"<b>Use a different causal mechanism from every idea listed so far, including the current idea.</b>",11.2,14.6,teal,maxh=31)
text(545,"Each question had two starts and two draws per start. Paradox and risk used contrastive gain 8. The heat control raised intermediate temperature from 0.6 to 1.5. Final temperature stayed at 1.1.",46)
text(602,"The intervals use 10,000 resamples of whole questions. One AI reader saw suggested grades for new proposals. Schedule and round were hidden. No independent human reader checked the ratings.",46)
sectionbox(661,"What remains uncertain?","This exploratory extension reused the first breaks and the same 24 questions. Alternative grades weakened the evidence for the later 8+2 gain. A fresh test needs new questions and independent readers.",69,clay)
end()
c.save()
