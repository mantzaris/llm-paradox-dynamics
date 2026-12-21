"""Standalone interactive trajectory and matched fifth-proposal reader."""
from pathlib import Path
import json
import sys
import design_repeat as cfg
import analyze_readout as readouts
from analyze_fork import joined
from analyze_repeat import mean,trace
from read_repeat import joined as main_data

TITLES=("City river","After midnight","Bread podcast","Living with rain","Railway museum",
        "Island investigation","Library attendance","Public square","Garden volunteers",
        "Local radio","Household reuse","New students")


def state(r,m):
    if not r["valid"]:
        return "Unclear"
    if m["new"]:
        return "New"
    if m["stay"]:
        return "Stayed"
    return "Revisited"


def entry(r,metrics):
    return [r["text"],r["name"],state(r,metrics),round(mean(r["H"]),3),
            round(mean(r["answer_H"]),3),r["stop"]=="budget",r["raw"]]


def payload(data):
    bundle={}
    for (b,_),title in zip(main_data(data),TITLES,strict=True):
        t=b["task"]
        task={**t,"title":title,"paths":{},"fork":{},"readouts":{}}
        for p in b["paths"]:
            trace1=trace(p["start"],p["steps"])
            key=p["start"]+str(p["draw"])
            task["paths"].setdefault(key,{})[p["arm"]]=[
                entry(r,{k:v[i] for k,v in trace1.items()}) for i,r in enumerate(p["steps"])]
        bundle[t["id"]]=task
    for t,rows in joined(data):
        for r in rows:
            key=r["start"]+str(r["draw"])+r["source"]
            bundle[t["id"]]["fork"].setdefault(key,{})[r["arm"]]=entry(r["step"],r["metrics"])
    for t,b in readouts.joined(data):
        for r in b["rows"]:
            key=r["start"]+str(r["draw"])+r["source"]
            bundle[t["id"]]["readouts"].setdefault(key,{})[r["arm"]]=[
                r["text"],r["name"],state(r,r["metrics"]),r["stop"]=="budget"]
    summary=json.loads((data/"summary.json").read_text())
    stats={a:dict(coverage=r["coverage"],H=r["H"],switch=r["switch"],new=r["new"])
           for a,r in summary["curves"].items()}
    return dict(labels=cfg.LABELS,items=bundle,stats=stats)

