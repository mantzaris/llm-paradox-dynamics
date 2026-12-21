from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_controls as cfg
P=cfg.HERE/"data"
study=json.loads((P/"summary.json").read_text())
data=study["pooled"]
E=data["totals"]
A=data["effects"]
F=data["matched"]
old=study["prior"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("The pause after eight | Paradox, risk and temperature")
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
    return [x/96 for x in accumulate(data["curves"][a]["new"])]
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
def score(a,k="late"):
    return E[a][k]
def pair(f,key,prec=None):
    u,v=[score(f+"_"+a,key) for a in ("all","stop")]
    make=lambda x:str(x) if prec is None else f"{x:.{prec}f}"
    return make(u)+" → "+make(v)

head(1,"01   /   Main result")
title("Which pause changed the ideas?")
par(44,106,w,"<b>Only the paradox pause produced a large late gain.</b> Leaving the cues off after eight rounds nearly doubled the number of new, plausible explanations. Neither pausing amplified risk nor lowering temperature showed a comparable increase.",12.3,16.9,maxh=54)
lab(178,"New sensible explanations in rounds 9–12")
caption(202,"Each schedule has 96 paths. We compare the two endings of each path after the same eight answers.")
rect(199,231,12,9,grey);txt(217,228,"Continue",9.7,"B",grey)
rect(298,231,12,9,teal);txt(316,228,"Pause for four rounds",9.7,"B",teal)
for i,f in enumerate(families):
    top=256+46*i
    txt(44,top+7,labels[i],10.7,"B")
    for j,a in enumerate(["all","stop"]):
        n=score(f+"_"+a);color=[grey,teal][j]
        width=4.00*n
        rect(171,top+j*16,width,11,color)
        txt(178+width,top+j*16-1,str(n),10,"H",color)
    txt(558,top+4,sign(score(f+"_stop")-score(f+"_all")),15,"H",teal if i==0 else grey,True)
line(397)
caption(408,"A discovery is a plausible cause that has not appeared earlier on that path. The same cause can count on different paths. Each pair of bars covers 384 late answers per schedule. The instruction to seek a new cause stays on throughout.",38)
lab(452,"How much did stopping add per path?")
xx=[208,285,394,514]
tabhead(481,["First eight rounds","Change","95% interval","Adjusted interval","Sensible late¹"],xx)
for i,f in enumerate(families):
    u=A[f+"_stop-all"]["late"]
    def span(a,b):
        return f"{a:+.3f} to {b:+.3f}".replace("-","−")
    row(504+i*24,24,labels[i],[f"{u[0]:+.3f}".replace("-","−"),span(*u[1:3]),"Historical" if i==0 else span(*u[3:5]),
         " → ".join(pct(score(f+"_"+a,"late_valid"),384) for a in ["all","stop"])],xx,i%2==0,teal if not i else ink,not i)
caption(585,"¹ Sensible answers include repeats. Arrows run from continued to paused. Intervals resample 24 whole questions. The two planned control tests also show 97.5% Bonferroni intervals. The original paradox result was known before this follow-up.",40)
sectionbox(644,"Timing matters more than the final total","Paused paradox found 28 more late explanations than the instruction alone, after finding 27 fewer in rounds 1–8. The full twelve-round totals were 265 and 264. Continuous temperature reached 284.",78)
end()
head(2,"02   /   Timing")
title("One missed cue or a longer break?")
text(105,"Each branch starts with eight consecutive interventions. A pause keeps the question, starting idea, novelty instruction and every earlier answer. Numbers below show which intervention comes next. A dash means an ordinary instructed answer.",49)
xx=[188,228,268,308,375,442,517]
tabhead(170,["Ending","R9","R10","R11","R12","Paradox","Risk","Temperature"],xx)
for i,(a,label,seq) in enumerate([("all","Continue",["9","10","11","12"]),("skip","Skip R9 only",["–","10","11","12"]),
                 ("resume","Resume alternation",["–","9","–","10"]),("stop","Stop after eight",["–"]*4)]):
    row(193+i*23,23,label,seq+[score(f+"_"+a) for f in families],xx,i%2==1,teal if i==3 else ink,i==3)
caption(293,"The last three columns count discoveries in rounds 9–12. The ordinary instruction alone reached 48. All three interrupted endings share the same ninth answer within each intervention.")
lab(339,"Where did the additional discoveries appear?")
xx=[213,315,414,517]
tabhead(368,["History","R9","R10–12","New twice¹","Any late²"],xx)
for i,f in enumerate(families):
    row(391+23*i,23,labels[i],[pair(f,m) for m in ("ninth_new","post","repeat_gain","late_paths")],xx,i%2==0)
caption(469,"Continued → paused for four rounds. ¹ Paths with a first visit at round 9 and another in rounds 10–12. ² Paths with any late discovery. Both counts are out of 96. Later answers about an earlier cause never earn fresh credit.")
text(509,"Omitting just the ninth paradox produced 64 late discoveries, up from 40. Twenty of the 24 extra discoveries appeared immediately. Restoring the original schedule left only four extra discoveries in rounds 10–12, a difference of +0.04 per path (95% interval −0.08 to +0.18).",60)
sectionbox(583,"The two question sets tell different timing stories","On the original 12 questions, the full paradox pause added 16 discoveries at round 9 and zero afterward. On the later 12, it added four at round 9 and 16 afterward. Risk lost seven and one across the two sets. Temperature gained one in each.",83)
caption(683,"The previous study also tested alternating from round one. On the later questions, alternation yielded 20 late discoveries, continuous paradox 18 and the instruction alone 29. Waiting until round 9 to pause yielded 38.",40)
end()
head(3,"03   /   Meaning and movement")
title("Novelty across the whole sequence")
text(105,"The gap between the paradox branches opens late. The instruction alone builds a lead before the break, then ends almost level with paused paradox. Temperature finds many explanations early and keeps a small cumulative lead.",46)
legend(50,168,"Pause paradox",teal);legend(175,168,"Continuous paradox",clay,1)
legend(318,168,"Instruction alone",blue,2);legend(449,168,"Higher temperature",grey,1)
txt(44,193,"Cumulative discoveries per path",10.4,"B",grey)
rect(76+470*7.5/11,217,470*3.5/11,134,mint)
chart(76,217,470,134,[(cum(a),col,sty) for a,col,sty in [("plain",blue,2),("t_all",grey,1),("p_all",clay,1),("p_stop",teal,0)]],[0,1,2,3],3.15)
center(471,332,"Rounds 9–12",9.3,"B",teal)
lab(404,"What else changed when guidance stopped?")
xx=[207,307,390,463,531]
tabhead(431,["History","Entropy¹","Distance²","Stays","Repeats","Sustained³"],xx)
for i,f in enumerate(families):
    row(454+i*24,24,labels[i],[pair(f,"late_H",2),pair(f,"late_distance_when_sensible",3),pair(f,"late_stay"),pair(f,"late_verbatim"),pair(f,"strong")],xx,i%2==0)
caption(536,"Continuous → paused. ¹ Intermediate bits per token. ² Mean distance of sensible answers to the nearest earlier idea. Stays repeat the previous sensible cause. Repeats match earlier text. ³ Paths with a new cause in each four-round window and at least three sensible late answers. All other measures here cover rounds 9–12.",49)
text(594,"Pausing risk reduced adjacent repetition yet produced fewer new explanations. Lowering temperature reduced token entropy the most and barely moved novelty. The three ordinary endings all averaged about 0.71 bits per token, despite different histories and outcomes.",49)
sectionbox(657,"A stricter test of sustained novelty","Pausing paradox raised the number of qualifying paths from 19 to 21 of 96. Instruction alone had 22, and continuous risk had 26. The late gain gives little evidence of sustained superiority.",69)
end()
head(4,"04   /   Matched examples")
title("What the model actually proposed")
text(104,"For each example, round 9 begins from identical earlier answers and random draws within the pair. The branches can diverge from then on. These public excerpts were selected after scoring.",38)
def example(y,title,sub,k,f,s,d,desc):
    lab(y,title)
    caption(y+23,sub,27)
    for i,(a,label,color,bg) in enumerate([("all","CONTINUE",grey,"#EFF3F2"),("stop","PAUSE",teal,mint)]):
        x=x0+268*i
        rect(x,y+46,256,90,bg)
        txt(x+10,y+54,label+"    /    ROUND 9",8.9,"H",color)
        par(x+10,y+70,236,textat(k,f+"_"+a,s,d,9),10.45,13.6,ink,maxh=58)
    par(44,y+144,w,desc,10.4,13.7,maxh=43)
example(152,"Paradox   /   Why might free tune-ups increase breakdowns?",
        "Set B · Starting idea B, rushed mechanics miss faults · Draw 2","repair","p","b",2,
        "The pause introduced heavy loads, then faulty parts replacement and neglect of basic checks. The continuous path stayed with over-repair or offered weak links. The late discovery count rose from zero to three.")
example(348,"Risk   /   Why might news alerts weaken memory?",
        "Set B · Starting idea B, people read only headlines · Draw 1","alerts","r","b",1,
        "Continued risk introduced habituation and then a bias toward urgent information. The pause returned to overload, then repeated a distraction explanation. Continuing found two new causes. Pausing found none.")
example(544,"Temperature   /   How could cloud backup lose more photos?",
        "Set B · Starting idea B, users stop making independent backups · Draw 2","backup","t","b",2,
        "The model had already mentioned overwriting. The pause introduced an interruption in coverage. The next three answers went back to overwriting. This was a gain of one at the break, with no further new cause.")
end()
head(5,"05   /   Interpretation and method")
title("How specific is the pause effect?")
text(105,"The relevant comparison is the difference between each control’s pause effect and the paradox pause effect. Both estimates favor the paradox schedule in these 24 questions. The first eight answers can differ across interventions.",49)
xx=[290,422,524]
tabhead(169,["Difference in pause effects","Estimate","95% interval","Sets A / B¹"],xx)
for i,f in enumerate(["r","t"]):
    k=f+"_stop-paradox_effect"
    v=A[k]["late"]
    def num(v):
        from decimal import Decimal,ROUND_HALF_UP
        val=Decimal(str(v)).quantize(Decimal(".001"),rounding=ROUND_HALF_UP)
        return f"{val:+.3f}".replace("-","−")
    row(192+25*i,25,["Risk minus paradox","Temperature minus paradox"][i],
        [num(v[0]),num(v[1])+" to "+num(v[2])," / ".join(num(study[x]["effects"][k]["late"][0]) for x in ["prior","fresh"])],xx,i==0)
caption(251,"¹ All estimates are changes in late discoveries per path. Sets A and B each contain 12 questions. Intervals use 10,000 paired bootstrap resamples of whole questions within each set. These comparisons are exploratory.",38)
lab(299,"How the comparison was made")
par(44,326,w,"<b>Shared instruction.</b> Use a different causal mechanism from every idea listed so far, including the current idea. Each question had two starting ideas and two draws. Every path generated twelve public answers. A prior weak mention blocked later credit for that cause.",10.95,14.65,maxh=46)
par(44,384,w,"<b>Interventions.</b> Paradox and risk used the same four benefits and contrastive gain of 8. Temporary text cues changed both the label and the connective (because or while). Mehdi’s embedding insertion code supplied the cues. No soft prompt was trained. Temperature rose from 0.6 to 1.5 only during the 40 intermediate tokens. Final proposals used 1.1 throughout.",10.95,14.65,maxh=62)
par(44,458,w,"<b>Reader.</b> One AI reader graded 1,633 new normalized answers with condition and position hidden. Earlier matches inherited their grades. Removing credit for near-duplicates with conflicting labels left the paradox comparison at 39 versus 76, risk at 51 versus 41 and temperature at 55 versus 55. Independent ratings are still needed.",10.95,14.65,maxh=63)
par(44,531,w,"<b>Scope.</b> The paradox result motivated the comparison and uses previously observed paths. All single omissions and the new risk and temperature breaks were generated locally. Of 14,976 positions including shared histories, 1,999 proposals required new sampling. The tokenizer and embedding checks passed.",10.95,14.65,maxh=61)
sectionbox(613,"What the evidence supports","A delayed pause after this repeated paradox cue shifted plausible discoveries toward the end. A general benefit of changing conditions looks unlikely here. Earlier coverage differed across histories. The experiment cannot separate cue wording from that history or establish an optimal pause time.",88)
caption(712,"Companion materials include the earlier pause report, detailed tables, public-answer viewer, code, grades and data.",25)
end()
c.save()
