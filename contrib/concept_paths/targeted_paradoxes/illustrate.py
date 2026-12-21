from pathlib import Path
import json, gzip, html, csv, re
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader
import sys
import target_design as cfg
from report import ci,num,pct,quote,name,ORDER
P=cfg.HERE/"data"
data=json.loads((P/"summary.json").read_text())
G=data["full"]
F=G["frames"]
D=G["delta"]
T=cfg.TARGETS
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1)
c.setTitle("Can we choose the proposed cause? | Qwen3-4B")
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
    line(747);txt(x0,757,"Conceptual exploration    /    19 December 2026    /    NVIDIA RTX 5000 Ada",8.8,"B",grey)
    txt(x1,756,f"{num:02d}    /    04",9.2,"H",teal,True)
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

def vp(x,a,b,col,wt=.6):
    c.setStrokeColor(HexColor(col));c.setLineWidth(wt);c.line(x,H-a,x,H-b)
def dot(x,y,r,col):
    c.setFillColor(HexColor(col));c.circle(x,H-y,r,fill=1,stroke=0)
def txtblock(y,k,body,limit):
    txt(x0,y,k,11,"H",teal)
    par(x0,y+17,w,body,10.8,14.3,ink,maxh=limit-17)
def high(k):
    return teal if k.startswith("p") else clay if k.startswith("r") else blue

head(1,"Results  /  Directional steering")
title("Can a paradox steer the proposed cause?")
par(x0,105,w,"Changing the topic of a temporary prompt shifted which cause Qwen proposed. The strongest paradox gave the largest average shift. Ordinary risk prompts and the topic alone produced comparable shifts.",12.6,17,ink,maxh=54)
txt(x0,171,"24 problems     /     8 paired draws     /     20 conditions     /     3,840 newly generated answers",10.1,"H",teal)
line(193)
lab(208,"How much did the cue favor its intended explanation?")
par(x0,232,w,"For each mechanism, compare its frequency under its matching topic with its frequency under the two other topics. Average those three changes. Points show this selectivity in percentage points. Lines show 95% intervals from resampling whole problems.",10.6,14.1,grey,maxh=44)
loc=lambda v:196+v*12.5
for v in (-2,0,5,10,15,20):
    x=loc(v)
    vp(x,291,428,grey if v==0 else faint,1 if v==0 else .55)
    center(x,275,str(v).replace("-","−"),9,"B",grey)
txt(x1,275,"Estimate   [95% interval]",9,"B",grey,True)
for j,f in enumerate(ORDER):
    y=306+27*j
    est,lo,hi=F[f]["selectivity"]["mean"]
    col=high(f)
    txt(x0,y-7,name(f),10.7,"H",col)
    line(y,loc(lo),loc(hi),col,2)
    vp(loc(lo),y-4,y+4,col,1.3);vp(loc(hi),y-4,y+4,col,1.3)
    dot(loc(est),y,4.6,col)
    txt(x1,y-7,ci([est,lo,hi]),10,"B",ink,True)
line(436)
par(x0,448,w,"The paradox’s estimated advantage over matched risk was <b>3.7 points [−1.2, 8.7]</b> at 1× and <b>2.7 [−4.8, 10.4]</b> at 8×. Both intervals span zero. The experiment leaves open whether paradox framing adds value beyond an equally informative risk prompt.",11,14.6,maxh=46)
lab(514,"What strength changed")
xx=[250,341,430,520]
tabhead(541,["Paradox","Demand","Per case","Rework","Mean"],xx)
for i,f in enumerate(("p1","p8")):
    row(564+i*25,25,name(f),[num(F[f]["selectivity"][t][0]) for t in (*T,"mean")],xx,i==0,teal,True)
par(x0,625,w,"At 1× the work-per-case interval crossed zero, so the planned test of control over all three mechanisms fell short. At 8× all three intervals were positive in the full screen. Increasing gain from 1× to 8× raised the mean by 4.7 points [−0.7, 10.0].",10.8,14.3,maxh=45)
box(681,55,"Control is probabilistic","All three cues elicited their predicted causes together in 5 of 192 matched draws at 8×.")
end()

head(2,"Design  /  Temperature and ordinary risk")
title("Three cues for the same observation")
par(x0,104,w,"Each problem describes a change intended to help, followed by a worse outcome. Qwen gives one possible cause and one measurement. It never sees the mechanism categories. We vary the topic after the same short opening, pairing the sampling noise across branches.",11.2,15,maxh=46)
for j,(label,topic,goal) in enumerate((
    ("ACCESS","Easier for newcomers to start","More demand or a rush of arrivals"),
    ("TAILORING","A closer fit to individual needs","More time or material per case"),
    ("DETECTION","Earlier discovery of mistakes","Corrections or repeated attempts"))):
    y=164+26*j
    if j%2==0:rect(x0,y,w,26,mint)
    txt(52,y+6,label,9.5,"H",teal);txt(138,y+6,topic,10.1);txt(320,y+6,"→",10.2,"H",grey);txt(346,y+6,goal,10.1)
txtblock(261,"What the wording changes","The paradox says greater success makes the overall goal harder. Risk describes that same harm as a possible side effect. Both share the same topic and closing question. At 8× the model amplifies the logit difference between <i>harder</i> and <i>easier</i> on its current history.",64)
lab(336,"How often did each explanation appear?")
par(x0,360,w,"Each targeted percentage reads from its matching cue, with 192 answers per cell. Heat has no topic, so each heat row uses one distribution. The targeted rows need not sum to 100%.",10.5,14,grey,maxh=30)
xx=[245,378,510]
tabhead(402,["Condition","Demand","Work per case","Rework"],xx)
for i,f in enumerate(("heat","hot","lens","p1","r1","p8","r8")):
    rates=[pct(G["counts"][f if f in ("heat","hot") else f+t][t],192) for t in T]
    row(425+i*22,22,name(f),rates,xx,i%2==0,high(f) if f not in ("heat","hot") else ink,f in ("p8","r8"))
