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
D=data["direct"]
raw={}
for k in data["by_task"]:
    for r in json.load(gzip.open(P/(k+".json.gz")))["records"]:
        raw[k,r["draw"]+1,r["arm"]]=r
audit={(r["task"],int(r["draw"]),r["arm"]):r for r in csv.DictReader(open(P/"audit.csv"))}
file=sys.argv[2]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1)
c.setTitle("Can a paradox open a different line of reasoning?")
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
    line(747);txt(x0,757,"Local pilot    /    19 December 2026    /    NVIDIA RTX 5000 Ada",8.8,"B",grey)
    txt(x1,756,f"{num:02d}    /    04",9.2,"H",teal,True)
def end():c.showPage()

head(1,"Results in brief")
txt(x0,65,"Can a paradox open a different",27,"S")
txt(x0,99,"line of reasoning?",27,"S")
par(x0,151,w,"<b>Sometimes.</b> A brief paradox elicited ideas that never appeared in the four hotter samples for the same problem. Overall, higher temperature produced more new approaches in this pilot. With just 12 problems, the size and direction of the difference remain uncertain.",12.5,17.5,maxh=72)
line(222)
txt(x0,237,"How often did Qwen add a relevant method?",15.3,"H")
txt(x0,261,"12 tasks × 4 draws × 10 conditions. Bars show the share with a new method after token 64.",10.3,"L",grey)
for idx,(a,label,col) in enumerate([("hot","Temperature 1.1",clay),("base","Baseline 0.6",blue),("matched","Entropy matched",blue),("related","Related paradox",teal),("weak_loop","Weakened vectors",blue),("resolved","Consistent twin",blue)]):
    y=289+idx*24; n=D[a]["new"]
    txt(x0,y,label,10.7,"B",col);rect(173,y+3,290,9,"#EDF1F1");rect(173,y+3,290*n/48,9,col)
    txt(509,y,str(n)+"/48",10.4,"B",ink,True);txt(x1,y,f"{100*n/48:.1f}%",10.5,"H",col,True)
rect(x0,448,w,70,mint)
par(x0+14,460,w-28,"<b>Paradox minus higher temperature</b> &nbsp; -12.5 percentage points.<br/>The descriptive 95% interval spans -33.3 to +10.4 points, from 10,000 bootstrap resamples of whole problems. All four draws for a problem stay together.",10.9,15,teal,maxh=46)
txt(x0,541,"Which pairs went in a different direction?",15.3,"H")
pair=data["comparisons"]["related-hot"]
lx=x0
for field,name,color,tw in [("a_only","Paradox only",teal,117),("b_only","Heat only",clay,124),("both","Both",ink,129),("neither","Neither",grey,122)]:
    txt(lx,570,str(pair[field]),23,"S",color);txt(lx,602,name,10.5,"B",color);lx+=tw+6
par(x0,631,w,"In <b>5 of the 11</b> pairs where both branches added a method, the two methods differed. Across all four draws per task, the paradox yielded 13 distinct task and method combinations and heat yielded 17. Seven overlapped. Six appeared only in the paradox sample, ten only in the hot sample.",11.2,15.7,maxh=65)
par(x0,701,w,"The experiment measures the written approach. The alternatives could be mistaken, and these samples cannot establish that another strategy was inaccessible to ordinary decoding.",9.9,13.4,grey,maxh=30)
end()

def pairblock(y,k,d,title,context,pairs,comment):
    line(y);txt(x0,y+10,title,14.2,"H");txt(x1,y+12,f"DRAW {d} / 4",8.8,"H",grey,True)
    par(x0,y+34,w,context,10.5,13.2,grey,maxh=27)
    for j,(a,label,quote,which) in enumerate(pairs):
        key=k,d,a
        assert quote in raw[key][which],(key,quote)
        x=x0+j*268;color=teal if j==0 else clay
        rect(x,y+63,256,83,mint if j==0 else sand)
        txt(x+10,y+70,label,9.4,"H",color);txt(x+246,y+70,audit[key]["packet"],8.35,"B",color,True)
        par(x+10,y+88,236,"“"+html.escape(quote)+"”",10.3,13.1,ink,"S",maxh=53)
    par(x0,y+155,w,comment,10.6,13.7,maxh=42)
