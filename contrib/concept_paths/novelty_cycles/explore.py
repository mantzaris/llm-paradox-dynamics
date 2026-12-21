"""Build a self-contained, local reader for all paths and matched visits."""
import json
from pathlib import Path
import sys
import design_cycles as cfg
from read_cycles import joined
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
    for (b,_,_),title in zip(joined(data),TITLES,strict=True):
        t=b["task"]
        question=dict(t,title=title,paths={},order={})
        for p in b["paths"]:
            s,d=p["start"],p["draw"]
            key=s+str(cfg.DRAWS.index(d))
            question["order"][key]=cfg.bank(t,s,d)
            rows=p["steps"]
            z=trace(s,rows)
            items=[]
            for i,r in enumerate(rows):
                branches={a:entry(u,trace(s,rows[:i]+[u]),i)
                          for a,u in r.get("fork",{}).items()}
                items.append(entry(r,z,i)+[branches or None])
            question["paths"].setdefault(key,{})[p["arm"]]=items
        bundle[t["id"]]=question
    data=json.loads((data/"summary.json").read_text())
    stats={a:dict(coverage=[sum(r["new"][:i+1])/48 for i in range(12)],H=r["H"],
                  valid=[100*x/48 for x in r["valid"]],new=r["new"],on=r["on"]) for a,r in data["curves"].items()}
    names=dict(cfg.LABELS,cycle="Paradox cycle on alarm",risk="Risk cycle on alarm",heat="Heat on alarm",
               fixed="Fixed paradox on alarm",bare="No instruction or pulse")
    return dict(labels=names,items=bundle,stats=stats,benefits=cfg.base.BENEFITS,extra=data["alternatives"])

