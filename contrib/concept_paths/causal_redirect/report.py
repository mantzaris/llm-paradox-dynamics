"""Build the detailed Markdown report from the archived counts and reviewed examples."""
from pathlib import Path
import argparse,json
import design_redirect as cfg
from design_redirect import HERE,ARMS,NAMES,STARTS,CLASSES
import audit

GROUPS=("open","unit","volume","Queues","Resources","Workload")
DISPLAY=dict(open="No assigned cause",unit="Per-unit start",volume="Volume start",all="All starts")
MAIN=("b8-heat","b8-w8","b8-risk")


def num(n):
    return f"{n:.1f}".replace("-","−")


def pct(n,d):
    return num(100*n/d)+"%" if d else "—"


def ci(d):
    return f"{num(d['delta'])} [{num(d['lo'])}, {num(d['hi'])}]"


def label(k):
    a,b=k.split("-")
    return NAMES[a]+" minus "+NAMES[b]


def table(head,rows):
    vals=["| "+" | ".join(head)+" |","|"+'|'.join(['---']+['---:']*(len(head)-1))+"|"]
    for r in rows:
        assert len(r)==len(head)
        vals.append("| "+" | ".join(map(str,r))+" |")
    return "\n".join(vals)


def share(m,a,c="V"):
    return pct(m["counts"][a][c],m["n"])