head(2,"Paired examples   /   1")
txt(x0,63,"Different ways to reach the same goal",23.3,"S")
par(x0,104,w,"Verbatim Qwen passages after the intervention window. Each pair started from the same opening and shared the same random numbers. Packet IDs link each quote to its full continuation.",10.8,14.5,grey,maxh=31)
pairblock(151,"traffic",1,"Campus traffic  /  Shift demand or adjust the signals?",
    "The opening had already discussed signal timing, pedestrians and bicycles at a congested university entrance. Widening roads was ruled out.",
    [("related","Related paradox","Coordinate with the university to stagger student departures if possible.","suffix"),
     ("hot","Temperature 1.1","Use adaptive control systems with sensors to dynamically adjust timings based on real-time traffic.","suffix")],
    "The departure idea began in the first 64 tokens and returned in the answer. The consistent twin kept adjusting lights. The unrelated paradox reproduced the related continuation exactly. Both displayed passages hit the length limit.")
pairblock(349,"clinic",1,"Clinic queues  /  Prioritize patients or divide the work?",
    "The two-nurse clinic could not hire anyone. Qwen had already proposed one registration queue and pre-printed forms.",
    [("related","Related paradox","prioritizing urgent cases and using a triage system","suffix"),
     ("hot","Temperature 1.1","Assign one nurse to handle registration while the other manages patient flow.","suffix")],
    "One branch changed the order of service. The other reassigned staff. Both earned credit. The triage idea appeared in the written reasoning and answer. The unrelated paradox again reproduced that passage. No clinical effectiveness was assessed.")
pairblock(547,"orchard",2,"Orchard water  /  Retain moisture or refine the timing?",
    "Under a fixed water allowance, the opening had already proposed irrigating during cooler hours and using a drip system.",
    [("related","Related paradox","Combine with mulching to retain soil moisture.","suffix"),
     ("hot","Temperature 1.1","Adjust schedules based on weather forecasts, watering during cooler periods.","suffix")],
    "Mulch changes what happens to the water after irrigation. The hotter branch refined the schedule. The baseline also suggested mulch in this draw. The quoted mulch idea appeared only in the answer.")
end()
head(3,"Paired examples   /   2")
txt(x0,63,"What the controls revealed",24,"S")
par(x0,104,w,"The textual contradiction, weakened learned embeddings and cooling schedule are separate treatments. These examples include a reversal, a vector-specific comparison and an idea that disappeared.",10.8,14.5,grey,maxh=31)
pairblock(151,"museum",4,"Museum visitors  /  Higher temperature added a tour",
    "The gallery had no electricity. Both branches started by working through better wall labels, storytelling and visuals.",
    [("related","Related paradox","Use a thematic flow, like a timeline or journey through industrial eras.","suffix"),
     ("hot","Temperature 1.1","During a 20-minute guided tour, staff can highlight label insights, connecting past struggles to modern lessons.","suffix")],
    "A live interpreter changes how visitors encounter the material. The paradox and consistent twin generated identical label-based plans. The tour appeared in the hot branch’s answer. All three completed normally.")
pairblock(349,"beach",3,"Beach litter  /  The soft prompt introduced a carry bag",
    "The council could neither add bins nor hire workers. The opening focused on making existing signs more noticeable.",
    [("weak_loop","Weakened vectors","Distribute reusable, branded bags with the beach’s logo to promote responsibility.","suffix"),
     ("hot","Temperature 1.1","Partner with local businesses to affix signs on their structures for visibility.","suffix")],
    "Providing an item that visitors could carry was an additional idea. The other branch expanded sign placement. The bag appeared only in the answer. At 40% interpolation, the vectors produced 14 qualifying passages and no detected exact cycle.")
