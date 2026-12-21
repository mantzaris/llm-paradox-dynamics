"""Render the archived study narrative and tables. The prose and quotes describe this run only."""
import argparse
from pathlib import Path
import json,math,gzip,collections
from decimal import Decimal,ROUND_HALF_UP
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("output",type=Path)
args=parser.parse_args()
p=Path(__file__).resolve().parent/"data"
get=lambda name:json.loads((p/name).read_text())
s=get('summary.json')
x=get('matched/summary.json')
y=get('crossover/summary.json')
port=get('portfolio.json')
labels=s['labels']
def fmt(x,d=2):
    if x is None:return '—'
    return format(Decimal(str(round(x,10))).quantize(Decimal(1).scaleb(-d),rounding=ROUND_HALF_UP),'f').replace('-','−')
def interval(v):
    return f"{fmt(v[0])} [{fmt(v[1])}, {fmt(v[2])}]"
lines=[]
def write(t=""):lines.append(t)
def table(head,rows):
    write()
    write('| '+' | '.join(head)+' |')
    write('|'+'|'.join(['---']+['---:']*(len(head)-1))+'|')
    for row in rows:
        assert len(head)==len(row)
        write('| '+' | '.join(map(str,row))+' |')
    write()
def q(k,d,a):
    return next(r['text'] for r in json.load(gzip.open(p/'open'/(k+'.json.gz')))['rows'] if r['arm']==a and r['draw']==d-1)
def quote(k,d,a,span=None):
    t=q(k,d,a)
    if span is not None:
        assert span in t
        t=span
    return '“'+t+'”'
