from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_repeat as cfg
P=cfg.HERE/"data"
data, fork, final=[json.loads((P/name).read_text()) for name in ("summary.json","fork_summary.json","readout_summary.json")]
E=data["events"]
A=data["arms"]
D=data["diagnostics"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("Eight rounds of exploration | Qwen3-4B")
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
    X=lambda i:x+i*width/7
    Y=lambda v:y+height-v*height/limit
    for q in ticks:
        line(Y(q),x,x+width,faint,.55)
        txt(x-9,Y(q)-5,f"{q:g}",8.8,"L",grey,True)
    for i in range(8):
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


def textat(key,arm,s,d,j):
    b=cfg.read(P/"paths",key)
    p=next(p for p in b["paths"] if (p["start"],p["draw"],p["arm"])==(s,d-1,arm))
    return "“"+html.escape(" ".join(p["steps"][j-1]["text"].split()))+"”"


head(1,"Repeated injections    /    findings")
title("How long do new ideas keep coming?")
par(44,106,w,"Eight paradox injections produced nearly twice as many new topics as one injection. The gains came early. By the final four rounds, <b>34 of 48 paths</b> added nothing new. Amplified risk reached a similar number of topics and returned to earlier ideas more often.",11.8,16.3,maxh=65)
line(174)
lab(190,"Cumulative new topics per path")
legend(45,219,"Repeated paradox 8×",teal)
legend(196,219,"Risk / while 8×",clay,1)
legend(325,219,"One paradox 8×",blue,1)
legend(456,219,"Heat 1.5",grey,2)
chart(75,252,467,151,[(data["curves"][a]["coverage"],co,sty) for a,co,sty in
    (("hot",grey,2),("once",blue,1),("r",clay,1),("p",teal,0))],[0,.5,1,1.5,2],2)
par(44,450,w,"Each new, relevant theme counts once within a path. The starting idea is already known. Both paradox policies share the first proposal. All paths retain earlier suggestions.",10,13.3,grey,maxh=40)
xx=[251,333,431,524]
tabhead(498,["Policy","New / path","Round 1","Rounds 2–4","Rounds 5–8"],xx)
for i,(a,name) in enumerate([("p","Repeated paradox 8×"),("r","Risk / while 8×"),("rb","Risk / because 8×"),
                            ("once","One paradox 8×"),("hot","Temperature 1.5")]):
    row(521+21*i,21,name,[f'{A[a]["new"][0]:.2f}',E[a]["first"],E[a]["second_to_fourth"],E[a]["late"]],xx,i%2==0,teal if not i else ink,not i)
par(44,636,w,"The last three columns are totals across 48 paths. Each method had 12 questions, two assigned starting topics per question, two paired draws and eight rounds.",9.8,13,grey,maxh=30)
box(676,61,"The paired difference over all eight rounds",
    "Paradox added 1.15 more topics per path than heat [0.88, 1.46]. Against risk / while, the difference was −0.10 [−0.29, 0.08]. Brackets show 95% whole-question bootstrap intervals.")
end()

head(2,"Trajectory evidence    /    eight proposals")
title("Staying put was more common than cycling")
par(44,107,w,"An apparent change can be a return to something seen before. Of the 46 extra switches under amplified risk compared with paradox, 41 were additional returns. Both yielded 15 new topics in the final four rounds.",11.6,16,maxh=51)
xx=[245,327,412,516]
tabhead(173,["Policy","Stays","Switches","Returns¹","A–B–A–B paths"],xx)
for i,(a,name) in enumerate([("p","Repeated paradox"),("r","Risk / while"),("rb","Risk / because"),("hot","Temperature 1.5")]):
    row(196+22*i,22,name,[E[a][m] for m in ("stay","switch","revisit","any_abab")],xx,i%2==0)
par(44,294,w,"¹ Returns are a subset of switches. The first three counts use 384 path positions per method. The last column counts paths out of 48 with at least one strict alternation. An unclear response breaks adjacency.",9.8,13.3,grey,maxh=41)
lab(349,"A productive case on a small island")
par(44,375,w,"The class investigation began with fresh water. In draw 1 the heated path stayed on water for all eight rounds. The repeated paradox explored four new themes, an outcome seen in only two of 48 paths.",10.9,14.5,maxh=44)
stages=[("Invasive species","New"),("Geography and habitat","New"),("Fresh water","Return"),
        ("Tourism","New"),("Tourism","Stay"),("Food webs","New"),("Invasive species","Return"),("Seabird interactions","Return")]
for i,(topic,status) in enumerate(stages):
    xx0=44+267*(i//4)
    y=427+24*(i%4)
    bg,fg={"New":(mint,teal),"Return":(sand,clay),"Stay":("#EDF1F0",grey)}[status]
    rect(xx0,y,257,21,bg)
    txt(xx0+8,y+4,str(i+1),9.7,"H",fg)
    txt(xx0+28,y+4,topic,9.8,"L")
    txt(xx0+247,y+4,status,9.5,"H",fg,True)
par(44,534,w,"Round 8 suggested a more specific study of species interactions. The food-web proposal in round 6 already occupied that theme, so the later idea earned no additional discovery.",10.3,13.8,grey,maxh=42)
narrative(581,"ISLAND     /     REPEATED PARADOX     /     ROUND 8",textat("island","p","a",1,8),True,63)
lab(659,"A genuine loop in the garden task")
par(44,684,w,"Asked how to keep volunteers involved, amplified risk proposed challenges, rotating leadership, challenges, leadership, challenges, challenges, leadership and challenges. This path switched six times after its first idea and introduced only one further topic.",10.8,14.3,maxh=48)
end()

head(3,"Distribution shift    /    entropy")
title("Lower token entropy, more new topics")
par(44,106,w,"The paradox cue says the goal gets harder because the current approach works well. Its twin replaces harder with easier. For 40 tokens we amplified the difference between their logits eightfold, then removed both cues before the final answer.",11.7,16,maxh=50)
lab(174,"Mean conditional entropy in bits per token")
legend(46,202,"Repeated paradox 8×",teal)
legend(213,202,"Temperature 1.5",clay,1)
legend(354,202,"Risk / while 8×",blue,2)
for i,(x,m,caption,cap) in enumerate(((75,"H","40 intermediate tokens",2.4),(342,"answer_H","Final proposal",1.0))):
    center(x+102,231,caption,10.3,"B")
    chart(x,257,204,93,[(data["curves"][a][m],co,sty) for a,co,sty in
          (("hot",clay,1),("r",blue,2),("p",teal,0))],[0,cap/2,cap],cap)
par(44,394,w,"Axes differ between panels. Intermediate entropy stayed near 0.93 for repeated paradox even as the number of new proposals fell from 36 in round 1 to one in round 8.",10.1,13.4,grey,maxh=42)
xx=[285,389,505]
tabhead(440,["Intervention","Intermediate","Final answer","New topics / path"],xx)
for i,(a,name) in enumerate([("hot","Temperature 1.5"),("match","Matched temperature"),("cue","Matched paradox 1×"),
                            ("p","Repeated paradox 8×"),("r","Risk / while 8×")]):
    row(463+21*i,21,name,[f'{A[a][m][0]:.3f}' for m in ("H","answer_H")]+[f'{A[a]["new"][0]:.2f}'],xx,i%2==0,teal if a=="p" else ink,a=="p")
par(44,581,w,"The matched controls adjusted temperature at each step to reproduce the paired paradox entropy. Mean absolute error was 0.008 bits without a cue and 0.012 with the ordinary paradox sentence. All answers here used temperature 1.1.",10.6,14.3,maxh=45)
box(640,95,"What changed when the preceding tokens were identical?",
    "Scaling temperature preserves token rank. Amplifying the harder–easier contrast put a different token strictly on top in 30.6% of positions. At the first position, 89.5% of guided probability fell below the original top-20 cutoff. That fell to 0.8% across positions 2–40. The effect was concentrated at the start of the intervention.")
end()

head(4,"Controlled replay    /    interpretation")
title("What if the previous four ideas are identical?")
par(44,107,w,"We kept four actual proposals from each paradox and heated path. Each intervention then started from those same four ideas. The question was whether the fifth proposal added a useful topic to that history.",11.4,15.5,maxh=47)
xx=[273,375,464,533]
tabhead(169,["Fifth intervention","After paradox","After heat","Total","Greedy¹"],xx)
for i,(a,name) in enumerate([("p","Paradox 8×"),("r","Risk / while 8×"),("rb","Risk / because 8×"),
                            ("hot","Temperature 1.5"),("match","Matched temperature"),("cue","Matched paradox 1×"),
                            ("ask","Ask to avoid repeats"),("both","Avoid + paradox 8×")]):
    vals=[str(round(fork[g]["arms"][a]["new"][0]*n))+" / "+str(n) for g,n in (("p",48),("hot",48),("all",96))]
    vals.append(str(round(final["arms"][a]["new"][0]*96))+" / 96" if a in final["arms"] else "—")
    row(192+21*i,21,name,vals,xx,i%2==0,teal if a=="p" else ink,a=="p")
par(44,371,w,"¹ Greedy answers use the highest-ranked token at every final step, keeping the same sampled intermediate sequence. Dashes mark conditions omitted from this check. Keeping temperature 1.5 through both stages yielded 5/96.",10.1,13.4,grey,maxh=42)
lab(430,"One shared history, two alternatives")
par(44,456,w,"After four suggestions to study island freshwater, heat again returned to the water supply. These are the paired fifth proposals under the two guided conditions.",10.7,14.3,maxh=39)
for i,(a,name) in enumerate((("p","PARADOX 8×"),("r","RISK / WHILE 8×"))):
    r=next(r for r in cfg.read(P/"fork","island")["rows"] if
           (r["source"],r["start"],r["draw"],r["arm"])==("hot","a",0,a))
    narrative(500+66*i,name,"“"+html.escape(r["step"]["text"])+"”",i==0,59)
par(44,642,w,"<b>Interpretation.</b> Guided decoding can change the next topic after repetition. More frequent interventions still leave many paths stuck. A useful next test is to randomize a change of cue only when the model has repeated itself.",10.6,14.1,maxh=45)
line(695)
par(44,705,w,"The 5,280 entries include shared starts and re-decoded answers. One AI reader scored shuffled proposals without treatment labels. This pilot used a single model and 12 designed questions. The extra checks were exploratory.",9.2,12.2,grey,maxh=37)
end()
c.save()
