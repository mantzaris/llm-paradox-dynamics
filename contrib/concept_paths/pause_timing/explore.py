"""Generate the offline timing chart and paired proposal browser. No network access."""
import json
from pathlib import Path
import sys
import design_timing as cfg
from read_timing import joined
from analyze_direction import trace

EARLIER=("Smaller plates","Gym reservations","Free buses","Solar subsidies",
         "Silent rooms","Self-checkouts","Mobile ordering","Shared calendars",
         "Tree prizes","Reusable cups","Free admission","Parcel lockers")


def payload(data):
    summary=json.loads((data/"summary.json").read_text())
    blocks={}
    for i,(b,_,_) in enumerate(joined(data)):
        t=b["task"]
        part="fresh" if i<12 else "prior"
        title=("B · "+t["title"]) if i<12 else ("A · "+EARLIER[i-12])
        q=dict(id=t["id"],title=title,question=t["question"],a=t["a"],b=t["b"],part=part,paths={})
        for p in b["paths"]:
            z=trace(p["start"],p["steps"])
            records=[]
            for j,r in enumerate(p["steps"]):
                status="Weak" if not r["valid"] else "New" if z["new"][j] else "Known"
                records.append([r["text"],r["name"],status,r["action"],round(sum(r["H"])/len(r["H"]),3),
                                round(1-r["score"],3),r["raw"]])
            key=p["start"]+str(1+p["draw"]%2)
            q["paths"].setdefault(key,{})[p["arm"]]=records
        blocks[t["id"]]=q
    stats={}
    for group,g in summary.items():
        stats[group]=dict(count=g["paths"],items={},effects=g["primary"])
        for arm,r in g["items"].items():
            stats[group]["items"][arm]={k:v for k,v in r.items() if k in ("continued","paused","plain","effect")}
    return dict(questions=blocks,summary=stats,benefits=cfg.base.BENEFITS)


