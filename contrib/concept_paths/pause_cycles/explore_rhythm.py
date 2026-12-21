"""Generate the offline cycle comparison and paired proposal browser. No network access."""
import json
from pathlib import Path
import sys
import design_rhythm as cfg
from read_rhythm import joined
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
        table=cfg.index(b)
        for (s,d,a),steps in table.items():
            z=trace(s,cfg.history(table,s,d,a))
            records=[]
            for j,r in enumerate(steps,cfg.start(a)):
                status="Weak" if not r["valid"] else "New" if z["new"][j] else "Known"
                records.append([r["text"],r["name"],status,r["action"],round(sum(r["H"])/len(r["H"]),3),
                                round(1-r["score"],3),r["raw"]])
            q["paths"].setdefault(s+str(1+d%2),{})[a]=records
        blocks[t["id"]]=q
    stats={k:{f:v[f] for f in ("paths","totals","rounds","forks","later","comparisons","breaks")}
           for k,v in summary.items() if k!="reading"}
    return dict(questions=blocks,summary=stats,benefits=cfg.base.BENEFITS)


HTML=r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Repeated pauses · Qwen3-4B</title>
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
.strip{margin:12px 0 18px}.strip label:last-child{margin-left:auto}.strip{align-items:end}.strip button,.actions button{font-weight:600;font-size:14px}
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
@media(max-width:815px){.deck{grid-template-columns:1fr;gap:16px}.strip label:last-child{margin:0}.row label:nth-child(2){flex-basis:100%}}
@media(max-width:600px){main{padding:12px}.summary{padding:12px 8px}.strip button,.strip select{font-size:13px}.strip{gap:5px}
table{border-spacing:2px 4px}td,td button{font-size:12px}td button{padding:4px}th{font-size:10px}.row label:first-child,.row label:nth-child(2){flex-basis:100%}
#paths{grid-template-columns:1fr}.pathHead{display:none}.answer{border-bottom:1px solid var(--line);font-size:14px}.answer:not(.on){margin-top:12px;border-top:3px solid var(--teal)}.answer.on{border-top:2px solid var(--rust)}
h2{font-size:21px}.row button{font-size:13px}}
.schedule{display:grid;grid-template-columns:repeat(30,1fr);gap:3px;margin:8px 0 5px}
.schedule span{font-size:11px;text-align:center;background:#edf2f1;padding:4px 0;border-radius:2px}
.schedule span.off{background:#d4eae1;color:#04554e;font-weight:700;border-bottom:2px solid #08776c}
.summary .deck{grid-template-columns:1.2fr 1fr;gap:24px}
#treat td:first-child,#treat th:first-child{text-align:left;width:34%}
#treat td:first-child{font-size:13px;padding-left:5px}#treat td{font-weight:500;background:#f2f5f4}
#treat td:nth-child(4){font-weight:750;color:var(--teal);background:#e6f2ed}
#treat .active td{background:#d9eee6}
#breaks td:first-child{width:26%}#breaks td:last-child{background:#edf1f0}
#breaks td button{padding:4px 1px}
#effect{font-size:23px;margin:3px 0 6px}
#detail{margin:9px 0 5px;font-size:13px}
#caption{margin-top:9px}
.track{display:grid;grid-template-columns:repeat(30,1fr);gap:3px;margin:9px 0}
.track button{font-size:12px;padding:6px 0;border-radius:3px;border:1px solid #d1dddd;font-weight:650}
.track .Known{background:#e8eff1}.track .New{background:#07685f;color:white}.track .Weak{background:#f6e6d9}
.track button.off{border-bottom:3px solid #b96032}.hide .track button{background:white;color:var(--ink)}.track button.picked{outline:2px solid #182d35;outline-offset:0}
#pairInfo{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap;margin:15px 0 7px}
#pairInfo h3{margin:0}#pairInfo label{flex-direction:row;align-items:center;flex-wrap:wrap}
#tip{margin-top:8px}.cue{font-variant-numeric:tabular-nums;font-size:12px;color:#4a6570;display:block;margin:6px 0 0}
.proposal{font-size:16px;margin:9px 0 13px}#paths{margin-top:10px}
.subtle{font-weight:400;color:var(--muted)}
#trajectory{margin-top:16px}.answer.empty{background:#f3f6f5}
#past{padding-top:10px}#history{max-height:320px;overflow:auto}
#history li{padding:4px 6px}.strip{margin-top:10px}.grade{padding:3px 0}
@media(max-width:895px){.summary .deck{grid-template-columns:1fr} .schedule,.track{grid-template-columns:repeat(15,1fr)}}
@media(max-width:600px){#treat td:first-child{font-size:11px;line-height:1.2;padding-left:3px}#treat td{font-size:12px}.schedule span{font-size:10px}
#treat th:first-child{width:32%}.summary{padding:12px 9px}.strip{gap:4px}.strip button{font-size:12px;padding:6px}#effect{font-size:21px}.track{gap:3px}.track button{font-size:11px}#pairInfo select{max-width:100%}.row label,.row select{max-width:100%;min-width:0}.row #start{width:100%}}
</style></head><body><main>
<header><div class="kicker">LLM Paradox Dynamics &nbsp; / &nbsp; Qwen3-4B</div>
<h1>Does a second or third pause open a new path?</h1>
<p>Every path keeps its earlier answers and a request for a different cause. Each cycling schedule uses 24 interventions and three two-round pauses. Compare the entire search with instruction alone, then isolate a single pause by continuing from exactly the same history.</p></header>
<div class="strip">
<label>Intervention<select id="family"><option value="p">Paradox</option><option value="r">Amplified risk</option><option value="t">Higher temperature</option></select></label>
<button data-gap="6">6 on, 2 off</button><button data-gap="8">8 on, 2 off</button>
<label>Summary sample<select id="group"><option value="pooled">All 24 questions</option><option value="prior">Set A · earlier 12</option><option value="fresh">Set B · later 12</option></select></label></div>
<div class="summary">
<div class="deck"><div><h3>New, plausible causes by round</h3>
<table id="treat"><thead><tr><th>Schedule</th><th>1–10</th><th>11–20</th><th>21–30</th><th>All 30</th></tr></thead><tbody id="summary"></tbody></table>
<p id="caption" class="muted"></p></div>
<div><h3 id="local"></h3>
<table id="breaks"><thead><tr><th>Rounds</th><th>Continue</th><th>Pause</th><th>Change</th></tr></thead><tbody id="effects"></tbody></table>
<div id="effect"></div><p class="muted" id="uncertainty"></p><p class="muted">The comparison at each break uses a separate two-answer continuation. Click the round pair to inspect an example.</p></div></div>
<div id="timing" class="schedule"></div>
<div class="muted" id="guide"></div></div>
<h2>Read the model’s proposals</h2>
<p class="muted">Explore all 30 answers or pick one of the three breaks. The colored strip below follows a single draw. The two columns use the same starting idea. Only the paired continuation shares every answer up to the selected break.</p>
<div class="actions" id="demos"></div>
<div class="row"><label>Question<select id="qid"></select></label><label>Starting idea<select id="start"></select></label>
<label>Draw<select id="draw"><option>1</option><option>2</option></select></label>
<label>Break<select id="which"><option value="1">First</option><option value="2">Second</option><option value="3">Third</option></select></label>
<button id="show" aria-pressed="true">Hide grades</button></div>
<h2 id="question"></h2><p id="origin" class="muted"></p>
<div class="scorebar"><div id="trajectory" class="track"></div><div class="grade muted">Green marks a discovery, blue-grey a known cause and tan a weak answer. An orange underline marks a pause. Select any round to read the original text.</div></div>
<div id="pairInfo"><h3 id="section"></h3><label>Compare with<select id="compare"></select></label></div>
<div id="tip" class="muted"></div>
<details id="past"><summary id="shared"></summary><ol id="history"></ol></details>
<div id="paths"></div>
<details><summary>How were the paths judged?</summary>
<p>Each discovery had to be relevant, plausible and missing from the starting idea and all earlier answers on that path. An identifiable weak mention blocks later credit. A single AI reader used prior grades and text-based suggestions, with treatment and position masked. Judgments are provisional.</p>
<p>The ordinary intermediate temperature was 0.6, the higher one 1.5. All final answers used 1.1. Paradox and risk cycled four matched benefits with contrastive gain 8. Each answer shows its distance to the closest earlier idea, including the starting idea, and the entropy of the intermediate sample in bits per token.</p>
<p>Intervals resample entire questions 10,000 times within the two sets. The first pause was already observed. The average effect of subsequent pauses is equally weighted across pauses 2 and 3. A benefit during a pause can coexist with fewer discoveries over the whole path.</p></details>
<footer>20 December 2026 &nbsp; / &nbsp; RTX 5000 Ada &nbsp; / &nbsp; Offline viewer · 24 questions · 96 assignments · 30 rounds</footer>
</main><script>
const db=__DATA__,demos=__DEMOS__,$=id=>document.getElementById(id),el=(tag,s,cl='')=>{const x=document.createElement(tag);x.textContent=s;x.className=cl;return x}
const names={p:'Paradox',r:'Amplified risk',t:'Temperature'},schedules=['plain','p6','p8','r6','r8','t6','t8'],
name=a=>a==='plain'?'Instruction alone':names[a[0]]+' '+a[1]+'+2',sign=(x,p=0)=>(x>0?'+':'')+x.toFixed(p).replace('-','−'),
bounds=v=>'['+sign(v[1],2)+', '+sign(v[2],2)+']',stop=(g,b)=>(+g+2)*b-2,
arm=()=>$('family').value+gap,base=()=>stop(gap,+$('which').value)
let gap=6,solo=0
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

function comparisons(){
 const x=$('compare'),prev=x.value
 x.replaceChildren()
 if(!solo)x.add(new Option('Continue for two rounds','continue'))
 for(let a of schedules)if(a!==arm())x.add(new Option(name(a),a))
 if([...x.options].some(q=>q.value===prev))x.value=prev
}
function chart(){
 const g=db.summary[$('group').value],a=arm()
 for(let b of document.querySelectorAll('[data-gap]'))b.setAttribute('aria-pressed',String(+b.dataset.gap===gap))
 $('summary').replaceChildren()
 for(let key of schedules){
   let r=el('tr','',''+(key===a?'active':'')),v=g.totals[key]
   r.append(el('td',name(key)))
   for(let m of ['early','middle','late','full'])r.append(el('td',v[m]))
   $('summary').append(r)
 }
 let tot=g.totals[a],inc=tot.late-g.totals.plain.late
 $('caption').textContent='The last ten rounds yielded '+sign(inc)+' discoveries versus instruction alone across '+g.paths+' paths. '+tot.all_blocks+' paths found at least one cause in each ten-round block.'
 $('effects').replaceChildren()
 $('local').textContent='Two-round pauses · '+name(a)
 for(let j=1;j<=3;j++){
  const c=stop(gap,j),v=g.forks[a+'_'+j],d=v.paused.new-v.continued.new
  const tr=el('tr'),first=el('td'),btn=el('button',(c+1)+'–'+(c+2))
  btn.setAttribute('aria-pressed',String(!solo&&+$('which').value===j))
  btn.onclick=()=>{pause(j)}
  first.append(btn);tr.append(first,el('td',v.continued.new),el('td',v.paused.new),el('td',sign(d)))
  $('effects').append(tr)
 }
 const later=g.later[a]
 $('effect').textContent=sign(later[0],2)+' per later pause'
 $('uncertainty').textContent='Mean change per path over breaks 2 and 3. Paired 95% interval '+bounds(later)+'.'
 $('timing').replaceChildren()
 for(let j=0;j<30;j++)$('timing').append(el('span',j+1,j%(gap+2)>=gap?'off':''))
 $('guide').textContent='Green shows the six ordinary rounds. '+(gap===6?'The path ends with six more interventions.':'The path ends with its third pause.')
}
function action(tag){
 if(tag==='base')return 'Ordinary sampling'
 if(tag==='hot')return 'Higher temperature'
 let [f,k]=tag.split('.')
 return names[f]+' · '+db.benefits[k]
}
function story(){
 const q=db.questions[$('qid').value],s=$('start').value,p=q.paths[s+$('draw').value],a=arm(),j=+$('which').value
 const n=solo?solo-1:base(),b=$('compare').value,branch=b==='continue',left=p[a],right=p[branch?a+'_'+j:b]
 $('question').textContent=q.question
 $('origin').textContent='Starting idea · '+q[s]
 $('trajectory').replaceChildren()
 for(let [i,r] of left.entries()){
  const btn=el('button',i+1,r[2]+(r[3]==='base'?' off':'')+(i>=n&&i<n+(solo?1:2)?' picked':''))
  btn.title=r[0];btn.setAttribute('aria-label','Round '+(i+1)+', '+r[2])
  btn.onclick=()=>{solo=i+1;render()}
  $('trajectory').append(btn)
 }
 $('section').replaceChildren()
 if(solo){
   $('section').append('Round '+solo+'  ')
   let back=el('button','Return to pause')
   back.onclick=()=>pause(j);$('section').append(back)
 }else $('section').textContent='Pause '+j+' · Rounds '+(n+1)+'–'+(n+2)
 $('tip').textContent=branch?'Both paths have the same history up to round '+n+'. The second answer in each column sees the first answer in that column.':'These schedules share a starting idea and draw. Each has its own public history.'
 $('shared').textContent='Earlier answers · '+(branch?'shared history':name(a))+' ('+n+')'
 $('history').replaceChildren()
 for(let i=0;i<n;i++){
    let item=el('li',left[i][0]);item.append(el('div',action(left[i][3])+' · '+left[i][2]+' · '+left[i][1],'grade'));$('history').append(item)
 }
 $('paths').replaceChildren()
 const headers=[name(a)+(solo?'':' · pause'),branch?'Continue guidance':name(b)]
 for(let t=0;t<2;t++)$('paths').append(el('div',headers[t],'pathHead'+(t?' on':'')))
 for(let step=0;step<(solo?1:2);step++)for(let col=0;col<2;col++){
   const r=col?right[(branch?0:n)+step]:left[n+step],card=el('article','','answer'+(col?' on':''))
   card.append(el('small',headers[col]+' · Round '+(n+step+1)),el('div',action(r[3]),'muted'),el('p',r[0],'proposal'))
   const grade=el('div','','grade')
   grade.append(el('span',r[2],'tag '+r[2]),el('span',' '+r[1]))
   card.append(grade,el('span','Distance '+r[5].toFixed(3)+' · '+r[4].toFixed(2)+' bits','cue'))
   $('paths').append(card)
 }
}
function render(){comparisons();chart();story()}
function pause(j){solo=0;$('which').value=j;$('compare').value='continue';render()}
function choose(id,s,d,a,j){
 $('group').value='pooled';questions();$('qid').value=id;starts();$('start').value=s
 $('draw').value=d;$('family').value=a[0];gap=+a[1];pause(j)
}
for(const [title,...selection] of demos){
 let btn=el('button',title);btn.onclick=()=>choose(...selection);$('demos').append(btn)
}
for(const b of document.querySelectorAll('[data-gap]'))b.onclick=()=>{gap=+b.dataset.gap;pause(+$('which').value)}
$('group').onchange=()=>{questions();render()}
$('qid').onchange=()=>{starts();render()}
$('family').onchange=$('which').onchange=()=>pause(+$('which').value)
$('compare').onchange=$('start').onchange=$('draw').onchange=story
$('show').onclick=()=>{let on=document.body.classList.toggle('hide');$('show').setAttribute('aria-pressed',String(!on));$('show').textContent=on?'Show grades':'Hide grades'}
$('demos').firstChild.click()
</script></body></html>"""

DEMOS=[["A translation barrier","faq","b",1,"p8",3],["Bike repair, second pause","repair","b",2,"p6",2],["Bike repair, third pause","repair","b",2,"p6",3],["Only continued guidance finds a cause","delivery","b",2,"p6",3],["Both branches find a cause","express","b",1,"p8",3],["Risk and ticket prices","express","a",2,"r6",3],["Cooling and lighting controls","lights","a",2,"t6",3]]


if __name__=="__main__":
    def dump(v):
        return json.dumps(v,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    Path(sys.argv[1]).write_text(HTML.replace("__DEMOS__",dump(DEMOS)).replace("__DATA__",dump(payload(cfg.DATA))))