par(x0,590,w,"Raising reasoning temperature from 1.1 to 1.5 changed the leading cause in 56 of 192 draws. Rework barely moved, from 7 answers to 8. At 8×, early detection led to 32 rework answers with the paradox and 31 with ordinary risk.",10.9,14.3,maxh=45)
box(648,86,"A general shift can look like precise steering","The access paradox at 8× led to more demand explanations than risk (63 vs 31). It also raised demand under tailoring (37 vs 12) and detection (41 vs 20). Pooled across topics, the demand shares were 25.2% for paradox and 10.9% for risk. Heat 1.1 reached 30.7%.")
end()

def proposal(y,label,k,d,a,col,limit=46):
    txt(45,y+2,label,10.1,"H",col)
    q=html.escape(quote(P,k,d,a))
    return par(162,y,405,"“"+q+"”",10.2,13.3,maxh=limit)

head(3,"Matched examples  /  Verbatim answers")
title("One poster tool, three explanations")
par(x0,104,w,"A print shop introduced a web design tool to cut staff hours. Hours rose. Here is draw 6, with the same question, model opening and sampling noise. Only the temporary cue or reasoning temperature changes.",11.4,15.2,maxh=48)
for i,(f,lab0) in enumerate((("heat","Heat 1.1"),("p1V","Access · 1×"),("p1U","Tailoring · 1×"),("p1R","Detection · 1×"),("r1V","Access risk · 1×"))):
    y=162+i*53
    line(y)
    proposal(y+6,lab0,"posters",6,f,grey if i==0 else high(f))
line(427)
par(x0,439,w,"The three paradoxes shift the unit of investigation from orders, to minutes per design, to errors that require correction. Heat 1.1 also found errors. Heat 1.5 found complexity. This draw shows how a cue can make a direction easier to request. It provides no evidence that temperature could never reach it.",10.7,14.1,maxh=57)
lab(508,"A risk prompt can also find a different cause")
par(x0,533,w,"After a bike workshop added a diagnostic tool, mechanic hours rose. In draw 4, the early-detection risk prompt names a particularly concrete mechanism.",10.6,14.1,grey,maxh=29)
for j,(a,label) in enumerate([("heat","Heat 1.1"),("r1R","Detection risk"),("p1R","Paradox · 1×")]):
    y=573+49*j
    line(y)
    proposal(y+5,label,"repairs",4,a,grey if j==0 else high(a),42)
txt(x0,724,"Illustrations selected after reading. Whitespace is normalized and the shared answer prefix is restored.",9,"L",grey)
end()

head(4,"Evidence quality  /  Reproducibility")
title("How much should we trust the labels?")
par(x0,105,w,"Qwen classified every proposal twice with the list of categories reversed. A separate AI assistant read a shuffled, condition-hidden sample of 312 answers. The two category orders agreed on 66.8%. The assistant and the combined Qwen screen agreed on 67.9%.",11.4,15.3,maxh=48)
lab(172,"Does the alternative suggest something to measure?")
par(x0,196,w,"The audit used one paired draw per problem. Each frame has 72 proposals. The last column also requires a different mechanism from heat 1.1 and an observation linked to that mechanism.",10.6,14.1,grey,maxh=42)
xx=[234,356,496]
tabhead(240,["Frame","Predicted cause","Also measurable","Also new vs heat"],xx)
for i,f in enumerate(("p1","r1","p8","r8")):
    values=[sum(data[part]["counts"][f+t][t] for t in T) for part in ("reader","measured")]
    values.append(sum(data["redirection"]["linked"][f]["detail"][t]["linked"] for t in T))
    row(263+24*i,24,name(f),[f"{v} / 72" for v in values],xx,i%2==0,high(f),True)
par(x0,371,w,"The audit offers little support for a paradox advantage. Its estimated 1× selectivity difference was −4.2 points [−19.4, 11.8]. Restricting the full screen to mechanisms chosen in both category orders, with all proposals still in the denominator, gave +0.3 [−3.3, 3.7].",10.7,14.1,maxh=44)
box(430,85,"A concrete labeling error","In the shortened grant form example, draw 5, two answers attribute rising review hours to more applications. The screen calls one demand and the other work per case. The archived labels remain unchanged. The viewer lets you inspect both answers and the two votes.")
txtblock(535,"Run and uncertainty","Qwen3-4B in BF16 on a local RTX 5000 Ada. Twelve prior and twelve fresh problems span queues, resource use and workload. We used two phrasings, four draws each. Intervals resample the 24 whole problems 10,000 times. They exclude judgment error and do not adjust for multiple comparisons.",78)
txtblock(626,"What this run can establish","Mehdi’s runtime inserted text embeddings for 40 reasoning steps. All final answers used temperature 1.1 without the cue. No vectors were fitted. The results concern stated explanations on these problems. They leave open the model’s internal process and whether the ideas are novel outside this sample.",80)
line(708)
txt(x0,720,"The companion report, viewer and replication archive include the exact prompts, outputs, labels and analysis.",9,"B",grey)
end()
c.save()
assert len(PdfReader(file).pages)==4
