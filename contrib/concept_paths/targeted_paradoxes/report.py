"""Rebuild the detailed report with tables from verified data and quotes by record ID."""
from pathlib import Path
import json,sys
import target_design as cfg
from target_design import HERE, FRAMES, TARGETS as T, ARMS, NAMES, CLASSES as C
import read_targets as audit

ORDER=("p1","r1","lens","p8","r8")
LABEL={"V":"Demand","U":"Per case","R":"Rework","C":"Capacity","X":"Other"}


def num(x):
    x=0 if abs(x)<.05 else x
    return f"{x:.1f}".replace("-","−")


def pct(x,n):
    return num(100*x/n)+"%"


def ci(x):
    m,l,h=x
    return f"{num(m)} [{num(l)}, {num(h)}]"


def name(a):
    return NAMES[a] if a in NAMES else NAMES[a[:-1]]+" · "+LABEL[a[-1]]


def quote(data,k,d,a):
    row=next(r for r in cfg.read(data/"answers",k)["rows"] if r["draw"]==d-1 and r["arm"]==a)
    return " ".join(("Cause:"+row["text"]).split())


def table(header,rows):
    def line(row):
        assert len(row)==len(header)
        return "| "+" | ".join(map(str,row))+" |"
    return "\n".join([line(header),line(["---"]+["---:"]*(len(header)-1)),*(line(r) for r in rows)])


EXAMPLES=[
    ("posters",6,"One poster tool, three explanations",("heat","hot","p1V","p1U","p1R","r1V","r1U","r1R"),
     "The access cue changes the quantity to inspect to total orders. Tailoring points to time per design. Detection points to a correction rate. Heat already reached two of these ideas across its two temperatures. Both label orders agree on all three paradox branches. The suggested volume check would be stronger with order counts on both sides of implementation."),
    ("models",8,"More prints, more material in a print, or reprints",("heat","p8V","p8U","p8R","r8V","r8U","r8R"),
     "The 8× paradox branches distinguish how many jobs the shop starts, how a single job is configured and how many parts it must print again. All three category decisions agree across orders. The risk prompt aimed at tailoring also reaches rework. The directed cue is only one way to reach that mechanism."),
    ("repairs",4,"An ordinary risk prompt can also steer",("heat","r1V","r1U","r1R","p1R"),
     "The ordinary risk branches distinguish more frequent checks, slower checks and false positives that cause redundant checks. The detection paradox instead mentions frequent and detailed repairs. In the blinded audit the first risk answer lacked a direct frequency measure."),
    ("grants",5,"When a label overstates the movement",("p1V","p1U","p1R","p8V","p8U","p8R"),
     "The combined screen calls the three 1× answers demand, per case and rework. In the text, the first two both describe more applications. The third mentions errors without explaining extra work. The 8× version gives a clearer distinction. The archived automated labels are unchanged. This example illustrates why the triple counts are only a screen.")
]


