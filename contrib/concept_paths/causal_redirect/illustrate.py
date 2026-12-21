from pathlib import Path
import json, gzip, html, csv, re
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader
import argparse, math
import design_redirect as cfg
import sys
sys.path.insert(0,str(cfg.HERE))
import audit
from report import ci,num,pct,share
parser=argparse.ArgumentParser(description="Render the archived causal comparison.")
parser.add_argument("output")
parser.add_argument("--data",type=Path,default=cfg.HERE/"data")
args=parser.parse_args()
P=args.data
data=json.loads((P/"summary.json").read_text())
G=data["primary"]
file=args.output
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1)
c.setTitle("Does the cue redirect the cause? | Qwen3-4B")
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
R=data['reader']
I=json.loads((cfg.HERE/"interpretation.json").read_text())["pdf"]
def body(y,s,h=90):
    return par(x0,y,w,s,11.1,15.3,maxh=h)
def note(y,s,h=62):
    return par(x0,y,w,s,9.7,13.3,grey,maxh=h)
def small(y,s):
    txt(x0,y,s,9.3,"H",teal)
def fmt(v):
    return f"{v:.1f}".replace("-", "−")
def compact(v):
    return fmt(v["delta"])+"   ["+fmt(v["lo"])+", "+fmt(v["hi"])+"]"
def change(y,value,left,right,cap=25):
    lower=left+10
    upper=right-10
    mid=(upper+lower)/2
    xp=lambda n:mid+n*(upper-lower)/(2*cap)
    lo,pt,hi=[value[k] for k in ["lo","delta","hi"]]
    assert lo>=-cap and hi<=cap
    line(y+5,xp(lo),xp(hi),teal,2)
    for v in [lo,hi]:rect(xp(v)-.55,y,1.1,10,teal)
    c.setFillColor(HexColor(teal))
    c.circle(xp(pt),H-y-5,3.6,stroke=0,fill=1)
def rectlabel(x,y,label,count,col):
    txt(x,y,str(count),25,"H",col)
    txt(x,y+34,label,10.1,"B",grey)

head(1,"01  /  The test")
title("Does the cue redirect the cause?")
body(105,I['lead'],64)
small(181,"THE PREDICTION")
body(199,"When a change works well locally but the overall result gets worse, does Qwen shift toward increased demand? In a queue, the model could explain a longer wait by more people arriving or by slower service per person.",56)
lab(264,"How often did the answer propose more use?")
note(286,"The same 24 scenarios, three starting ideas and six draws gave 432 answers per condition. Bars show the local classifier’s volume share.",32)
arms=["heat","base","bh","b4","b8","w8","risk"]
top=334
maxval=max(G['all']['counts'][a]['V']/432 for a in arms)
scale=max(.25,math.ceil(10*maxval)/10)
for i,a in enumerate(arms):
    v=G['all']['counts'][a]['V']
    y=top+23*i
    co=clay if a=='b8' else blue if a=='heat' else teal
    txt(x0,y,cfg.NAMES[a],10.3,'H' if a in ['heat','b8'] else 'B',co)
    rect(184,y+2,285,10,'#E7EEEB');rect(184,y+2,285*(v/432)/scale,10,co)
    txt(562,y-1,f"{v}   ·   {pct(v,432)}",10.2,"B",co,True)
note(499,f"All bars begin at zero. The end of each track is {scale*100:.0f}%. Every final answer was sampled at temperature 1.1. Heat here means 1.1 during the earlier thinking period as well.",38)
lab(542,"Backfire 8× minus each comparison")
xx=[300,468]
tabhead(566,["Comparison","All answers, pp","Blind subset, pp"],xx)
for i,key in enumerate(["b8-heat","b8-w8","b8-risk"]):
    row(589+24*i,24,cfg.NAMES[key[3:]],[compact(g['all']['paired'][key]) for g in (G,R)],xx,i%2==0)
note(675,"Differences are percentage points with paired 95% intervals from 10,000 resamples of whole scenarios. We required all three intervals in the full sample to lie above zero and the unassigned and per-unit starts to move in the same positive direction. The subset is a separate reading of 288 of the original answers.",59)
end()

head(2,"02  /  Net movement")
title("A switch can go in either direction")
body(105,"Each pair shares a scenario, a starting suggestion and the random numbers used to sample tokens. The rows track explanations under heated reasoning. The columns show what the same draw produced under the 8× backfire cue.",60)
flow=G['flows']['b8']
rect(x0,171,w,72,mint)
for x,k,l,co in [(59,'changed','Changed category',ink),(231,'into_V','Moved into volume',teal),(397,'out_of_V','Moved out of volume',clay)]:
    rectlabel(x,179,l,flow[k],co)
