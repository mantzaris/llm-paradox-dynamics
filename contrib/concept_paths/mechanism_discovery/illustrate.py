from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import discovery as cfg
P=cfg.HERE/"data"
data, follow, cross=[json.loads((P/name).read_text()) for name in ("summary.json","followup.json","isolation.json")]
G=data["cause"]
T=cross["topic"]["arms"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1)
c.setTitle("New explanations and changes of topic | Qwen3-4B")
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


def answer(key,draw,arm,start="_"):
    for folder in ("answers","challenge","isolate"):
        if (P/folder/(key+".sha256")).exists():
            for r in cfg.read(P/folder,key)["rows"]:
                if (r["draw"],r["start"],r["arm"])==(draw-1,start,arm):
                    return "“"+html.escape(" ".join(r["text"].split()))+"”"
    raise ValueError((key,draw,start,arm))


def pair(y,caption,body,hi=False,height=71):
    rect(x0,y,w,height,mint if hi else "#F1F4F3")
    rect(x0,y,3,height,teal if hi else faint)
    txt(58,y+8,caption,9.5,"H",teal if hi else grey)
    par(58,y+24,w-28,body,11,14,maxh=height-26)


def count(a,m="jump"):
    return round(.96*T[a][m][0])


def metric(x,y,value,label,co=teal):
    txt(x,y,value,25,"H",co)
    txt(x,y+34,label,10,"B",grey)


head(1,"Findings    /    matched comparisons")
title("Can a paradox surface a new idea?")
par(44,109,w,"A strong intervention changed which explanation came to mind and often moved the model away from a starting topic. Calling the situation a paradox gave no consistent advantage over calling it a risk.",12.4,17.2,maxh=56)
line(173)
metric(44,181,"3 vs 4","Exclusive links · paradox vs risk 1×")
metric(234,181,"70 vs 74","Jumps · paradox vs risk at 8×")
metric(420,181,"19 vs 14","Random paradox vs heat 1.5",clay)
line(243)
lab(261,"One meeting, two ways the process could fail")
par(44,286,w,"A research group automatically summarizes meetings. Decisions are quicker to look up. How might coordination suffer? The model received the same question, opening and random draw.",11,15,maxh=46)
pair(332,"TEMPERATURE 1.5     /     DRAW 19",answer("notes",19,"hot"))
pair(410,"PARADOX WITH BECAUSE     /     8×     /     DRAW 19",answer("notes",19,"p8"),True)
par(44,497,w,"The first explanation concerns the record. The second concerns the conversation. A more faithful summary could fix missing details and still leave colleagues asking fewer questions. A study could hold the record fixed and count the exchanges between people.",11.3,15.4,maxh=62)
box(575,97,"How unusual was this particular suggestion?",
    "In 24 additional draws, three amplified paradox answers named real-time or spontaneous discussion. None of 168 additional no-cue, temperature or risk answers used those phrases. This was a retrospective search on a selected question. Broader versions of reduced deliberation appeared in the controls.")
par(44,690,w,"Local pilot   /   3,712 proposals across 16 causal problems and 12 topic problems. One AI reader grouped final answers with condition labels hidden. Independent human validation is still needed.",9.8,13,grey,maxh=42)
end()

head(2,"Causal mechanisms    /    16 questions")
title("What survives a one-word change?")
par(44,108,w,"Each problem stated a local benefit and a larger goal. We held both fixed and varied a temporary sentence during generation. No prompt named an intermediate cause.",11.5,15.5,maxh=46)
rect(x0,158,w,64,mint)
par(58,171,w-28,"Consider this <b>paradox / risk</b>. The overall goal gets harder <b>because / while</b> decisions are quicker to look up.",12.2,17,teal,maxh=39)
par(44,235,w,"Switching the label preserves the proposition. Switching the connector changes whether local success causes the difficulty or merely accompanies it. We tested each change separately.",10.8,14.4,maxh=44)
lab(286,"Distinct sensible mechanisms seen in just one setting")
xx=[249,329,415,515]
tabhead(314,["Comparison","Paradox","Risk","Heat 1.1","Heat 1.5"],xx)
for i,(label,key,arms) in enumerate([
        ("Ordinary cue","main",("p","r","heat","hot")),
        ("Amplified cue","strong",("p8","r8","heat","hot")),
        ("Ordinary, broader families","main_broad",("p","r","heat","hot")),
        ("Amplified, broader families","strong_broad",("p8","r8","heat","hot"))]):
    row(337+i*24,24,label,[G[key]["arms"][a]["count"] for a in arms],xx,i%2==0,ink,i<2)
par(44,443,w,"Each setting had eight attempts per problem against the other 24. Any recognizable competing mention vetoed a discovery. The heated answers are reused, so changing their competitors can change their exclusive counts. No ordinary exclusive recurred in both halves of the draws.",10.25,13.6,grey,maxh=55)
lab(506,"Same reference set for every wording")
xx=[301,387,491]
tabhead(533,["New links beyond no cue and heat","Because","While","Mean label effect¹"],xx)
for i,(a,b,label,effect) in enumerate([("p","pw","Paradox", "−0.094"),("rb","r","Risk",""),
                                      ("p8","pw8","Paradox 8×","−0.156"),("rb8","r8","Risk 8×","")]):
    arms=cross["cause"]["code"]["arms"]
    row(556+i*22,22,label,[arms[a]["count"],arms[b]["count"],effect],xx,i%2==0)