def report(data):
    s=json.loads((data/"summary.json").read_text())
    g=s["full"]
    frame=g["frames"]
    groups=s["groups"]
    r=s["reader"]
    quality=s["measured"]
    out=[]
    p=out.append
    p("# Can a paradox steer the cause an LLM proposes?")
    p("**A targeted cue can bias which explanation Qwen3-4B offers. The evidence for an extra benefit from paradox wording is weak.** In one poster-design problem the same model moved from more poster orders to more labor per design to correcting mistakes as we changed the cue. Across problems, all three predicted moves occurred together in just 2 of 192 matched draws at 1× and 5 of 192 at 8× by the automated screen. These are shifts in probabilities, with limited control over any individual response.")
    p("This follow-up to the generic backfire study uses 3,840 new proposals on the local NVIDIA RTX 5000 Ada. It asks whether the model explores different explanations of the same observation. The experiment scores the proposed mechanism and whether a suggested measurement bears on it. It has no answer key.")
    p("## Main results")
    p("**Changing the topic matters.** At 1×, focusing on easier access raised demand explanations by 14.8 percentage points relative to the other two paradox topics. Focusing on customization raised work-per-case explanations by 3.1 points, with an interval spanning zero. Focusing on early detection raised rework by 3.6 points. The planned criterion for steering all three directions at 1× was missed.")
    p("**The stronger contrast is promising.** At 8× the respective shifts were 12.5, 10.2 and 13.0 points. Each interval was positive in the combined screen. All three directions were also positive on the 12 new questions. This is a secondary result. The mean gain from 1× to 8× was 4.7 points [−0.7, 10.0]. Higher strength did not consistently increase every type of explanation.")
    p("**The topic alone did much of the work.** Mean selectivity was 9.5 points with the topic alone, 7.2 with the 1× paradox and 3.5 with ordinary risk. The paradox-minus-risk difference was 3.7 points [−1.2, 8.7] at 1× and 2.7 [−4.8, 10.4] at 8×. Both intervals include zero. The data do not establish superiority or equivalence.")
    p("### What changes compared with temperature?")
    p("Each of the first three columns gives the share of that explanation under its matching topic. For the untargeted controls, all three numbers come from a single distribution. The last column counts a departure from the heat 1.1 mechanism that lands on the intended cause, averaged over three targets. For heat 1.5 the same answer is tested against each possible target. These paired rates are exploratory.")
    def compact(f):
        def match(t):
            return g["counts"][f if f in ("heat","hot") else f+t][t]
        return [name(f),*[pct(match(t),192) for t in T],ci(s["redirection"]["full"][f]["rate"])+"%" if f!="heat" else "Reference"]
    p(table(["Setting","Demand","Per case","Rework","New target vs heat 1.1"],[compact(f) for f in ("heat","hot",*ORDER)]))
    p("Increasing reasoning temperature from 1.1 to 1.5 changed the leading cause in 56/192 draws (29.2%). The marginal rework count barely moved, from 7 to 8. The 8× detection paradox yielded 32 rework explanations, with 29 entering that category and 4 leaving it relative to heat 1.1. Matched risk yielded 31. The two targeted cues produced similar absolute rework rates. The 8× access paradox produced 63 demand explanations against 59 at heat 1.1, a much smaller change.")
    p("### A broad preference can resemble precise control")
    p("At 8×, the access paradox elicited 63 demand explanations against 31 under matched risk. But the paradox also elicited more demand when targeting tailoring (37 vs 12) and detection (41 vs 20). Across all three topics, the demand shares were 145/576 (25.2%) and 63/576 (10.9%). The 1.1 heat control was higher still at 59/192 (30.7%). Much of the between-frame difference reflects how rarely amplified risk suggested demand.")
    p("As a post hoc check we separated the general shift across topics from the change under each matching cue. The numbers below are changes in raw class share. The demand preference at 8× was also visible in the smaller assistant reading, +12.5 points [1.4, 25.0] pooled over topics. It deserves a separate test on fresh prompts.")
    p(table(["Paradox minus risk","Demand","Per case","Rework"],[
        [label,*[ci(s["framing"]["full"][k][z][t]) for t in T]] for k,z,label in (
        ("p1-r1","pooled","1× across topics"),("p1-r1","own","1× matching topic"),
        ("p8-r8","pooled","8× across topics"),("p8-r8","own","8× matching topic"))]))
    p("The practical implication depends on the desired direction. Access at 1× produced the largest observed demand share among the paradox settings. Amplifying detection raised the absolute rework share from 7.3% to 16.7%, a 9.4-point increase [1.6, 18.2]. Amplifying the matched risk prompt raised it from 8.3% to 16.1%. Across topics, framing appears to redistribute which mechanisms are common. The ability to choose a direction above that background remains more uncertain.")
    p("## Paired examples")
    p("These cases were selected after reading to illustrate both movement and limits. They are illustrative, with no claim of typicality. Draw numbers are one-based. Text is verbatim with whitespace collapsed and the shared answer prefix restored. Read the complete set in the accompanying offline viewer.")
    for k,d,heading,keys,note in EXAMPLES:
        task=next(t for t in cfg.tasks() if t["id"]==k)
        p("### "+heading)
        p(task["question"]+" ("+k+", draw "+str(d)+")")
        for a in keys:
            p("**"+name(a)+"**")
            p("> “"+quote(data,k,d,a)+"”")
        p(note)
    p("## What Qwen saw")
    p("Each problem describes an attempted improvement followed by a worse outcome. We asked for one plausible cause and one diagnostic observation. The generator never saw a list of mechanisms. A short, common Qwen opening and the same uncommitted sentence preceded all 20 conditions. Each problem had eight paired draws. Every branch within a draw used the same random numbers indexed by token ID at each step. Pairing reduces sampling noise and makes individual switches inspectable. The resulting pairs depend on this sampling convention.")
    p(table(["Temporary topic","Predicted change","Phrasing A","Phrasing B"],[
        [x,y,cfg.LENSES[0][t],cfg.LENSES[1][t]] for t,x,y in zip(T,["Access","Tailoring","Detection"],
        ["More or concentrated demand","More work or resource per case","Errors and corrective work"],strict=True)]))
    p("The topic was intentionally informative. It did not specify the resulting causal chain. For example, catching faults can prompt corrections, slow routine checks or do neither. The two phrasings alternate over the eight draws. They use different random seeds, so the split is a robustness check.")
    p("Here are the exact access cues for phrasing A, with leading whitespace removed. The other paired cues replace only the topic.")
    for a in ("p1V","r1V","lensV"):
        p("**"+name(a)+"**")
        p("> "+cfg.cues(0)[a].strip())
    p("The paradox is a self-defeating improvement. The ordinary risk version allows an adverse side effect without saying that greater success makes it worse. Both preserve the same topic and final question. Topic alone is shorter. Generic risk and paradox replace the topic with putting the change into practice. These are semantic prompts, without formal logical contradictions.")
    p("We used Mehdi’s insertion runtime with ordinary token embeddings. Each cue was present for 40 generated reasoning tokens. Qwen then wrote its answer from the original prompt, shared opening and generated continuation after the insert was removed. All final answers used temperature 1.1 and at most 62 tokens after the shared Cause prefix. Reasoning used 0.6 except for heat-only branches at 1.1 and 1.5. All sampling was top 20. There were no weight updates or fitted soft-prompt vectors.")
    p("At 1× Qwen reads the cue as written. At 8× the next-token logits are z(easier) + 8 × [z(harder) − z(easier)]. Each reference uses the same topic and generated history as its treatment. This amplifies the harder/easier contrast, leaving the topic shared between branches. A larger gain need not strengthen the topic. The design tests these two settings and cannot locate an optimum.")
    p("## How to read the comparisons")
    p("For demand, subtract the average demand share under the tailoring and detection cues from the demand share under the access cue. Repeat for work per case and rework. The average is **selectivity**. Each comparison stays inside one framing. A model that always proposes extra work per case gets zero, even though that explanation is common. A temperature-only prompt supplies no target, so assigning its same distribution to all three topics gives zero by construction. We compare its actual proposal frequencies and paired changes separately.")
    p("All effects use percentage points. Brackets show paired 95% percentile intervals from 10,000 resamples of 24 whole problems, keeping all conditions and draws together. Each problem has equal weight. The intervals describe variability across this designed set. They exclude labeling uncertainty and do not adjust for the number of comparisons. Fractions use all proposals, including unclear ones. No real-world outcomes were checked.")
    p("## Which mechanism moved?")
    p(table(["Frame","Demand","Per case","Rework","Mean"],[
        [name(f),*[ci(frame[f]["selectivity"][t]) for t in (*T,"mean")]] for f in ORDER]))
    p("The planned test for three-way control requires all three 1× paradox intervals above zero with consistent positive directions on the new questions. The separate test for added value requires a positive lower limit for mean 1× paradox minus risk. The protocol was fixed locally before sampling. This is an exploratory study.")
    p(table(["Selectivity difference","Demand","Per case","Rework","Mean"],[
         [name(k.split("-")[0])+" minus "+name(k.split("-")[1]),*[ci(v[t]) for t in (*T,"mean")]]
         for k,v in g["delta"].items()]))
    p("## The full distribution of proposed causes")
    p("Each row covers 192 answers. Capacity includes bottlenecks and shared overhead. Other includes incoherent or nonspecific accounts. Entropy is the mean per-token sampling entropy in bits during the 40 temporary reasoning steps.")
    p(table(["Condition",*[LABEL[c] for c in C],"Entropy"],[
        [name(a),*[str(g["counts"][a][c])+" ("+pct(g["counts"][a][c],g["n"])+")" for c in C],f'{s["runs"][a]["entropy"]:.2f}']
        for a in ARMS]))
    p("The next table subtracts the control’s frequency of the relevant cause from the corresponding targeted arm. An increase against other topic cues may coexist with little change against temperature if those other cues suppress a common explanation.")
    p(table(["Targeted frame","Control","Demand","Per case","Rework"],[
        [name(f),name(a),*[ci(frame[f]["vs"][a][t]) for t in T]] for f in ORDER for a in ("heat","hot","base","pg","rg")]))
    p("## Can a single draw reach three different explanations?")
    p("These exploratory counts compare all three targeted branches for the same question and draw. There are 192 triplets per frame. The last column requires all three mechanisms to follow their intended cue on that draw. A nonzero count can arise by chance.")
    p(table(["Frame","Same cause on all three","Three distinct classes","Demand, per case and rework in any order","All three as predicted"],[
        [name(f),*[s["triplets"]["full"][f][k] for k in ("same","distinct","all_three","ordered")]] for f in ORDER]))
    p("These paired switches compare each targeted frame with heat 1.1. Entered counts the draws where the target cause was absent under heat but appeared with the cue. Left counts the reverse. Retained means both proposed the target. Entered minus left gives the net change in counts. The matched comparison uses the chosen common-random-number coupling.")
    p(table(["Frame","Proposed cause","Entered","Left","Retained","Any class change"],[
        [name(f),LABEL[t],*[s["redirection"]["full"][f]["detail"][t][k] for k in ("entered","left","retained","changed")]]
        for f in ORDER for t in T]))
    p("For a direct example of turning one cue into another, consider replacing access with detection. These paired flows use no heat baseline. Each row covers 192 draws.")
    p(table(["Frame","Demand → rework","Rework → demand","Demand → per case","Per case → rework"],[
        [name(f),*[frame[f]["moves"]["VR"][pair] for pair in ("VR","RV","VU","UR")]] for f in ORDER]))
    p("## Does it depend on the question or phrasing?")
    p("The set contains four reused and four new questions per family. All answers were newly generated. Each cell gives selectivity in the order demand / per case / rework, followed by the mean in parentheses. Each phrasing uses four draws per question.")
    p(table(["Subset",*[name(f) for f in ORDER]],[
        [label,*[" / ".join(num(x) for x in groups[k][f][:3])+" ("+num(groups[k][f][3])+")" for f in ORDER]]
        for k,label in [("prior","12 prior problems"),("new","12 new problems"),("Queues","8 queues"),("Resources","8 resources"),("Workload","8 workload"),("A","Phrasing A"),("B","Phrasing B")]]))
    p("## Checks on what the answers mean")
    p("The same frozen Qwen model classified each distinct answer with the original question and no condition labels. We aligned the five single-letter logits across two reversed label orders and averaged before taking the largest. A separate assistant reading used a shuffled, condition-hidden sample with one independently chosen draw per problem for all twelve targeted paradox and risk branches plus heat 1.1. Repeated texts were judged once within problem, then restored. Both readings use the leading mechanism, with no access to hidden treatment labels during coding. Wording can still suggest a cue.")
    def agree(key):
        yes,n=s["audit"][key]
        return f"{yes:,}/{n:,} ({pct(yes,n)})"
    p(f'The two orders agreed on {agree("orders")} proposals. The assistant and Qwen agreed on {agree("reader")} in the audit, which covered {s["audit"]["unique"]} distinct question–text pairs. These are two AI readings. Neither substitutes for independent human annotation.')
    p(table(["Labels","Paradox 1×","Risk 1×","Difference 1×","Paradox 8×","Risk 8×"],[
        [label,*[ci(s[k]["frames"][f]["selectivity"]["mean"]) for f in ("p1","r1")],
         ci(s[k]["delta"]["p1-r1"]["mean"]),*[ci(s[k]["frames"][f]["selectivity"]["mean"]) for f in ("p8","r8")]]
        for k,label in [("full","Combined, full set"),("order1","Order 1"),("order2","Order 2"),
                        ("concordant","Both orders required"),("same_sample","Qwen on audit subset"),("reader","Assistant on audit subset"),("measured","Assistant, linked measurement required")]]))
    p("The measurement check requires a proposed observation that bears on the cause. For instance, an increase in order arrivals calls for a count or arrival rate. A longer wait by itself cannot distinguish arrivals from slower service. A linked observation can still leave other explanations open. This proxy does not establish originality, realism or validity.")
    p("There are 72 targeted proposals per frame in the audit. In the final column a proposal must take the predicted direction, differ from heat 1.1 in mechanism and supply a linked observation. The shared heat response is reused within a draw. These counts are descriptive.")
    p(table(["Frame","Any linked measurement","Predicted cause","Predicted and linked","New vs heat, predicted and linked"],[
        [name(f),72-sum(quality["counts"][f+t]["-"] for t in T),sum(r["counts"][f+t][t] for t in T),
         sum(quality["counts"][f+t][t] for t in T),sum(s["redirection"]["linked"][f]["detail"][t]["linked"] for t in T)]
        for f in ("p1","r1","p8","r8")]))
    p("In the post hoc agreement check, either label order can withhold credit by disagreeing, while all answers stay in the denominator. The 8× paradox still had positive mean selectivity at 9.0 points [3.9, 14.8], but demand alone then had an interval spanning zero. Comparing the two orders separately changes the sign of the estimated 1× advantage over risk. Of 46 answers that the assistant judged as rework, Qwen called 23 work per case. The sample is too small for precise comparisons of linked measurements.")
    p("The 8× paradox had mean selectivity of 8.2 points on reused questions and 15.6 on new ones. Its two phrasings gave 7.6 and 16.1. Workload problems contributed the largest rework shift. These are exploratory splits, and wording varies with draw. No split identifies an independently validated optimum.")
    p("## Limits and next experiment")
    p("All 24 questions describe a useful change followed by an adverse outcome. That structure already invites stories about backfire. The same model generated and screened answers. The second reading is small and uses a single assistant. Each topic cue offers semantic information, and the two wordings cannot represent every way of expressing risk or paradox. A cue may also prime relevant words without producing a well-founded mechanism. The experiment measures which stated explanation is offered. It cannot establish what changed inside the model, the true cause of an event or novelty outside this sample.")
    p("A useful follow-up would fix a set of new problems without an adverse outcome in the question, vary only the success-to-harm relation while keeping the topic wording, length and final question matched, and have independent blinded readers judge whether each alternative states a distinct causal link and predicts an informative observation. Replicate across checkpoints before treating the effect as general.")
    meta=json.loads((data/"answers/manifest.json").read_text())
    caps=sum(v["cap"] for v in s["runs"].values())
    p(f'Run information · Qwen3-4B at {meta["model"]}, {meta["gpu"]}, BF16, PyTorch {meta["torch"]}, Transformers {meta["transformers"]}. {caps:,} of 3,840 responses reached the token cap. The replication archive contains the protocol, codebook, exact prompts and cues, code, saved token sequences, label logits, blinded judgments, analysis and reproduction instructions.')
    return "\n\n".join(out)+"\n"


if __name__=="__main__":
    Path(sys.argv[1]).write_text(report(HERE/"data"))