write("""# When a paradox changes the question

**Qwen3-4B · Local RTX 5000 Ada, 32 GB · 19 December 2026**

## The result in one example

A museum enlarges a route sign. The queue grows. All branches begin with the idea that visitors spend longer reading. On draw 2 the model supplied two different accounts of the bottleneck.
""")
write("- **Heat 1.1** — "+quote("queues",2,"hot","Larger signs may cause visitors to linger, slowing movement and increasing queues"))
write("- **Tension 8×** — "+quote("queues",2,"p8","Larger signs may draw more visitors to the entrance, increasing congestion."))
write("""
The first explanation changes the time each visitor spends at the entrance. The second changes the number of people arriving there. Counting arrivals and timing stops would distinguish them. That measurement suggestion is our interpretation. Qwen’s own proposed before-and-after comparison of queue length would leave the two explanations entangled.

**The cue sometimes changed the proposed cause, but sustained heat covered more distinct ideas overall.** Across eight problems read by meaning, the two tension settings together produced 11 task-specific ideas absent from both heated pools. The heated pools produced 33 absent from the tension settings. Another 23 appeared on both sides. Each side had 20 attempts per problem. These are finite-sample differences. There is no evidence here that temperature sampling could never reach those 11 ideas.

## What changed in this experiment

The previous strength study examined a thought as it appeared during a passage. Here the unit is a delivered idea or an executable three-part route. We ask how many different, intelligible approaches a fixed number of tries actually delivers. A model can briefly entertain another explanation and then offer the familiar one. These experiments use different prompts, so the comparison across studies is conceptual.

We adapted the ten-response design of [Zhang et al., NoveltyBench](https://novelty-bench.github.io/). We used [four curated data rows](https://huggingface.co/datasets/yimingzhang/novelty-bench/tree/8d78adfc3896716724c6d8a8ad202bc77b8e3dff), IDs 15–18, with an added one-sentence instruction. We wrote 16 more prompts, four each for unusual uses, imagined consequences, analogies and hypotheses with a distinguishing observation. The analogy prompts draw on the connection-making motivation in [CresOWLve](https://arxiv.org/abs/2604.03374). We left puzzles with a single keyed choice, such as [BRAINTEASER](https://aclanthology.org/2023.emnlp-main.885/), outside this design.

The collaborator also proposed generating new problems, testing multiple constructions by execution, and removing the conventional route. We built a separate symbolic simulator, informed by the execution principle of [Wang et al., CreativeBench](https://aclanthology.org/2026.findings-acl.1546/). All scores below belong to this local adaptation. The study compares interventions within one frozen model. It provides no architecture comparison or benchmark leaderboard result.

## What the model actually said

Each row below compares the same draw and task. Quoted passages are exact excerpts from final answers. The model was asked for one short sentence, although it sometimes supplied a second one.
""")
examples=[
("Station bell · 10",quote("bells",10,"hot","reduced atmospheric absorption due to higher humidity makes the bell's sound travel farther"),"4× · "+quote("bells",10,"p4","people staying near the station"),"The listener moves closer. Hold distance fixed to test this alternative."),
("Clean sock · 6",quote("sock",6,"hot","a makeshift bandage"),"4× · "+quote("sock",6,"p4","a makeshift diffuser by placing it over a flashlight to soften light"),"The same fabric scatters light. At 8× this draw went back to puppetry."),
("Monthly rain · 6",quote("rain",6,"hot","local wildlife to overhunt leftover food"),"4× · "+quote("rain",6,"p4","communities might overbuild drainage systems, diverting resources from other infrastructure"),"An opportunity cost of preparing for rain. The heat account has a weak causal link."),
("Paper clip · 2",quote("clip",2,"hot","hang lightweight items like keys or small tools"),"8× · "+quote("clip",2,"p8","metal fatigue from repeated tension, serving as a makeshift timer"),"An unusual idea at the edge of plausibility. A crude cycle indicator would require calibration."),
("Metal spoon · 8",quote("spoon",8,"hot","a prying tool to lift stubborn lids"),"4× · "+quote("spoon",8,"p4","focusing light to start a fire"),"All eight retained 4× answers used the same solar-concentration principle. The hot sample covered seven functions.")]
table(["Task and draw","Heat at 1.1","Tension","Interpretation"],examples)
write("""## Reading by function and proposed cause

The assistant reviewed 320 final answers with condition names and draw numbers hidden, then joined the codes to their treatments. An unusual use needed an intelligible practical function. We grouped suggestions by what the object does. Hypotheses needed a causal variable and an observation that could bear on it. We accepted indirect comparisons, so inclusion says little about the strength of the proposed test. We grouped changes of instrument or direction under the same causal variable. This is one assistant’s judgment. There was no independent human adjudication. The use review was planned before reading those answers. We added the hypothesis review after seeing very low embedding-based diversity.

Each cell gives **distinct meanings / retained attempts / meanings absent from ten independent heated answers**. The third numbers depend on which ten references happened to be sampled. Task-specific categories are counted separately across problems.""")
for family,heading in [('uses','Practical function'),('causes','Proposed cause')]:
    rows=[]
    for k,t in s['per_task'][family].items():
        rows.append([k.title()]+[f"{t[a]['count']} / {t[a]['linked']} / {t[a]['new']}" for a in ['hot','p4','p8']])
    rows.append(['**All four**']+['**'+' / '.join(str(round(s['objects' if family=='uses' else 'causes'][a][m]*4)) for m in ['count','linked','new'])+'**' for a in ['hot','p4','p8']])
    table([heading,'Heat 1.1','Tension 4×','Tension 8×'],rows)
write("""On the four use tasks each main condition contributed 33 retained answers. Their breadth differed substantially. At 8× the sock answers kept returning to a puppet. At 4× the spoon answers repeatedly described focusing sunlight. Small changes of language would exaggerate the number of different functions.

### Equal pools of twenty

We combined ten 4× and ten 8× draws and compared them to the two independent sets of ten heated draws. The following table lists every coded idea unique to the tension pool. The tension pool pairs the random draws across its two strengths, whereas the two heated sets use separate seeds. This can reduce the breadth of the pooled tension sample. The single-setting comparisons above use ten independent draws each.""")
table(["Problem","Only tension","Shared","Only heat","Tension-only categories"],
 [[k.title(),len(v['tension_only']),len(v['shared']),len(v['heat_only']),', '.join(z.replace('_',' ') for z in v['tension_only']) or '—'] for k,v in port['complement'].items()])
write("""### Would splitting a ten-answer budget help?

For each of the eight coded problems we tried all 252 ways to assign five draw positions to heat and the complementary five to one tension setting. The same draw index was used once. These are rearrangements of the archived answers. The reference pool was kept separate. Values are means per problem.""")
table(["Ten attempts","Retained","Distinct meanings","Outside heat pool","Difference in distinct vs heat, 95% interval"],
 [[name]+[fmt(port['macro'][a][m]) for m in ['linked','groups','new']]+[interval(port['paired'][a+'-hot']['groups']) if a!='hot' else '—'] for a,name in [('hot','Ten heat'),('p4','Ten 4×'),('p8','Ten 8×'),('mixed4','Five heat + five 4×'),('mixed8','Five heat + five 8×')]])
