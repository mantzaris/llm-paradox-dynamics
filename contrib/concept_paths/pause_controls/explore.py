"""Build a self-contained, local reader for all paths and matched visits."""
import json
from pathlib import Path
import sys
import design_controls as cfg
from read_controls import joined
from analyze_direction import mean, trace
TITLES=("Smaller plates","Gym reservations","Free buses","Solar subsidies",
        "Silent rooms","Self-checkouts","Mobile ordering","Shared calendars",
        "Tree prizes","Reusable cups","Free admission","Parcel lockers")


def entry(r,z,i):
    status="Unclear" if not r["valid"] else "New" if z["new"][i] else "Stayed" if z["stay"][i] else "Revisited"
    return [r["text"],r["name"],status,round(mean(r["H"]),3),round(mean(r["answer_H"]),3),
            r["stop"]=="budget",r["raw"],r["action"],r.get("score"),r.get("nearest")]


def payload(data):
    bundle={}
    for num,(b,_,_) in enumerate(joined(data)):
        prior=num>=12
        title=("Set A · "+TITLES[num-12]) if prior else "Set B · "+b["task"]["title"]
        t=b["task"]
        question=dict(t,title=title,part='prior' if prior else 'fresh',paths={},order={})
        for p in b["paths"]:
            s,d=p["start"],p["draw"]
            key=s+str(cfg.draws(question['part']).index(d))
            question["order"][key]=cfg.parent.bank(t,s,d)
            rows=p["steps"]
            z=trace(s,rows)
            items=[]
            for i,r in enumerate(rows):
                branches={a:entry(u,trace(s,rows[:i]+[u]),i)
                          for a,u in r.get("fork",{}).items()}
                items.append(entry(r,z,i)+[branches or None])
            question["paths"].setdefault(key,{})[p["arm"]]=items
        for k,paths in question["paths"].items():
            for f in cfg.FAMILIES:
                paths[f+"_stop"][8][10]={"next":paths[f+"_all"][8][:10]}
        bundle[t["id"]]=question
    data=json.loads((data/"summary.json").read_text())
    stats={part:{a:dict(coverage=[sum(r["new"][:i+1])/48 for i in range(12)],H=r["H"],
                  valid=[100*x/48 for x in r["valid"]],new=r["new"]) for a,r in v["curves"].items()}
           for part,v in data.items() if part!="pooled"}
    return dict(labels={"plain":"Instruction alone",**{f+"_"+a:v+" · "+cfg.TITLES[a].lower()
                        for f,v in cfg.LABELS.items() for a in cfg.ENDS}},items=bundle,stats=stats,benefits=cfg.base.BENEFITS)

HTML=r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Pauses after eight interventions · Qwen3-4B</title>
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
#start{max-width:min(100%,440px);text-overflow:ellipsis}.settings{margin-top:17px;border-top:1px solid var(--faint);padding-top:13px}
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
footer{margin-top:20px;border-top:1px solid var(--faint);padding-top:12px}.hide .judgment{display:none!important}
[hidden]{display:none!important}#shared{background:#edf3ef;padding:12px 17px;border-radius:6px;margin-top:14px}
#shared li{margin-bottom:4px}#shared ol{margin:8px 0 0}input{accent-color:var(--teal)}
@media(max-width:710px){main{padding:14px}.panels,.charts{grid-template-columns:1fr}label{max-width:100%}
.settings label{flex:1 0 44%}.controls label{flex:auto}nav button{font-size:13px}button,select{font-size:14px}h2{font-size:20px}.top{flex-wrap:wrap}}

