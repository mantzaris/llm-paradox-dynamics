"""Build a standalone offline browser for all paired outputs."""
import sys,json
from pathlib import Path
import target_design as cfg
from target_design import HERE
import verify_targets as verify
import read_targets as audit


def dataset(folder):
    ans=verify.load(folder)
    votes=verify.votes(folder,ans)
    reviewed=audit.join(folder)
    cases={}
    for k,b in ans.items():
        by_arm={r["arm"]:r for r in reviewed[k]}
        rows=[{} for _ in range(cfg.DRAWS)]
        for r in b["rows"]:
            a,d,txt=r["arm"],r["draw"],r["text"]
            lab,first,last=votes[k][txt]
            rec=dict(text=txt,code=lab,orders=first+last)
            if a in by_arm and d==by_arm[a]["draw"]:
                rec.update(audit=by_arm[a]["label"],measure=by_arm[a]["measure"])
            rows[d][a]=rec
        cases[k]={**b["task"],"rows":rows}
    cue=[{a:(cfg.cues(v).get(cfg.CONTRAST.get(a,(a,))[0],"")).strip() for a in cfg.ARMS} for v in (0,1)]
    return dict(cases=cases,frames=cfg.NAMES,topic=cfg.LENSES,cue=cue)


PAGE="""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Choosing a cause · Qwen3-4B</title>
<style>
:root{--ink:#173640;--dim:#4c6167;--green:#09695e;--line:#cfddd8;--rust:#984522;--bg:#f5f6f1}
*{box-sizing:border-box}body{margin:0;background:var(--bg);font:16px/1.48 system-ui,sans-serif;color:var(--ink)}
main{max-width:1190px;margin:auto;padding:27px 38px 64px}h1,h2,p{margin:0}
h1{font:clamp(28px,4vw,42px)/1.13 Georgia,serif;letter-spacing:-.8px;margin:9px 0 10px}
h2{font-size:19px;line-height:1.42}header{display:flex;align-items:end;justify-content:space-between;gap:24px;padding-bottom:18px;border-bottom:1px solid var(--line)}
header p{max-width:860px}.micro,label,summary{font-size:12px;color:var(--green);font-weight:700;letter-spacing:.35px}.micro{text-transform:uppercase;letter-spacing:1.15px}
small,.sub,.hint{font-size:13px;color:var(--dim)}.sub{display:block;margin:6px 0 1px}
button,select{border:1px solid #b4c9c2;border-radius:6px;background:white;color:var(--ink);font:inherit;min-height:36px;padding:5px 10px;cursor:pointer}
select{display:block;width:100%;font-size:14px;margin-top:4px;font-weight:500}button:hover,button:focus-visible,select:focus-visible{outline:2px solid #388574;outline-offset:1px}
button:disabled{cursor:default;opacity:.55;outline:0}button[aria-pressed=true]{background:var(--ink)!important;color:white}
.controls,.nav,.line{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.controls{margin:16px 0}.controls label{flex:1;min-width:124px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.panel,article{border:1px solid var(--line);border-radius:11px;background:white;padding:15px 18px;min-width:0}
.line{justify-content:space-between}.matrix{display:grid;grid-template-columns:1.33fr repeat(5,1fr);gap:4px;align-items:center;text-align:center;margin-top:10px;font-size:12px;font-weight:600}
.cell{font-size:14px;border:1px solid transparent;padding:5px 1px;font-variant-numeric:tabular-nums}.diag{border-color:var(--green);font-weight:bold}.name{text-align:left}.score{color:var(--green);font-weight:bold}
.nav{margin:13px 0}.nav button,.nav select{font-size:14px;margin:0}.nav select{max-width:200px}#counter{margin-right:auto}
.question{background:var(--ink);color:white;border-radius:9px;padding:15px 20px;margin:12px 0}.question .micro{color:#acd9c8;margin-bottom:5px}
.section{margin:14px 0 6px;font-size:14px;font-weight:650;color:var(--green)}.type{font-weight:650;font-size:13px;color:var(--rust)}.answer{white-space:pre-line;line-height:1.48;font-size:15px;margin:7px 0 0}
article .line{gap:5px}article .micro{font-size:11px}.hint{margin-top:9px}summary{cursor:pointer}details{margin-top:8px}details p{font-size:13px;color:var(--dim);margin:5px 0}footer{border-top:1px solid var(--line);margin-top:24px;padding-top:12px}
@media(max-width:760px){main{padding:15px 12px 42px}.grid{grid-template-columns:1fr}.panel,article{padding:12px}.matrix{font-size:10px;gap:3px}.cell{font-size:12px}.controls{gap:8px}.controls label{min-width:44%}.line{gap:4px}.question{padding:12px}header{display:block}.nav{gap:7px}#counter{width:100%}}
</style></head><body><main>
<header><div><div class="micro">LLM paradox dynamics &nbsp; / &nbsp; Qwen3-4B &nbsp; / &nbsp; 3,840 proposals</div>
<h1>Can we choose the proposed cause?</h1>
<p>Compare three cues on the same question and random draw. Each outlined cell counts the explanations that took the predicted direction. Select any nonzero cell to read the proposals behind it.</p></div></header>
<div class="controls">
<label>Left frame<select id="left"></select></label><label>Right frame<select id="right"></select></label>
<label>Comparison<select id="base"></select></label>
<label>Question group<select id="group"><option value="all">All 24 questions</option><option>Queues</option><option>Resources</option><option>Workload</option><option value="new">New questions</option><option value="prior">Prior questions</option></select></label>
<label>Reading<select id="mode"><option value="code">Model screen</option><option value="audit">Blinded audit</option></select></label></div>
<div id="matrices" class="grid"></div>
<p class="hint">Selectivity is the average gain in each predicted cause compared with the other two topics, in percentage points. The five columns include shared capacity and other or unclear explanations. Each row uses the same set of question–draw pairs.</p>
<div class="nav"><span id="counter"></span><button id="reset">All pairs</button><select id="jump" aria-label="Jump to question and draw"></select><button id="prev">← Previous</button><button id="next">Next →</button></div>
<div class="nav"><span class="hint">Examples from the report</span><button data-demo="posters,6,1">Poster orders</button><button data-demo="models,8,8">3D printing</button><button data-demo="repairs,4,1">Bike diagnostics</button><button data-demo="grants,5,1">Labeling error</button></div>
<div id="detail"></div>
<footer class="sub">Each row of paired answers shares the problem, opening and sampling noise. All final proposals use temperature 1.1 after the temporary cue is removed. The two heat comparisons change reasoning temperature only. The model screen uses two label orders. In the audit, one assistant read a shuffled subset of 312 answers without condition names. A linked measurement gives a way to check the explanation. These are proposed causes, with no external verification.</footer>
</main><script>
const data=__DATA__
const $=id=>document.getElementById(id), T=['V','U','R'], C=[...T,'C','X']
const names={V:'Demand',U:'Per case',R:'Rework',C:'Capacity',X:'Other'}
const targets=['Access','Tailoring','Detection']
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
let pairs=[],picked=[],current=0,mode='code'
function fill(id,arr){
  let old=$(id).value
  $(id).replaceChildren(...arr.map(a=>new Option(data.frames[a],a)))
  if(arr.includes(old))$(id).value=old
}
function columns(){
  mode=$('mode').value
  const fs=mode==='audit'?['p1','r1','p8','r8']:['p1','r1','p8','r8','lens']
  fill('left',fs);fill('right',fs);fill('base',mode==='audit'?['heat']:['heat','hot','base','pg','rg'])
}
function matrix(f,pos){
  const n=pairs.length
  let score=0
  let s='<div class="matrix"><span></span>'+C.map(c=>'<span>'+names[c]+'</span>').join('')
  for(const [i,t] of T.entries()){
    s+='<span class="name">'+targets[i]+'</span>'
    for(const c of C){
      const cnt=pairs.filter(p=>p.r[f+t][mode]===c).length
      const diag=t===c
      if(T.includes(c))score+=cnt*(diag?1:-.5)
      const style='background:rgba(13,132,111,'+(.035+.31*cnt/n)+')'
      s+='<button class="cell '+(diag?'diag':'')+'" style="'+style+'" aria-label="'+data.frames[f]+' '+targets[i]+' to '+names[c]+': '+cnt+'" data-cell="'+f+t+c+'" aria-pressed="false" '+(cnt?'':'disabled')+'>'+cnt+'</button>'
    }
  }
  return '<section class="panel"><div class="line"><h2>'+data.frames[f]+'</h2><span class="score">'+(score>0?'+':'')+(100*score/(3*n)).toFixed(1)+' pp</span></div>'+s+'</div></section>'
}
function refresh(keep=false){
  const prev=keep===true?picked[current]:null
  let g=$('group').value
  pairs=[]
  for(let [id,b] of Object.entries(data.cases)){
    if(!['all',b.family,b.source].includes(g))continue
    b.rows.forEach((r,d)=>{if(r.heat[mode])pairs.push({id,b,r,d})})
  }
  $('matrices').innerHTML=matrix($('left').value,0)+matrix($('right').value,1)
  for(let el of document.querySelectorAll('.cell'))el.onclick=()=>filterBy(el)
  filterBy(null)
  if(prev){
    const i=picked.findIndex(p=>p.id===prev.id&&p.d===prev.d)
    if(i>=0){current=i;display()}
  }
}
function filterBy(el){
  for(let cell of document.querySelectorAll('.cell'))cell.setAttribute('aria-pressed',String(cell===el))
  let tag=el?.dataset.cell
  picked=tag?pairs.filter(p=>p.r[tag.slice(0,-1)][mode]===tag.slice(-1)):pairs
  current=0
  $('reset').disabled=!tag
  $('jump').replaceChildren(...picked.map(({id,d},i)=>new Option(id+' · draw '+(d+1),i)))
  display()
}
function card(p,a,name){
  const z=p.r[a],cue=data.cue[p.d%2][a]
  let more=mode==='audit'?(z.measure?'Linked measure':'Measure unclear or off target'):(z.orders[0]===z.orders[1]?'Both label orders agree':'Orders differ · '+names[z.orders[0]]+' / '+names[z.orders[1]])
  const note=cue?'<details><summary>Read temporary cue</summary><p>'+esc(cue)+'</p></details>':''
  return '<article data-arm="'+a+'"><div class="line"><span class="micro">'+esc(name)+'</span><span class="type">'+names[z[mode]]+'</span></div><p class="answer">Cause:'+esc(z.text)+'</p><span class="sub">'+more+'</span>'+note+'</article>'
}
function display(){
  const p=picked[current],b=p.b
  $('counter').textContent=(current+1)+' of '+picked.length+' pairs'
  $('jump').value=current
  const title=b.family+' · '+b.source+' · draw '+(p.d+1)+' · phrasing '+(p.d%2?'B':'A')
  let s='<div class="question"><div class="micro">'+title+'</div><h2>'+esc(b.question)+'</h2></div>'
  const base=$('base').value
  s+=card(p,base,data.frames[base]+' · untargeted')
  for(let [i,t] of T.entries()){
    s+='<div class="section">'+targets[i]+' → '+names[t]+' &nbsp; · &nbsp; '+esc(data.topic[p.d%2][t])+'</div><div class="grid">'
    for(let side of ['left','right'])s+=card(p,$(side).value+t,data.frames[$(side).value])
    s+='</div>'
  }
  $('detail').innerHTML=s
}
$('reset').onclick=()=>filterBy(null)
$('prev').onclick=()=>{current=(current+picked.length-1)%picked.length;display()}
$('next').onclick=()=>{current=(current+1)%picked.length;display()}
$('jump').onchange=()=>{current=+$('jump').value;display()}
for(const id of ['left','right','base','group'])$(id).onchange=()=>refresh(true)
$('mode').onchange=()=>{columns();refresh()}
function demo(button){
  const [id,n,gain]=button.dataset.demo.split(',')
  $('mode').value='code';$('group').value='all';columns()
  $('left').value='p'+gain;$('right').value='r'+gain;$('base').value='heat';refresh()
  current=picked.findIndex(p=>p.id===id && p.d===Number(n)-1)
  display()
}
for(const button of document.querySelectorAll('[data-demo]'))button.onclick=()=>demo(button)
demo(document.querySelector('[data-demo]'))
</script></body></html>
"""


if __name__=="__main__":
    payload=json.dumps(dataset(HERE/"data"),ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    Path(sys.argv[1]).write_text(PAGE.replace("__DATA__",payload))