HTML=r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Eight rounds of exploration · Qwen3-4B</title>
<style>
:root{--ink:#17323d;--teal:#036759;--rust:#a34b1d;--faint:#d4e0dc;--muted:#47616d}
*{box-sizing:border-box}body{font:15px/1.48 system-ui,sans-serif;margin:0;background:#f8f9f5;color:var(--ink)}
main{max-width:1160px;margin:0 auto;padding:30px 26px 46px}header{border-top:4px solid var(--teal);padding-top:17px}
.over{font-size:12px;color:var(--teal);letter-spacing:1.4px;text-transform:uppercase;font-weight:700}
h1,h2{font:clamp(32px,5vw,47px)/1.2 Georgia,serif;margin:9px 0}h2{font-size:23px;margin:18px 0 6px}
p{margin:0 0 10px}.small,details,footer{font-size:13px;color:var(--muted)}
button,select{font:inherit;color:var(--ink);background:white;border:1px solid #adc4bc;padding:8px 11px;border-radius:5px;cursor:pointer;max-width:100%}
button:hover,button[aria-pressed=true]{background:var(--teal);border-color:var(--teal);color:#fff}
button:focus-visible,select:focus-visible{outline:3px solid #d99d44}label{display:flex;flex-direction:column;gap:4px;color:var(--muted);font-weight:600;min-width:0;font-size:13px}
.controls,nav,.settings{display:flex;flex-wrap:wrap;gap:10px;align-items:end}
nav{margin:17px 0}.controls{padding:14px;background:#edf3ef;border-radius:6px;border:1px solid var(--faint)}
#start{max-width:250px}.settings{margin-top:17px;border-top:1px solid var(--faint);padding-top:13px}
.settings label{flex:1}.settings button{font-size:14px}.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
article,.chart{margin:13px 0 0;background:white;border:1px solid var(--faint);padding:14px 16px;border-radius:6px;border-top:3px solid var(--teal)}
article+article{border-top-color:var(--rust)}.top{display:flex;justify-content:space-between;gap:10px;align-items:center}
h3{font-size:16px;margin:0;color:var(--teal)}article+article h3{color:var(--rust)}.score{font-weight:650}
.round{display:grid;grid-template-columns:25px minmax(0,1fr);border-top:1px solid var(--faint);padding-top:10px;margin-top:10px}
.round b{color:var(--muted);font-size:13px}.answer{white-space:pre-wrap;overflow-wrap:anywhere;margin:5px 0}
.pill{display:inline-block;font-size:12px;font-weight:700;padding:2px 7px;border-radius:4px;margin-right:7px;background:#f0f1ef;color:var(--muted)}
.New{background:#ddf4eb;color:#005c51}.Revisited{background:#fbe9d9;color:#934317}.Unclear{background:#eee6f5;color:#67457d}
.theme{color:var(--muted);font-size:13px}.bar{display:flex;gap:5px;align-items:center;padding:7px 0 0}
.bar span{height:7px;flex:1;border-radius:2px}.bar .New{background:#148172}.bar .Revisited{background:#d7945d}.bar .Stayed{background:#d7e1de}.bar .Unclear{background:#aa93bd}
.charts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}svg{display:block;width:100%;height:auto}
.chart{padding:10px 14px 4px;border-top-width:1px}.chart strong{font-size:13px}.key{color:var(--teal);font-weight:bold}
.two{color:var(--rust)}summary{cursor:pointer;font-weight:650}details{margin-top:12px}details p{margin:8px 0}
footer{margin-top:20px;border-top:1px solid var(--faint);padding-top:12px}.hide .judgment{display:none}
[hidden]{display:none!important}#shared{background:#edf3ef;padding:12px 17px;border-radius:6px;margin-top:14px}
#shared li{margin-bottom:4px}#shared ol{margin:8px 0 0}input{accent-color:var(--teal)}
@media(max-width:710px){main{padding:14px}.panels,.charts{grid-template-columns:1fr}label{max-width:100%}
.settings label{flex:1 0 44%}.controls label{flex:auto}nav button{font-size:13px}button,select{font-size:14px}h2{font-size:20px}.top{flex-wrap:wrap}}
</style></head><body><main><header><div class="over">LLM paradox dynamics &nbsp; / &nbsp; Qwen3-4B &nbsp; / &nbsp; 5,280 entries</div>
<h1>Does the next idea go anywhere new?</h1>
<p>Compare eight proposals in order, or give two interventions the same first four ideas and inspect what each proposes next.</p></header>
<nav aria-label="Examples">__DEMOS__</nav>
<div class="controls">
<label>Question<select id="key"></select></label><label>Starting idea<select id="start"></select></label>
<label>Draw<select id="draw"><option value="0">1</option><option value="1">2</option></select></label>
<label>Comparison<select id="view"><option value="path">Eight rounds</option><option value="p">Shared paradox history</option><option value="hot">Shared heat history</option></select></label>
</div>
<h2 id="question"></h2><p id="where" class="small"></p>
<div class="settings"><label><span class="key">First intervention</span><select id="left"></select></label><label>
<span class="key two">Second intervention</span><select id="right"></select></label>
<button id="swap">Swap sides</button><button id="show" aria-pressed="true">Show judgments</button></div>
<div id="aggregate"><div class="charts"><div class="chart"><strong>New topics accumulated · all 48 paths per setting</strong><div id="coverage"></div></div>
<div class="chart"><strong>Intermediate entropy · mean bits per token</strong><div id="H"></div></div></div></div>
<div id="shared" hidden></div>
<section class="panels" id="panels" aria-live="polite"></section>
<div id="altwrap" hidden><h2>Same intermediate tokens, different final decoding</h2><p class="small">The first five answers use the top-ranked token at each step. The last answer keeps temperature 1.5 through the final proposal. These results reuse the history above.</p><section class="panels" id="alternate"></section></div>
<details><summary>What counts as a new idea?</summary><p>One AI reader grouped shuffled final answers with settings and path positions hidden. The first substantive topic determines the code. A new topic must be intelligible, relevant and absent from the whole earlier path, including the starting idea. Even a weak recognizable earlier mention counts as seen. Revisited includes returns after a missing or unclear answer. A stay repeats the immediately preceding usable theme.</p>
<p>Each round retains all preceding public ideas. A temporary cue or temperature pulse affects 40 intermediate tokens, followed by the proposal at the same final temperature in all settings. The eight-step graphs average all questions, starts and draws for the selected methods. Shared histories use a separate fresh draw for the fifth proposal.</p>
<p>Matched heat uses no cue and adjusts temperature to follow the repeated paradox’s intermediate entropy. Matched paradox uses its sentence without amplification and adjusts temperature the same way. The two explicit avoidance settings ask for a different theme outside the list. Output text is verbatim, including any visible formatting or incomplete text.</p></details>
<footer>19 December 2026 &nbsp; / &nbsp; RTX 5000 Ada &nbsp; / &nbsp; Offline reader · 3,840 path entries and 864 additional branches and 576 alternate answers</footer></main>
<script>
const db=__DATA__, $=id=>document.getElementById(id),el=(tag,s,cls='')=>{const z=document.createElement(tag);z.textContent=s;z.className=cls;return z}
for(const t of Object.values(db.items))$('key').add(new Option(t.title,t.id))
const get=() => db.items[$('key').value]
function options(){
 for(const id of ['left','right']){
  const select=$(id),value=select.value;select.replaceChildren()
  for(const [a,label] of Object.entries(db.labels))if(a!=='once'||$('view').value==='path')select.add(new Option(label,a))
  select.value=value==='once'&&$('view').value!=='path'?'base':value
 }
}
function starts(){
 const s=$('start').value||'a';$('start').replaceChildren()
 for(const k of ['a','b'])$('start').add(new Option(get()[k],k));$('start').value=s
}
function graph(id,l,r){
 const series=[l,r].map(a=>db.stats[a][id]),max=Math.max(...series.flat())
 const limit=Math.max(.5,Math.ceil(max*2)/2),X=i=>33+56*i,Y=y=>115-96*y/limit
 let svg='<svg viewBox="0 0 456 142" role="img" aria-label="'+id+' by round">'
 for(const y of [0,limit/2,limit])svg+='<path d="M33 '+Y(y)+'H425" stroke="#d6e2de"/><text x="25" text-anchor="end" font-size="11" y="'+(Y(y)+4)+'">'+y+'</text>'
 for(let i=0;i<8;i++)svg+='<text x="'+X(i)+'" text-anchor="middle" font-size="11" y="134">'+(i+1)+'</text>'
 for(const [j,v] of series.entries()){
  const color=j?'#aa4e24':'#007265'
  svg+='<polyline fill="none" stroke="'+color+'" stroke-width="2.5" '+(j?'stroke-dasharray="6 4"':'')+' points="'+v.map((y,i)=>X(i)+','+Y(y)).join(' ')+'"/>'
  for(let i=0;i<8;i++)svg+='<circle cx="'+X(i)+'" cy="'+Y(v[i])+'" r="'+(j?2.8:4.2)+'" fill="'+color+'"><title>'+db.labels[[l,r][j]]+' · round '+(i+1)+' · '+v[i].toFixed(3)+'</title></circle>'
 }
 $(id).innerHTML=svg+'</svg>'
}
function display(){
 const t=get(),s=$('start').value,d=$('draw').value,k=s+d,v=$('view').value,l=$('left').value,r=$('right').value
 const path=v==='path';$('question').textContent=t.question
 $('where').textContent='Starting idea: '+t[s]+'  ·  Draw '+(+d+1)+'  ·  '+(path?'Each method follows its own path.':'Both proposals use the same four previous answers.')
 $('aggregate').hidden=!path;$('shared').hidden=path
 for(const b of document.querySelectorAll('[data-demo]'))b.setAttribute('aria-pressed',String(b.dataset.demo===[t.id,s,d,v,l,r].join(',')))
 $('panels').replaceChildren();$('alternate').replaceChildren();$('altwrap').hidden=path
 if(!path)for(const [a,[text,topic,status,cap]] of Object.entries(t.readouts[k+v])){
  const card=el('article','');card.dataset.arm=a
  card.append(el('h3',a==='sustain'?'Sustained temperature 1.5':db.labels[a]+' · greedy'))
  const type=el('div','','judgment');type.append(el('span',status,'pill '+status),el('span',topic,'theme'))
  card.append(el('p',text,'answer'),type)
  if(cap)card.append(el('span','Token cap','small'))
  $('alternate').append(card)
 }
 if(path){graph('coverage',l,r);graph('H',l,r)}
 else{
  const list=el('ol','');for(const x of t.paths[k][v].slice(0,4))list.append(el('li',x[0]))
  $('shared').replaceChildren(el('strong','First four proposals · '+db.labels[v]),list)
 }
 for(const a of [l,r]){
  const steps=path?t.paths[k][a]:[t.fork[k+v][a]],n=steps.filter(x=>x[2]==='New').length
  const card=el('article',''),h=el('div','','top'),bar=el('div','','bar judgment')
  card.dataset.arm=a;h.append(el('h3',db.labels[a]),el('span',path?n+' new topics':'Round 5','score judgment'))
  card.append(h);if(path)card.append(bar)
  steps.forEach(([text,topic,status,entropy,answer,cap],i)=>{
   const item=el('div','','round'),content=el('div',''),type=el('div','','judgment')
   type.append(el('span',status,'pill '+status),el('span',topic,'theme'))
   content.append(type,el('p',text,'answer'),el('div','Intermediate '+entropy.toFixed(2)+' bits · Answer '+answer.toFixed(2)+' bits'+(cap?' · Token cap':''),'small'))
   item.append(el('b',path?i+1:5),content);card.append(item);bar.append(el('span','',status))
  });$('panels').append(card)
 }
}
function choose(id,s,d,v,l,r){
 $('key').value=id;starts();$('start').value=s;$('draw').value=d;$('view').value=v;options()
 $('left').value=l;$('right').value=r;display()
}
$('key').onchange=()=>{starts();display()};$('view').onchange=()=>{options();display()}
for(const k of ['start','draw','left','right'])$(k).onchange=display
$('swap').onclick=()=>{const l=$('left').value;$('left').value=$('right').value;$('right').value=l;display()}
$('show').onclick=()=>{const hide=document.body.classList.toggle('hide');$('show').setAttribute('aria-pressed',String(!hide))}
for(const b of document.querySelectorAll('[data-demo]'))b.onclick=()=>choose(...b.dataset.demo.split(','))
document.querySelector('[data-demo]').click()
</script></body></html>"""


DEMOS=[
    ("island,a,0,path,p,hot","A productive path"),
    ("library,b,0,path,p,once","One pulse vs eight"),
    ("garden,a,0,path,r,p","Two ideas on repeat"),
    ("reuse,b,0,path,p,hot","A familiar destination"),
    ("island,a,0,hot,p,r","Same four ideas"),
    ("plaza,a,0,path,p,match","Matched entropy")
]

if __name__=="__main__":
    content=json.dumps(payload(cfg.HERE/"data"),ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    demos="".join(f'<button data-demo="{key}">{name}</button>' for key,name in DEMOS)
    Path(sys.argv[1]).write_text(HTML.replace("__DEMOS__",demos).replace("__DATA__",content))