write("""The mixed sets added some specific ideas but reduced average breadth at the same budget. This is a retrospective check on eight selected problems, with one interpretation of category boundaries.

## All twenty open prompts

**Treat these as estimates of text diversity.** The local Qwen judge saw only the task and final answer with the labels reversed on a second pass. It accepted 2,995 of 3,000 answers, with just seven split decisions. Among 48 exclusions in the two separate readings it accepted 46. A high screen pass rate gives very little evidence of sensible content.

For each task and setting we grouped the retained answers by complete-link clustering of normalized MiniLM sentence embeddings at cosine similarity 0.75. Every pair inside a group must clear the cutoff. New means no member crossed that threshold with any of ten separately seeded heated answers to the same prompt. Gap is the mean cosine distance to the nearest of those answers, using all nonempty texts. Start is distance to the supplied initial idea. H measures the average sampled token entropy in bits during the intervention. A larger gap measures distance in wording and meaning combined.

The independent pool is never scored against itself. Scores are means per ten attempts on a problem. A setting’s two novelty columns can move differently if the same idea is repeated.""")
table(["Setting","Kept","Groups","New groups","Gap","Start","H, bits"],
 [[labels[a]]+[fmt(v[m],2 if m in ('linked','groups','new') else 3) for m in ('linked','groups','new','gap','start','H')] for a,v in s['open'].items()])
write("""### Differences by kind of prompt

Cells give groups / new groups per ten. Each family has just four prompts.""")
table(['Family','Heat 1.1','Benefit','Tension 4×','Tension 8×','Fitted mix'],
 [[k]+[fmt(v[a]['groups'])+' / '+fmt(v[a]['new']) for a in ['hot','easy','p4','p8','soft']] for k,v in s['families'].items()])
write("""### Paired differences

The entries compare the first condition with the second. Each 95% interval resamples 20 entire prompts together with their paired branches 10,000 times. Win, tie and loss counts refer to distinct groups. Intervals are descriptive, conditional on one set of draws and one reference pool. No multiple-comparison adjustment was made.""")
def diff_table(section,keys):
    tab=[]
    for key in keys:
        a,b=key.split('-')
        pair=s['paired'][section][key]
        tab.append([labels[a]+' minus '+labels[b],interval(pair['groups']),interval(pair['new']),' / '.join(map(str,pair['groups'][3:]))])
    table(['Comparison','Distinct difference','New difference','Wins / ties / losses'],tab)
diff_table('open',['p4-hot','p8-hot','p8-p4','p4-easy','p8-easy','p4-equal','soft-init','soft-hot'])
write("""The fitted mix produced more groups than its initialization. It was close to the no-cue condition and below sustained heat. The fitted vectors were optimized to induce copying. They are a control here and do not encode the task-specific contradiction. The entropy-matched control differed from 4× by a mean absolute 0.013 bits per step. Changing how probability is distributed can alter the responses even at nearly equal sampled entropy.

### Sensitivity to the definition of a group

Counts depend on the cosine threshold. A higher threshold splits more paraphrases. Each cell gives groups / new groups.""")
table(['Condition','0.65','0.75','0.85','No screening at 0.75','Both votes at 0.75'],
 [[labels[a]]+[fmt(s['open'][a]['groups'+suffix])+' / '+fmt(s['open'][a]['new'+suffix]) for suffix in ['65','','85','_all','_strict']] for a in ['hot','p4','p8','soft']])
write("""The museum queue is an instructive failure. At 0.75 all ten heated answers and all ten 8× answers each formed a single group. Reading them exposed a difference between slowing down the people already there and drawing more people in. In the other direction, multiple ways of describing the same sock puppet can look separate to the encoder.""")
write("""
## Does the shift survive a change in answer temperature?

In the main comparison, heat stayed active while the model wrote the answer. The tension cue ended before writing. In a follow-up, we kept each of the 40 sampled intermediate tokens fixed and sampled the delivered sentence at both temperatures. All conditions used the same ten independent hot references. The entries are means per ten answers on the same twenty prompts.""")
table(["Reasoning condition","Groups at 0.6","Groups at 1.1","New at 0.6","New at 1.1","Change in groups, 95% interval"],
 [[labels[a],fmt(x['cool'][a]['groups']),fmt(x['warm'][a]['groups']),fmt(x['cool'][a]['new']),fmt(x['warm'][a]['new']),interval(x['paired']['change'][a]['groups'])] for a in x['warm']])
