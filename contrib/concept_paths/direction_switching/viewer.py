"""Offline trajectory comparison, including all matched switches."""
from pathlib import Path
import json
import sys
import design_direction as cfg
from analyze_direction import mean, trace, outcomes
from read_direction import joined
import analyze_gain as gain
import analyze_request as req
from sample_gain import ACTIONS
TITLES=("Smaller plates","Gym reservations","Free buses","Solar subsidies",
        "Silent rooms","Self-checkouts","Mobile ordering","Shared calendars",
        "Tree prizes","Reusable cups","Free admission","Parcel lockers")


def entry(r,z,i):
    status="Unclear" if not r["valid"] else "New" if z["new"][i] else "Stayed" if z["stay"][i] else "Revisited"
    return [r["text"],r["name"],status,round(mean(r["H"]),3),round(mean(r["answer_H"]),3),
            r["stop"]=="budget",r["raw"],r["action"],r.get("score"),r.get("nearest")]


def payload(data):
    bundle={}
    for (b,_),title in zip(joined(data),TITLES,strict=True):
        t=b["task"]
        task={**t,"title":title,"paths":{}}
        for p in b["paths"]:
            s=p["start"]
            z=trace(s,p["steps"])
            key=s+str(p["draw"])
            rows=[]
            for i,r in enumerate(p["steps"]):
                item=entry(r,z,i)
                forks={}
                if "fork" in r:
                    z0=outcomes(p,i)
                    for a,u in r["fork"].items():
                        forks[a]=entry(u,{m:[q] for m,q in z0[a].items()},0)
                item.append(forks or None)
                if p["arm"]=="switch":
                    item.append(r["coverage"])
                rows.append(item)
            task["paths"].setdefault(key,{})[p["arm"]]=rows
        bundle[t["id"]]=task
    for t,records in gain.joined(data):
        for u in records:
            group=bundle[t["id"]]["paths"][u["s"]+str(u["d"])]
            original=group["switch"][u["j"]]
            for arm in ACTIONS:
                v=u["choices"][arm]
                z={m:[n] for m,n in v["outcome"].items()}
                original[10][arm]=entry(dict(v,action=arm+"."+u["new"]),z,0)
    summary=json.loads((data/"summary.json").read_text())
    stats={a:dict(coverage=[sum(r["new"][:i+1])/48 for i in range(12)],H=r["H"],
                  new=r["new"],on=r["on"]) for a,r in summary["curves"].items()}
    labels=dict(cfg.LABELS,risk="Switching amplified risk",fixedrisk="Fixed amplified risk",fixed="Fixed paradox",four="Four-direction cycle")
    means={}
    for k,p,_ in req.paths(data):
        if p["arm"]=="original":
            continue
        a="ask_"+p["arm"]
        labels[a]=req.LABELS[p["arm"]]+" · R9+"
        key=p["start"]+str(p["draw"])
        z=trace(p["start"],p["steps"])
        rows=[entry(r,z,i)+[None] for i,r in enumerate(p["steps"])]
        bundle[k]["paths"][key][a]=rows
        means.setdefault(a,[]).append([mean(r["H"]) for r in p["steps"]])
    for a,values in means.items():
        items=[p[a] for t in bundle.values() for p in t["paths"].values()]
        assert len(items)==48
        n=[sum(p[i][2]=="New" for p in items) for i in range(12)]
        stats[a]=dict(coverage=[sum(n[:i+1])/48 for i in range(12)],new=n,
                      H=[round(mean(h),6) for h in zip(*values,strict=True)],
                      on=[sum(p[i][7]!="base" for p in items) for i in range(12)])
    return dict(labels=labels,items=bundle,stats=stats,cuts=cfg.CUTS,benefits=cfg.BENEFITS,extra=summary["extra"])

