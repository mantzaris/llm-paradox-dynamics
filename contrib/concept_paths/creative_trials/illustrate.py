"""Rebuild the four-page report on Linux with Lato, DejaVu Serif, ReportLab and pypdf."""
import argparse
from pathlib import Path
import json, gzip, html, csv, re
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader
P=Path(__file__).resolve().parent/"data"
data=json.loads((P/"summary.json").read_text())
G=data["open"]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("output")
file=parser.parse_args().output
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1)
c.setTitle("When a paradox changes the question | Qwen3-4B")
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
from decimal import Decimal,ROUND_HALF_UP
def num(x):
    return str(Decimal(str(x)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP))
def kicker(y,s):
    txt(x0,y,s,9.4,"H",teal)
def body(y,s,h=100):
    return par(x0,y,w,s,11.25,15.4,maxh=h)
def note(y,s,h=100):
    return par(x0,y,w,s,9.7,13.1,grey,maxh=h)
def cite(x,y,s,url):
    txt(x,y,s,9.6,"B",teal)
    z=pdfmetrics.stringWidth(s,'B',9.6)
    line(y+13,x,x+z,teal,.5)
    c.linkURL(url,(x,H-y-15,x+z,H-y+1),relative=0)
def two(y,h,left,right):
    for i,(name,quote,why) in enumerate([left,right]):
        x=x0+i*269
        col=[blue,clay][i]
        rect(x,y,255,h,["#EDF2F7",sand][i]);rect(x,y,255,2.5,col)
        txt(x+12,y+12,name,9.3,"H",col)
        bottom=par(x+12,y+33,231,"“"+quote+"”",11.35,15.35,ink,"S",h-53)
        assert bottom<=y+h-27,(bottom,y+h-27)
        txt(x+12,y+h-22,why,9.9,"B",col)
head(1,"01   /   Main finding")
title("When a paradox changes the question")
body(107,"A brief contradiction sometimes shifted the cause Qwen considered. Sustained heat yielded a wider range of ideas overall. Increasing the strength of the contradiction did not reliably increase breadth.",51)
kicker(172,"MUSEUM ENTRANCE     /     DRAW 2 OF 10")
lab(190,"A bigger route sign. A longer queue. Why?")
body(219,"All branches started with the idea that visitors take longer to read a bigger sign. These excerpts come from the final answers to the same prompt.",40)
two(269,130,("HEAT THROUGHOUT   /   1.1","Larger signs may cause visitors to linger, slowing movement and increasing queues","Measure time spent at the entrance."),("TENSION   /   8×","Larger signs may draw more visitors to the entrance, increasing congestion.","Measure the number of people arriving."))
body(415,"One explanation changes how long each person stays. The other changes how many people arrive. The latter idea also appeared without a cue when only the answer was warmed. Both explanations fit inside one automatic similarity group.",60)
lab(490,"Which ideas appeared in each sample?")
note(513,"Eight prompts read by meaning. Each side contributed 20 attempts per prompt. We counted a function or cause once per prompt, even if Qwen repeated it many times.",35)
x=x0
for n,k,col in [(33,"Heat only",blue),(23,"Both",teal),(11,"Tension only",clay)]:
    size=w*n/67
    rect(x,555,size,45,col);center(x+size/2,558,str(n),19,"H",white);center(x+size/2,581,k,9.6,"B",white)
    x+=size
note(610,"Heat combines two independently seeded pools. Tension combines 4× and 8× using paired random draws, which can reduce combined breadth. These are differences within finite samples. An idea missing from twenty draws may appear on the next one.",52)
box(663,69,"What the numbers support","Use the cue to test whether the model shifts attention to a different cause. For broad idea generation on these tasks, heat was the stronger starting point.")
end()

head(2,"02   /   Reading by meaning")
title("How many ideas survive a closer read?")
body(107,"With the setting labels hidden, the assistant grouped final answers by practical function or proposed cause. There was one reader and no independent human panel. Each setting had ten attempts per problem.",54)
lab(173,"Distinct functions and causes per ten attempts")
xx=[340,430,521]
tabhead(199,["Prompt","Heat 1.1","Tension 4×","Tension 8×"],xx)
order=["hot","p4","p8"]
for i,(key,name) in enumerate([("brick","Brick"),("sock","Sock"),("spoon","Spoon"),("clip","Paper clip"),("bells","Station bell"),("paint","Painted walls"),("queues","Museum queue"),("tiles","Courtyard tiles")]):
    group="uses" if i<4 else "causes"
    t=data["per_task"][group][key]
    row(222+i*22,22,name,[t[a]["count"] for a in order],xx,i%2==0)