HTML=r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Novelty and four recurring cues · Qwen3-4B</title>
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
</style></head><body><main><header><div class="over">LLM paradox dynamics &nbsp; / &nbsp; Qwen3-4B &nbsp; / &nbsp; 12 rounds</div>
<h1>Do four recurring cues sustain novelty?</h1>
<p id="explain">Compare two paths or inspect five answers from a shared history. The eight instructed policies all ask the model to use a different causal mechanism from every idea already listed.</p></header>
<nav aria-label="Examples">__DEMOS__</nav>
<div class="controls">
<label>Question<select id="key"></select></label><label>Starting idea<select id="start"></select></label>
<label>Draw<select id="draw"><option value="0">1</option><option value="1">2</option></select></label>
<label>View<select id="view"><option value="path">Full paths</option><option value="cycle">Late alarm</option><option value="every">Third pass</option></select></label>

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
<details><summary>How the detector and the scoring work</summary><p>After each answer, a frozen sentence encoder compares the text with all earlier answers and the starting phrase. The largest cosine similarity triggers a pulse next round at 0.45 after the first answer and 0.85 thereafter. The adaptive cycle uses the next of four assigned benefits whenever the detector fires. The fixed condition keeps its first benefit. The every-round conditions always intervene. The two controls without a novelty instruction use either a cycle on alarms or ordinary sampling. The explicit instruction reads <em>Use a different causal mechanism from every idea listed so far, including the current idea.</em></p>
<p>One AI reader grouped shuffled final answers with settings and path positions hidden. A new idea must be intelligible, relevant and absent from the whole earlier path, including the starting idea. A weak recognizable earlier mention still counts as seen. Revisited includes returns after an unclear answer. A stay repeats the immediately preceding usable topic.</p>
<p>Paradox and risk use 8× contrastive guidance. The risk control uses “while” in place of “because” and a separate risk control keeps “because”. Heat raises intermediate temperature from 0.6 to 1.5 for 40 tokens. All final proposals use 1.1. Each round retains all preceding public ideas. The matched views branch at the first late alarm on the adaptive paradox path or at the start of the third scheduled pass on the every-round paradox path. Each comparison uses an identical history and common sampling draws. Only the original answer enters the next round. The messages show the exact final texts.</p></details>
<footer>December 2026 &nbsp; / &nbsp; RTX 5000 Ada &nbsp; / &nbsp; Offline reader · 5,760 path entries · __N__ matched alternatives</footer></main>
<script>
const db=__DATA__, $=id=>document.getElementById(id),el=(tag,s,cls='')=>{const z=document.createElement(tag);z.textContent=s;z.className=cls;return z}
for(const t of Object.values(db.items))$('key').add(new Option(t.title,t.id))
const get=() => db.items[$('key').value]
for(const id of ['left','right']) for(const [a,name] of Object.entries(db.labels))$(id).add(new Option(name,a))
function starts(){
 const s=$('start').value||'a';$('start').replaceChildren()
 for(const k of ['a','b'])$('start').add(new Option(k.toUpperCase()+" · "+get()[k],k));$('start').value=s
}
function graph(id,l,r){
 const series=[l,r].map(a=>db.stats[a][id]),max=Math.max(...series.flat())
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
const actions={base:'No pulse',p:'Paradox 8×',r:'Risk 8×',rb:'Risk / because 8×',hot:'Heat 1.5',topic:'Benefit only'}
const branches={actual:'Original paradox',plain:'Instruction alone',risk:'Risk with the same benefit',label:'Risk keeping the word because',heat:'Temperature 1.5'}
const short=tag=>{const [a,k]=tag.split('.');return actions[a]+(k?' · '+k:'')}
function display(focusRound=null){
 const t=get(),s=$('start').value,d=$('draw').value,k=s+d,v=$('view').value,l=$('left').value,r=$('right').value
 const path=v==='path',ap=t.paths[k][v],labels=branches;$('question').textContent=t.question
 $('panels').classList.toggle('alternatives',!path)
 $('where').textContent='Start '+s.toUpperCase()+' · '+t[s]+'   /   Draw '+(+d+1)
 $('order').textContent='Four directions · '+t.order[k].join(' → ')
 $('benefitlist').replaceChildren(...t.order[k].map(x=>el('li',db.benefits[x])))
 $('aggregate').hidden=!path;$('focus').hidden=path
 for(const x of document.querySelectorAll('.paths'))x.hidden=!path
 for(const b of document.querySelectorAll('[data-demo]'))b.setAttribute('aria-pressed',String(b.dataset.demo===[t.id,s,d,v,l,r].join(',')))
 $('panels').replaceChildren()
 let idx=-1
 if(path){
  graph('coverage',l,r);graph($('metric').value,l,r)
  $('guide').textContent='The two plots cover all questions. The selected paths appear below. A dark mark above a round means a pulse fired. Each similarity score measures the answer against its own history.'
 }else{
  const select=$('pulse');select.replaceChildren()
  ap.forEach((x,j)=>{if(x[10])select.add(new Option('Round '+(j+1)+' · '+x[7].split('.')[1]+' · previous similarity '+ap[j-1][8].toFixed(3),j))})
  select.disabled=!select.length
  if(!select.length){$('past').textContent='No matched comparison for this path.';$('guide').textContent='Select a different starting idea or draw.';return}
  if(focusRound!==null&&ap[focusRound]?.[10])select.value=focusRound
  idx=Number(select.value)
  const list=el('ol','')
  for(const x of ap.slice(0,idx))list.append(el('li',x[0]))
  $('past').replaceChildren(el('strong','Earlier answers on this paradox path'),list)
  $('guide').textContent='Same history, same random draws. Only the first answer below enters the next round. Each alternative is scored against the earlier answers shown above.'
 }
 for(const a of (path?[l,r]:Object.keys(labels))){
  const steps=path?t.paths[k][a]:[a==='actual'?ap[idx]:ap[idx][10][a]],n=steps.filter(x=>x[2]==='New').length
  const card=el('article',''),h=el('div','','top'),bar=el('div','','bar judgment')
  card.dataset.arm=a
  h.append(el('h3',path?db.labels[a]:labels[a]),el('span',path?n+' new · '+steps.filter(x=>x[2]!=='Unclear').length+' sensible':'Round '+(idx+1),'score judgment'))
  card.append(h);if(path){card.append(bar);card.append(el('div',(['bare','cycleonly'].includes(a)?'No novelty instruction':'Novelty instruction')+' · '+steps.filter(x=>x[7]!=='base').length+' pulses','muted'))}
  steps.forEach(([text,topic,status,entropy,answer,cap,code,act,score,near,fork],i)=>{
   const j=path?i:idx,item=el('div','','round'),content=el('div',''),type=el('div','')
   type.append(el('span',short(act),'trigger'+(act==='base'?'':' action')),el('span',status,'judgment pill '+status),el('span',topic,'judgment theme'))
   if(path&&j%4===0) content.prepend(el('div','Rounds '+(j+1)+'–'+(j+4),'key'))
   const lens=act.split('.')[1],sim=score===null?'Final '+answer.toFixed(2)+' bits':'Similarity '+score.toFixed(3)+' to '+(near?'round '+near:'the start')
   content.append(type)
   if(lens)content.append(el('div','Cue benefit · '+(db.benefits[lens]||'my current approach works well'),'benefit'))
   content.append(el('p',text,'answer'),el('div',sim+' · '+entropy.toFixed(2)+' intermediate bits'+(cap?' · Token cap':''),'muted'))
   if(path&&fork){
    const button=el('button','Compare five answers','compare')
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
  [
    "fast,a,0,path,cycle,plain",
    "Coffee shop · five causes"
  ],
  [
    "fast,a,1,path,cycle,heat",
    "Cycle vs heat"
  ],
  [
    "checkout,a,1,path,cycle,risk",
    "Six early, then none"
  ],
  [
    "refill,b,0,cycle,cycle,risk",
    "A late breakthrough"
  ],
  [
    "trees,a,1,every,every,plain",
    "What if we skip a cue?"
  ],
  [
    "bus,a,1,every,every,hotevery",
    "A win shared with heat"
  ]
]

if __name__=="__main__":
    db=payload(cfg.HERE/"data")
    content=json.dumps(db,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    demos="".join(f'<button data-demo="{key}">{name}</button>' for key,name in DEMOS)
    Path(sys.argv[1]).write_text(HTML.replace("__N__",str(db["extra"])).replace("__DEMOS__",demos).replace("__DATA__",content))
