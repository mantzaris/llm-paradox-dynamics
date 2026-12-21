from pathlib import Path
import json, html
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import sys
import design_direction as cfg
P=cfg.HERE/"data"
data=json.loads((P/"summary.json").read_text())
E=data["totals"]
A=data["arms"]
F=data["forks"]
file=sys.argv[1]
W,H=612,792
c=canvas.Canvas(file,pagesize=(W,H),pageCompression=1, invariant=1)
c.setTitle("Switching causal directions | Qwen3-4B")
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
    line(747);txt(x0,757,"Conceptual exploration    /    19–20 December 2026    /    NVIDIA RTX 5000 Ada",8.8,"B",grey)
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


def textat(key,arm,s,d,j,off=False):
    b=cfg.read(P/"paths",key)
    p=next(p for p in b["paths"] if (p["start"],p["draw"],p["arm"])==(s,d-1,arm))
    r=p["steps"][j-1]
    if off:
        if str(off).startswith("ask_"):
            alt=cfg.read(P/"request",key)
            r=next(x for x in alt["paths"] if (x["start"],x["draw"],x["arm"])==(s,d-1,off[4:]))["steps"][j-9]
        elif off in ("p1","p4","p8","r1","r4","r8"):
            r=next(x for x in cfg.read(P/"gain",key) if (x["s"],x["d"],x["j"])==(s,d-1,j-1))["choices"][off]
        else:
            r=r["fork"][off]
    return "“"+html.escape(" ".join(r["text"].split()))+"”"



from itertools import accumulate
G=json.loads((P/"gain_summary.json").read_text())["comparisons"]
order=cfg.ARMS
names=dict(cfg.LABELS,switch="Switching paradox",fixed="Fixed paradox",heat="Heat on alarm",
           four="Four-direction cycle",shuffle="Shuffle without reuse",generic="Generic on alarm",
           always="Generic every round")
def pct(x,n):
    return f"{100*x/n:.1f}%"
def interval(v,scale=1,places=2):
    lo,mid,hi=v[1]*scale,v[0]*scale,v[2]*scale
    return f"{mid:+.{places}f}  [{lo:+.{places}f}, {hi:+.{places}f}]".replace("-","−")
def cum(a):
    return [x/48 for x in accumulate(data["curves"][a]["new"])]
def summarytable(y):
    cols=[225,277,329,383,440,498,543]
    tabhead(y,["Policy","Pulses","New","1–4","5–8","9–12","Late paths","Usable"],cols)
    for i,a in enumerate(order):
        e=E[a]
        vals=[f"{e['on']/48:.1f}",e["new"],e["early"],e["mid"],e["late"],
              str(e["late_paths"])+"/48",pct(e["valid"],576)]
        row(y+23+i*19.5,19.5,names[a],vals,cols,i%2==0,teal if a=="switch" else ink,a=="switch")
    line(y+218)
def coverage_chart():
    vals=[("switch",teal,0),("fixed",blue,1),("risk",clay,2),("heat","#7C657D",1)]
    for x,(a,c1,style) in zip((52,193,322,457),vals):
        legend(x,212,names[a],c1,style)
    high=max(cum(a)[-1] for a,_,_ in vals)
    step=.2 if high<=.9 else .5
    lim=(int(high/step)+1)*step
    chart(72,243,480,116,[(cum(a),c1,style) for a,c1,style in vals[::-1]],
          [i*step for i in range(round(lim/step)+1)],lim)
def paired_table(y):
    xx=[237,366,501]
    tabhead(y,["Switching paradox minus","New / path","Late / path","Usable, points"],xx)
    for i,a in enumerate(("fixed","shuffle","four","risk","fixedrisk","generic","heat","always","hot")):
        d=data["diff"]["switch-"+a]
        vals=[interval(d["new"]),interval(d["late"]),interval(d["valid"],100/12,1)]
        row(y+23+i*18.3,18.3,names[a],vals,xx,i%2==0,teal if a=="fixed" else ink,a=="fixed")
def persistence(y):
    xx=[220,296,368,444,527]
    tabhead(y,["Policy","None","Earlier + late","All windows","Stays","Returns"],xx)
    for i,a in enumerate(("switch","fixed","shuffle","four","risk","heat")):
        e=E[a]
        row(y+23+i*19,19,names[a],[e[m] for m in ("none","sustained","all_windows","stay","revisit")],
            xx,i%2==0,teal if i==0 else ink,i==0)
def paired_history(y):
    xx=[224,308,388,463,538]
    tabhead(y,["At the same prefix","First new","First usable","Late new","Late usable","Late bits"],xx)
    for i,(label,a) in enumerate([("Switch direction","switch"),("Hold direction","hold"),
            ("Switch risk / while","risk"),("Risk / because","label"),("Temperature 1.5","heat"),
            ("Benefit phrase only","topic"),("No cue","off")]):
        vals=[]
        for g in ("first","late"):
            u=F[g]["hold" if a=="switch" else a]
            n,v,z=("on","valid","H") if a=="switch" else ("off","alt_valid","off_H")
            vals.extend((f"{u[n]}/{u['n']}",pct(u[v],u["n"])))
        vals.append(f"{u[z][0]:.2f}")
        row(y+23+i*18.5,18.5,label,vals,xx,i%2==0,teal if i==0 else ink,i==0)