rect(x0,398,w,24,mint);row(398,24,"Total across eight prompts",[36,23,26],xx,False,teal,True)
note(431,"All three settings yielded 33 retained answers out of 40 on practical uses. Heat covered 23 functions, compared with 11 at 4× and 14 at 8×. The four hypothesis prompts were much closer at 13, 12 and 12 causes.",45)
kicker(485,"TWO CHANGES WORTH INSPECTING")
lab(505,"A sock becomes a light diffuser")
body(531,"Heat suggested a bandage. At 4× on the same draw, Qwen proposed “a makeshift diffuser by placing it over a flashlight to soften light”. At 8× it proposed a puppet. All eight retained 8× sock answers were versions of puppetry.",58)
lab(595,"A louder bell could mean closer listeners")
body(620,"Heat suggested that less sound was lost in the air. At 4×, Qwen considered “people staying near the station” in fog. It proposed measuring the sound from a fixed distance. The two answers change different variables.",56)
line(683)
note(694,"A separate fixed-budget check averaged all 252 ways to use five heated draws and five tension draws. The mixed sets averaged 3.79 meanings with 4× or 3.93 with 8×. Ten heated draws averaged 4.50.",39)
end()

head(3,"03   /   Temperature crossover")
title("Warmer wording can look like a new idea")
body(108,"We replayed the same 40 intermediate tokens and changed only the temperature used to write the final answer. A second shuffled reading covered 160 more answers from the same eight prompts.",51)
lab(174,"What changed at 8×?")
note(199,"Totals across eight prompts, ten attempts each. The two measures group the very same answers.",30)
for j,(name,n1,n2) in enumerate([("Text similarity",27,39),("Practical function or cause",26,27)]):
    yy=242+91*j
    txt(x0,yy,name,11.2,"H",ink)
    for i,(n,co) in enumerate([(n1,blue),(n2,clay)]):
        y=yy+24+i*23
        txt(x0,y,"Answer at "+["0.6","1.1"][i],10,"B",co)
        rect(145,y+1,374,13,"#EBEFED");rect(145,y+1,374*n/40,13,co)
        txt(145+374*n/40+8,y-1,str(n),11,"H",co)
box(420,78,"The difference between wording and mechanism","The sentence encoder found 12 more text groups. The separate reading found one more distinct meaning in total. The average change was +0.125 meanings per prompt, with a paired 95% interval of −0.375 to +0.625.")
lab(515,"Across all 20 prompts")
xx=[329,430,525]
tabhead(542,["Reasoning condition","Answer 0.6","Answer 1.1","New at 1.1"],xx)
mat=json.load(open(P/"matched"/"summary.json"))
for i,(a,nm) in enumerate([("base","No cue at 0.6"),("hot","No cue at 1.1"),("p4","Tension 4×"),("p8","Tension 8×"),("soft","Fitted vector mix")]):
    row(565+i*21,21,nm,[num(mat["cool"][a]["groups"]),num(mat["warm"][a]["groups"]),num(mat["warm"][a]["new"])],xx,i%2==0)
note(682,"Means per ten answers. A group is new if no member matched any of ten independent heated samples at cosine similarity 0.75. The same-model relevance screen kept 2,995 out of 3,000 original answers, including 46 of the 48 rejected by the separate reader. Treat these as measures of text diversity.",53)
end()

head(4,"04   /   Simulated mechanisms")
title("A distant route can still be repetitive")
body(106,"Each museum machine has four inputs, two compatible transfers per input and two finishers per transfer. Removing the proposed input leaves 12 working routes. We sampled ten programs per setting and replayed all selected routes in a symbolic simulator.",56)
lab(176,"With the usual input removed")
xx=[274,353,432,521]
tabhead(201,["Setting","Routes","New","Inputs","Changed"],xx)
for i,(a,nm) in enumerate([("hot","Heat 1.1"),("p4","Tension 4×"),("p8","Tension 8×"),("r8","Ordinary risk 8×"),("ask","Explicit switch"),("soft","Fitted vector mix")]):
    d=data["blocked"][a]
    row(224+i*23,23,nm,[num(d["groups"]),num(d["new"]),num(d["inputs"]),f'{100*d["gap"]:.1f}%'],xx,i%2==0,blue if a=="hot" else ink,a=="hot")
note(373,"Means across 16 inventories. New routes are absent from the independent hot pool. Changed is the share of the original three components replaced per draw. All 4,800 programs were feasible by construction across the two inventory conditions. Only available actions could be selected.",53)
box(435,80,"An example from the flag machine","After removal of the air pump, both tension settings used the light gate, rotor and drop weight eight times, and the magnet, relay and cam twice. Heat used five routes. All three settings used just two input types.")
lab(534,"What to test next")
body(560,"Keep the answer temperature fixed and ask independent readers to name the cause and the observation it suggests. Include the simple risk wording. With all parts available, risk at 8× averaged 2.44 alternative routes versus 1.56 for heat. The ordering reversed when the usual input was removed.",72)
line(637)
note(647,"Methods     /     One frozen Qwen3-4B. The task cue contrasts a helpful effect with a backfire effect for 40 tokens. The fitted control uses a 40% interpolation toward Mehdi’s copying vectors. Paired intervals resample whole problems 10,000 times. All 1,200 unchanged controls replayed exactly in the matched batch.",55)
cite(44,711,"NoveltyBench protocol","https://novelty-bench.github.io/")
cite(188,711,"Four source prompts","https://huggingface.co/datasets/yimingzhang/novelty-bench/tree/8d78adfc3896716724c6d8a8ad202bc77b8e3dff")
cite(341,711,"CreativeBench execution principle","https://aclanthology.org/2026.findings-acl.1546/")
end()
c.save()
assert len(PdfReader(file).pages)==4
print(file)