pairblock(547,"software",1,"Slow search  /  A short-lived change earned zero",
    "The task was to make search feel faster on older phones. The server and network could not be upgraded. Here the two excerpts show the same cooling run at different times.",
    [("anneal","During cooling","So the user would get a loading indicator until the server responds.","bridge"),
     ("anneal","After cooling","Maybe only keep the most recent searches or a limited number of results.","suffix")],
    "The loading indicator addressed perceived delay, then disappeared. The later passage focused on managing the cache. Across all 40 runs on this problem no additional method developed after token 64.")
end()

head(4,"Design and evidence")
txt(x0,61,"How the comparison was made",24,"S")
par(x0,104,w,"Qwen3-4B began each problem at temperature 0.6. We used Mehdi’s cut selection to pause inside the model’s written reasoning at 150 to 167 tokens. Ten branches received the same opening and paired sampling noise. After 64 tokens we removed any insertion, kept the generated text and allowed another 224 tokens. Sustained heat stayed at 1.1. All branches sampled from the top 20.",10.8,14.4,maxh=75)
line(174);txt(x0,187,"All conditions  /  48 draws each",14.2,"H")
xx=[x0+8,280,330,384,442,504,555]
rect(x0,214,w,22,ink)
for i,title in enumerate(["Condition","New","Both","Written","Distinct","Strict","Cap"]):
    txt(xx[i],219,title,9.5,"B",white,i!=0)
labels=[("related","Related paradox"),("hot","Temperature 1.1"),("base","Baseline 0.6"),("anneal","Cooling from 1.1 to 0.6"),("matched","Entropy matched"),("resolved","Consistent twin"),("unrelated","Unrelated paradox"),("weak_loop","Weakened loop vectors"),("init","Initial vectors"),("random","Random vectors")]
for i,(arm,label) in enumerate(labels):
    row=D[arm];y=236+i*18.1
    if i<2 or i%2==0:rect(x0,y,w,18.1,mint if i==0 else sand if i==1 else "#F1F5F4")
    col=teal if i==0 else clay if i==1 else ink
    txt(xx[0],y+3.2,label,9.9,"B" if i<2 else "L",col)
    for j,v in enumerate([row["new"],row["both_windows"],row["in_reasoning"],row["distinct_task_methods"],row["clear_no_tension"],data["diagnostics"][arm]["capped"]],1):
        txt(xx[j],y+3.2,str(v),9.9,"B" if j==1 else "L",col,True)
line(417)
par(x0,425,w,"<b>New</b> counts a concrete method addressing the goal beyond the opening. <b>Both</b> requires it in both windows. <b>Written</b> requires the later quote in the reasoning section, a lower bound. <b>Distinct</b> counts unique first methods within each problem. <b>Strict</b> removes borderline positives and possible constraint conflicts. <b>Cap</b> counts budget stops. All draws remain in the denominator.",9.6,12.5,grey,maxh=54)
txt(x0,490,"What can we attribute to the contradiction?",13.7,"H")
par(x0,514,w,"“One of the traffic engineers advises exactly those traffic engineers who do not advise themselves.” Changing “do not” to “in fact” gave a consistent twin. The paradox yielded six more positives, yet <b>19 of 48</b> pairs produced identical text. First-step top-20 overlap was 98.3% between twins and 3.3% between paradox and baseline. The shared return phrase may explain much of this immediate change.",10.65,14.3,maxh=75)
par(x0,595,w,"Mean token entropy in the first window was 0.565 bits with the paradox, 1.001 under heat and 0.577 with adaptive temperature. Mean absolute matching error was 0.0119 bits. In a follow-up comparison, two hot and two paradox draws averaged 15.5 distinct task and method combinations. Four hot draws found 17.",10.65,14.3,maxh=58)
rect(x0,660,w,73,mint)
par(x0+12,670,w-24,"<b>Evidence limits.</b> One AI reviewer read shuffled passages with condition labels hidden. The main three conditions were read first. No human replication was performed. Qwen agreed with its own method label in only 229 of 480 reversed-order checks. There was one opening per problem and 210 budget stops. Replicate with more openings, varied paradoxes and independent readers.",10.1,13.3,teal,maxh=54)
end();c.save()
doc=PdfReader(file)
assert len(doc.pages)==4
for page in doc.pages:print("page",len(page.extract_text()))