par(44,657,w,"¹ Paradox minus risk per question, averaging over connectors. The 95% paired intervals were [−0.313, 0.094] at ordinary strength and [−0.406, 0.094] at 8×. Both include zero. The extra high-gain cells were added after the main study.",10,13.5,grey,maxh=50)
line(710)
txt(44,719,"Gallery, draw 7    /    Risk and paradox gave the same explanation about expected crowds.",10,"B",teal)
end()

head(3,"Topic changes    /    12 questions")
title("Does a random interruption work?")
par(44,107,w,"The model started with one of two given ideas. A jump counted when its next proposal stayed useful and changed the subject. A third topic also had to avoid the other possible start. No cue supplied a destination.",11.4,15.5,maxh=48)
lab(175,"Useful jumps in 96 attempts")
txt(568,180,"Third topics are included in each total",9.2,"B",grey,True)
rect(45,209,10,10,teal);txt(61,207,"Third topic",9.6,"B",grey)
rect(151,209,10,10,"#9DCBC1");txt(167,207,"Switched to the other start",9.6,"B",grey)
txt(568,207,"Total  /  96",9.5,"H",grey,True)
bars=[("Temperature 1.5","hot"),("No cue","base"),("Consistent interruption","plain"),
      ("Random contradiction","odd"),("External falsehood 8×","external"),("Random contradiction 8×","odd8"),
      ("Ask for another topic","ask"),("Paradox / because 8×","p8"),("Risk / because 8×","rb8"),
      ("Risk / while 8×","r8"),("Paradox / while 8×","pw8")]
for i,(label,a) in enumerate(bars):
    y=234+22*i
    txt(44,y,label,9.9,"B" if a in ("p8","odd","odd8") else "L")
    v=count(a);v3=count(a,"third")
    rect(194,y+1,310,11,"#E6ECE9")
    rect(194,y+1,310*v/96,11,"#9DCBC1")
    rect(194,y+1,310*v3/96,11,teal)
    txt(563,y-1,str(v),10.5,"H",teal,True)
line(487)
par(44,499,w,"An unrelated contradiction beat its consistent twin by 8.3 percentage points [1.0, 15.6]. Its 5.2-point lead over heat 1.5 was uncertain [−7.3, 16.7]. It produced fewer pairs of useful, different destinations than heat did.",10.9,14.5,maxh=46)
par(44,553,w,"Amplifying the contradiction increased movement. An external false statement came close, with a jump difference of just 4.2 points [−4.2, 11.5]. The contradiction leaked into 9 of 96 answers, including the example below.",10.9,14.5,maxh=46)
pair(607,"ISLAND INVESTIGATION     /     STARTED WITH BOATS     /     CONTRADICTION 8×",answer("island",3,"odd8","b"),False,70)
par(44,692,w,"At high gain, averaging over connectors, switching from risk to paradox changed the useful jump rate by +1.6 points [−4.2, 6.8]. Reversing guidance toward an easier goal gave only 2 jumps.",10.2,13.7,grey,maxh=43)
end()

head(4,"Interpretation    /    limits")
title("A new direction can still be familiar")
par(44,108,w,"For a library seeking new visitors, we started the model on longer hours. The two answers below use the same random draw. A separate run without an assigned start also suggested a book swap.",11.5,15.5,maxh=47)
pair(166,"TEMPERATURE 1.5     /     DRAW 3",answer("library",3,"hot","b"))
pair(244,"PARADOX WITH BECAUSE     /     8×     /     DRAW 3",answer("library",3,"p8","b"),True)
lab(334,"How much of the movement survives stricter tests?")
for i,(v,caption) in enumerate([(count("p8"),"Useful jumps away from the assigned idea"),
                                 (count("p8","third"),"Also outside both possible starts"),
                                 (cross["beyond_defaults"]["p8"]["count"],"Also absent in four unanchored proposals")]):
    y=368+28*i
    txt(44,y,caption,10.4,"B" if i==2 else "L")
    rect(281,y+1,222,12,"#E6ECE9")
    rect(281,y+1,222*v/96,12,teal if i==2 else "#6DA99E")
    txt(566,y-1,f"{v} / 96",10.4,"H",teal,True)
par(44,463,w,"At the strictest level, amplified risk/while gave 15 and asking directly gave 16. With repeated draws from the same start, 28.5% of pairs gave two useful, different jumps under amplified paradox, versus 36.1% for amplified risk and 4.2% for heat 1.5. This is evidence for a change in the next idea. Persistence was not tested.",10.9,14.6,maxh=59)
line(537)
lab(554,"How the intervention worked")
par(44,582,w,"Frozen Qwen3-4B received text through Mehdi’s prompt assembly for 40 intermediate tokens. The model kept the continuation and dropped the cue before answering. At 8×, each step amplified the logit difference between harder and easier, or false and true. No embeddings were trained.",10.7,14.4,maxh=58)
par(44,643,w,"The model sampled from the top 20 tokens. Intermediate temperature was 0.6 except during heat pulses. Final temperature was always 1.1. Mean intermediate entropy was 1.92 bits under heat 1.5 and 0.85 under amplified paradox. Higher token entropy did not predict more topic changes here.",10.7,14.4,maxh=58)
par(44,706,w,"Intervals resample whole questions 10,000 times. The full report separates 2,112 initial proposals from 1,600 follow-ups and records the reader’s borderline decisions.",9.5,12.5,grey,maxh=36)
end()
c.save()
