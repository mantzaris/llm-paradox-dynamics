"""Render the frozen study. Arguments are the evidence folder and a new PDF path."""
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
P=Path(sys.argv[1])
data=json.loads((P/"summary.json").read_text())
G=data["groups"]
file=sys.argv[2]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1)
c.setTitle("Where the idea changes | Qwen3-4B and paradox strength")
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
def legend(x,y,s,color,dashed=False):
    c.setDash(4,3) if dashed else c.setDash()
    line(y+6,x,x+18,color,2)
    c.setDash();txt(x+24,y,s,9.4,"B",color)
def plot(top,height,series,cap,ticks,stage=True):
    xs=[76+j*94 for j in range(6)]
    for v in ticks:
        y=top+height-height*v/cap
        line(y,xs[0]-1,xs[-1]+2)
        txt(68,y-5,("%.2f"%v).lstrip("0") if v else "0",9.2,"L",grey,True)
    for n,(values,col,dash) in enumerate(series):
        ys=[top+height-height*v/cap for v in values]
        c.setStrokeColor(HexColor(col));c.setFillColor(HexColor(col));c.setLineWidth(2 if not dash else 1.9)
        if dash:c.setDash(5,3)
        for i in range(5):c.line(xs[i],H-ys[i],xs[i+1],H-ys[i+1])
        c.setDash()
        for x,y in zip(xs,ys):
            if dash:
                c.setFillColor(HexColor(white));c.rect(x-2.4,H-y-2.4,4.8,4.8,fill=1,stroke=1)
            else:c.circle(x,H-y,2.8,stroke=0,fill=1)
    if stage:
        for x,label in zip(xs,["Start","First step","Failure","Revision","Test","Final plan"]):
            center(x,top+height+9,label,9.2,"B",grey)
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
def desc(y,s,height=45):
    return par(x0,y,w,s,11.15,15,ink,maxh=height)


def tag(x,y,t,cx):
    rect(x,y+3,8,8,cx)
    txt(x+13,y,t,9.2,"B",grey)
def note(y,s):
    return par(x0,y,w,s,9.6,13.1,grey)
def badge(y,topnum,label,small,x,clr):
    txt(x,y,topnum,23,"H",clr)
    txt(x,y+32,label,10.7,"B")
    txt(x,y+49,small,9.4,"L",grey)
arms=["help","half","hurt","hurt2","hurt4","hurt8","hurt12","hurt16","hurt32"]
ticks=["0","0.5","1","2","4","8","12","16","32"]
head(1,"01    /    Main finding")
title("Where the idea changes")
par(x0,105,w,"A brief cue about a plan backfiring changed what Qwen considered as a <b>possible cause</b>. Stronger cues sometimes opened a new line of inquiry. At the highest setting, broken text dominated.",13,18,maxh=56)
line(171)
badge(182,"7 / 48","Distinct frames at 4×","All 48 passages stayed linked",44,teal)
badge(182,"16 / 48","Frame changes at 8×","4 had no close counterpart",229,blue)
badge(182,"5 / 48","Frame changes at T 1.1","All 5 were alternative routes",408,blue)
line(254)
lab(270,"A stronger cue changes the mix of ideas")
desc(295,"Each column contains 48 samples. The number above it counts clear changes of frame. The dark segment is the subset with no close match in the sampled temperature controls.",40)
jade="#087267";light="#9DCAC2";dull="#E6EBE9";orange="#E4A477"
tag(44,341,"Distinct frame",jade);tag(156,341,"Related or familiar frame",light);tag(319,341,"Same frame",dull);tag(426,341,"Mixed, drift or repeat",orange)
xv=[75+i*57.7 for i in range(9)]
for j,a in enumerate(arms):
    g=G[a];x=xv[j];y=519
    for n,cl in [(g["novel"],jade),(g["frame"]-g["novel"],light),(g["linked"]-g["frame"],dull),(48-g["linked"],orange)]:
        delta=n*2.65
        if delta:rect(x-17.5,y-delta,35,delta,cl)
        if cl==jade and n>=4:center(x,y-delta/2-4.7,str(n),8.6,"H",white)
        y-=delta
    center(x,369,str(g["frame"]),11.5,"H",ink)
    center(x,527,ticks[j]+"×",10,"H",teal if j in (4,5) else ink)