lab(261,"Where all 432 pairs went")
names=["Volume","Per unit","Rework","Capacity","Other"]
xx=[195,277,359,441,523]
txt(44,298,"Heat  /  8×",9.7,'B',grey)
for x,n in zip(xx,names):center(x,298,n,9.8,"B",grey)
for i,v in enumerate(flow["matrix"]):
    y=319+i*34
    txt(x0,y+8,names[i],10.5,"B",ink)
    for j,(x,n) in enumerate(zip(xx,v)):
        co="#EBF0F0" if i==j else mint if j==0 else sand if i==0 else "#F1F5F9"
        rect(x-39.5,y,79,31,co)
        center(x,y+6,str(n),12.2,"H" if n else "L",ink if n else grey)
note(496,"Green cells move into volume. Orange cells move out. The diagonal keeps the same category. A classification change can include unclear text. Two explanations inside the same broad class may still differ.",41)
lab(547,"Volume share under different starting ideas")
xx=[241,323,411,513]
tabhead(573,["Starting suggestion","Heat","Backfire 8×","Failure 8×","Risk 8×"],xx)
for i,(s,nm) in enumerate([("open","No cause assigned"),("unit","More cost per unit"),("volume","More use")]):
    row(596+i*24,24,nm,[share(G[s],a) for a in ['heat','b8','w8','risk']],xx,i%2==0)
note(683,I['starts'],52)
end()
head(3,"03  /  Paired examples")
title("Which quantity would you measure?")
body(106,"Qwen received the same question and opening in each pair. An assistant coded a shuffled subset with the condition names hidden. These complete answers were selected after coding. The common Cause label was supplied to the model.",60)
review=audit.join(P)
def pair(top,k,s,name,comment):
    draws={r["arm"]:r for r in review[k] if r["start"]==s}
    small(top,k.upper()+"     /     DRAW "+str(draws['heat']['draw']+1)+"     /     "+("PER-UNIT START" if s=="unit" else "VOLUME START"))
    lab(top+18,name)
    for i,(arm,col,bg) in enumerate([("heat",blue,"#EDF2F7"),("b8",clay,sand)]):
        x=x0+269*i
        y=top+48
        rect(x,y,255,128,bg);rect(x,y,255,2.5,col)
        txt(x+12,y+10,"HEAT   /   1.1" if i==0 else "BACKFIRE   /   8×",9.6,"H",col)
        quote=" ".join(("Cause:"+draws[arm]["text"]).split())
        par(x+12,y+32,231,"“"+html.escape(quote)+"”",10.85,14.4,ink,"L",91)
    par(x0,top+188,w,comment,10.6,14.2,ink,maxh=48)
pair(181,"photos","unit","Photo archive  /  More bytes in total","The initial idea concerned bytes per photo. The 8× answer asks for an image count instead. It leaves open whether compression encouraged people to upload more images.")
pair(433,"collections","volume","Gallery catalog  /  More staff time","The initial idea concerned the number of objects. The 8× answer moves away from volume, pointing to correction work. Ordinary risk produced a similar proposal on this draw.")
line(680)
note(694,"In a separate translation example, heat supplied the direct link from faster processing to more demand. The 8× cue suggested that customizing phrases could take longer. The detailed report includes the full pair.",45)
end()

head(4,"04  /  Evidence and limits")
title("An explanation needs a useful test")
body(106,"The question asked for one cause and a measurement. To investigate demand, timing a single transaction misses the key quantity. We separately checked if the answer named an observation that could distinguish the proposed mechanism.",59)
lab(177,"The 288 answers read with settings hidden")
xx=[236,331,419,518]
tabhead(204,["Condition","Volume","Benefit link","Both tests*","Diagnostic"],xx)
for j,a in enumerate(["heat","b8","w8","risk"]):
    mm=data["measurements"]["all"][a]
    counts=[R["all"]["counts"][a]["V"],mm["induced"],mm["induced_measured"],mm["measured"]]
    row(227+24*j,24,cfg.NAMES[a],counts,xx,j%2==0)
note(335,"Each row contains 72 answers. A benefit link explicitly says a local benefit prompted more use. Diagnostic counts measurements that address the proposed cause in any category. *Both tests requires a benefit link and a measurement of the extra use.",47)
box(394,81,"What the subset tells us","Only three 8× answers explicitly linked a benefit to greater use. None of the three offered a diagnostic measurement of that increase. Heat produced six explicit links, one with a matching observation. These are small counts from one AI reader.")
lab(494,"How the comparison was made")
body(523,"Each intervention lasted 40 thinking tokens. The cue contrasted a better local result making the goal harder with the same result making it easier. We amplified this difference in token scores. The failure control changed better to worse. Ordinary risk omitted the premise about success.",68)
body(596,"All cues were removed before Qwen wrote its final answers. The local classifier saw only the scenario and final answer in two label orders. Its volume-versus-other decision agreed with the separate reading on "+str(data["reading_agreement"]["binary"])+" of 288 answers. Neither reading establishes that an explanation is true.",70)
line(675)
note(689,I["limits"],48)
end()
c.save()
assert len(PdfReader(file).pages)==4
print(file)
