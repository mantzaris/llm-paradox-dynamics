from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_pauses as cfg
P=cfg.HERE/"data"
study=json.loads((P/"summary.json").read_text())
data=study["fresh"]
E=data["totals"]
A=data["effects"]
F=data["matched"]
old=study["prior"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("Pauses and sensible novelty | Qwen3-4B")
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

names=dict(cfg.LABELS,heat="Alternating temperature",heatall="Continuous temperature",
           reverse="Pause first",resume="Eight, then alternate",stop="Eight, then pause")
def textat(key,arm,s,d,j,alt=False,part="fresh"):
    b=cfg.base.read(P/part,key)
    p=next(p for p in b["paths"] if (p["arm"],p["start"],p["draw"]%2)==(arm,s,d-1))
    r=p["steps"][j-1]
    if alt:r=r["fork"]["next"]
    return "“"+html.escape(" ".join(r["text"].split()))+"”"


head(1,"01   /   Main comparison")
title("When does a pause help?")
par(44,105,w,"<b>Alternating from the first round did little for sustained novelty.</b> The clearest gain came when Qwen3-4B paused after eight consecutive paradoxes. Keeping the cues off then worked about as well as bringing them back.",12.5,17.2,maxh=56)
def schedule(y,label,a,color):
    txt(44,y+1,label,10.2,"B")
    for j,symbol in enumerate(cfg.PLANS[a]):
        x=195+j*30.5
        rect(x,y,26,16,color if symbol=="P" else "#E8ECEA")
        center(x+13,y+1.4,"P" if symbol=="P" else "–",9.2,"H",white if symbol=="P" else grey)
txt(44,177,"TWELVE ANSWERS PER PATH",9.1,"H",teal)
txt(568,177,"P   Paradox      /      –   Instruction alone",9.1,"B",grey,True)
for j,r in enumerate(["alt","continuous","resume","stop"]):
    schedule(198+j*21,names[r],r,teal if j==0 else clay if j==1 else blue)
par(44,291,w,"Every answer kept the novelty instruction and the full list of earlier proposals. Four benefit phrases cycled in the same order, advancing only when a cue was used.",10.4,13.8,grey,maxh=30)
lab(335,"New mechanisms in rounds 9–12")
txt(44,357,"One count per first sensible explanation on a path. Each schedule had 48 paths and 192 late answers.",10,"L",grey)
for j,r in enumerate(["alt","continuous","plain","risk","heat","riskall","heatall","resume","stop"]):
    y=384+j*22.2
    col=teal if j==0 else clay if j==1 else blue if j>=7 else "#71888C"
    v=E[r]["late"]
    txt(44,y,names[r],10,"B" if j in (0,1,7,8) else "L",ink)
    rect(180,y+2,310,9,"#EDF1EF")
    rect(180,y+2,310*v/40,9,col)
    txt(516,y-1,str(v),10.6,"H",ink,True)
    txt(568,y,pct(E[r]["late_valid"],192),9.3,"B",grey,True)
line(589)
txt(44,596,"The rightmost column shows the share of late answers that made sense, including repeated causes.",9.3,"L",grey)
sectionbox(624,"Primary comparison     /     +0.04 new mechanisms per path",
    "Alternating yielded 20 first visits and continuous cycling yielded 18. The paired 95% interval was −0.17 to +0.23 per path. Each schedule found at least one late idea on 15 of 48 paths.",78)
txt(44,714,"Exploratory pilot    /    12 new questions × 2 starting ideas × 2 draws    /    One AI reader",9.3,"B",grey)
end()


head(2,"02   /   Persistence")
title("Did the model keep exploring?")
par(44,106,w,"The first four answers often introduced a new explanation. Discoveries slowed across all schedules. Starting with a paradox and pausing every other round produced just two first visits in the final round.",11.7,15.6,maxh=48)
lab(171,"Cumulative first visits per path")
legend(44,198,"Alternating paradox",teal)
legend(184,198,"Continuous paradox",clay,1)
legend(326,198,"Instruction alone",blue,2)
legend(450,198,"Eight, then pause","#76609C",1)
chart(73,230,478,125,[(cum("plain"),blue,2),(cum("continuous"),clay,1),(cum("alt"),teal,0),
                       (cum("stop"),"#76609C",1)],(0,1,2,3),3.1)
lab(405,"A stricter test of sustained novelty")
par(44,428,w,"We required a discovery in each four-round window and at least three sensible answers in the final four. The last column counts paths meeting both criteria, out of 48.",10.5,13.5,grey,maxh=30)
xx=[217,270,321,381,461,535]
tabhead(468,["Schedule","1–4","5–8","9–12","Total","All windows","Both"],xx)
arms=["alt","continuous","plain","risk","heat","riskall","heatall","reverse","blocks","resume","stop"]
for j,a in enumerate(arms):
    v=E[a]
    row(491+18*j,18,names[a],[v[k] for k in ["early","mid","late","new","all_windows","strong"]],xx,
        j%2==0,teal if j==0 else ink,j in (0,5))
line(690)
par(44,701,w,"Window and total columns count discoveries across all 48 paths. Continuous amplified risk led on the stricter test, with 16 qualifying paths. Continuous temperature had the largest total at 146 discoveries.",9.8,13,grey,maxh=40)
end()


head(3,"03   /   Shared histories")
title("What happened after eight cues?")
par(44,105,w,"The three schedules below shared the exact first eight answers. At round 9, two schedules paused. One then resumed the cycle on rounds 10 and 12. The other kept only the novelty instruction.",11.5,15.4,maxh=47)
lab(168,"Where the additional discoveries occurred")
def stacked(top,part,label):
    txt(44,top,label,10.4,"H",grey)
    for j,a in enumerate(cfg.LATE):
        y=top+23+j*27
        v=study[part]["totals"][a]
        first=v["ninth_new"]
        tail=v["post"]
        txt(44,y+2,names[a],10.2,"B")
        x=177
        for val,col in [(first,clay),(tail,teal)]:
            rect(x,y,val*8.8,18,col)
            center(x+val*4.4,y+2,str(val),10,"H",white)
            x+=val*8.8
        txt(560,y+2,str(tail+first),10.8,"H",ink,True)
rect(44,198,11,10,clay);txt(61,196,"Round 9",10,"B",clay)
rect(127,198,11,10,teal);txt(144,196,"Rounds 10–12",10,"B",teal)
txt(560,196,"Late total",9.6,"B",grey,True)
stacked(224,"fresh","New questions    /    All four late rounds newly sampled")
stacked(342,"prior","Earlier questions    /    Round 9 and the continuous path were already recorded")
line(449)
par(44,461,w,"<b>The timing differed.</b> On new questions, leaving the cues off added 4 discoveries at round 9 and 16 over the next three rounds relative to continuous cycling. On earlier questions, all 16 additional discoveries occurred at round 9.",11,14.4,maxh=45)
lab(524,"Was there a second discovery?")
xx=[251,341,440,532]
tabhead(552,["New questions","New at R9","New later","Both","≥2 later"],xx)
for j,a in enumerate(cfg.LATE):
    v=E[a]
    row(575+j*21,21,names[a],[v[k] for k in ("ninth_new","after9","repeat_gain","post_two")],xx,j%2==0)
par(44,645,w,"Counts are paths out of 48. Later means rounds 10–12. Both requires at least one discovery then and one at round 9.",9.5,12.5,grey,maxh=27)
sectionbox(676,"Restarting produced no clear gain",
    "Resuming beat staying off on 9 paths, lost on 9 and tied on 30. The difference was +0.02 discoveries per path, with a paired 95% interval from −0.15 to +0.21.",61)
end()


head(4,"04   /   Examples")
title("Two ways the same history can end")
par(44,105,w,"These selected answers show what counted as a new explanation. The offline viewer includes every answer, both starting ideas and both draws. All quoted text below is model output.",11,14.8,maxh=44)
lab(151,"News alerts    /    Context or overload?")
par(44,176,w,"Why might readers remember less after receiving instant alerts? The starting idea was interrupted attention. In draw 2, alternating paradox had already produced two distinct causes.",10.5,14,grey,maxh=30)
def sample(y,tag,s,color=teal,ht=53):
    rect(44,y,w,ht,mint if color==teal else sand if color==clay else "#EDF2F6")
    txt(55,y+8,tag,9.1,"H",color)
    par(176,y+7,380,s,10.35,13.2,maxh=ht-8)
sample(218,"01    Overload",textat("alerts","alt","a",2,1),blue,42)
sample(264,"05    Shallow encoding",textat("alerts","alt","a",2,5),blue,42)
sample(310,"12    Pause",textat("alerts","alt","a",2,12),teal,47)
sample(361,"12    Next paradox",textat("alerts","alt","a",2,12,True),clay,47)
par(44,418,w,"At round 12 the pause introduced missing context. The next paradox repeated overload. This was a direct comparison with identical earlier answers and sampling draws.",10.4,13.6,grey,maxh=28)
lab(459,"Free returns    /    Three new explanations")
par(44,484,w,"Why would fewer customers come back? With refund delays as the start, draw 2 kept returning to perceived product quality. After eight cues, the two schedules that paused produced exactly the same next three answers.",10.4,13.6,grey,maxh=43)
sample(536,"09    Fatigue",textat("returns","stop","a",2,9),teal,42)
sample(582,"10    Impulse buying",textat("returns","stop","a",2,10),teal,42)
sample(628,"11    Stigma",textat("returns","stop","a",2,11),teal,42)
par(44,682,w,"Continuous paradox repeated perceived value in rounds 10 and 11. Continuous temperature found another route at round 12. "+textat("returns","heatall","a",2,12),10.7,14.3,maxh=51)
end()


head(5,"05   /   Measurement")
title("What the comparison establishes")
par(44,106,w,"A pause can change the next idea even when the model samples from a more concentrated token distribution. The effect depended on the history and on how broadly we grouped the causes.",11.7,15.7,maxh=50)
lab(167,"One answer at a time")
par(44,192,w,"Each row compares two answers from the same preceding history and draws. Pairs for rounds 10 and 12 come from the alternating path. Round 9 follows eight consecutive cues.",10.5,13.9,grey,maxh=31)
xx=[250,338,430,526]
tabhead(232,["New questions","Pairs","New","Sensible","Entropy"],xx)
for j,(key,label) in enumerate([("r9","Round 9"),("r10","Round 10"),("r12","Round 12"),("combined","Rounds 10 + 12")]):
    v=F[key]
    def split(m):
        def f(branch):
            return f"{v[branch][m]:.2f}" if m=="H" else str(v[branch][m])
        return f("pause")+" / "+f("pulse")
    row(255+j*22,22,label,[v["n"],split("new"),split("valid"),split("H")],xx,j%2==0,ink,j==3)
par(44,353,w,"Paired entries show pause / next paradox. Entropy is the mean in bits per intermediate token. The totals include all pairs. A sensible repeat earns no novelty credit. Weak answers count in neither column.",9.8,13,grey,maxh=39)
sectionbox(396,"At rounds 10 and 12 the trade-off was visible",
    "Pauses produced three more first visits in 96 pairs and nine fewer sensible answers. In 21 of the 48 pairs where both answers made sense, their causal mechanisms differed. A change in cause can revisit an earlier idea.",78,clay)
lab(492,"How to interpret the evidence")
par(44,519,w,"<b>Novelty.</b> One AI reader grouped shuffled public answers with schedule, cue and position hidden. A sensible cause counted once per path. The supplied start and earlier weak mentions counted as seen. This tests plausible conceptual variety. It does not test factual accuracy.",10.6,14.3,maxh=48)
par(44,576,w,"<b>Granularity.</b> Collapsing related mechanisms into broader groups reduced the late counts to 7 for alternating paradox, 2 for continuous paradox, 5 for instruction alone and 7 for continuous temperature. No alternating paradox path introduced a new broad group in all three windows.",10.6,14.3,maxh=48)
par(44,632,w,"<b>Controls.</b> Paradox and risk used the same four benefits and 8× contrastive guidance. Temperature rose from 0.6 to 1.5 for 40 intermediate tokens. All final answers used 1.1 with the cue removed. A pause retained the novelty request and generated an answer normally.",10.6,14.3,maxh=48)
line(688)
par(44,698,w,"Intervals resampled 12 whole questions 10,000 times. Secondary comparisons are exploratory. One reader, one model and twelve rounds limit the claim. The archive includes the judgments, robustness checks and schedule comparisons.",9.6,12.7,grey,maxh=42)
end()
c.save()
