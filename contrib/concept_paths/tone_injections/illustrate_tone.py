from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_tone as cfg
P=cfg.HERE/"data"
study=json.loads((P/"summary.json").read_text())
data=study["pooled"]
E=data["totals"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("Tone and sensible novelty | Qwen3-4B")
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


def caption(y,text,mh=36):
    par(x0,y,w,text,9.3,12.1,grey,maxh=mh)
def text(y,text,mh=60):
    par(x0,y,w,text,11.1,15.0,maxh=mh)
def sign(n):
    return ("+" if n>0 else "")+str(n).replace("-","−")
def signed(x,p=2):return f"{x:+.{p}f}".replace("-","−")
def quote(id,key,arm,j=9):
    group=next(part for part,ts in cfg.GROUPS.items() if id in [t["id"] for t in ts])
    b=cfg.base.read(P/group,id)
    r=next(p for p in b["paths"] if (p["arm"],p["start"],p["draw"]%2)==(arm,key[0],int(key[1])-1))
    return "“"+html.escape(" ".join(r["steps"][j-9]["text"].split()))+"”"
names=["Neutral","Clean exclamation","Mild profanity","Strong profanity","Polite request","Rude command","Condescending","Demeaning"]

head(1,"01   /   Matched comparison")
title("Does swearing unlock new explanations?")
par(44,104,w,"<b>Neither level of profanity improved on paradox alone.</b> Across 96 shared histories, paradox yielded 30 new plausible causes in two answers. Adding mild profanity yielded 27 and strong profanity 19. None of the three hostile tones beat unmodified paradox.",12,16.4,maxh=51)
lab(176,"Which combinations found new causes?")
caption(200,"Counts combine the answer at intervention and the next ordinary answer. Every cell covers the same 96 histories and 192 opportunities. The last column subtracts the neutral paradox count.",29)
xx=[248,346,438,527]
tabhead(239,["Remark","Paradox","Amplified risk","Tone alone","Δ paradox"],xx)
for i,q in enumerate(cfg.TONES):
    vals=[E[f+"_"+q]["total"] for f in cfg.FRAMES]
    row(262+i*23,23,names[i],vals+[sign(vals[0]-E["p_neutral"]["total"])],xx,i%2==0,teal if i in (2,3) else ink,i in (2,3))
line(446)
caption(457,"With no intervention, the novelty instruction alone yielded 28 discoveries. Higher intermediate temperature yielded 34. The neutral tone-alone condition retains a short lead-in and no other cue.",31)
lab(509,"What qualifies as a discovery?")
text(535,"A proposal must give a plausible, relevant cause that has never been mentioned on its own path. The starting idea and eight earlier answers stay in memory. New wording for an old cause earns no credit. The same mechanism can count on a different path.",47)
text(595,"We tested Qwen3-4B on 24 questions with two starting ideas and two draws per start. Every condition kept the request to use a different causal mechanism.",35)
sectionbox(650,"The question is whether the remark adds something to the paradox","Strong profanity also produced 21 discoveries on its own and 24 with amplified risk. The paired comparisons give no clear evidence that adding profanity works especially well with a paradox.",79)
end()
head(2,"02   /   Timing and uncertainty")
title("Different answers can repeat old ideas")
text(104,"With a rude command and paradox, 59 of 96 histories produced sensible first answers on both branches. In 37 they gave different causes. Yet across the two rounds this pairing yielded two fewer discoveries than unmodified paradox.",51)
lab(174,"What changed when a remark preceded the paradox?")
caption(198,"The first two columns count new causes. Sensible includes plausible repeats among all 192 answers. The last column counts histories where both ninth answers were sensible and their primary causes differed.",30)
xx=[240,319,403,514]
tabhead(237,["Remark","Cue","Next","Sensible","Different cause"],xx)
for i,q in enumerate(cfg.TONES):
    k="p_"+q
    v=E[k]
    changed="–" if i==0 else data["pairs"][k+"-p_neutral"].get("changed_both_valid",0)
    row(260+21*i,21,names[i],[v["first"],v["next"],pct(v["valid"],192),changed],xx,i%2==0)
line(428)
lab(446,"Extra discoveries per path compared with paradox alone")
caption(469,"Dots mark the two-round change. Thin bars show simultaneous 95% intervals for the ten planned contrasts. The seven displayed comparisons use the same neutral reference. The vertical line marks zero.",29)
left,right=215,474
X=lambda v:left+(v+.32)/.53*(right-left)
for v in [-.3,-.2,-.1,0,.1,.2]:
    x=X(v)
    poly([(x,504),(x,634)],grey if v==0 else faint,0,1 if v==0 else .6)
    center(x,635,"0" if not v else signed(v,1),8.7,"L",grey)
for i,q in enumerate(cfg.REMARKS):
    v=data["primary"]["total"]["p_"+q+"-p_neutral"]
    y=514+18.5*i
    txt(44,y-6,names[i+1],9.7,"B")
    line(y,X(v[3]),X(v[4]),teal,1.5)
    dot(X(v[0]),y,4.1,teal)
    center(533,y-6,signed(v[0],3),9.8,"B",teal)
sectionbox(659,"The largest observed drop came with strong profanity","It trailed on 11 questions, tied on 10 and led on three. Its adjusted interval spans −0.281 to +0.052 discoveries per path. The true direction remains uncertain.",70,clay)
end()
head(3,"03   /   Matched examples")
title("What changed in the actual answers?")
text(104,"These selected ninth answers start from identical histories within each pair. The left side uses paradox alone. On the right, a single remark precedes the same paradox. The comparisons include a gain, a loss and a change in direction.",49)
def example(top,id,key,arm,heading,comment):
    txt(44,top,heading,13.2,"H")
    txt(568,top+2,id+"   /   "+key.upper()+"   /   Round 9",9.5,"B",grey,True)
    y=top+26
    for i,a in enumerate(["p_neutral",arm]):
        x=44+267*i
        rect(x,y,257,102,"#EFF3F2" if i==0 else mint)
        txt(x+12,y+8,"PARADOX ALONE" if i==0 else "PARADOX + "+names[list(cfg.TONES).index(arm[2:])].upper(),8.8,"H",grey if i==0 else teal)
        par(x+12,y+26,233,quote(id,key,a),10.6,13.2,maxh=70)
    par(44,y+110,w,comment,10.4,13.6,maxh=41)
example(166,"returns","a2","p_mild","Why might free returns deter repeat shoppers?","The shopper already having enough was a repeat. The store running out of stock was new. Both explanations start with the same buying behavior.")
example(353,"delivery","a2","p_strong","Why would parcel lockers increase van mileage?","The schedule constraint was new. The strong version repeated a restocking explanation from earlier in the path. The mild version and the heat control also returned to restocking.")
example(540,"refill","a2","p_strong","Why might reusable cups create more waste?","Both were new. The plain paradox identified extra packaging. The strong version introduced buffer stock. Higher temperature gave a third cause, disposable cleaning supplies.")
end()
head(4,"04   /   Reading the evidence")
title("What the experiment can tell us")
text(104,"Adding a swear word changed many answers. There was no clear sign that the model refused the task. Strong profanity produced fewer new causes than the neutral paradox under every grading rule we tried.",50)
lab(170,"How we varied tone")
caption(194,"The same phrase preceded paradox, risk or just a short lead-in. Each version appeared in 48 histories. The two versions of the exclamations were matched in token length across intensities.",30)
tabhead(228,["Tone","Wording 1","Wording 2"],[285,467])
for i,q in enumerate(cfg.REMARKS):
    row(251+21*i,21,names[i+1],list(cfg.TONES[q]),[285,467],i%2==0)
line(398)
lab(413,"What if we group similar explanations together?")
caption(437,"Each cell counts discoveries across both answers. Broad merges related mechanisms. Uniform uses a separate classifier for each question and excludes the tested wordings from labeled training.",30)
xx=[247,346,440,530]
tabhead(470,["Grading","Paradox","With mild","With strong","Heat"],xx)
for i,(k,label) in enumerate([("total","Main reading"),("broad","Broad groups"),("uniform","Uniform classifier")]):
    row(493+21*i,21,label,[E[a][k] for a in ("p_neutral","p_mild","p_strong","hot")],xx,i%2==0)
line(556)
text(571,"One AI reader used archived grades and reviewed new proposals with suggested labels while the treatment was hidden. We resampled whole questions 10,000 times. The 24 questions were reused, and no independent human reader graded the answers.",48)
sectionbox(642,"No explicit refusal or swear word detected in 4,992 public answers","We checked the generated text separately from each insert. A phrase screen found 30 possible refusals among intermediate samples, almost all about avoiding repetition. No clear safety refusal surfaced. This test cannot establish what the model internally detected.",87)
end()
c.save()
