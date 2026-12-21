from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_adaptive as cfg
P=cfg.HERE/"data"
data=json.loads((P/"summary.json").read_text())
E=data["totals"]
A=data["arms"]
F=data["forks"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("Adaptive intervention after repetition | Qwen3-4B")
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


def textat(key,arm,s,d,j,off=False):
    b=cfg.read(P/"paths",key)
    p=next(p for p in b["paths"] if (p["start"],p["draw"],p["arm"])==(s,d-1,arm))
    r=p["steps"][j-1]
    if off:r=r["off"]
    return "“"+html.escape(" ".join(r["text"].split()))+"”"


from itertools import accumulate
late=json.loads((P/"late_summary.json").read_text())
order=("ap","p","yoke","cool","ar","r","arb","ah","hot","base")
names=dict(cfg.LABELS,arb="Adaptive risk / because",cool="Adaptive with pause",yoke="Replayed timing")
def pct(x,n):
    return f"{100*x/n:.1f}%"
def interval(v):
    return f"{v[0]:+.2f}   [{v[1]:+.2f}, {v[2]:+.2f}]".replace("-","−")
def cum(a):
    return [x/48 for x in accumulate(data["curves"][a]["new"])]
def summarytable(y):
    cols=[227,288,351,421,485,542]
    tabhead(y,["Policy","Pulses","New / path","New total","Late new","Late paths","Usable"],cols)
    for i,a in enumerate(order):
        e=E[a]
        vals=[f"{e['on']/48:.1f}",f"{e['new']/48:.2f}",str(e["new"]),str(e["late"]),
              str(e["late_paths"])+"/48",pct(e["valid"],576)]
        row(y+23+i*19.5,19.5,names[a],vals,cols,i%2==0,teal if a=="ap" else ink,a=="ap")
    line(y+218)
def coverage_chart():
    vals=[("ap",teal,0),("p",blue,1),("ar",clay,2),("hot","#7C657D",1)]
    for x,(a,c1,style) in zip((52,193,338,459),vals):
        legend(x,212,names[a],c1,style)
    lim=max(1.,int(max(cum(a)[-1] for a,_,_ in vals)*2+1)/2)
    chart(72,243,480,116,[(cum(a),c1,style) for a,c1,style in vals[::-1]],
          [i*.5 for i in range(int(lim*2)+1)],lim)
def phases_table(y):
    xx=[244,319,394,471,537]
    tabhead(y,["Policy","1–4","5–8","9–12","All three","None"],xx)
    for i,a in enumerate(("ap","p","yoke","cool","ar","r","ah","hot")):
        row(y+23+i*19,19,names[a],[E[a][m] for m in ("early","mid","late","all_windows","none")],
            xx,i%2==0,teal if a=="ap" else ink,a=="ap")
def rate_table(y):
    xx=[209,285,365,476]
    tabhead(y,["Eligible pulses","Pairs","New with","New without","Gain in percentage points"],xx)
    for i,(a,label) in enumerate((("all","All pulses"),("first","First pulse"),("subsequent","Further pulses"),("late","Rounds 9–12"),("confirmed","Confirmed repeats"))):
        v=F[a]
        delta,lo,hi=[100*q for q in v["delta"]]
        vals=[v["n"],v["on"],v["off"],f"{delta:+.1f}   [{lo:+.1f}, {hi:+.1f}]".replace("-","−")]
        row(y+23+i*20,20,label,vals,xx,i%2==0,teal if i==0 else ink,i==0)
def compare_table(y):
    xx=[220,298,376,454,532]
    tabhead(y,["Intervention","First new","Late new","Late usable","First bits","Late bits"],xx)
    for i,(label,a,b) in enumerate([("Paradox","ap","p"),("Risk / while","ar","r"),("Risk / because","arb","rb"),
                                   ("Temperature 1.5","ah","hot"),("No intervention","base","base")]):
        v,u=data["first_pulse"][a],late["arms"][b]
        vals=[f"{v['off']}/{v['n']}",f"{u['off']}/{u['n']}",pct(u['alt_valid'],u['n']),
              f"{v['off_H'][0]:.2f}",f"{u['off_H'][0]:.2f}"]
        row(y+23+i*20,20,label,vals,xx,i%2==0,teal if i==0 else ink,i==0)
def paired_table(y):
    xx=[265,415,535]
    tabhead(y,["Adaptive paradox minus…","New / path","Late / path","Pulses"],xx)
    for i,a in enumerate(("p","yoke","cool","ar","r","arb","ah","hot")):
        d=data["diff"]["ap-"+a]
        vals=[interval(d["new"]),interval(d["late"]),f"{d['on'][0]:+.2f}".replace("-","−")]
        row(y+23+i*18.3,18.3,names[a],vals,xx,i%2==0)
def sectionbox(y,title,body,height=64,color=teal):
    rect(x0,y,w,height,mint if color==teal else sand)
    rect(x0,y,3,height,color)
    txt(57,y+9,title,10.8,"H",color)
    par(57,y+27,w-26,body,10.3,13.6,maxh=height-28)
def quote_pair(y,key,s,d,j,letter,topic,comment):
    txt(x0,y,letter+"   "+topic,12.3,"H")
    txt(x1,y+2,f"Start {s.upper()}   /   Draw {d}   /   Round {j}",9,"B",grey,True)
    line(y+22)
    for dx,offset,who,col in ((0,False,"WITH ADAPTIVE PARADOX",teal),(268,True,"SAME HISTORY, WITHOUT THE PULSE",clay)):
        txt(x0+dx,y+30,who,8.4,"H",col)
        par(x0+dx,y+46,253,textat(key,"ap",s,d,j,offset),10.5,13.2,font="L",maxh=53)
    par(x0,y+105,w,comment,10.4,13.8,grey,maxh=43)

head(1,"01   /   Twelve-round experiment")
title("Does intervening on repetition work?")
par(x0,108,w,"<b>Sometimes a pulse changed the next idea. Sustained exploration was rare.</b> Adaptive paradox found 33 new, sensible ideas across 48 paths. Repeated paradox found 49, adaptive risk found 44 and repeated heat found 14. Only three adaptive paradox paths added an idea in the final four rounds.",11.7,16,maxh=66)
lab(185,"Cumulative new ideas per path")
coverage_chart()
lab(411,"Novelty, effort and sensibility")
summarytable(440)
par(x0,671,w,"Each policy had 48 paths of 12 proposals. Pulses are means per path. New ideas are first visits within a path, including the starting idea in its history. Late covers rounds 9–12. Late paths added at least one idea then. Usable is the share of 576 answers judged sensible, including repeated ideas.",10.3,13.6,grey,maxh=62)
end()

head(2,"02   /   Timing and persistence")
title("The detector fired almost every round")
par(x0,106,w,"A frozen sentence encoder compared the latest answer with every earlier idea. A cosine of 0.45 after the first answer or 0.85 thereafter triggered a pulse next round. The detector fired on <b>469 of 528 eligible decisions</b> and on 182 of the last 192. Once the model settled on a phrase, nearly every round brought another intervention.",11.1,15,maxh=62)
lab(171,"When did the ideas arrive?")
phases_table(196)
par(x0,381,w,"The three windows count discoveries. The last two columns count paths with a discovery in all three windows or no discovery at all. Adaptive paradox repeated the preceding topic in 441 of 576 answers. Only six paths added at least two ideas.",10.1,13.6,grey,maxh=46)
lab(440,"What did adaptive paradox gain or give up?")
paired_table(465)
par(x0,644,w,"Entries are paired mean differences per path. Brackets give 95% intervals from 10,000 whole-question resamples. Eleven of the 16 discoveries lost to repeated paradox came in the first round, before an alarm was possible.",10.1,13.4,grey,maxh=43)
par(x0,696,w,"<b>Timing control.</b> Replaying the other draw’s schedule preserved the same number of pulses and gave 35 discoveries. The two schedules shared 416 pulse positions, limiting how sharply timing could be tested.",10.6,14,ink,maxh=44)
end()

head(3,"03   /   Identical histories")
title("The largest gain came at the first alarm")
par(x0,108,w,"Every time adaptive paradox fired, we generated a second answer with the pulse disabled. Both branches saw the exact same earlier proposals and shared the same random draws. Only the original answer entered the next round.",11.2,15.4,maxh=60)
lab(176,"What changed when we disabled one pulse?")
rate_table(203)
par(x0,338,w,"A confirmed repeat means that the preceding answer was sensible and its topic had appeared before. Rows overlap. The gain is the difference in discovery rates with a paired 95% interval. The first pulse added 14.6 percentage points. Subsequent pulses added 3.1 points.",10.3,13.8,grey,maxh=56)
lab(404,"What if another intervention saw the same history?")
compare_table(431)
par(x0,566,w,"At the first alarm, all adaptive controls still shared the same history. For the late test we took the first alarm in rounds 9–12 on each adaptive paradox path and drew two fresh samples per intervention. The 96 attempts per setting measure the immediate response at a late alarm. Bits are mean intermediate token entropies.",10.5,14.1,grey,maxh=62)
sectionbox(648,"Higher token uncertainty did not guarantee a new idea","At the first alarm, paradox and both risk wordings found 9 new ideas each. Heat found one, with about twice the entropy. At late alarms all five approaches produced at most four discoveries in 96 attempts. These results leave the contribution specific to paradox unresolved.",86)
end()

head(4,"04   /   Reading the paths")
title("A new explanation can also repeat")
par(x0,105,w,"These selected, verbatim pairs show what changed with the same history and random draws. The offline viewer contains all paths, all 469 no-pulse comparisons and 480 fresh late answers.",11,14.9,maxh=45)
quote_pair(157,"trees","b",1,9,"01","A prize for planting trees",
           "Eight answers had focused on removal. Round 9 introduced the fit between species and site. The next three answers repeated that new explanation. A fresh paradox sample at the same point suggested competition for resources.")
quote_pair(313,"shoe","b",1,7,"02","A children’s workshop about shoes",
           "The path went from footprints to making shoes to storing them. The next answers awkwardly combined bags and footprints. Returning to shoe design in round 11 earned no extra credit.")
quote_pair(467,"quiet","b",2,12,"03","Why silent rooms could make an office louder",
           "The mechanism shifted from behavior to perception. We counted the shift. Requiring a physical increase in sound would remove this discovery and leave just two late additions for adaptive paradox.")
line(622)
txt(x0,633,"Design and limits",11.8,"H")
par(x0,655,w,"Twelve new questions crossed two starting ideas and two draws. Six asked for creative themes and six for plausible causes. One AI reader scored shuffled answers with policy and position hidden. Adaptive paradox found only seven new causal mechanisms. Cues used 8× logit guidance for 40 tokens. Heat raised temperature from 0.6 to 1.5. All final answers used 1.1. The findings apply to these questions and this model.",10.4,14,maxh=80)
end()
c.save()