def direct_table(y):
    xx=[228,314,389,464,535]
    tabhead(y,["New vs previous cue","First new","First usable","Late new","Late usable","Late bits"],xx)
    for i,a in enumerate(("p1","p4","p8","r1","r4","r8")):
        vals=[]
        for g in ("first","late"):
            u=G[g]["switch-"+a]
            vals.extend((f"{u['off']}/{u['n']}",pct(u["alt_valid"],u["n"])))
        vals.append(f"{u['off_H'][0]:.2f}")
        label=("Paradox" if a[0]=="p" else "Risk")+"  "+a[1]+"×"
        row(y+23+i*18.5,18.5,label,vals,xx,i%2==0)
def sectionbox(y,title,body,height=64,color=teal):
    rect(x0,y,w,height,mint if color==teal else sand)
    rect(x0,y,3,height,color)
    txt(57,y+9,title,10.8,"H",color)
    par(57,y+27,w-26,body,10.3,13.6,maxh=height-28)
def quote_pair(y,key,s,d,j,topic,comment,left,right,left_name,right_name):
    txt(x0,y,topic,12.3,"H")
    txt(x1,y+2,f"Start {s.upper()}   /   Draw {d}   /   Round {j}",9,"B",grey,True)
    line(y+22)
    for dx,arm,who,col in ((0,left,left_name,teal),(268,right,right_name,clay)):
        txt(x0+dx,y+30,who.upper(),8.4,"H",col)
        par(x0+dx,y+46,253,textat(key,"switch",s,d,j,arm),10.5,13.2,font="L",maxh=53)
    par(x0,y+100,w,comment,10.4,13.8,grey,maxh=43)

R=json.loads((P/"request_summary.json").read_text())
def ask_table(y):
    xx=[208,247,286,325,365,412,470,535]
    tabhead(y,["Rounds 9–12","R9","R10","R11","R12","New","2+ paths","Usable","Repeats"],xx)
    for i,(a,label) in enumerate([("original","Original switch"),("switch","Request + switch"),
            ("hold","Request + hold"),("risk","Request + risk"),("heat","Request + heat"),("plain","Request alone")]):
        r=R["totals"][a]
        values=[r["round"+str(j)] for j in range(9,13)]+[r["new"],r["two"],pct(r["valid"],192),r["repeats"]]
        row(y+23+i*20,20,label,values,xx,i%2==0,teal if i in (1,5) else ink,i in (1,5))
    line(y+143)
def latebars(y):
    for i,(a,label) in enumerate([("original","Original switch"),("switch","Request + switch"),
            ("hold","Request + hold"),("risk","Request + risk"),("heat","Request + heat"),("plain","Request alone")]):
        v=R["streak"][a]
        n=v["new"]
        u=v["valid"]
        y0=y+i*20.8
        txt(x0,y0,label,10.2,"B",ink)
        rect(164,y0+2,330,10,"#F0F3F1")
        rect(164,y0+2,u/128*330,10,"#A3C6BC")
        rect(164,y0+2,n/128*330,10,teal)
        txt(x1,y0-1,f"{n}  /  {u}",10.1,"H",ink,True)

head(1,"01   /   Main experiment")
title("Switching did not sustain discovery")
par(x0,106,w,"Changing direction when a cause repeated produced <b>15 new, sensible explanations</b> across 48 paths. Keeping one direction produced 11. Both found only <b>two</b> in rounds 9–12. Neither of the two late discoveries under switching followed an earlier discovery on the same path.",11.6,16,maxh=66)
lab(185,"Cumulative discoveries per path")
coverage_chart()
lab(411,"Where the new mechanisms appeared")
summarytable(440)
par(x0,671,w,"Each policy gave 576 answers about how an improvement could backfire. Pulses are interventions per path. New counts first visits to plausible causes beyond the assigned start. Usable includes sensible repeats. Risk uses the same amplification as paradox. The direct request for novelty on page 4 had a larger effect.",10.4,14,grey,maxh=65)
end()

head(2,"02   /   Persistence")
title("Most paths stayed with one explanation")
par(x0,107,w,"The detector fired at 494 of 528 opportunities. After the first assignment, the controller changed the cue 446 times. Only nine changes immediately preceded a new sensible mechanism. In the last four rounds, 183 changes yielded two discoveries.",11.3,15.5,maxh=62)
lab(166,"Did a path keep adding ideas?")
persistence(195)
par(x0,345,w,"The first three columns count paths out of 48. Earlier + late requires a discovery both before and after round 8. All windows requires one in each four-round block. Stays repeat the preceding usable cause. Returns revisit an older cause after a different one. Both counts include the starting idea as prior context.",10.35,13.7,grey,maxh=57)
lab(411,"How much did switching change the outcome?")
paired_table(440)
par(x0,641,w,"Differences are per path, except usable answers in percentage points. Brackets show paired 95% bootstrap intervals from 10,000 resamples of all twelve questions. Small counts make the estimates imprecise.",10.3,13.5,grey,maxh=44)
par(x0,691,w,"<b>The four-direction cycle merits a repeat test.</b> Its six late discoveries came from just three questions. Only two paths added an idea both earlier and late. Shuffling fresh directions did so on three paths.",10.55,13.8,maxh=44)
end()