.trigger{display:inline-block;font-size:12px;margin:0 7px 3px 0;color:#244965;font-weight:700}
.action{background:#e9effb;padding:2px 6px;border-radius:4px}
summary{color:var(--teal)}.compare{font-size:12px;padding:4px 9px;margin:6px 0 0}
#explain{max-width:850px}#focus{border-left:3px solid #518c82;margin-top:12px;background:#eef5f1;padding:12px 16px}
#focus ol{margin:5px 0 8px;overflow-wrap:anywhere}#focus li{margin:4px 0}
#focus label{flex-direction:row;align-items:center;flex-wrap:wrap}
.bar span{height:9px}.bar span.on{box-shadow:0 -3px 0 #435e7e}
.bar{margin-top:7px}.muted{color:var(--muted);font-size:12px}.settings .key{display:block}
#focus select{max-width:100%}.alternatives article{margin-top:9px;border-top:1px solid var(--faint)}
.alternatives .round{min-height:0;margin-top:3px;padding-top:4px;border-top:0}
.alternatives article h3{color:var(--teal)}.alternatives{grid-template-columns:1fr}
@media(min-width:711px){.round{min-height:138px}.answer{font-size:15.5px}}
.benefit{font-size:13px;color:#3b5968;margin:4px 0 7px}.benefit strong{color:#07685f}
#choices{display:grid;gap:5px;max-width:670px;margin:10px 0}#choices div{display:grid;grid-template-columns:60px 1fr;gap:7px}.chosen{color:#005d4f;font-weight:bold}
.alternatives article+article h3{color:var(--rust)}.alternatives article:first-child{border-top:3px solid var(--teal)}.alternatives article h3{font-size:16px}
@media(max-width:580px){.settings label.paths{flex:1 0 100%;max-width:100%}.settings label.paths select{width:100%}.settings button{flex:1 0 auto}}
</style></head><body><main><header><div class="over">LLM paradox dynamics &nbsp; / &nbsp; Qwen3-4B &nbsp; / &nbsp; 12 rounds</div>
<h1>What happens after round eight?</h1>
<p id="explain">Compare complete paths or change one round while holding its history and random draws fixed. Every round asks for a different causal mechanism. A pause keeps that request and returns intermediate sampling to 0.6 without a cue.</p></header>
<nav aria-label="Examples">__DEMOS__</nav>
<div class="controls">
<label>Question<select id="key"></select></label><label>Starting idea<select id="start"></select></label>
<label>Draw<select id="draw"><option value="0">1</option><option value="1">2</option></select></label>
<label>View<select id="view"><option value="path">Full paths</option><option value="p_stop">R9 · Paradox</option><option value="r_stop">R9 · Amplified risk</option><option value="t_stop">R9 · Temperature</option></select></label>

</div>
<h2 id="question"></h2><p id="where" class="small"></p><details style="margin:5px 0 13px"><summary id="order"></summary><ol id="benefitlist"></ol></details>
<div class="settings"><label class="paths"><span class="key">First policy · solid</span><select id="left"></select></label><label class="paths">
<span class="key two">Second policy · dashed</span><select id="right"></select></label>
<button class="paths" id="swap">Swap sides</button><button id="show" aria-pressed="true">Show judgments</button></div>
<div id="aggregate" class="judgment"><div class="charts"><div class="chart"><strong>Cumulative new mechanisms per path · all 48 starts and draws</strong><div id="coverage"></div></div>
<div class="chart"><select id="metric" aria-label="Second chart" style="padding:0 3px;font-size:13px;font-weight:650"><option value="valid">Sensible answers · % of 48 paths</option><option value="new">New mechanisms · total over 48 paths</option><option value="H">Intermediate entropy · bits per token</option></select><div id="second"></div></div></div></div>
<section id="focus" hidden><label>Matched round<select id="pulse"></select></label><div id="past"></div></section>
<p id="guide" class="small" style="margin:15px 0 0"></p>
<section class="panels" id="panels" aria-live="polite"></section>
<details><summary>How to read the paths</summary><p>Each path begins with one idea and adds twelve answers. The instruction reads <em>Use a different causal mechanism from every idea listed so far, including the current idea.</em> All 24 questions have 13 schedules. After eight interventions, stop removes guidance for four rounds. Resume alternation uses ordinary generation on 9 and 11 and interventions 9 and 10 on rounds 10 and 12. Skip round 9 only restores the uninterrupted sequence from round 10. The continuous paths, the instruction alone and the stop and resume paradox paths are archived.</p><p>One AI reader grouped shuffled final answers with settings and path positions hidden. A new idea must be intelligible, relevant and absent from the whole earlier path, including the starting idea. A weak recognizable earlier mention still counts as seen. Revisited includes returns after an unclear answer. A stay repeats the preceding answer’s mechanism, or the start at round one.</p>
<p>Paradox and risk use 8× contrastive guidance. The risk cue changes the label and uses “while” in place of “because” with the same benefit. Heat raises intermediate temperature from 0.6 to 1.5 for 40 tokens. All final proposals use 1.1. The plots summarize 48 paths per schedule in the selected set of questions. Set A comes from the original four-cue experiment. Set B comes from the subsequent pause experiment. Only public answers enter the next round. The messages show the exact final texts.</p></details>
<footer>December 2026 &nbsp; / &nbsp; RTX 5000 Ada &nbsp; / &nbsp; Offline reader · 14,976 path entries including shared histories · 288 matched round-nine comparisons</footer></main>
<script>
const db=__DATA__, $=id=>document.getElementById(id),el=(tag,s,cls='')=>{const z=document.createElement(tag);z.textContent=s;z.className=cls;return z}
for(const t of Object.values(db.items))$('key').add(new Option(t.title,t.id))
const get=() => db.items[$('key').value]
function menus(){
 const t=get(),arms=Object.keys(t.paths.a0),changed=$('key').dataset.part!==t.part
 $('key').dataset.part=t.part
 for(const id of ['left','right']){
  const saved=$(id).value;$(id).replaceChildren()
  for(const a of arms)$(id).add(new Option(db.labels[a],a))
  if(!changed&&arms.includes(saved))$(id).value=saved
  else $(id).value=id==='left'?'r_stop':'r_all'
 }

}
function starts(){
 menus()
 const s=$('start').value||'a';$('start').replaceChildren()
 for(const k of ['a','b'])$('start').add(new Option(k.toUpperCase()+" · "+get()[k],k));$('start').value=s
}
function graph(id,l,r){
 const series=[l,r].map(a=>db.stats[get().part][a][id]),max=Math.max(...series.flat())
 const limit=id==="valid"?100:Math.max(.5,Math.ceil(max*2)/2),X=i=>33+392*i/11,Y=y=>115-96*y/limit
 let svg='<svg viewBox="0 0 456 142" role="img" aria-label="'+id+' by round">'
 for(const y of [0,limit/2,limit])svg+='<path d="M33 '+Y(y)+'H425" stroke="#d6e2de"/><text x="25" text-anchor="end" font-size="11" y="'+(Y(y)+4)+'">'+y+'</text>'
 for(let i=0;i<12;i++)svg+='<text x="'+X(i)+'" text-anchor="middle" font-size="11" y="134">'+(i+1)+'</text>'
 for(const [j,v] of series.entries()){
  const color=j?'#aa4e24':'#007265'
  svg+='<polyline fill="none" stroke="'+color+'" stroke-width="2.5" '+(j?'stroke-dasharray="6 4"':'')+' points="'+v.map((y,i)=>X(i)+','+Y(y)).join(' ')+'"/>'
  for(let i=0;i<12;i++)svg+='<circle cx="'+X(i)+'" cy="'+Y(v[i])+'" r="'+(j?2.8:4.2)+'" fill="'+color+'"><title>'+db.labels[[l,r][j]]+' · round '+(i+1)+' · '+v[i].toFixed(3)+'</title></circle>'
 }
 $(id==="coverage"?id:"second").innerHTML=svg+'</svg>'
}
const actions={base:'Instruction only',p:'Paradox 8×',r:'Risk 8×',hot:'Temperature 1.5'}
const branches={actual:'Pause · instruction only',next:'Continue intervention'}
const short=tag=>{const [a,k]=tag.split('.');return actions[a]+(k?' · '+k:'')}
function display(focusRound=null){
 const t=get(),s=$('start').value,d=$('draw').value,k=s+d,v=$('view').value,l=$('left').value,r=$('right').value
 const path=v==='path',ap=t.paths[k][v],labels=branches;$('question').textContent=t.question
 $('panels').classList.toggle('alternatives',!path)
 $('where').textContent='Start '+s.toUpperCase()+' · '+t[s]+'   /   Draw '+(+d+1)
 $('order').textContent='Cue order for paradox and risk · '+t.order[k].join(' → ')
 $('benefitlist').replaceChildren(...t.order[k].map(x=>el('li',db.benefits[x])))
 $('aggregate').hidden=!path;$('focus').hidden=path
 for(const x of document.querySelectorAll('.paths'))x.hidden=!path
 for(const b of document.querySelectorAll('[data-demo]'))b.setAttribute('aria-pressed',String(b.dataset.demo===[t.id,s,d,v,l,r].join(',')))
 $('panels').replaceChildren()
 let idx=-1
 if(path){
  graph('coverage',l,r);graph($('metric').value,l,r)
  $('guide').textContent='The plots cover all 12 questions in this set. The selected paths appear below. A dark mark above a round indicates a cue or raised temperature. Similarity compares each answer to its nearest earlier idea.'
 }else{
  const select=$('pulse');select.replaceChildren()
  ap.forEach((x,j)=>{if(x[10])select.add(new Option('Round '+(j+1)+' · '+short(x[10].next[7])+' · previous similarity '+ap[j-1][8].toFixed(3),j))})
  select.disabled=!select.length
  if(!select.length){$('past').textContent='No matched comparison for this path.';$('guide').textContent='Select a different starting idea or draw.';return}
  if(focusRound!==null&&ap[focusRound]?.[10])select.value=focusRound
  idx=Number(select.value)
  const list=el('ol','')
  for(const x of ap.slice(0,idx))list.append(el('li',x[0]))
  $('past').replaceChildren(el('strong','Earlier answers shared by both options'),list)
  $('guide').textContent='Same history and draws. The three paused schedules share the first option. The uninterrupted schedule uses the second option.'

 }
 for(const a of (path?[l,r]:Object.keys(labels))){
  const steps=path?t.paths[k][a]:[a==='actual'?ap[idx]:ap[idx][10][a]],n=steps.filter(x=>x[2]==='New').length
  const card=el('article',''),h=el('div','','top'),bar=el('div','','bar judgment')
  card.dataset.arm=a
  h.append(el('h3',path?db.labels[a]:labels[a]),el('span',path?n+' new · '+steps.filter(x=>x[2]!=='Unclear').length+' sensible':'Round '+(idx+1),'score judgment'))
  card.append(h);if(path){card.append(bar);card.append(el('div',(t.part==='prior'?'Set A · Earlier questions':'Set B · Later questions')+' · '+steps.filter(x=>x[7]!=='base').length+' interventions','muted'))}
  steps.forEach(([text,topic,status,entropy,answer,cap,code,act,score,near,fork],i)=>{
   const j=path?i:idx,item=el('div','','round'),content=el('div',''),type=el('div','')
   type.append(el('span',short(act),'trigger'+(act==='base'?'':' action')),el('span',status,'judgment pill '+status),el('span',topic,'judgment theme'))
   if(path&&j%4===0) content.prepend(el('div','Rounds '+(j+1)+'–'+(j+4),'key'))
   const lens=act.split('.')[1],sim=score===null?'Final '+answer.toFixed(2)+' bits':'Similarity '+score.toFixed(3)+' to '+(near?'round '+near:'the start')
   content.append(type)
   if(lens)content.append(el('div','Cue benefit · '+(db.benefits[lens]||'my current approach works well'),'benefit'))
   content.append(el('p',text,'answer'),el('div',sim+' · '+entropy.toFixed(2)+' intermediate bits'+(cap?' · Token cap':''),'muted'))
   if(path&&fork){
    const button=el('button','Compare round nine on this history','compare')
    button.onclick=()=>{$('view').value=a;display(j);$('focus').scrollIntoView({block:'start'})}
    content.append(button)
   }
   item.append(el('b',j+1),content);card.append(item)
   const mark=el('span','',status+(act==='base'?'':' on'));mark.title='Round '+(j+1)+' · '+status+' · '+short(act);bar.append(mark)
  });$('panels').append(card)
 }
 alignRows()
}
function alignRows(){
 if($("view").value!=="path")return
 const cards=[...$('panels').children]
 if(cards.length!==2)return
 const sets=cards.map(el=>[...el.querySelectorAll('.round')])
 for(const list of sets)for(const item of list)item.style.minHeight=''
 if(innerWidth>710){
   const heights=sets[0].map((x,i)=>Math.ceil(Math.max(x.getBoundingClientRect().height,sets[1][i].getBoundingClientRect().height)))
   for(const list of sets)list.forEach((x,i)=>x.style.minHeight=heights[i]+'px')
 }
}
window.addEventListener('resize',alignRows)
function choose(id,s,d,v,l,r){
 $('key').value=id;starts();$('start').value=s;$('draw').value=d;$('view').value=v
 $('left').value=l;$('right').value=r;display()
}
$('key').onchange=()=>{starts();display()}
$('pulse').onchange=()=>display(Number($('pulse').value))
for(const k of ['start','draw','view','left','right','metric'])$(k).onchange=()=>display()
$('swap').onclick=()=>{const l=$('left').value;$('left').value=$('right').value;$('right').value=l;display()}
$('show').onclick=()=>{const hide=document.body.classList.toggle('hide');$('show').setAttribute('aria-pressed',String(!hide));alignRows()}
for(const b of document.querySelectorAll('[data-demo]'))b.onclick=()=>choose(...b.dataset.demo.split(','))
document.querySelector('[data-demo]').click()
</script></body></html>"""


DEMOS=[
    ("repair,b,1,path,p_stop,p_all","Bicycles · paradox"),
    ("alerts,b,0,path,r_stop,r_all","News alerts · risk"),
    ("faq,a,1,path,t_stop,t_all","Help center · temperature"),
    ("returns,a,1,path,p_stop,r_stop","A shared explanation"),
    ("delivery,b,1,r_stop,r_stop,r_all","Same history"),
    ("repair,b,1,path,p_skip,p_stop","One omission")
]

if __name__=="__main__":
    db=payload(cfg.HERE/"data")
    content=json.dumps(db,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    demos="".join(f'<button data-demo="{key}">{name}</button>' for key,name in DEMOS)
    Path(sys.argv[1]).write_text(HTML.replace("__DEMOS__",demos).replace("__DATA__",content))