HTML=r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Pause timing · Qwen3-4B</title>
<style>
:root{--ink:#142f38;--teal:#06685f;--muted:#49636b;--rust:#9d491d;--line:#d1dedc;--warm:#f9e8db;--cool:#d7efe8}
*{box-sizing:border-box}body{margin:0;font:15px/1.46 system-ui,sans-serif;background:#f8faf7;color:var(--ink)}
main{max-width:1160px;margin:auto;padding:25px 26px 60px}header{border-top:4px solid var(--teal);padding:17px 0 6px}
.kicker,small{font-size:11px;letter-spacing:1.6px;font-weight:750;text-transform:uppercase;color:var(--teal)}
h1,h2{font:normal clamp(29px,4.5vw,44px)/1.14 Georgia,serif;margin:9px 0 12px}h2{font-size:24px}p{margin:5px 0 10px}
button,select{color:var(--ink);background:white;font:inherit;border:1px solid #9ebbb6;border-radius:6px;padding:7px 11px;max-width:100%;cursor:pointer}
button:hover,select:hover{border-color:var(--teal)}button[aria-pressed=true]{color:white;background:var(--teal)}button:focus-visible,select:focus-visible{outline:3px solid #d09733}
label{display:flex;flex-direction:column;gap:4px;font-size:13px;font-weight:650;color:var(--muted);min-width:0}select{font-weight:500;font-size:14px}
header p{max-width:865px}.strip,.row,.actions{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.strip{margin:12px 0 18px}.strip label{margin-left:auto}.strip button,.actions button{font-weight:600;font-size:14px}
.summary{background:white;border:1px solid var(--line);padding:19px 22px;margin-bottom:15px;border-radius:9px}
.deck{display:grid;grid-template-columns:1.44fr 1fr;gap:32px}.muted,details,footer{font-size:13px;color:var(--muted)}
h3{font-size:16px;margin:0 0 9px}table{border-collapse:separate;border-spacing:4px 5px;width:100%;font-variant-numeric:tabular-nums;table-layout:fixed}
th{text-align:center;color:var(--muted);font-size:12px}td{text-align:center;font-size:14px;font-weight:600;border-radius:3px;height:31px}
td button{padding:4px 7px;width:100%;font-size:14px;font-weight:650}
tr.active td{box-shadow:inset 0 -2px 0 var(--teal)}td:last-child{background:#eef2f3}
.toggles{display:flex;gap:3px;flex-wrap:wrap}.toggles button{padding:3px 9px;font-size:12px;font-weight:650}
.running tr>:last-child{display:none}
#effect{margin:2px 0 6px;font:normal 31px/1.25 Georgia,serif;color:var(--teal)}
.bar{display:grid;grid-template-columns:76px 1fr 33px;gap:9px;align-items:center;margin:8px 0;font-size:13px}
.bar i{height:12px;display:block;background:var(--teal)}.bar.on i{background:#536d7d}.bar b{text-align:right}
#detail{margin-top:12px;font-size:14px}#uncertainty{font-size:12.5px;color:var(--muted)}
.actions{margin:12px 0}.actions button{font-size:12.5px}
.row{background:#e9f0ed;padding:13px;border-radius:7px;align-items:end}.row label:nth-child(2){flex:1}.row button{font-size:14px}
details{padding:8px 1px}summary{font-weight:650;cursor:pointer;color:var(--teal)}
ol{margin:7px 0 0;padding-left:24px}li{padding:4px 0}#paths{display:grid;grid-template-columns:1fr 1fr;gap:0 16px;margin:12px 0}
.pathHead,.answer{background:white;border:1px solid var(--line);border-bottom:0;padding:13px 15px;overflow-wrap:anywhere}
.pathHead{border-top:3px solid var(--teal);font-weight:700}.pathHead.on{border-top-color:var(--rust)}
.answer:nth-last-child(-n+2){border-bottom:1px solid var(--line)}.answer small{display:block;font-size:10.5px;letter-spacing:1px}
.answer.on small{color:var(--rust)}.grade{font-size:12.5px;color:var(--muted);font-weight:500}.hide .grade{display:none}
.tag{display:inline-block;padding:2px 6px;font-size:11px;font-weight:700;background:#e8edf0;color:#365267;border-radius:4px}
.tag.New{background:var(--cool);color:#075348}.tag.Weak{color:var(--rust);background:var(--warm)}
footer{margin-top:20px;border-top:1px solid var(--line);padding-top:13px}
@media(max-width:815px){.deck{grid-template-columns:1fr;gap:16px}.strip label{margin:0}.row label:nth-child(2){flex-basis:100%}}
@media(max-width:600px){main{padding:12px}.summary{padding:12px 8px}.strip button,.strip select{font-size:13px}.strip{gap:5px}
table{border-spacing:2px 4px}td,td button{font-size:12px}td button{padding:4px}th{font-size:10px}.row label:first-child,.row label:nth-child(2){flex-basis:100%}
#paths{grid-template-columns:1fr}.pathHead{display:none}.answer{border-bottom:1px solid var(--line);font-size:14px}.answer:not(.on){margin-top:12px;border-top:3px solid var(--teal)}.answer.on{border-top:2px solid var(--rust)}
h2{font-size:21px}.row button{font-size:13px}}
</style></head><body><main>
<header><div class="kicker">LLM Paradox Dynamics &nbsp; / &nbsp; Qwen3-4B</div>
<h1>When does a pause open a new path?</h1>
<p>Choose an intervention and a break point. Each pause leaves the novelty instruction and full history in place. Both branches then generate six proposals. A discovery is a plausible cause that hasn’t appeared earlier on that path. The table shows paused minus continued discoveries.</p></header>
<div class="strip" id="families"><button data-f="p">Paradox</button><button data-f="r">Amplified risk</button><button data-f="t">Higher temperature</button>
<label>Summary sample<select id="group"><option value="pooled">All 24 questions</option><option value="prior">Set A · earlier 12</option><option value="fresh">Set B · later 12</option></select></label></div>
<div class="summary"><div class="deck"><div><h3>Discoveries after the pause</h3><div class="toggles"><button data-m="one">By round</button><button data-m="all">Running totals</button></div>
<table><thead><tr><th>After</th><th>+1</th><th>+2</th><th>+3</th><th>+4</th><th>+5</th><th>+6</th><th>Σ 1–4</th></tr></thead><tbody id="heat"></tbody></table>
<p id="guide" class="muted"></p></div>
<div><h3 id="comparison"></h3><div id="effect"></div><div id="bars"></div><div id="uncertainty"></div><p id="detail"></p></div></div></div>
<h2>Read the two continuations</h2>
<p class="muted">The table summarizes all assignments in the selected sample. Below, inspect a single question, starting idea and draw. The two branches share their entire history through the last intervention.</p>
<div class="actions" id="demos"></div>
<div class="row"><label>Question<select id="qid"></select></label><label>Starting idea<select id="start"></select></label>
<label>Draw<select id="draw"><option>1</option><option>2</option></select></label>
<label>Pause after<select id="cut"></select></label><button id="show" aria-pressed="true">Show judgments</button></div>
<h2 id="question"></h2><p class="muted" id="origin"></p>
<p class="grade" id="drawn"></p><details id="past" open><summary id="shared"></summary><ol id="history"></ol></details>
<div id="paths"></div>
<details><summary>How to interpret the results</summary>
<p>All rounds request a different causal mechanism from every earlier idea. A sensible new cause earns one discovery per path. A weak identifiable mention prevents later credit. One AI reader used earlier grades and text-based suggestions, with the treatment and position hidden. Judgments are provisional.</p>
<p>The ordinary intermediate temperature is 0.6. Higher temperature uses 1.5. Risk and paradox use the same four benefits, contrastive gain 8, and different wording. Each final proposal uses 1.1. The distance is one minus the closest prior cosine similarity, including the assigned start. Entropy measures intermediate bits per token.</p>
<p>Intervals use 10,000 resamples of whole questions within each set. The simultaneous interval covers the family of 15 contrasts for the first four rounds. A positive cumulative difference can remain after the per-round gain has ended. The break after eight through lag four was previously observed.</p></details>
<footer>20 December 2026 &nbsp; / &nbsp; Local RTX 5000 Ada &nbsp; / &nbsp; Offline viewer · 24 questions, 96 matched assignments, five break points</footer>
</main><script>
const db=__DATA__,demos=__DEMOS__,$=id=>document.getElementById(id),el=(tag,s,cl='')=>{const x=document.createElement(tag);x.textContent=s;x.className=cl;return x}
const cuts=[2,4,6,8,10],names={p:'Paradox',r:'Risk',t:'Temperature'},sign=(v,d=0)=>(v>0?'+':'')+v.toFixed(d).replace('-','−')
let family='p',running=false
for(let n of cuts)$('cut').add(new Option(n,n))
function questions(){
 const q=$('qid').value,g=$('group').value
 $('qid').replaceChildren()
 for(const t of Object.values(db.questions))if(g==='pooled'||g===t.part)$('qid').add(new Option(t.title,t.id))
 if([...$('qid').options].some(x=>x.value===q))$('qid').value=q
 starts()
}
function starts(){
 const q=db.questions[$('qid').value],s=$('start').value||'a'
 $('start').replaceChildren()
 for(const id of ['a','b'])$('start').add(new Option(id.toUpperCase()+' · '+q[id],id))
 $('start').value=s
}
function chart(){
 const g=db.summary[$('group').value],n=+$('cut').value,arm=family+'_'+n
 for(let b of document.querySelectorAll('[data-f]'))b.setAttribute('aria-pressed',String(b.dataset.f===family))
 for(let b of document.querySelectorAll('[data-m]'))b.setAttribute('aria-pressed',String((b.dataset.m==='all')===running))
 $('heat').closest('table').classList.toggle('running',running)
 $('guide').textContent=(running?'Each cell totals the change through that round. A lead can persist even after discovery rates converge.':'Each + column covers one round. The last column sums the first four.')+' Green means more discoveries after pausing. Orange means fewer.'
 $('heat').replaceChildren()
 for(let k of cuts){
  let v=g.items[family+'_'+k],tr=el('tr','',n===k?'active':''),td=el('td',''),b=el('button',String(k))
  b.setAttribute('aria-label','Pause after '+k);b.setAttribute('aria-pressed',String(k===n));b.onclick=()=>{$('cut').value=k;render()}
  td.append(b);tr.append(td)
  let oa=0,oc=0
  for(const m of ['lag1','lag2','lag3','lag4','lag5','lag6','four']){
   let a=v.paused[m],c=v.continued[m]
   if(running&&m!=='four'){oa+=a;oc+=c;a=oa;c=oc}
   let x=a-c,t=el('td',sign(x))
   t.title=a+' paused, '+c+' continued'
   if(m!=='four'&&x!==0)t.style.background='rgba('+(x>0?'38,162,129,':'227,132,65,')+Math.min(.44,.09+Math.abs(x)*1.9/g.count)+')'
   tr.append(t)
  }
  $('heat').append(tr)
 }
 let v=g.items[arm],u=g.effects[arm],count=g.count
 $('comparison').textContent=names[family]+' · pause after '+n+' · '+count+' paths'
 $('effect').textContent=sign(v.paused.four-v.continued.four)+' in four rounds'
 $('bars').replaceChildren()
 let largest=Math.max(1,v.paused.four,v.continued.four)
 for(const key of ['paused','continued']){
   let x=v[key].four,bar=el('div','',key==='continued'?'bar on':'bar'),fill=el('i','')
   fill.style.width=(100*x/largest)+'%'
   bar.append(el('span',key==='continued'?'Continued':'Paused'),fill,el('b',String(x)))
   $('bars').append(bar)
 }
 $('uncertainty').textContent=sign(u[0],2)+' per path · 95% interval ['+sign(u[1],2)+', '+sign(u[2],2)+'] · simultaneous ['+sign(u[3],2)+', '+sign(u[4],2)+']'
 $('detail').textContent='Rounds +5 and +6 added '+v.paused.tail+' discoveries after pausing versus '+v.continued.tail+' with continued guidance. Over all six rounds, '+(100*v.paused.valid/(6*count)).toFixed(1)+'% of paused proposals were sensible versus '+(100*v.continued.valid/(6*count)).toFixed(1)+'% with guidance.'
}
function action(act){
 const [f,k]=act.split('.')
 if(f==='hot')return 'Temperature 1.5'
 if(f==='base')return 'Ordinary generation'
 return names[f]+' · '+db.benefits[k]
}
function render(){
 chart()
 const t=db.questions[$('qid').value],s=$('start').value,d=$('draw').value,n=+$('cut').value
 const paths=t.paths[s+d],off=paths[family+'_'+n],on=paths[family+'_all']
 $('question').textContent=t.question
 $('origin').textContent='Start '+s.toUpperCase()+' · '+t[s]+' / Draw '+d
 const hits=p=>p.slice(n,n+6).filter(r=>r[2]==='New').length
 $('drawn').textContent='New causes over the next six rounds on this draw · '+hits(off)+' after pausing, '+hits(on)+' with continuation.'
 $('shared').textContent='Shared history · '+n+' interventions'
 $('history').replaceChildren(...on.slice(0,n).map(r=>{let q=el('li',r[0]);q.append(el('span',' · '+r[2]+' · '+r[1],'grade'));return q}))
 $('paths').replaceChildren(el('div','Pause for six rounds','pathHead'),el('div','Continue '+names[family].toLowerCase(),'pathHead on'))
 for(let j=n;j<n+6;j++)for(let p of [off,on]){
  const a=p[j],c=el('article','','answer'+(p===on?' on':''))
  c.append(el('small',(p===on?'Continue':'Pause')+' · +'+(j+1-n)+' · Round '+(j+1)))
  c.append(el('div',action(a[3]),'muted'),el('p',a[0],'proposal'))
  const grade=el('div','','grade')
  grade.append(el('span',a[2],'tag '+a[2]),el('span',' '+a[1]))
  c.append(grade,el('div','Distance '+a[5].toFixed(3)+' · '+a[4].toFixed(2)+' bits','muted'))
  $('paths').append(c)
 }
}
function choose(id,s,d,f,n){
 $('group').value='pooled';questions();$('qid').value=id;starts();$('start').value=s
 $('draw').value=d;family=f;$('cut').value=n;render()
}
for(const [title,...selection] of demos){
 let btn=el('button',title);btn.onclick=()=>choose(...selection);$('demos').append(btn)
}
for(const b of document.querySelectorAll('[data-m]'))b.onclick=()=>{running=b.dataset.m==='all';chart()}
for(const b of document.querySelectorAll('[data-f]'))b.onclick=()=>{family=b.dataset.f;render()}
$('group').onchange=()=>{questions();render()}
$('qid').onchange=()=>{starts();render()}
for(const id of ['start','draw','cut'])$(id).onchange=render
$('show').onclick=()=>{let on=document.body.classList.toggle('hide');$('show').setAttribute('aria-pressed',String(!on))}
$('demos').firstChild.click()
</script></body></html>"""

DEMOS=[["Photo loss · six","backup","b",1,"p",6],["Trains · two","express","a",1,"p",2],["Bikes · four","repair","a",1,"p",4],["Museum · six","museum","b",2,"p",6],["Support calls · risk","faq","a",2,"r",2],["Photo loss · heat","backup","b",1,"t",6]]


if __name__=="__main__":
    def dump(v):
        return json.dumps(v,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    Path(sys.argv[1]).write_text(HTML.replace("__DEMOS__",dump(DEMOS)).replace("__DATA__",dump(payload(cfg.DATA))))