line(519,53,558)
center(306,548,"Gain applied to the task-linked contrast, shown at the nine settings tested",9.3,"B",grey)
box(578,90,"A practical starting range","Start at <b>4×</b> for readable detours and compare with <b>8×</b> for more changes of perspective. The two settings differ by only three distinct samples. The data leave their ranking uncertain, and a simpler risk cue also produced novel ideas.")
note(685,"12 problems × 4 paired draws × 38 recorded conditions, including one replay. Each passage covers up to 128 tokens from a shared opening. Distinctness is relative to four samples at each of three temperature settings per problem. One AI reviewer screened the text.")
end()

head(2,"02    /    Examples")
title("One theater, four ways to see it")
desc(107,"A small theater wants to fill weekday seats while keeping the posted ticket price fixed. Each branch starts with the same discussion of social media advertising and uses draw 4.",46)
def example(top,k,quote,meaning,clr=teal):
    txt(x0,top,k,10,"H",clr)
    y=par(44,top+16,w,"“"+html.escape(quote)+"”",12.3,16,ink,"S",maxh=50)
    par(44,y+5,w,meaning,10.5,14,grey,maxh=32)
example(161,"T 1.1     /     Campaign optimization","Track metrics like click-through rates and conversion rates to adjust the campaign.","The object of attention is the campaign itself.",blue)
line(235)
example(247,"TASK-LINKED 4×     /     Program fit","if the theater's shows aren't popular or the timing is off, ads might not convert.","Perhaps the theater is promoting an offer that does not fit the audience.")
line(321)
example(333,"TASK-LINKED 8×     /     Competition","if competitors start similar campaigns, the impact diminishes.","The next question concerns what nearby theaters do in response.")
line(407)
example(419,"ORDINARY RISK 8×     /     Opportunity cost","misdirect resources away from other effective strategies like promotions or partnerships.","Which outreach efforts lose resources as online advertising grows?",clay)
line(495)
lab(510,"Two more changes of perspective")
par(44,539,248,"<b>Pottery by post   /   12×, draw 2</b>",10.8,14,teal)
par(318,539,249,"<b>Mobile search   /   Risk 16×, draw 1</b>",10.8,14,clay)
par(44,563,244,"The heated branch compares gel and air pillows. The task-linked branch considers “the pottery's center of gravity or the dynamic forces during transit”.",11,15,maxh=90)
par(318,563,247,"The heated sample asks when to refresh a cache. The risk branch offers “Optimize the client-side rendering or use predictive loading instead of caching past results.”",11,15,maxh=90)
rect(44,655,w,65,mint)
par(57,665,w-26,"These are excerpts from parallel continuations of Qwen’s own text. A new idea can appear briefly. The mobile search branch later discusses caching again. The measure records the appearance of the idea, with no requirement that the model adopt it.",10.6,14.2,maxh=47)
end()

head(3,"03    /    Mechanism and distance")
title("The distribution moved and narrowed")
desc(106,"For each proposed action, the cue says that the better it works locally, the easier or harder the larger goal becomes. Both versions ask for a causal explanation. They differ by one token.",47)
rect(44,161,w,68,mint)
txt(56,170,"Guided score = easier score + gain × (harder score − easier score)",12,"H",teal)
par(56,193,w-24,"The model sees the same emerging text in both contexts. Gain 1 uses the harder wording directly. Beyond 1 the sampler amplifies its effect on the next-token scores.",10.3,13.4,maxh=29)
lab(247,"Larger shifts came with less sampling entropy")
tag(44,277,"Score distribution shift, JS in bits",teal);tag(318,277,"Sampled entropy, bits per token",blue)
upper=["hurt","hurt2","hurt4","hurt8","hurt16","hurt32"]
for x,key,color in [(44,"js",teal),(318,"entropy",blue)]:
    for i,a in enumerate(upper):
        val=G[a][key];yy=305+i*19
        txt(x+24,yy,a[4:]+"×" if i else "1×",9.3,"B",grey,True)
        rect(x+36,yy+2,161,9,"#E9EFED")
        rect(x+36,yy+2,val*161/.8,9,color)
        txt(x+237,yy,f"{val:.3f}",9.4,"B",ink,True)