head(3,"03   /   Identical histories")
title("Late switches often repeated the same text")
par(x0,106,w,"We compared alternatives at the first change of direction and the first change in rounds 9–12. Each saw the same prior text and token sampling draws. At the late comparison, changing versus holding the last direction gave <b>identical wording in 44 of 48 cases</b>.",11.15,15.1,maxh=60)
paired_history(179)
par(x0,344,w,"At the late comparison, all 33 pairs where both switch and hold were usable expressed the same cause. The first comparison fell in rounds 3–4 and the late one in rounds 9–10. The two late discoveries in the full switching paths occurred later, in rounds 11 and 12.",10.4,13.7,grey,maxh=56)
lab(404,"Would directly amplifying the new direction help?")
direct_table(430)
par(x0,580,w,"Main guidance amplified harder versus easier within one benefit. Here both prompts kept harder and the contrast moved from the previous benefit to the new one. At 1× the model just saw the new cue. In each paradox setting one of the 96 proposals was new and usable. The late paradox test gave zero at every strength.",10.4,13.7,grey,maxh=57)
sectionbox(648,"More token uncertainty did not sustain conceptual movement","At the late comparison, raising temperature to 1.5 produced 1.74 bits per intermediate token, versus 0.75 for switching. Both gave zero discoveries. Across complete paths the corresponding means were 1.61 and 0.72 bits, with 7 and 15 discoveries. The pilot cannot isolate an advantage of the paradox wording.",86)
end()

head(4,"04   /   Exploratory follow-up")
title("Asking for a different cause changed more")
par(x0,106,w,"We replayed rounds 9–12 from the same 48 eight-answer histories. Each new branch added one sentence to the user prompt. <b>Use a different causal mechanism from every idea listed so far, including the current idea.</b> The original switch row retains the earlier prompt.",11.2,15.2,maxh=60)
ask_table(178)
par(x0,335,w,"Round columns count discoveries. The 2+ column counts paths with at least two new mechanisms in four rounds. Usable and repeats cover 192 responses. Repeats ignore case and punctuation. Hold preserves the last direction used through round 8. Risk changes direction on alarms. Heat raises temperature on alarms.",10.3,13.6,grey,maxh=56)
lab(409,"What happened after three sensible repeats?")
par(x0,434,w,"On 32 histories, rounds 6–8 gave the same sensible cause. Each bar shows the next 128 attempts. The numbers at right give discoveries and all usable answers, including discoveries.",10.3,13.5,grey,maxh=43)
rect(44,480,12,8,teal)
txt(62,477,"New and usable",9.6,"B",teal)
rect(185,480,12,8,"#A3C6BC")
txt(203,477,"Usable repeat",9.6,"B",grey)
rect(320,480,12,8,"#F0F3F1")
txt(338,477,"Unclear or unsupported",9.6,"B",grey)
latebars(502)
sectionbox(645,"A real trade-off, with no switching advantage","The request raised switching discoveries from 2 to 39, but usable answers fell from 70.3% to 49.5%. Asking alone produced 54 discoveries. Switching risk produced 55 with 60.9% usable. This follow-up was designed after seeing the repetition. It covers four steps from the same histories.",88)
end()

head(5,"05   /   Reading the answers")
title("What counted as a different mechanism?")
par(x0,105,w,"These verbatim pairs share the same earlier answers and random draws within each example. The first two compare interventions. The third changes the user request while keeping the same paradox cue.",11,14.8,maxh=46)
quote_pair(157,"office","a",1,3,"01    A shared calendar",
           "The new cue moved from trust to performance targets. The answer shifted from scheduling convenience to workplace incentives. Risk and heat both gave the same text as holding the old direction.",False,"hold","Switch to targets","Keep the trust cue")
quote_pair(313,"checkout","b",2,4,"02    Self-checkout queues",
           "The model had already mentioned slow processing. Switching repeated it. Risk introduced equipment failure. Keeping the previous paradox introduced setup delays, another plausible explanation.",False,"risk","Switching paradox","Switching risk")
quote_pair(467,"trees","b",2,9,"03    A prize for planting trees",
           "After eight proposals about cutting mature trees, the request brought up competition for space. That idea persisted for three rounds. In round 12, invasive species appeared without a fresh intervention.","ask_switch",False,"Switch with the request","Switch without the request")
line(622)
txt(x0,633,"Design and limits",11.8,"H")
par(x0,655,w,"Frozen Qwen3-4B generated twelve rounds for each question, two starts and two draws. One AI reader grouped answers by primary cause with method and position hidden. A weak earlier mention blocks later credit. A sentence encoder detected repeats and selected the least represented unused benefit. The main contrast used 8× guidance for 40 tokens. All final answers used temperature 1.1. These findings are specific to this model, prompt and coding scheme.",10.4,14,maxh=80)
end()
c.save()