HTML=r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Switching causal directions · Qwen3-4B</title>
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
<h1>Does a new angle change the cause?</h1>
<p id="explain">Compare two policies over twelve rounds, or inspect alternative continuations from the same point. Each answer is scored against the ideas that came before it on its own path.</p></header>
<nav aria-label="Examples">__DEMOS__</nav>
<div class="controls">
<label>Question<select id="key"></select></label><label>Starting idea<select id="start"></select></label>
<label>Draw<select id="draw"><option value="0">1</option><option value="1">2</option></select></label>
<label>View<select id="view"><option value="path">Full paths</option><option value="fork">Same history</option><option value="gain">Direction strength</option></select></label>

</div>
<h2 id="question"></h2><p id="where" class="small"></p>
<div class="settings"><label class="paths"><span class="key">First policy · solid</span><select id="left"></select></label><label class="paths">
<span class="key two">Second policy · dashed</span><select id="right"></select></label>
<button class="paths" id="swap">Swap sides</button><button id="show" aria-pressed="true">Show judgments</button></div>
<div id="aggregate" class="judgment"><div class="charts"><div class="chart"><strong>Cumulative new mechanisms per path · all 48 starts and draws</strong><div id="coverage"></div></div>
<div class="chart"><strong>Intermediate entropy · mean bits per token over 48 paths</strong><div id="H"></div></div></div></div>
<section id="focus" hidden><label>Matched switch<select id="pulse"></select></label><div id="past"></div></section>
<p id="guide" class="small" style="margin:15px 0 0"></p>
<section class="panels" id="panels" aria-live="polite"></section>
<details><summary>How the detector and the scoring work</summary><p>After each answer, a frozen sentence encoder compares the text with all earlier answers and the starting phrase. The largest cosine similarity triggers a pulse next round at 0.45 after the first answer and 0.85 thereafter. At the first alarm the four targeted paradox policies share an assigned direction. At subsequent alarms the switching policy chooses the least represented unused benefit, the fixed policy keeps its first cue, and the other two follow either a shuffled ordering or a four-direction cycle. The detector has no access to topic labels. Policies marked R9+ are exploratory continuations from the same eight switching rounds. In each of the final four rounds they also see this user instruction. <em>Use a different causal mechanism from every idea listed so far, including the current idea.</em></p>
<p>One AI reader grouped shuffled final answers with settings and path positions hidden. A new idea must be intelligible, relevant and absent from the whole earlier path, including the starting idea. A weak recognizable earlier mention still counts as seen. Revisited includes returns after an unclear answer. A stay repeats the immediately preceding usable topic.</p>
<p>Paradox and risk use 8× contrastive guidance. The risk control uses “while” in place of “because” and a separate risk control keeps “because”. Heat raises intermediate temperature from 0.6 to 1.5 for 40 tokens. All final proposals use 1.1. Each round retains all preceding public ideas. Same-history comparisons share the adaptive path’s prior answers and token sampling draws. Same-history checks branch at the first switch and the first switch in rounds 9–12. Only the switching paradox answer enters the next round. In the direction strength view, 1× is the new cue alone. The 4× and 8× settings amplify the difference between the new and old benefit, with “harder” retained throughout. All answer text is verbatim.</p></details>
<footer>December 2026 &nbsp; / &nbsp; RTX 5000 Ada &nbsp; / &nbsp; Offline reader · 5,760 path entries · __N__ matched alternatives · __N__ direction-strength answers · 960 request continuations</footer></main>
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
 const limit=Math.max(.5,Math.ceil(max*2)/2),X=i=>33+392*i/11,Y=y=>115-96*y/limit
 let svg='<svg viewBox="0 0 456 142" role="img" aria-label="'+id+' by round">'
 for(const y of [0,limit/2,limit])svg+='<path d="M33 '+Y(y)+'H425" stroke="#d6e2de"/><text x="25" text-anchor="end" font-size="11" y="'+(Y(y)+4)+'">'+y+'</text>'
 for(let i=0;i<12;i++)svg+='<text x="'+X(i)+'" text-anchor="middle" font-size="11" y="134">'+(i+1)+'</text>'
 for(const [j,v] of series.entries()){
  const color=j?'#aa4e24':'#007265'
  svg+='<polyline fill="none" stroke="'+color+'" stroke-width="2.5" '+(j?'stroke-dasharray="6 4"':'')+' points="'+v.map((y,i)=>X(i)+','+Y(y)).join(' ')+'"/>'
  for(let i=0;i<12;i++)svg+='<circle cx="'+X(i)+'" cy="'+Y(v[i])+'" r="'+(j?2.8:4.2)+'" fill="'+color+'"><title>'+db.labels[[l,r][j]]+' · round '+(i+1)+' · '+v[i].toFixed(3)+'</title></circle>'
 }
 $(id).innerHTML=svg+'</svg>'
}
const actions={base:'No pulse',p:'Paradox 8×',r:'Risk 8×',rb:'Risk / because 8×',hot:'Heat 1.5',topic:'Benefit only'}
const branches={switch:'Change direction',hold:'Keep the preceding direction',risk:'Risk with the new benefit',label:'Change only the label to risk',heat:'Temperature 1.5',topic:'Benefit without amplification',off:'No pulse'}
const gains={switch:'Original switching paradox · harder vs easier',p1:'Paradox · ordinary cue',p4:'Paradox · change of direction 4×',p8:'Paradox · change of direction 8×',r1:'Risk · ordinary cue',r4:'Risk · change of direction 4×',r8:'Risk · change of direction 8×'}
for(const a of ['p1','p4','p8','r1','r4','r8'])actions[a]=(a[0]==='p'?'Paradox':'Risk')+' '+a[1]+'×'
const short=tag=>{const [a,k]=tag.split('.');return actions[a]+(k?' · '+k:'')}
function basis(ap,idx){
 const scores=ap[idx-1][11],chosen=ap[idx][7].split('.')[1],prev=new Set(ap.slice(0,idx).map(x=>x[7].split('.')[1]))
 const group=el('details',''),box=el('div','');box.id='choices'
 group.append(el('summary','Why this direction was selected'))
 group.append(el('p','Each score is the largest similarity between the benefit phrase and any prior answer or the starting idea. The controller picks the lowest among the remaining directions. Already used directions are excluded.'))
 for(const [k,s] of Object.entries(scores).sort((a,b)=>a[1]-b[1])){
  const row=el('div','',k===chosen?'chosen':'')
  row.append(el('span',s.toFixed(3)),el('span',db.benefits[k]+(prev.has(k)?' · used':chosen===k?' · selected':'')))
  box.append(row)
 }
 group.append(box);return group
}
function display(focusRound=null){
 const t=get(),s=$('start').value,d=$('draw').value,k=s+d,v=$('view').value,l=$('left').value,r=$('right').value
 const path=v==='path',ap=t.paths[k].switch,labels=v==='gain'?gains:branches;$('question').textContent=t.question
 $('panels').classList.toggle('alternatives',!path)
 $('where').textContent='Start '+s.toUpperCase()+' · '+t[s]+'   /   Draw '+(+d+1)+'   /   '+(t.source==='prior'?'Earlier question':'New question')
 $('aggregate').hidden=!path;$('focus').hidden=path
 for(const x of document.querySelectorAll('.paths'))x.hidden=!path
 for(const b of document.querySelectorAll('[data-demo]'))b.setAttribute('aria-pressed',String(b.dataset.demo===[t.id,s,d,v,l,r].join(',')))
 $('panels').replaceChildren()
 let idx=-1
 if(path){
  graph('coverage',l,r);graph('H',l,r)
  $('guide').textContent='The two plots cover all questions. The selected paths appear below. A dark mark above a round means a pulse fired. Each similarity score measures the answer against its own history.'
  if([l,r].some(a=>a.startsWith('ask_')))$('guide').textContent+=' The request policies share rounds 1–8 with switching paradox. In rounds 9–12 they add the same instruction to use a cause distinct from every idea already listed. Hold repeats the last direction used before round 9. Request alone has no temporary cue.'
 }else{
  const select=$('pulse');select.replaceChildren()
  ap.forEach((x,j)=>{if(x[10])select.add(new Option('Round '+(j+1)+' · '+x[7].split('.')[1]+' · previous similarity '+ap[j-1][8].toFixed(3),j))})
  select.disabled=!select.length
  if(!select.length){$('past').textContent='No matched comparison for this path.';$('guide').textContent='Select a different starting idea or draw.';return}
  if(focusRound!==null&&ap[focusRound]?.[10])select.value=focusRound
  idx=Number(select.value)
  const list=el('ol','')
  for(const x of ap.slice(0,idx))list.append(el('li',x[0]))
  $('past').replaceChildren(el('strong','Earlier answers under switching paradox'),list,basis(ap,idx))
  $('guide').textContent=v==='gain'?'The first answer is the original. The other six reuse its history and random draws, changing how strongly the benefit moves from '+ap[idx][10].hold[7].split('.')[1]+' to '+ap[idx][7].split('.')[1]+'. These one-step alternatives do not enter the next round.':'Same history, same random draws. Only the first answer below enters the next round. Each alternative is scored against the earlier answers shown above.'
 }
 for(const a of (path?[l,r]:Object.keys(labels))){
  const steps=path?t.paths[k][a]:[a==='switch'?ap[idx]:ap[idx][10][a]],n=steps.filter(x=>x[2]==='New').length
  const card=el('article',''),h=el('div','','top'),bar=el('div','','bar judgment')
  card.dataset.arm=a
  h.append(el('h3',path?db.labels[a]:labels[a]),el('span',path?n+' new · '+steps.filter(x=>x[7]!=='base').length+' pulses':'Round '+(idx+1),'score judgment'))
  card.append(h);if(path)card.append(bar)
  steps.forEach(([text,topic,status,entropy,answer,cap,code,act,score,near,fork],i)=>{
   const j=path?i:idx,item=el('div','','round'),content=el('div',''),type=el('div','')
   type.append(el('span',short(act),'trigger'+(act==='base'?'':' action')),el('span',status,'judgment pill '+status),el('span',topic,'judgment theme'))
   const lens=act.split('.')[1],sim=score===null?'Final '+answer.toFixed(2)+' bits':'Similarity '+score.toFixed(3)+' to '+(near?'round '+near:'the start')
   if(path&&a.startsWith("ask_")&&j===8) content.append(el("strong","The novelty request starts here","key"))
   content.append(type)
   if(lens)content.append(el('div','Cue benefit · '+(db.benefits[lens]||'my current approach works well'),'benefit'))
   content.append(el('p',text,'answer'),el('div',sim+' · '+entropy.toFixed(2)+' intermediate bits'+(cap?' · Token cap':''),'muted'))
   if(path&&fork){
    const button=el('button','Inspect seven alternatives','compare')
    button.onclick=()=>{$('view').value='fork';display(j);$('focus').scrollIntoView({block:'start'})}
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
for(const k of ['start','draw','view','left','right'])$(k).onchange=()=>display()
$('swap').onclick=()=>{const l=$('left').value;$('left').value=$('right').value;$('right').value=l;display()}
$('show').onclick=()=>{const hide=document.body.classList.toggle('hide');$('show').setAttribute('aria-pressed',String(!hide));alignRows()}
for(const b of document.querySelectorAll('[data-demo]'))b.onclick=()=>choose(...b.dataset.demo.split(','))
document.querySelector('[data-demo]').click()
</script></body></html>"""


DEMOS=[
    ("office,a,0,path,switch,fixed","A change in incentives"),
    ("checkout,b,1,fork,switch,fixed","When risk found more"),
    ("checkout,b,0,path,four,switch","Cycling four cues"),
    ("fast,a,1,gain,switch,fixed","Amplifying the cue"),
    ("trees,b,1,path,ask_switch,switch","Asking for novelty"),
    ("office,b,0,path,ask_plain,ask_heat","Request vs heat")
]

if __name__=="__main__":
    db=payload(cfg.HERE/"data")
    content=json.dumps(db,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    demos="".join(f'<button data-demo="{key}">{name}</button>' for key,name in DEMOS)
    Path(sys.argv[1]).write_text(HTML.replace("__N__",str(db["extra"])).replace("__DEMOS__",demos).replace("__DATA__",content))