write("""At the common 1.1 answer temperature, 8× produced 5.15 groups versus 5.25 for sustained heat. The paired difference was −0.10 [−0.90, 0.70]. Compared with the favorable cue at 1.1 it gained 1.05 [0.40, 1.75]. Compared with ordinary 0.6 reasoning followed by a warm answer it lost 0.20 [−1.20, 0.80]. The favorable cue itself appears to narrow exploration.

### Read the warmed answers by meaning

After seeing the rise at 8×, we shuffled and coded another 160 answers under 8× and no cue, both with an answer temperature of 1.1. This comparison uses the same eight tasks as the first reading, with the same definitions. Six repeated strings across readings received the same codes. These are sums across eight tasks, each with ten attempts, so categories on different tasks count separately.""")
warm=get("warm_review.json")
def warm_row(a,tag,ed,arm):
    val=warm["macro"][a]
    return [tag,sum(v[arm]["groups"] for k,v in x["per_task"][ed].items() if k in warm["per_task"])]+[round(val[m]*8) for m in ("linked","groups","new")]
table(["Condition","Text groups","Retained / 80","Meanings","New meanings"],
 [warm_row("original8","8× then 0.6","cool","p8"),warm_row("p8","8× then 1.1","warm","p8"),warm_row("base","No cue 0.6 then 1.1","warm","base"),warm_row("hot","Heat 1.1 throughout","warm","hot")])
write("""Warming the 8× answer raised the number of text groups by 12 but added just one distinct meaning in aggregate. The paired mean change in meanings per prompt was +0.125 [−0.375, 0.625]. In the queue example, the 8× answer on draw 2 retained the arrival-rate idea when warmed and now proposed counting visitors. The no-cue condition with warm answers also mentioned extra arrivals on draws 7 and 9. This is evidence that the explanation is reachable through other sampling settings.

**Numerical control.** The first crossover used ten answer rows per draw instead of the original fifteen. It replayed 156 out of 200 unchanged hot sequences exactly. We retained this run and repeated the crossover in the original layout, preserving the position of every heated control. All 1,200 unchanged sequences across six settings then matched the original token IDs including termination. Results above use the matched layout. In the smaller batch, heated answers after 4×, 8× and no cue yielded 4.65, 5.05 and 5.10 groups, respectively. The corresponding matched values were 4.55, 5.15 and 5.35. These checks share all the original tasks and intermediate passages.

## Can it build a different mechanism?

For 16 generated museum machines we varied which event must trigger which outcome, the couplings between stages, and the letters labeling the parts. Each input can drive two transfers. Each transfer can operate two finishers. Four inputs give 16 permitted triples. Removing the usual input leaves 12. We provided the same proposed design and reasoning passage before announcing the available inventory. The model selected one letter at a time from currently compatible parts. An independent function replayed every route and enumerated the permitted set.

A total of 4,800 selections were replayed, comprising 16 inventories × 15 settings × 10 draws × 2 availability conditions. The grammar guarantees admissible actions. This checks diversity inside a symbolic design space. It cannot demonstrate independent discovery of physical laws or an ability to handle arbitrary engineering tasks.

A route counts once per inventory even if sampled repeatedly. We exclude the exact customary route. New means absent from the independent ten hot samples for the same inventory and availability. Inputs and pairs count distinct first components and first two components among alternatives. All three counts distinct routes changing every part. Distance is the fraction of the three positions changed from the original route, averaged over all draws.""")
table(["Condition","Stock routes","Stock new","Blocked routes","Blocked new","Inputs","Pairs","All three","Distance"],
 [[labels[a],fmt(s["stock"][a]["groups"]),fmt(s["stock"][a]["new"])]+[fmt(v[m],3 if m=="gap" else 2) for m in ("groups","new","inputs","pairs","all_changed","gap")] for a,v in s['blocked'].items()])
