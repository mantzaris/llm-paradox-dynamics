from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_timing as cfg
P=cfg.HERE/"data"
study=json.loads((P/"summary.json").read_text())
data=study["pooled"]
E=data["items"]
A=data["average"]["all"]
CUT=cfg.BREAKS
old=study["prior"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("When to pause | Six rounds of conceptual exploration")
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
def key(f,n):return E[f+"_"+str(n)]
def diff(f,n,m):return key(f,n)["paused"][m]-key(f,n)["continued"][m]
def paired(f,n,m):
    v=key(f,n)
    return " → ".join(str(v[a][m]) for a in ["continued","paused"])
def units(f,n):return data["primary"][f+'_'+str(n)]
def ci(v,i=1,places=2):
    return f"[{v[i]:+.{places}f}, {v[i+1]:+.{places}f}]".replace("-","−")
overlap=json.loads((P/"overlap.json").read_text())["pooled"]
def signed(x,p=2):return f"{x:+.{p}f}".replace("-","−")
def difftext(f,n,m="four"):
    return paired(f,n,m)+"   ("+sign(diff(f,n,m))+")"
def shade(v):
    if v==0:return "#F2F5F3"
    end=(50,150,135) if v>0 else (229,137,73)
    frac=.12+min(.68,abs(v)/30)
    return "#"+"".join(f"{round((1-frac)*255+frac*x):02x}" for x in end)

head(1,"01   /   Main result")
title("When should paradox guidance pause?")
par(x0,104,w,"<b>Pausing paradox guidance helped at all five timings in this sample.</b> The largest four-round gain came after eight injections. Six was close. None of the ten timing comparisons showed a clear winner after adjustment.",12.3,16.7,maxh=55)
lab(171,"How many new, plausible causes appeared in the next four rounds?")
caption(194,"Each cell reads continued → paused (change). All 96 paths retain the novelty instruction for the entire six-round pause.")
xx=[187,336,487]
tabhead(222,["Pause after","Paradox","Amplified risk","Higher temperature"],xx)
for i,n in enumerate(CUT):
    y=245+i*26
    row(y,26,str(n)+" rounds",["", "", ""],xx,i%2==0)
    for x,f in zip(xx,families):
        center(x,y+7,difftext(f,n),10,"H" if f=="p" else "L",teal if f=="p" else ink)
line(375)
caption(384,"A discovery must explain the outcome and introduce a mechanism absent from the starting idea and all earlier proposals on that path. An identifiable weak mention blocks later credit. The same mechanism can count on different paths.",34)
lab(427,"How large was the paradox pause effect?")
caption(451,"Change per path after pausing. Thin bars show simultaneous 95% bounds across all 15 comparisons. Thick bars show the separate 95% interval for each paradox timing.",29)
lo=min(-.2,min(units("p",n)[3] for n in CUT))
hi=max(.4,max(units("p",n)[4] for n in CUT))
import math
lo=math.floor(lo*5)/5
hi=math.ceil(hi*5)/5
xx0=121;xx1=421
X=lambda v:xx0+(v-lo)/(hi-lo)*(xx1-xx0)
for j in range(round(lo*5),round(hi*5)+1):
    x=X(j/5)
    poly([(x,493),(x,606)],grey if j==0 else faint,0,1 if j==0 else .6)
    center(x,611,"0" if j==0 else signed(j/5,1),8.7,"L",grey)
center(505,476,"Change and 95% interval",8.6,"B",grey)
for i,n in enumerate(CUT):
    y=502+i*24
    v=units("p",n)
    txt(44,y-6,"After "+str(n),10,"B")
    line(y,X(v[3]),X(v[4]),grey,1)
    line(y,X(v[1]),X(v[2]),teal,3.6)
    dot(X(v[0]),y,4.7,white);dot(X(v[0]),y,3.6,teal)
    center(505,y-6,interval(v),9.9,"B",teal)
sectionbox(646,"The clearest evidence concerns the pause itself","After 2, 6 and 8 injections, the four-round gain remained above zero in the simultaneous analysis. Eight was selected in an earlier study. Across the four other timings, pausing added 0.27 discoveries per path, with a 95% interval of 0.18 to 0.36.",78)
end()
head(2,"02   /   Duration")
title("The largest gains came early")
text(105,"Averaging across the five timings, pausing paradox raised the chance of a new cause by 11.7 percentage points on the first answer and 8.3 on the second. The next four gains were 5.4, 3.5, 5.0 and 3.8 points.",46)
caption(161,"Each cell counts extra discoveries from pausing across 96 matched paths. Green indicates more and orange fewer. For example, +1 after two is absolute round 3. After ten it is round 11.",28)
for u,(f,label) in enumerate(zip(families,labels)):
    y=197+144*u
    txt(44,y,label,11.5,"H",teal if f=="p" else ink)
    for j,t in enumerate(["+1","+2","+3","+4","+5","+6","All six"]):
        center(203+j*55,y+1,t,9.3,"H",grey)
    for i,n in enumerate(CUT):
        y1=y+18+i*21
        txt(44,y1+3,"After "+str(n),9.5,"B")
        for j,m in enumerate(("lag1","lag2","lag3","lag4","lag5","lag6","six")):
            val=diff(f,n,m)
            x=203+j*55
            rect(x-26.5,y1,53,19,shade(val) if j<6 else "#E4ECEB")
            center(x,y1+3,sign(val),10.1,"H" if j==6 or abs(val)>=10 else "B",ink)
    line(y+130,44,566)
sectionbox(633,"Did any pause keep new ideas coming for longer?","Across timings, the first two answers added 96 discoveries, the middle two added 43 and the final two added 42. Only the first two rounds cleared the simultaneous bounds individually. The final pair added 0.088 per path (simultaneous interval −0.021 to +0.196). No timing clearly prolonged the gain.",91)
end()
head(3,"03   /   Comparisons")
title("Risk also benefits from a break")
text(105,"After two rounds, pausing risk added 26 discoveries, close to the 28 from pausing paradox. At eight, risk lost eight while paradox gained 36. Lowering temperature gave little consistent benefit at any timing.",49)
lab(173,"What changes if we leave out the original result?")
xx=[267,397,516]
tabhead(203,["Pause effect","Four rounds · all","Four · omit 8","Six · omit 8¹"],xx)
for i,f in enumerate(["p","r","t","p-r","p-t"]):
    v=data["average"]["without8"][f]
    row(226+i*25,25,(labels+["Paradox minus risk","Paradox minus temperature"])[i],
         [interval(A[f]["four"]),interval(v["four"]),interval(v["six"])],xx,i%2==0,teal if not i else ink,not i)
caption(360,"¹ The last two columns exclude the break after eight. Estimates are additional discoveries per path with paired 95% intervals. The bottom two rows compare pause effects. Each timing has the same weight.",32)
lab(405,"Direct comparisons at each break")
caption(429,"Each row subtracts the four-round effect for the control from that for paradox. Positive values favor the paradox pause. Bounds account for all ten comparisons.",27)
xx=[226,451]
tabhead(466,["Pause after","Paradox minus risk","Paradox minus temperature"],xx)
for i,n in enumerate(CUT):
    v=[data["versus_control"][f+"_"+str(n)] for f in ("r","t")]
    row(489+i*24,24,str(n)+" rounds",[signed(a[0])+"   "+ci(a,3) for a in v],xx,i%2==0)
line(609)
sectionbox(634,"The contrast with risk depends on the window","Across the four new timings, the four-round difference between paradox and risk is uncertain. At six rounds the main reading favors paradox by 0.17 discoveries per path (95% interval 0.03 to 0.31). Using one classifier per question throughout, this falls to 0.11 (−0.06 to 0.26).",90,clay)
end()
head(4,"04   /   Matched examples")
title("What changed on individual paths?")
text(105,"These selected examples show a late discovery in each direction. After the break, each side sees its own earlier answers. The right margin identifies the timing, follow-up round, question set, starting idea and local draw.",48)
def example(top,id,s,d,f,n,j,part,heading,context,why):
    txt(44,top,heading,13.5,"H")
    txt(568,top+3,f"After {n}   /   +{j}   /   {'B' if part=='fresh' else 'A'} · {s.upper()} · {d}",9.6,"H",grey,True)
    par(44,top+23,524,context,10.5,13.7,maxh=29)
    y=top+58
    for i,a in enumerate([str(n),"all"]):
        x=44+267*i
        rect(x,y,257,104,mint if i==0 else "#EFF3F2")
        txt(x+12,y+9,"PAUSE" if i==0 else "CONTINUE",8.7,"H",teal if i==0 else grey)
        quote=textat(id,f+"_"+a,s,d,n+j,part)
        par(x+12,y+27,233,quote,10.7,14,maxh=72)
    par(44,top+171,524,why,10.5,13.8,maxh=43)
example(167,"backup","b",1,"p",6,5,"fresh","Why might automatic backup lose more photos?",
        "Before the pause, both paths kept returning to storage limits and failed uploads. They started from the idea that users stop making independent backups.",
        "At +5, pausing introduced an access-control failure. The other path continued discussing user deletion. Across all six answers the paused path earned three discoveries and its sibling earned none.")
example(400,"repair","a",1,"p",4,6,"fresh","How might free tune-ups lead to more breakdowns?",
        "The starting idea was greater mileage. Both paths had already covered wear from extra riding and owners neglecting maintenance. The comparison below is the final answer.",
        "With the pause, leisure cycling repeated the original idea. Continued paradox introduced heavier loads. Pausing found one new cause across six answers, while continuing found two.")
sectionbox(636,"A gain on average can coexist with long runs of repetition","Across all five timings, 34 of 480 paused paradox paths found a new cause in each successive two-round block, versus 19 of 480 uninterrupted paths. Those 480 paths share the same 96 assignments. Examples illustrate the ratings and cannot establish the frequency of an effect.",88)
end()
head(5,"05   /   Overall coverage and limits")
title("Did a pause widen the overall search?")
text(105,"The strongest pause effect came after eight. By round 14, paused paradox had accumulated 285 discoveries, versus 289 for the novelty instruction alone. None of the five matched endpoints showed a clear overall advantage over that simple reference.",50)
lab(170,"All discoveries from the opening to the end of follow-up")
caption(193,"Read across a single row to compare equal budgets. Totals are over 96 paths. The first number uses uninterrupted guidance and the second turns it off. The instruction alone runs throughout at ordinary settings.",30)
xx=[154,239,326,411,516]
tabhead(231,["Pause after","End round","Instruction","Paradox","Risk","Temperature"],xx)
for i,n in enumerate(CUT):
    row(254+24*i,24,str(n)+" rounds",[n+6,key("p",n)["plain"]["cume"]]+[paired(f,n,"cume") for f in families],xx,i%2==0)
line(374)
lab(396,"What each branch saw")
text(421,"The same 24 questions each had two initial ideas and two draws per idea. Each branch retained the starting idea, all earlier public proposals and the instruction below. We changed only the next intervention at the split. The two histories could then diverge.",49)
rect(44,478,w,48,mint)
par(56,486,502,"<b>Use a different causal mechanism from every idea listed so far, including the current idea.</b>",11.2,14.6,teal,maxh=31)
text(540,"Paradox and risk cycled the same four benefits with contrastive gain 8. Only the temperature control rose from 0.6 to 1.5 for 40 intermediate tokens. All final proposals used 1.1. The pause restored ordinary sampling for six rounds without restarting guidance.",49)
text(601,"Intervals use 10,000 paired resamples of whole questions within two sets. One AI reader used existing grades and text-based suggestions, with the intervention and timing hidden. A single classifier per question reduced the four-round paradox estimate from 0.29 to 0.19. Human validation remains open.",49)
sectionbox(661,"A limit on causal interpretation","Waiting longer changes the previous answers and which cue comes next. The results measure the benefit of switching after these histories. They cannot identify a uniquely effective paradox or a universal pause time.",69,clay)
end()
c.save()
