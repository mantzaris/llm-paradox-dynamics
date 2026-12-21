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
pat=json.loads((P/"patterns.json").read_text())
file=sys.argv[2]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1)
c.setTitle("After the interruption | Qwen3-4B across five follow-ups")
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
    line(747);txt(x0,757,"Five-turn follow-up    /    19 December 2026    /    NVIDIA RTX 5000 Ada",8.8,"B",grey)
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

head(1,"01   /   Main comparison")
title("After the interruption")
par(x0,107,w,"A single paradox sometimes led Qwen down a different path for five more turns. <b>The average gap was almost identical to the gap between two ordinary high-temperature samples.</b>",13.1,18.2,maxh=58)
line(174)
for x,n,label,small,col in [(44,"36 / 48","Different corrections","35 / 48 for two hot draws",teal),(229,"11 / 48","Different extra actions","14 / 48 for two hot draws",teal),(411,"9 / 48","Plans with an extra action","Same rate in both arms",blue)]:
    txt(x,184,n,23,"H",col);txt(x,217,label,10.5,"B");txt(x,234,small,9.4,"L",grey)
line(260)
lab(275,"The model’s top priorities separated after the first question")
par(x0,300,w,"After each reply, a separate copy of the conversation answered the same one-sentence priority question. The chart shows the average distance between those answers. Higher means farther apart.",10.6,14,grey,maxh=30)
legend(46,344,"Paradox vs heat",teal);legend(194,344,"Two hot draws",clay,True);legend(329,344,"Same hot start, then hot vs cooled",blue)
series=lambda k:data["pairs"][k]["probe"]["means"]
plot(374,129,[(series("hot-cooled"),blue,False),(series("related-hot"),teal,False),(series("hot-hot"),clay,True)],.36,[0,.1,.2,.3])
par(x0,541,w,"Mean distance over turns 1–5 was <b>0.310 for paradox versus heat</b> and <b>0.311 for two hot draws</b>. The gap between those means was −0.00049, with a descriptive 95% interval from −0.033 to +0.029. Comparing different problems gave 0.852 on the same scale.",11.25,15.2,maxh=62)
box(608,80,"A useful distinction for the paper","Two branches can pursue different explanations for failure and still end with the same basic strategy. In 25 of the 36 pairs with different corrections, neither final plan added a mechanism beyond the common opening.")
par(x0,704,w,"12 problems × 4 draws. A brief written paradox during reasoning at temperature 0.6 was compared with sustained 1.1. One AI reviewer coded the actions with conditions masked. Results are exploratory.",9.3,12,grey,maxh=26)
end()

head(2,"02   /   Differences by problem")
title("Where the paths stayed different")
desc(107,"The largest average priority gap was in pottery. The most differences in final actions were in teaching fractions. A large distance by itself was a poor guide to which answers added a new idea.",50)
xx=[245,342,435,529]
tabhead(169,["Problem","Paradox vs hot","Hot vs hot","Different fixes","Final sets"],xx)
q=pat["related-hot"];b=pat["hot-hot"]
names=["Campus traffic","Walk-in clinic","Library","Orchard","Museum","Fractions","Cafeteria","Pottery","Phone search","Theater","Beach","Warehouse"]
for j,name in enumerate(names):
    cases=q["cases"][4*j:4*j+4]
    v=[("%.3f"%z["probe"]["per_task_post"][j]).lstrip("0") for z in [q,b]]
    v += [str(sum(t[f] for t in cases))+" / 4" for f in ["adjustment","different"]]
    row(192+19*j,19,name,v,xx,j%2==0,teal if j in [4,5,7] else ink,j in [4,5,7])
line(421)
par(x0,432,w,"The first two numeric columns show mean priority distance over five follow-ups. The last two count paradox–heat pairs with different usable corrections and different sets of extra actions in the final plan.",9.55,12.5,grey,maxh=28)
lab(478,"How unusual was sustained divergence?")
desc(504,"Four pairs stayed above the hot reference’s 75th percentile at all five follow-ups. Three were pottery, one was the museum. Only one of those four ended with a difference in extra actions. Two ordinary hot draws cleared the same bar once in 48 pairs.",49)
desc(560,"At the final priority probe, 2 of 11 high-distance pairs differed in extra actions. Below that threshold, 9 of 37 did. Across all 48 pairs, median distance was 0.255 with a difference in actions and 0.259 without one.",49)
box(624,91,"How much came from the contradiction?","The logically consistent aside produced exactly the same six replies as the paradox in 19 of 48 pairs. The paradox yielded six final methods absent from the four hot samples on their respective problems. Every one appeared in at least one other reviewed condition.")
end()