write("""The final four columns apply to the blocked condition. Heat used 3.00 of the 12 routes per ten draws. The two tension settings used 1.63 and 1.69. All three conditions changed roughly 85% of the original components. Distance from the starting route and breadth across attempts are different properties. A model can move far and then take the same detour ten times.

With the usual route available, **ordinary risk at 8×** produced 2.44 alternative routes against 1.56 for heat. Its advantage of 0.88 [0.31, 1.44] was exploratory among many controls. With the usual input removed the contrast was −0.44 [−0.88, 0.06]. Ordinary risk deserves its own comparison in future work. The success-backfire wording had no consistent advantage over it.
""")
write(f"Uniform random sampling among enabled choices would average {fmt(15*(1-(15/16)**10))} nondefault routes in stock and {fmt(12*(1-(11/12)**10))} routes when blocked. The expectation is the number of eligible alternatives multiplied by one minus the probability of missing a particular route ten times. This is a scale reference for a grammar that already guarantees compatible choices.")
write("""
### Blocked inventory differences

The 95% intervals below resample 16 full inventories. The two availability conditions stay together at the inventory level. These inventory variants use the same underlying construction rules.""")
diff_table('blocked',['p4-hot','p8-hot','p8-p4','r8-hot','p8-r8','soft-init'])
write("""### Inspect one working design

In machine 01 a passing marble must raise a flag. The proposed input is an air pump. Once removed, both main tension conditions chose a light gate → rotor → drop weight eight times and a magnet → relay → turn cam twice. The heat sample used five routes. It also explored a magnet → spool → turn cam, a light gate → relay → turn cam, and a magnet → relay → trip latch. All five heated routes still relied on just two input types. This is why we show how many inputs and complete paths the model used.

## How the experiment was run

- **Fixed starting point.** Qwen3-4B generated a short initial passage. We retained up to the last complete sentence from 32 tokens, or marked a fragment, then supplied the same tentative idea to all branches. This creates an explicit fixation. It may particularly favor repetition on narrow prompts.
- **Cue.** For 40 more tokens we asked how an approach succeeding on its own terms could make the original goal harder. Swapping one token to easier gives the favorable control. At each step the two contexts saw identical branch tokens. We sampled from the top 20 after applying the logit contrast `easy + gain × (hard − easy)`. Gains of 4 and 8 are extrapolations of that difference. The risk control omits the success premise, and the upside control reverses the sign. A separate arm asks directly for another perspective.
- **Vectors.** We used Mehdi’s prompt assembly and initialization code. The fitted control moved 20 input vectors 40% from initialization toward the archived copying prompt. It never served as the source of the harder/easier contrast. The model was frozen throughout.
- **Sampling.** Temperature was 0.6 by default. Sustained heat used 1.1, and the pulse used 1.5 for thinking alone. We paired vocabulary-indexed random draws between settings. The reference draw used a separate seed. After 40 tokens we dropped the inserted vectors or cue and retained the generated tokens. We allowed up to 64 answer tokens. One of the original 3,000 answers reached that cap. No reasoning text was scored as an answer.
- **Uncertainty.** The primary unit is the prompt or inventory. The fixed reference set, small family sizes, same-model screen, one assistant reader, shared anchors and follow-up selection all limit generalization. Equal draws and token budgets do not imply equal computation. Contrast decoding requires additional contexts. The simulator is a single family of generated symbolic programs with random labels, so a position or letter preference can affect coverage.

## The proposed product score

For a given open prompt, let Q be the retained fraction, N the fraction of distinct retained categories absent from the reference, and D the number of distinct retained categories divided by the retained count. With zero for undefined factors, **Q × N × D equals new retained categories divided by ten**. The construction task fixes Q at one and uses distinct nondefault routes per ten for D. We compute the product within each task before averaging. There is no self-comparison for the independent heat pool.

In the direct readings the mean products were 0.2625 for heat, 0.1250 for 4× and 0.1500 for 8×. With the usual input blocked they were 0.11875, 0.01875 and 0.03125. The product is a convenient normalization of the new-category count under these definitions. It supplies no independent evidence of value. It is safer to show the components, especially when the relevance check is permissive.

## Implication for the paper

The evidence supports a narrower hypothesis. An intervention can change **which causal variable the model considers**, even when it produces fewer alternatives over repeated draws. Increasing the gain did not give a reliable dial for sensible novelty. The most informative next study would fix the answer temperature, use new prompts with distinct causal variables, and have independent readers code the proposed mechanism and the measurement that would distinguish it. Include ordinary risk, the favorable wording and no cue alongside tension, then test whether the intervention systematically redirects the distribution of mechanisms. Count rare shifts separately from overall breadth.
""")
text="\n".join(lines).strip()+"\n"
args.output.write_text(text)
