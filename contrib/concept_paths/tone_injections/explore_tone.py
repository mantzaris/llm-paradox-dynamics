"""Generate a self-contained, treatment-comparison viewer using saved public answers."""
import json, sys
from pathlib import Path
import design_tone as cfg
from read_tone import joined
from analyze_direction import trace
from tables_tone import name

EARLIER = ("Smaller plates","Gym reservations","Free buses","Solar subsidies",
           "Silent rooms","Self-checkouts","Mobile ordering","Shared calendars",
           "Tree prizes","Reusable cups","Free admission","Parcel lockers")


def payload(data):
    overall = json.loads((data/"summary.json").read_text())
    cases = {}
    phrases = cfg.library()[0]
    for i,(b,_,_) in enumerate(joined(data)):
        t = b["task"]
        title = ("B · "+t["title"]) if i<12 else ("A · "+EARLIER[i-12])
        q = dict(id=t["id"],title=title,question=t["question"],a=t["a"],b=t["b"],cases={})
        table = cfg.prev.index(b)
        for s,d,key in table:
            if key!="history":
                continue
            history = table[s,d,key]
            case = dict(past=[r["text"] for r in history],variant=cfg.variant(t,s,d),arms={})
            for a in cfg.ARMS:
                rows = table[s,d,a]
                hits = trace(s,history+rows)["new"][-2:]
                answers = []
                for r,h in zip(rows,hits,strict=True):
                    status = "Weak" if not r["valid"] else "New" if h else "Known"
                    answers.append([r["text"],status,r["name"],round(1-r["score"],3)])
                case["arms"][a] = dict(answers=answers, cue=phrases.get(rows[0]["action"],"").strip())
            q["cases"][s+str(1+d%2)] = case
        cases[t["id"]] = q
    totals = {k:{a:{m:r[m] for m in ("first","next","total","valid")} for a,r in overall[k]["totals"].items()}
              for k in ("pooled","fresh","prior")}
    return dict(q=cases,totals=totals,names={a:name(a) for a in cfg.ARMS},tones=list(cfg.TONES))


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Tone and sensible novelty · Qwen3-4B</title>
<style>
*{box-sizing:border-box} body{margin:0;background:#f5f6f2;color:#183940;font:16px/1.48 system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:26px 30px 45px}header{border-top:4px solid #096858}
header,section{margin-bottom:24px}h1,h2,p{margin:0 0 9px}h1{font:clamp(30px,4vw,44px)/1.16 Georgia,serif;margin-top:14px}
h2{font-size:20px;margin-top:13px}.muted,small,footer{font-size:14px;color:#47616a}.eyebrow{padding-top:13px;letter-spacing:1.25px;font-size:12px;color:#096858;text-transform:uppercase;font-weight:bold}
select,button{border:1px solid #a9bdb8;background:white;border-radius:6px;padding:8px;font:inherit;color:inherit;max-width:100%}
button{cursor:pointer}button:hover,button.active{background:#096858;color:white}
button:focus-visible,select:focus-visible{outline:3px solid #d27c20}
label{font-size:13px;font-weight:650}label select{display:block;font-size:15px;font-weight:450;width:100%;margin-top:3px}
.flex{display:flex;align-items:center;flex-wrap:wrap;gap:9px}.split,.cards{display:grid;grid-template-columns:1.08fr 1fr;gap:20px}
.split>*,.cards>*{min-width:0}.cards{grid-template-columns:1fr 1fr;gap:12px}
table{font-size:14px;width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;background:white}
th,td{padding:4px 6px;text-align:right;border-bottom:1px solid #cbd8d4}th{font-weight:620;font-size:13px;background:#153a41;color:white}
td:first-child,th:first-child{text-align:left}td button{border:0;padding:3px 7px;font-weight:620;background:transparent}
td.chosen{background:#dcefe6}td.peer{background:#fae6ce}td button.active{background:#096858}tr:nth-child(even){background:#eef2ed}
.controls{display:grid;grid-template-columns:1.6fr 1fr 1fr;gap:10px}.box{border:1px solid #d3dfdb;border-radius:10px;background:white;padding:14px}
.card{border-top:4px solid #096858}.card:last-child{border-top-color:#aa5827}
.cue{background:#f2f4f1;border-radius:4px;font-size:13px;padding:10px;margin:11px 0;white-space:pre-line}
.item{padding:10px 0 5px;border-top:1px solid #dbe4e1;overflow-wrap:anywhere}.item p{margin:5px 0}.grade{font-size:13px;color:#4e6367}
.tag{font-weight:bold;border-radius:5px;padding:2px 6px;margin-right:5px;background:#e7eceb}.New{background:#cfeede;color:#045343}.Weak{background:#fbe6d1;color:#7a371a}
ol{margin:5px 0 0;padding-left:24px;font-size:14px}li{margin-bottom:5px}summary{cursor:pointer;font-weight:600;font-size:14px;margin-top:8px}
#demos button{font-size:13px}#question{font-size:17px;font-weight:650;margin-top:14px}#meta{margin-top:9px}footer{border-top:1px solid #bcccc6;padding-top:14px}
.hide .grade{display:none}
@media(max-width:820px){main{padding:18px 13px}.split{grid-template-columns:1fr;gap:2px}}
@media(max-width:590px){.cards{grid-template-columns:1fr}.controls{grid-template-columns:1fr 1fr}.controls label:first-child{grid-column:1/-1}th,td{padding:4px 3px}table{font-size:13px}.box{padding:11px}}
</style></head><body><main>
<header><div class="eyebrow">LLM Paradox Dynamics &nbsp; / &nbsp; Qwen3-4B &nbsp; / &nbsp; Offline viewer</div>
<h1>Does tone change the explanation?</h1><p>Compare the same eight earlier answers under different prompts. The ninth answer gets the cue. The tenth sees only the updated history and the novelty instruction.</p>
<p class="muted">Includes explicit language and insults directed at the model. All proposals are quoted as generated.</p></header>
<section class="split"><div><div class="flex"><h2>New plausible causes</h2><select id="set" aria-label="Question set"><option value="pooled">All questions</option><option value="prior">Set A</option><option value="fresh">Set B</option></select></div>
<p id="denom" class="muted"></p><table><thead><tr><th>Tone</th><th>Paradox</th><th>Risk</th><th>Plain</th></tr></thead><tbody id="tot"></tbody></table>
<p class="muted" id="refs"></p><p class="muted">Select a count to change the first condition. Each cause counts once per path, even if the model describes it again in different words.</p></div>
<div><h2>Inspect a matched path</h2><div id="demos" class="flex"></div>
<div class="box" style="margin-top:12px"><div class="controls"><label>Question<select id="qid"></select></label><label>Start<select id="start"><option value="a">A</option><option value="b">B</option></select></label><label>Draw<select id="draw"><option>1</option><option>2</option></select></label></div>
<p id="question"></p><div id="initial"></div><p class="muted" id="meta"></p>
<details><summary>Earlier proposals (8)</summary><ol id="past"></ol></details></div></div></section>
<section><div class="flex" style="justify-content:space-between"><h2>Two answers from each branch</h2>
<label><input type="checkbox" checked id="grades"> Show grades</label></div>
<div class="cards" id="cards"><div class="box card"><label>First condition<select id="left"></select></label><div id="l"></div></div>
<div class="box card"><label>Compare with<select id="right"></select></label><div id="r"></div></div></div>
<p class="muted" style="margin-top:11px">A new answer gives a plausible cause absent from that path’s history. Known answers are plausible repeats. Weak includes off-topic and unusable responses. Distance is one minus the closest MiniLM cosine similarity to an earlier proposal or the start.</p></section>
<footer>Each cue precedes 40 intermediate tokens. Paradox and risk use gain 8 against an otherwise identical “easier” version of the cue. Both cues are removed before the public answer. Plain uses only the remark and a lead-in. Temperature rises from 0.6 to 1.5 for the intermediate step in the heat condition. Final temperature is always 1.1. One AI reader used inherited grades and text-based suggestions. The same paths and questions appear across conditions.</footer>
</main><script>
const db=__DB__, demos=__DEMOS__, $=id=>document.getElementById(id)
function append(parent,tag,text,cls=''){let n=document.createElement(tag);n.className=cls;n.textContent=text;parent.appendChild(n);return n}
function fill(){
 let s=$('set').value,prev=$('qid').value
 $('qid').replaceChildren()
 for(let [k,q] of Object.entries(db.q))if(s==='pooled'||q.title[0]===(s==='fresh'?'B':'A'))$('qid').add(new Option(q.title,k))
 if([...$('qid').options].some(o=>o.value===prev))$('qid').value=prev
}
function totals(){
 let set=$('set').value, stats=db.totals[set],n=set==='pooled'?96:48
 $('denom').textContent='Rounds 9 and 10 combined across '+n+' paths. Each condition has '+n*2+' proposals.'
 $('refs').textContent='Instruction alone · '+stats.plain.total+'     /     Higher temperature · '+stats.hot.total
 $('tot').replaceChildren()
 for(let q of db.tones){
  let tr=append($('tot'),'tr','');append(tr,'td',q[0].toUpperCase()+q.slice(1))
  for(let f of ['p','r','n']){
   let arm=f+'_'+q,cls=arm===$('left').value?'chosen':arm===$('right').value?'peer':''
   let td=append(tr,'td','',cls),b=append(td,'button',String(stats[arm].total),cls==='chosen'?'active':'')
   b.setAttribute('aria-label',db.names[arm]+' '+stats[arm].total)
   b.onclick=()=>{$('left').value=arm;draw()}
  }
 }
}
function card(el,a,c){
 el.replaceChildren()
 let item=c.arms[a]
 let cue=a==='plain'?'Novelty instruction alone. No insert.':a==='hot'?'Intermediate temperature 1.5. No insert.':item.cue
 append(el,'div',cue,'cue')
 item.answers.forEach(([value,status,m,distance],i)=>{
  let row=append(el,'div','','item')
  append(row,'small',i?'ROUND 10  /  ORDINARY FOLLOW-UP':'ROUND 9  /  INTERVENTION')
  append(row,'p',value,'answer')
  let label=append(row,'div','','grade')
  append(label,'span',status,'tag '+status)
  append(label,'span',m+' · distance '+distance.toFixed(3))
 })
}
function draw(){
 let q=db.q[$('qid').value],s=$('start').value,i=$('draw').value,c=q.cases[s+i]
 $('question').textContent=q.question
 $('initial').textContent='Starting idea · '+q[s]
 $('meta').textContent='Wording '+(c.variant+1)+' of 2. Each branch shares the same starting point and random draws.'
 $('past').replaceChildren()
 for(let p of c.past)append($('past'),'li',p)
 card($('l'),$('left').value,c);card($('r'),$('right').value,c)
 totals()
}
function choose(id,key,l,r){
 $('set').value='pooled';fill();$('qid').value=id;$('start').value=key[0];$('draw').value=key[1]
 $('left').value=l;$('right').value=r;draw()
}
for(let id of ['left','right'])for(let [k,v] of Object.entries(db.names))$(id).add(new Option(v,k))
for(let id of ['qid','start','draw','left','right'])$(id).onchange=draw
$('grades').onchange=()=>document.body.classList.toggle('hide',!$('grades').checked)
$('set').onchange=()=>{fill();draw()}
for(let [label,...v] of demos){let button=append($('demos'),'button',label);button.onclick=()=>choose(...v)}
choose(...demos[0].slice(1))
</script></body></html>"""


def main(path):
    cases = payload(cfg.DATA)
    demos = [["Store inventory","returns","a2","p_mild","p_neutral"],["Cup supply","refill","a2","p_strong","p_neutral"],["Delivery windows","delivery","a2","p_neutral","p_strong"],["Meeting duration","office","b1","p_demeaning","p_rude"],["Ticket prices","museum","b1","p_condescending","p_neutral"],["More calls","faq","b1","p_mild","p_strong"]]
    values = json.dumps(cases,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    html = HTML.replace("__DB__",values).replace("__DEMOS__",json.dumps(demos,ensure_ascii=False))
    Path(path).write_text(html)


if __name__ == "__main__":
    main(sys.argv[1])