def render(data):
    s=json.loads((data/"summary.json").read_text())
    p=s["primary"]
    r=s["reader"]
    same=s["same_sample"]
    m=s["measurements"]["all"]
    result=[]
    w=result.append
    context=json.loads((HERE/"interpretation.json").read_text())
    w("# Does a backfire cue redirect the cause Qwen proposes?")
    w("**19 December 2026 · Qwen3-4B · NVIDIA RTX 5000 Ada, 32 GB · Local exploratory study**")
    w(context["lead"])
    w("## What would count as selective redirection?")
    w("Our earlier museum example suggested a particular change of explanation. A growing queue could reflect longer service for each visitor or more visitors arriving. We tested whether the cue systematically shifts proposals toward increased or more concentrated use. The alternative is a general change of explanation with no consistent destination.")
    w("The test fixed before generation required the 8× backfire cue to increase the volume share against heated reasoning, ordinary risk at 8× and a wording-matched failure at 8×. All three paired 95% intervals had to lie above zero, with positive changes for both the unassigned and per-unit starts. Changes in the other four classes are secondary. We treat the cause the model offers as an observable outcome. We do not infer what mechanism it internally represents.")
    w("## Primary comparisons")
    w("The local model classified 432 answers per setting, with every answer in the denominator. The separate reading covered 72 per primary setting. Effects are percentage point differences with paired 95% percentile intervals. We resampled 24 entire scenarios 10,000 times, keeping the starts, draws and conditions together. Higher, tied and lower refer to scenario-level differences in the volume share.")
    w(table(["Backfire 8× minus","All answers","Higher / tied / lower","Separate reading","Model on same subset"],
            [[NAMES[k.split("-")[1]],ci(p["all"]["paired"][k])," / ".join(map(str,p["all"]["paired"][k]["signs"])),
              ci(r["all"]["paired"][k]),ci(same["all"]["paired"][k])] for k in MAIN]))
    w(context["primary"])
    w("## Changing a cause versus favoring one")
    w("For each starting idea and draw, compare heat with the second setting. The 432 paired cases in each row share the same sampling noise. A move into volume switches from a non-volume cause to volume. A move out goes in the opposite direction. Other switches occur entirely among the remaining classes. X is included, so a category change need not be an interesting idea.")
    w(table(["Compared with heat","Changed class","Into volume","Out of volume","Other switches","Net volume shift"],
        [[NAMES[a],f"{d['changed']} / 432",d["into_V"],d["out_of_V"],d["changed"]-d["into_V"]-d["out_of_V"],
          num((d["into_V"]-d["out_of_V"])*100/432)+" pp"] for a,d in p["flows"].items() if a!="heat"]))
    w("### From heated reasoning to backfire 8×")
    w("Rows give the heated category. Columns give the category under backfire. Diagonal entries stayed in the same class. Within-class changes can still be meaningful.")
    w(table(["From / to","Volume","Per unit","Rework","Capacity","Other"],
            [[cfg.MEANING[c]]+row for c,row in zip(CLASSES,p["flows"]["b8"]["matrix"],strict=True)]))
    w(context["flows"])
    w("## Do the starting suggestion and topic matter?")
    w("Each condition has 144 answers in each start row and 144 in each topic row. The two partitions cover the same answers. Each was examined separately.")
    w(table(["Group","No cue","Heat","Backfire 8×","Failure 8×","Risk 8×","8× minus heat, pp"],
            [[DISPLAY.get(k,k)]+[share(p[k],a) for a in ("base","heat","b8","w8","risk")]+[ci(p[k]["paired"]["b8-heat"])] for k in ("all",*GROUPS)]))
    w("The anchoring gap is the share proposing volume when seeded with volume minus the same share when seeded with a per-unit explanation. A large positive value means greater dependence on the suggestion. A small gap by itself says nothing about how many ideas the model can generate.")
    w(table(["Setting","Unassigned","Per-unit start","Volume start","Anchoring gap, pp"],
            [[NAMES[a]]+[share(p[k],a) for k in STARTS]+[ci(p["anchoring"][a])] for a in ARMS]))
    w(context["starts"])
    w("## What did each condition favor?")
    w("V covers additional usage or bunched arrivals, U a greater burden per underlying unit, R failures or corrective work, C shared bottlenecks or fixed overhead, and X other or unclear proposals. Figures are counts out of 432. H is mean entropy in bits during the 40-token intervention.")
    w(table(["Setting","V","U","R","C","X","Volume share","H"],
            [[NAMES[a]]+[p["all"]["counts"][a][c] for c in CLASSES]+[share(p["all"],a),f'{s["diagnostics"]["H"][a]:.3f}'] for a in ARMS]))
    w("### Secondary contrasts in the volume share")
    w(table(["Comparison","Difference in pp [95% interval]"],
            [[label(k),ci(d)] for k,d in p["all"]["paired"].items() if k not in MAIN]+
            [["Better/worse × harder/easier at 1×",ci(p["all"]["interaction"])]]))
    w("The interaction subtracts the harder-minus-easier change under the worse premise from the same change under the better premise. The four cells are real text cues with no amplification. Gains above one extrapolate differences in next-token logits. The matched failure comparison is important because amplifying the harder/easier contrast can itself change the generation.")
    w(table(["Class, percentage points","8× minus heat","8× minus failure","8× minus risk"],
            [[cfg.MEANING[c]]+[ci(p["classes"][c][k]) for k in MAIN] for c in CLASSES]))
    w(context["controls"])
    w("## What did Qwen actually propose?")
    w("These are selected paired examples from the condition-hidden reading. Only the final answers are quoted. The supplied response label is shown once per answer. Spacing has been normalized. The rows were selected after coding to illustrate different patterns, and they carry no extra statistical weight.")
    reviewed=audit.join(data)
    for example in context["examples"]:
        k,start=example["key"],example["start"]
        b=cfg.read(data/"answers",k)
        task=b["task"]
        d=audit.selected(k,start)
        w("### "+example["title"])
        w(f"{task['question']} **{DISPLAY[start]}, draw {d+1}.**"+(" The starting idea was that "+task[start]+"." if start!="open" else ""))
        for a in example["arms"]:
            row=next(x for x in reviewed[k] if x["arm"]==a and x["start"]==start)
            w("- **"+NAMES[a]+"** — “"+" ".join(("Cause:"+row["text"]).split())+"”")
        w(example["comment"])
    w("## Separate reading and measurement quality")
    w("One AI assistant read shuffled final texts with the question visible and the assigned cause, treatment and draw hidden. One draw per scenario and start was fixed by a separate seed and shared by all four settings. Exact duplicates were restored after labeling. This is a second reading of a subset of the same generations. There was no independent human panel.")
    w("The first five columns below are the proposed causes. A diagnostic observation names something that bears on the proposed variable. Measuring the wait alone cannot distinguish additional arrivals from longer service. V+ requires an explicit benefit prompting more use, a narrower claim than higher use alone. The final column requires both that link and a diagnostic observation.")
    w(table(["Setting","V","U","R","C","X","Diagnostic / 72","V with diagnostic","V+","V+ with diagnostic"],
            [[NAMES[a]]+[r["all"]["counts"][a][c] for c in CLASSES]+[m[a][v] for v in ("measured","v_measured","induced","induced_measured")] for a in audit.PRIMARY]))
    w(table(["Contrast, percentage points","V+","Diagnostic","V+ and diagnostic"],
            [[label(k)]+[ci(s["measurements"][v][k]) for v in ("induced","measure","both")] for k in MAIN]))
    w(context["reading"])
    pairs={True:[],False:[]}
    for sample in reviewed.values():
        for start in STARTS:
            pair={row["arm"]:row for row in sample if row["start"]==start}
            b,h=pair["b8"],pair["heat"]
            pairs[b["label"]==h["label"]].append((b["measure"],h["measure"]))
    w("### Did the observation fit when the explanation changed?")
    w(table(["Reader category","Paired draws","Diagnostic under 8×","Diagnostic under heat"],
            [[name,len(pairs[key]),sum(b for b,h in pairs[key]),sum(h for b,h in pairs[key])]
             for key,name in [(False,"Different"),(True,"Same")]]))
    w("This last breakdown was added after inspecting the reading. The treatment itself can change which cases enter each row. The numbers describe these pairs and cannot isolate an effect conditional on switching.")
    w("## Robustness of the measurement")
    agree=s["reading_agreement"]
    order=s["order_agreement"]
    w(f"The local classifier used the same frozen model as the generator. It saw the question and answer with no treatment or supplied anchor. It scored five labels twice, reversing category order and rotating the mapping across scenarios. The final label maximized the mean of the aligned logits. The two orders agreed on {order['exact']:,} of {order['n']:,} five-way decisions and {order['binary']:,} volume-versus-other decisions. The separate reading agreed with the local classifier on {agree['exact']} of 288 five-way decisions and {agree['binary']} of 288 volume-versus-other decisions.")
    w("The two orders and the separate reader all agreed on the photo example. In the gallery and translation examples the local label orders disagreed on the heated answer. The averaged classifier chose per-unit work, while the separate reader chose volume. These examples show why individual transitions require inspection.")
    w("Rows in this matrix are the assistant reading and columns are the local classifier on those same 288 answers.")
    w(table(["Reader / classifier","Volume","Per unit","Rework","Capacity","Other"],
            [[cfg.MEANING[c]]+row for c,row in zip(CLASSES,agree["matrix"],strict=True)]))
    w(table(["Sensitivity, percentage points","8× minus heat","8× minus failure","8× minus risk"],
            [[name]+[ci(d[k]) for k in MAIN] for name,d in [("First order",s["order1"]["all"]["paired"]),("Reversed order",s["order2"]["all"]["paired"]),("Both orders must say V",s["both_volume"]),("Either order says V",s["either_volume"])]+[("Omit "+f.lower(),p["sensitivity"][f]) for f in GROUPS[3:]]]))
    w("For a stricter check both label orders had to identify volume. For a more permissive check one was enough. These checks were added during analysis. For all checks the denominator retains every answer.")
    w("## Sampling and limits")
    w("We generated 5,184 answers on the local NVIDIA RTX 5000 Ada. The 24 new scenarios span queues, resources and staff workload. Within each, Qwen first generated a common short opening. We retained the last sentence boundary within 24 tokens or a marked fragment and gave it one of three starting suggestions. The unassigned condition supplied no specific cause. The task described an attempted improvement followed by an unfavorable outcome. The scenarios therefore invite backfire explanations even before any intervention.")
    w("The better/harder cue asks how greater local success could make the goal harder. Replacing better with worse creates the matched failure premise. Replacing harder with easier supplies each premise’s control. Ordinary risk asks about adverse effects without mentioning local success. At gain g we use the easier context’s logits plus g times the harder-minus-easier difference. Both contexts see the same tokens generated so far in that branch. The model saw no category list when writing answers.")
    w(f"During the 40-token thinking period, temperature was 0.6 except for heat at 1.1 and the matched-entropy branch. The latter tracked 8× to a mean absolute error of {s['diagnostics']['mismatch']:.3f} bits per step. We removed the inserted context, retained the 40 tokens and generated every answer at 1.1, top 20. A total of {s['diagnostics']['total_capped']} answers reached the 62-token cap. We retained all of them. The 144 scenario-by-draw seeds each supplied a common sequence of token-level random numbers across the 36 paired branches. Different interventions can still require different amounts of computation.")
    w("We reused Mehdi’s prompt assembly and the project’s sampling code. The particular intervention is a practical backfire premise with optional contrast amplification. It is distinct from a formal logical contradiction and from the fitted copying vectors. No weights were updated. All classifications describe textual explanations, with no inference about model-internal causal representations or the truth of any proposal.")
    w("The intervals quantify variation across these scenarios, conditional on these samples and labels. They do not capture uncertainty from class definitions, reader judgment, other models or other prompt families. Secondary comparisons, including direction changes in classes other than volume, were examined together without a multiplicity correction. They should motivate new tests.")
    w("## Implication for the paper")
    w(context["implication"])
    return "\n\n".join(result)+"\n"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--data",type=Path,default=HERE/"data")
    args=parser.parse_args()
    args.output.write_text(render(args.data))
