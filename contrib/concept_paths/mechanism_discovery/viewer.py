"""Build a portable, network-free viewer for the archived samples."""
import json
import sys
from pathlib import Path
import discovery as cfg
import isolate as iso
import challenge as ch
from analyze_isolation import joined, LABELS
from analyze_followup import CANDIDATES

TITLES = ("Bus service","Learning hints","Verified reviews","Court reservations",
          "Gallery previews","Private call booths","Sorting waste","Editorial templates",
          "Market deliveries","Museum access","Water use","Anonymous voting",
          "Appliance repair","Park trail","Music samples","Meeting summaries",
          "River exhibition","City after midnight","Bread podcast","Living with rain",
          "Railway museum","Island investigation","Library attendance","Public square",
          "Community garden","Local radio","Household reuse","New students")


def payload():
    data = cfg.HERE/"data"
    rows = joined(data)
    tasks = []
    for t,title in zip(cfg.tasks(),TITLES,strict=True):
        k=t["id"]
        cues=[{**cfg.cues(t,d),**iso.cues(t,d)} for d in range(cfg.DRAWS[t["study"]])]
        tasks.append({**t,"title":title,"cues":cues,"rows":rows[k]})
    return dict(tasks=tasks,names=LABELS,candidates=CANDIDATES,
                pairs={**cfg.CONTRAST,**ch.OTHER,**iso.OTHER})


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Which idea came next? · Qwen3-4B</title>
<style>
:root{--ink:#19373e;--sea:#00695d;--muted:#4b6469;--sand:#f6f5ee;--line:#d5e1dc;--rust:#99502a}
*{box-sizing:border-box}body{background:#f7f8f5;color:var(--ink);margin:0;font:16px/1.48 system-ui,sans-serif}
main{max-width:1112px;padding:32px 24px 56px;margin:auto}header{border-top:4px solid var(--sea);padding:18px 0 12px}
.eyebrow,.over{font-size:12px;letter-spacing:1.4px;text-transform:uppercase;font-weight:750;color:var(--sea)}
h1{font:clamp(32px,5vw,49px)/1.18 Georgia,serif;letter-spacing:-.7px;margin:9px 0}
p{margin:0 0 8px}.intro,.small{color:var(--muted);font-size:14px}.intro{max-width:850px;font-size:16px}
nav,.controls,.opts,.step,article header{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
button,select{line-height:1.25;font:inherit;font-size:14px;border:1px solid #b7ccc6;padding:9px 12px;border-radius:5px;background:#fff;color:var(--ink);cursor:pointer;max-width:100%}
button:hover,button[aria-pressed=true]{background:var(--sea);color:white;border-color:var(--sea)}
:focus-visible{outline:3px solid #d28237;outline-offset:2px}nav{margin:6px 0 19px}
.controls{padding:15px;border:1px solid var(--line);background:#eef3ef;border-radius:8px;align-items:flex-end;gap:14px}
label{display:flex;gap:5px;flex-direction:column;font-size:12px;font-weight:650;color:var(--muted);min-width:0}
.controls select{min-height:40px;font-weight:550}label[hidden]{display:none}#problem{min-width:216px}#start{width:215px}
.step{margin-left:auto;gap:6px}.step button{padding:10px 14px}#draw{width:74px}
.context{padding:18px 0 12px;border-bottom:1px solid var(--line)}h2{font:23px/1.35 Georgia,serif;margin:5px 0 9px}
#anchors{font-weight:650;color:var(--sea);font-size:15px}.opts{justify-content:space-between;margin:12px 0}
.opts label{flex-direction:row;font-size:14px;align-items:center;cursor:pointer}input{accent-color:var(--sea);width:16px;height:16px}
#grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
article {display:flex;flex-direction:column;border:1px solid var(--line);border-top:3px solid #aabdb8;background:white;border-radius:6px;padding:15px 17px}
article.primary{border-top-color:var(--sea)}article header{border:0;padding:0 0 9px;justify-content:space-between}
h3{font-size:15px;color:var(--sea);margin:0}.answer{white-space:pre-wrap;overflow-wrap:anywhere;flex-grow:1;font-size:16px}
.tag{font-size:12px;font-weight:650;letter-spacing:.2px;background:#e4f2eb;color:#155c50;padding:3px 7px;border-radius:3px}
.tag.weak{background:#f9ecdd;color:#8f461c}.tag.plain{background:#eef1f0;color:#496268}
.read{color:var(--muted);font-size:13px;padding:7px 0}.read b{color:var(--ink)}
details{font-size:13px;border-top:1px solid var(--line);padding-top:8px;color:var(--muted)}summary{cursor:pointer;font-weight:600}
details p{margin:7px 0 0;white-space:pre-wrap}.explain{margin-top:18px;font-size:14px}.hide .tag,.hide .read{display:none}
footer{padding-top:18px;font-size:13px;color:var(--muted)}button:disabled{opacity:.5;cursor:default}
@media(max-width:720px){main{padding:16px 14px 35px}#grid{grid-template-columns:1fr}.controls{gap:12px}.step{margin-left:0}
h2{font-size:21px}.controls label:first-child{width:100%}#problem{min-width:0}nav button{font-size:13px;padding:8px}#start{width:100%}}
</style></head>
<body><main>
<header><div class="eyebrow">LLM paradox dynamics &nbsp; / &nbsp; Qwen3-4B &nbsp; / &nbsp; 3,712 proposals</div>
<h1>Which idea came next?</h1><p class="intro">Compare final answers from the same question and random draw. See how a single word changes a proposed cause, or how far an idea travels from a given starting point.</p></header>
<nav aria-label="Worked examples">
<button data-demo="notes,_,19">Less discussion</button><button data-demo="gallery,_,7">Identical answers</button>
<button data-demo="reviews,_,13">A heat counterexample</button><button data-demo="island,a,2">Leaving fresh water</button>
<button data-demo="library,b,3">A familiar destination</button><button data-demo="island,b,3">A failed jump</button>
</nav>
<div class="controls">
<label>Question<select id="problem"></select></label>
<label id="startWrap">Current idea<select id="start"></select></label>
<label>Draw<select id="draw"></select></label>
<div class="step"><button id="prev" aria-label="Previous draw">←</button><button id="next" aria-label="Next draw">→</button></div></div>
<section class="context" aria-live="polite"><div class="over" id="kind"></div><h2 id="question"></h2><p id="anchors"></p><p class="small" id="hint"></p></section>
<div class="opts"><span id="counter" class="small"></span><label><input id="show" type="checkbox" checked>Show the reader’s judgments</label></div>
<div id="grid"></div>
<details class="explain"><summary>How to read these comparisons</summary>
<p>One AI reader grouped shuffled answers without the treatment key. A weak link cannot earn a discovery. Follow-up draws 9–32 on three causal questions screen selected candidate mentions only. A narrow match uses a more specific definition. The display preserves original packet labels, including the borderline judgment for meeting summaries at heat 1.1, draw 29.</p>
<p>A useful jump leaves the assigned theme with a clear, relevant idea. A third topic is outside both themes. The unanchored proposal is shared by the two starts. A jump can revisit a familiar topic. A visible intrusion from a random cue disqualifies it.</p>
<p>The cue lasts for 40 intermediate tokens and is removed before the answer. At 8× the model amplifies the difference between two contexts. Heating affects the intermediate phase only. All answers use temperature 1.1. Open any card to inspect the precise cue. Raw generated punctuation and formatting are preserved.</p></details>
<footer>19 December 2026 &nbsp; / &nbsp; Local RTX 5000 Ada &nbsp; / &nbsp; All texts are embedded and available offline.</footer>
</main><script>
const db=__DATA__;
const $=id=>document.getElementById(id), el=(kind,txt,cl='')=>{const e=document.createElement(kind);e.className=cl;e.textContent=txt;return e};
const tasks=Object.fromEntries(db.tasks.map(t=>[t.id,t]));
for(const [key,title] of [['cause','Causal mechanisms'],['topic','Topic changes']]){
 const o=document.createElement('optgroup');o.label=title;
 for(const t of db.tasks.filter(t=>t.study===key))o.append(new Option(t.title,t.id));$('problem').append(o)
}
const order=['p8','rb8','pw8','r8','p','rb','pw','r','heat','hot','base','ask','odd','plain','odd8','external','plain8','reverse','fresh'];
function choose(id,s='_',d=1){
 const t=tasks[id],topic=t.study==='topic';$('problem').value=id;
 $('startWrap').hidden=!topic;$('start').replaceChildren();
 for(const st of topic?['a','b']:['_'])$('start').add(new Option(topic?t[st]:'Shared start',st));
 $('start').value=topic&&s==='_'?'a':s;$('draw').replaceChildren();
 const max=1+Math.max(...t.rows.map(r=>r.draw));
 for(let i=1;i<=max;i++)$('draw').add(new Option(i,i));$('draw').value=String(d);display()
}
function classify(t,r){
 if(t.study==='topic'){
  const status=r.leakage?'Cue intrusion':!r.valid?'Unclear':r.arm==='fresh'?'Unanchored':r.code===r.start?'Same theme':['a','b'].includes(r.code)?'Other start':'Third topic';
  return [status,r.name,!r.valid?'weak':status==='Same theme'||r.arm==='fresh'?'plain':'']
 }
 if(r.draw>=8){
  const hits=Object.keys(db.candidates).filter(c=>r.marks.includes(c)).map(c=>db.candidates[c]+(r.narrow.includes(c)?' (narrow)':' (broad)'));
  return [hits.length?'Candidate mentioned':'No candidate',hits.join(' · ')||'No selected idea identified',hits.length?'':'plain']
 }
 return [r.valid?'Sensible link':r.code==='x'?'No clear link':'Weak link',r.name,r.valid?'':'weak']
}
function method(t,r){
 const a=r.arm, cue=t.cues[t.study==='topic'?r.draw:0], pair=db.pairs[a];
 if(pair)return 'Amplified\n'+cue[pair[0]].trim()+'\n\nReference\n'+cue[pair[1]].trim();
 if(cue[a])return cue[a].trim();
 if(a==='fresh')return 'Native opening only. No assigned theme or inserted text.';
 return 'No insertion. Intermediate temperature '+({base:'0.6',heat:'1.1',hot:'1.5'})[a]+'.'
}
function display(){
 const t=tasks[$('problem').value],s=$('start').value,d=Number($('draw').value)-1,topic=t.study==='topic';
 const rows=t.rows.filter(r=>r.draw===d&&(r.start===s||r.arm==='fresh')).sort((a,b)=>order.indexOf(a.arm)-order.indexOf(b.arm));
 $('kind').textContent=topic?'Topic change':d<8?'Causal discovery':'Selected mechanism follow-up';
 $('question').textContent=t.question;
 $('anchors').textContent=topic?'Started with '+t[s]+'  ·  Other possible start: '+t[s==='a'?'b':'a']:'';
 $('hint').textContent=topic?'One concrete idea and a reason. The final card shows the unanchored comparison.':d<8?'One specific causal chain. A sensible link can also appear under other settings.':'Only the selected candidate ideas were checked here. A non-match can still be a good explanation.';
 $('counter').textContent=rows.length+' settings  ·  Draw '+(d+1)+' of '+$('draw').options.length;
 for(const b of document.querySelectorAll('[data-demo]'))b.setAttribute('aria-pressed',String(b.dataset.demo===[t.id,s,d+1].join(',')));
 $('grid').replaceChildren();$('grid').classList.toggle('hide',!$('show').checked);
 for(const r of rows){
  const card=el('article','',''+(r.arm.endsWith('8')&&!['odd8','plain8'].includes(r.arm)?'primary':''));
  card.dataset.arm=r.arm;const h=el('header',''),[tag,desc,col]=classify(t,r);
  h.append(el('h3',db.names[r.arm]),el('span',tag,'tag '+col));
  const det=el('details','');det.append(el('summary','View intervention'+(r.stop==='budget'?' · token cap reached':'')),el('p',method(t,r)));
  card.append(h,el('p',r.text,'answer'),el('div',desc,'read'),det);$('grid').append(card)
 }
}
for(const b of document.querySelectorAll('[data-demo]'))b.onclick=()=>{const [k,s,d]=b.dataset.demo.split(',');choose(k,s,+d)};
$('problem').onchange=()=>choose($('problem').value);$('draw').onchange=$('start').onchange=display;
$('show').onchange=()=>$('grid').classList.toggle('hide',!$('show').checked);
for(const [key,step] of [['prev',-1],['next',1]])$(key).onclick=()=>{const z=$('draw');z.selectedIndex=(z.selectedIndex+step+z.length)%z.length;display()};
choose('notes','_',19);
</script></body></html>"""

if __name__=="__main__":
    body=json.dumps(payload(),ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    Path(sys.argv[1]).write_text(HTML.replace("__DATA__",body))