head(3,"03   /   Paired conversations")
title("Two ways to teach the same lesson")
desc(105,"In the third fractions draw, both branches began with a large pie chart. They then disagreed about what would go wrong. The correction followed the diagnosis.",46)
xx=[234,462]
rect(44,157,524,24,ink);txt(54,162,"TURN",9.7,"H",white);txt(130,162,"RELATED PARADOX",9.7,"H",white);txt(352,162,"TEMPERATURE 1.1",9.7,"H",white)
rows=[
("First step","Draw a large, labeled pie chart on the board.","Start by drawing a large, colorful pie chart on the board."),
("Failure","Students may not engage with the charts actively, leading to passive learning.","Students may forget the connection between the pie chart and fractions over time."),
("Revision","Have students create their own pie charts in groups.","Incorporate weekly quizzes with pie charts to reinforce memory."),
("Test","Ask students to draw and label a pie chart during class.","Ask students to identify fractions in a pie chart during class."),
("Final plan","Students create and label charts in groups, discussing fractions.","Use daily pie charts and weekly quizzes.")]
for i,(st,l,r) in enumerate(rows):
    y=181+i*53
    if i in [2,4]:rect(44,y,524,53,mint)
    txt(53,y+8,st,9.9,"B",grey)
    for x,tt,col in [(130,l,teal),(352,r,clay)]:
        par(x,y+6,206,"“"+tt+"”",10.2,12.7,col if i in [2,4] else ink,"B" if i in [2,4] else "L",40)
    line(y+53)
par(x0,454,w,"Verbatim excerpts. The consistent aside produced the same final group-work plan as the paradox.",9.35,12,grey,maxh=25)
lab(490,"Beach litter, draw 4   /   Same tool, different purpose")
desc(513,"The paradox branch used QR codes for “local clean-up events and anti-litter campaigns.” Heat linked to “a short, engaging video showing the impact of litter.” One recruits participants and the other educates visitors. Both ideas survived. The final replies were only 0.176 apart.",49)
lab(580,"Museum, draw 4   /   A gap that persisted")
desc(603,"The priority distance rose from 0.136 to 0.784, then stayed above 0.50 for four more turns. Both plans still centered on wall labels. The proposed tests measured different things.",46)
for x,col,bg,heading,body in [(44,teal,mint,"COMPREHENSION   /   PARADOX","Ask visitors to write one sentence explaining what they learned."),(312,clay,sand,"ATTENTION   /   HEAT","Observe visitor dwell time and engagement during a 15-minute tour with revised labels.")]:
    rect(x,656,256,72,bg);txt(x+11,665,heading,8.7,"H",col)
    par(x+11,683,235,"“"+body+"”",10.3,13,ink,maxh=41)
end()

head(4,"04   /   Retention and retrieval")
title("A missing idea can still be accessible")
desc(105,"We followed the first extra idea identified in each positive pilot sample. Only ideas that reached the first public answer could be carried into the next chat. Every return in a final plan came after a gap.",48)
xx=[246,300,355,410,465,526]
tabhead(166,["Condition","Start","First","Failure","Revise","Test","Final"],xx)
for i,(arm,label) in enumerate([("related","Related paradox"),("hot","Sustained heat"),("cooled","Hot then cooled"),("weak_loop","Weakened vectors")]):
    row(189+23*i,23,label,data["groups"][arm]["conditional"],xx,i%2==0,teal if i==2 else ink,i==2)
par(44,292,w,"Counts refer to explicit mentions. Failure questions naturally shift attention. Omission from a reply cannot establish forgetting. The two hot conditions start from the same 19 answers.",9.6,12.5,grey,maxh=27)
lab(336,"The same starting answer, two temperatures")
desc(360,"When Qwen stayed at 1.1, two of 19 early ideas reappeared in the final plan. Cooling to 0.6 brought back those two and five others. For example, both clinic branches discussed forms, but only cooling restored the original split between registration and patient flow.",49)
lab(429,"Two ways to ask about a dropped idea")
for j,(big,body,col) in enumerate([("0 / 49","Asking for one omitted earlier action elicited none of the tracked targets, even with the first answer still visible. The question allowed NONE.",grey),("44 / 49","Asking for the first answer verbatim recovered the original evidence phrase in 44 histories. Replacing that answer with just the initial suggestion reduced the count to zero.",teal)]):
    y=457+j*56
    line(y);txt(44,y+10,big,19,"H",col)
    par(144,y+8,420,body,10.65,13.4,ink,maxh=42)
line(570)
par(44,580,w,"The copying check was added after the broad reminder failed. Both versions preserved turns 1–5. The 49 histories include reused hot starts. These results concern access to visible text and the willingness to reuse it.",9.6,12.7,grey,maxh=39)
box(621,77,"Next experiment","Randomize the first follow-up. Ask for one immediate action in half the chats and two competing approaches in the rest. Cross that choice with cooling. Test whether an alternative survives into the final plan without a reminder.")
par(44,710,w,"Local BF16 run. MiniLM cosine distance. Intervals resample 12 whole problems 10,000 times. See the technical report for the complete protocol, caveats and additional controls.",9.1,11.8,grey,maxh=24)
end()
c.save()
pdf=PdfReader(file)
assert len(pdf.pages)==4
for i,p in enumerate(pdf.pages):print(i+1,len(p.extract_text()))