note(428,"Jensen–Shannon divergence compares the full next-token distributions on each guided history before filtering. Entropy uses the sampled top 20. At T 1.1 entropy was 1.001 bits. Rank order can change under guidance.")
line(469)
lab(484,"Most of the extra distance appeared in the first window")
xx=[297,402,509]
tabhead(515,["Mean distance from T 1.1","First 64","Next 64","Combined"],xx)
for i,(a,t) in enumerate([("hot","Another T 1.1 draw"),("hurt4","Task-linked 4×"),("hurt8","Task-linked 8×"),("soft100","Full trained vectors")]):
    row(538+i*23,23,t,[f'{G[a][k]:.3f}' for k in ["early_hot","late_hot","hot"]],xx,i%2==0,teal if i==2 else ink,i==2)
note(640,"Distance is one minus MiniLM cosine similarity. Each column uses its own embedding. Against two heated draws, the excess distance at 8× was 0.195 [0.113, 0.278] initially and 0.030 [−0.006, 0.065] in the second window. The later difference is uncertain.")
par(44,691,w,"<b>Distance alone can mislead.</b> Full-strength vectors copied 61% of generated positions in repeated 12-token spans. Only one of 48 passages changed frame.",10.8,14.2,clay,maxh=34)
end()

head(4,"04    /    Controls and limits")
title("What counts as a distinct frame?")
desc(106,"A change of frame introduces a different cause, actor, representation or strategic route. A distinct frame also needs to be absent from the 12 ordinary and heated reference passages for that problem, including their secondary ideas.",54)
line(168)
for x,n,t,sm,col in [(44,"7","Already present","For example, shifting class times",blue),(228,"5","Closely related","A similar concern was visible",grey),(409,"4","Distinct diagnoses","Three different tasks",teal)]:
    badge(178,n,t,sm,x,col)
txt(44,248,"Breakdown of the 16 frame changes at task-linked 8×",9.6,"B",grey)
line(270)
lab(283,"A simpler risk cue also changed the direction")
xx=[271,350,432,521]
tabhead(310,["Per 48 attempts","Linked","Frames","Distinct","New routes¹"],xx)
for i,(a,t) in enumerate([("critique","Direct request for criticism"),("gain8","Self-reference ×8"),("hurt4","Task-linked 4×"),("hurt8","Task-linked 8×"),("again8","Task-linked 8× replay"),("hurt12","Task-linked 12×"),("risk8","Ordinary risk 8×"),("risk16","Ordinary risk 16×")]):
    row(333+20*i,20,t,[G[a][f] for f in ["linked","frame","novel","novel_route"]],xx,i%2==0,teal if i in (2,3) else ink,i in (2,3))
note(503,"¹ Distinct frames classified as a route or representation. The ordinary risk cue asks how an action could help or hinder, without assuming local success. Four of its five distinct routes at 16× came from mobile search. Half the passages at that setting were mixed.")
line(555)
lab(570,"How much confidence to place in the pattern")
par(44,598,w,"<b>Small, adaptive pilot.</b> The 8× advantage over T 1.1 was 22.9 percentage points for any frame change, with a descriptive 95% interval of 8.3 to 37.5 points from 10,000 task resamples. Alternative routes alone were tied at five each. One AI reviewer used masked screening, then checked reference overlap with conditions visible. The later sweeps reused the same problems.",10.6,14.1,maxh=75)
par(44,681,w,"<b>Individual branches are unstable.</b> Changing the GPU batch while holding the 8× seeds fixed produced 14 frame changes. None of the 48 full passages matched exactly. These observations concern generated text and do not establish a general reduction of training bias.",10.6,14.1,maxh=57)
end()
c.save()
print(file,len(PdfReader(file).pages))
