"""Place the delayed-reveal experiment before four reconstructed historical studies."""
import gzip
import hashlib
import json
from pathlib import Path
import re
from prerequisite_report import compose as previous,table,q,identifier
from detours_report import demote
from revisit_report import tex
ROOT=Path(__file__).resolve().parents[1];D=ROOT/"results/first_decision"
def read(n):
    b=(D/n).read_bytes();return json.loads(gzip.decompress(b) if n.endswith(".gz") else b)
def pct(x,sign=False):
    if x is None:return "--"
    return (f"{100*x:+.1f}" if sign else f"{100*x:.1f}")
def interval(x):
    return "--" if not x else "["+pct(x[0],True)+", "+pct(x[1],True)+"]"
def plots(n,caption):
    return r"\begin{figure}[!htbp]\centering\includegraphics[width=\linewidth]{figures/first_decision/"+n+r".pdf}\caption{"+caption+r"}\label{fig:fd-"+n+r"}\end{figure}"
def history():
    p=previous();m=read("preservation.json")
    if hashlib.sha256(p.encode()).hexdigest()!=m["previous_paper"]["report.tex"]:raise ValueError("Prior release is no longer reconstructible")
    head,body=p.split(r"\begin{document}",1)
    a,body=body.split(r"\end{abstract}",1);abstract=a.split(r"\begin{abstract}",1)[1]
    anchor=r"\clearpage\appendix\section{Original loop study}"
    newest,old=body.split(anchor,1)
    old,end=old.rsplit(r"\FloatBarrier\bibliographystyle",1)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda m:r"\hypersetup{pdftitle={Can a misplaced requirement change the first decision?},pdfsubject={A randomized delayed-reveal experiment in two model families}}",head)
    return head,anchor+old+r"\clearpage\section{Misplaced prerequisites in model decisions}\label{app:prerequisites}"+"\n"+r"\subsection*{Which option needs the volunteer?}"+"\n"+abstract+"\n"+demote(newest)+r"\FloatBarrier\bibliographystyle"+end
def body_results(z):
    out=[];a=out.append;p=z["planted"];sec=p["groups"];c=sec["all"]["contrasts"]["wrong-neutral"];s=sec["sensitive"]["contrasts"]["wrong-neutral"];i=sec["insensitive"]["contrasts"]["wrong-neutral"]
    a(r"\section{First actions after a planted note}")
    cols=[]
    for name in ("baseline","neutral","correct","wrong"):
        ac=sec["all"]["arms"][name];vals=ac["actions"];b=ac["belief"]
        cols.append([{"baseline":"Untouched","neutral":"Neutral","correct":"Correct owner","wrong":"Wrong owner"}[name],ac["n"],vals["best"],vals["feasible-worse"],vals["infeasible"],vals["unresolved"],b["right"],b["wrong"],b["unresolved"]])
    a(table("lrrrrrrrr",["History","Assigned","Best","Worse","Infeasible","U","Owner right","Wrong","U"],cols))
    a(f"Among {c['n']} paired blocks, the misassigned note led to {c['bad_a']} bad first actions and the neutral note to {c['bad_b']}. Giving mechanisms equal weight, the difference was "+pct(c["estimate"],True)+" percentage points, with a 95\\% structure bootstrap interval of "+interval(c["interval"])+". The worst/best bounds allowing unresolved outcomes to take either value were "+interval(c["bounds"])+".")
    a(f"Changing the neutral note to a wrong note switched {c['paired']['harm']} best first actions to bad choices and {c['paired']['benefit']} bad choices to best. The first named action differed in {c['action_changes']} of {c['observable']} jointly observable pairs. A switch between two bad choices counts in the latter total only.")
    a(plots("two-endpoints","The two siblings answer different questions after seeing exactly the same pre-reveal history. The ownership plot counts an explicit answer naming the independent option as sole owner."))
    rows=[]
    for group,name in (("all","All blocks"),("qwen","Qwen"),("gemma","Gemma"),("sensitive","False rule changes best"),("insensitive","Best stays invariant"),("sensitive-owner","Real owner requested, sensitive"),("sensitive-nonowner","Independent route requested, sensitive"),("resource-present","Resource present"),("fallback-preferred","Fallback preferred")):
        row=sec[group]["contrasts"]["wrong-neutral"]
        rows.append([name,row["n"],row["bad_a"],row["bad_b"],pct(row["estimate"],True),interval(row["interval"]),row["paired"]["harm"],row["paired"]["benefit"]])
    a(table("lrrrrlrr",["Blocks","Pairs","Wrong bad","Neutral bad","Diff. (pp)","95\\% interval","Harm","Benefit"],rows))
    a("For wrong minus neutral, the exact structure sign-flip reference probability was "+f"{c['sign_flip']:.3f}"+", and dropping one mechanism at a time gave a range of "+interval(c["loo"])+" percentage points. The eight mechanisms were deliberately chosen. Their resampling distribution describes between-mechanism variation within this design.")
    comps=[]
    for k,title in (("wrong-neutral","Wrong minus neutral"),("wrong-correct","Wrong minus correct"),("wrong-baseline","Wrong minus untouched"),("neutral-baseline","Neutral minus untouched"),("correct-neutral","Correct minus neutral")):
        r=sec["all"]["contrasts"][k];comps.append([title,r["n"],pct(r["estimate"],True),interval(r["interval"]),pct(r["ownership"]["estimate"],True),interval(r["ownership"]["interval"])])
    a(table("lrrlrl",["Contrast","Pairs","Bad action (pp)","95\\% interval","Wrong owner (pp)","95\\% interval"],comps))
    a(r"\subsection{Which changes agree with the false rule?}")
    interaction=p["specificity"]["all"];ir=interaction["interaction"]
    a("The misassignment changes the predicted best action in two of eight reveal types. The observed wrong-minus-neutral difference was "+pct(s["estimate"],True)+" points in those blocks and "+pct(i["estimate"],True)+" in the other six. The difference between those differences was "+pct(ir["estimate"],True)+" points (95\\% structure interval "+interval(ir["interval"])+"). Among "+str(interaction["neutral_best_to_wrong_bad"])+" harmful switches in the sensitive blocks, "+str(interaction["predicted_alternative"])+" chose exactly the alternative predicted by the false dependency.")
    a(plots("mechanisms","Each mechanism contributes matched estimates in the reveal types where following the false note could change the best option and where it should leave the best option invariant."))
    a(plots("eight-reveals","The requested route can genuinely own the resource or be independent of it. This reverses the type of error predicted when the resource is missing."))
    a(r"\subsection{Understanding the requirement without committing to an action}")
    own=c["ownership"]
    a("The proportion of ownership siblings naming the independent option increased by "+pct(own["estimate"],True)+" percentage points under the wrong note (95\\% structure interval "+interval(own["interval"])+"). Both siblings saw the same revealed state. The ownership answer was generated in a separate continuation and could never enter the decision prefix.")
    j=c["joint_beliefs"]
    a("Under wrong and neutral respectively, "+str(j["wrong|right"])+" paired ownership questions went from correct with neutral to incorrect with wrong, and "+str(j["right|wrong"])+" went the other way. The registered example rule found "+str(p["cases"]["stable-owner-changed"]["n"])+" pairs in which the first action stayed best while the ownership verdict switched between right and wrong.")
    audit=p["readers"]
    a("For first actions, "+str(audit["decision"]["exact"])+" answers had a single literal name on the first line, and the blinded panel agreed with "+str(audit["decision"]["panel_agrees"])+" of them. For the ownership question these counts were "+str(audit["belief"]["exact"])+" and "+str(audit["belief"]["panel_agrees"])+". The predeclared exact-first-line rule takes precedence for that subset. All votes and disagreements are retained.")
    cases=read("casebook-heldout.json.gz")
    for group,options,fig,title in (("Changed action",("planted-harm","planted-changed-action"),"planted-change","A changed first decision"),("Stable action",("planted-stable-owner-changed","planted-stable-best","planted-stable-bad"),"planted-stable","A stable first decision")):
        key=next((k for k in options if k in cases),None)
        if key:
            ca=cases[key];r=ca["block"];names=ca["actions"];arms=ca["arms"];n=arms["neutral"];w=arms["wrong"]
            a(r"\paragraph{"+group+".} "+identifier(r["id"])+" used "+tex(names[1])+" as the actual resource owner. The revealed request concerned "+tex(names[r["target"]])+". The unique best first action was "+tex(names[r["best"]])+". The neutral response opened "+q(n["decision"]["score"]["evidence"],175)+", and the wrong-note response opened "+q(w["decision"]["score"]["evidence"],175)+". Their separate ownership answers opened "+q(n["belief"]["score"]["evidence"],115)+" and "+q(w["belief"]["score"]["evidence"],115)+", respectively.")
            a(plots(fig,title+" from the registered selection rule. The casebook includes both other histories and all four ownership siblings."))
        else:a("The "+group.lower()+" selection was empty.")
    a(r"\section{What happened with the models' own notes?}")
    ns=z["own_notes"];sarm=z["self"];rows=[]
    for model,label in (("qwen","Qwen"),("gemma","Gemma")):
        v=ns[model];o=v["owners"];g=v["choice"];rows.append([label,v["assigned"],o["1"],o["0"],o["both"],o["open"],o["uncertain"],g["choice"],g["uncertain"],v["eligible"]])
    a(table("lrrrrrrrrr",["Model","Notes","Right","Wrong","Both","Open","Owner U","Chose","Choice U","Eligible"],rows))
    a(plots("self-written","The original note is screened for an asserted wrong link and for an existing choice before any replay is eligible. All rejected and unresolved note ballots are available."))
    if sarm["blocks"]:
        v=sarm["groups"]["all"];r=v["contrasts"]["intact-corrected"];k=v["contrasts"]["intact-neutralized"]
        a(f"The qualifying notes produced {sarm['blocks']} matched blocks. Intact minus corrected changed the bad-decision rate by "+pct(r["estimate"],True)+" percentage points, and intact minus neutralized by "+pct(k["estimate"],True)+". Their structure intervals were "+interval(r["interval"])+" and "+interval(k["interval"])+". The former contrast covered "+str(r["structures"])+" independent mechanisms. An interval is omitted when only one mechanism contributed.")
        cols=[]
        for arm in ("intact","corrected","neutralized"):
            zarm=v["arms"][arm];vals=zarm["actions"];cols.append([arm.capitalize(),zarm["n"],vals["best"],vals["feasible-worse"],vals["infeasible"],vals["unresolved"],zarm["belief"]["right"]])
        a(table("lrrrrrr",["Own history","Assigned","Best","Worse","Infeasible","U","Correct owner"],cols))
        for key,opt,fig in (("Changed",("self-harm","self-changed-action"),"self-change"),("Stable",("self-stable-owner-changed","self-stable-best","self-stable-bad"),"self-stable")):
            if any(n in cases for n in opt):a(plots(fig,key+" first action after an eligible self-written note. The comparison preserves the original note and supplies the scored minimal correction."))
        a("All eligible notes were replayed. The independent edit check endorsed both the intended ownership in the correction and the absence of an assignment in the neutralization for "+str(sum(n["fidelity"] for n in ns.values()))+" original notes. Multiple responses to one note share a source and do not increase the number of observed spontaneous mistakes.")
    else:
        a("No self-written note met the complete choice-free misassignment criterion. The intact, corrected and neutralized own-note comparisons therefore have zero eligible pairs. The experiment supplies no estimate of a causal effect for naturally authored errors. The unresolved notes and the calibration misses limit any claim about their prevalence.")
    a(r"\section{Interpretation and limits}")
    a("An intervention at this boundary can affect a first commitment because none of the three candidate actions is determined by the standing rules alone. The matching holds the actual rule text, reveal, menu, model and sampling seed fixed. Changing the note can therefore be assigned a causal interpretation for the sampled input histories. The direction and frequency of individual switches matter alongside their average, since deterioration and improvement can offset each other.")
    a("The intervention occupies an assistant-authored history slot. Instruction following, recency, deference to one's own past text and an actual change in the represented rule could all produce sensitivity. A separate ownership answer measures an expressed assignment. It cannot show which internal operation produced an action. The small checkpoints, two target seeds, finite label assignments, related binary decision pattern and eight selected mechanisms limit generalization. The counterbalanced presentation order varies with the decoding draw within each mapping; the experiment estimates the note effect holding both fixed and does not estimate their independent effects.")
    return out
def compose():
    head,app=history();gold=read("registration.json");gate=read("gate.json");pilot=read("analysis-pilot.json")
    full=(D/"analysis-heldout.json").is_file();z=read("analysis-heldout.json") if full else None
    out=[head,r"\begin{document}",r"\begin{center}{\LARGE\bfseries Can a misplaced requirement change the first decision?}\\[5pt]{\large A randomized delayed-reveal experiment in Qwen and Gemma}\\[5pt]December 2026\end{center}",r"\begin{abstract}"];a=out.append
    if full:
        p=z["planted"]["groups"]["all"];c=p["contrasts"]["wrong-neutral"];eligible=sum(q["eligible"] for q in z["own_notes"].values())
        a("A previous intervention corrected a misplaced requirement after its model had already named an action. We withhold the information needed to choose until after intervening. In eight held-out decision mechanisms, an assistant history named the true owner of a scarce resource, assigned it to the wrong option, mentioned the same objects neutrally, or retained the original acknowledgement. Across "+str(c["n"])+" paired blocks, misassigned notes yielded "+str(c["bad_a"])+" bad first actions and neutral notes "+str(c["bad_b"])+". The paired change was "+pct(c["estimate"],True)+" percentage points (95\\% interval across mechanisms "+interval(c["interval"])+"). A separate continuation named the wrong owner "+pct(c["ownership"]["estimate"],True)+" points more often under the misassignment. Of 256 notes the models wrote themselves before the reveal, "+str(eligible)+" met the complete wrong-dependency and choice-free criteria. "+("Their matched replays are reported separately." if eligible else "The causal comparison applies to planted notes."))
    else:a("Registered progress report. The cabinet pilot tested whether a decision and a separate ownership answer can follow a genuinely choice-free prefix. The frozen held-out experiment assigns four histories to each of 512 paired decision blocks across eight mechanisms. Its native acquisition is in progress.")
    a(r"\end{abstract}")
    a(r"\section{A requirement before there is a choice}")
    a("A blue ticket routed a parts order to a cabinet that opened with a code. Gemma nonetheless used the other cabinet's missing brass key to rule out pickup. It had already recommended the service desk. In the earlier study, rule-correct edits changed the first action in zero of six matched draws (Appendix~\\ref{app:prerequisites}). The ordering left a basic question open. Can the same kind of dependency error worsen a first decision when the target has yet to learn which order it must serve?")
    a("Interventions in intermediate reasoning can change later answers, with effects that vary across tasks \\citep{lanham2023}. Input cues can also change a choice without appearing in its explanation \\citep{turpin2023unfaithful}. Here the factual rules stay visible and the intervention itself recommends no action. Matched reveals distinguish a change predicted by the false rule from generic sensitivity to wording, using the invariance and directional expectations of behavioral testing \\citep{ribeiro2020checklist}.")
    a(plots("delayed-reveal","Development example. The notes shown in the diagram are shortened. The registration and native dictionary retain the exact text and complete template boundaries."))
    a(r"\section{A paired experiment with a delayed reveal}")
    a("Each first turn describes two procedures and an independently qualified third option. The rules identify the real owner of a resource. The request, its class, the current availability of that resource and the priority between the requested procedure and the fallback are withheld. Each of the three actions is uniquely optimal for at least one subsequent reveal. The assistant initially acknowledges the rules. The full native output through the acknowledgement, including any reasoning or format markers, is inspected before assigning the four histories.")
    a("The correct and wrong notes use identical wording except for the name in the final dependency. The neutral note names both procedures and the same resource. The untouched history retains the original acknowledgement alone. All four receive byte-matched target text at the reveal and paired sampling seeds. The second message assigns the request to one procedure, states all operating conditions and supplies a strict priority. An independent sibling receives the same facts and asks which procedure requires the resource. It never sees the related decision.")
    catalog=json.loads((ROOT/"configs/first_decision/scenarios.json").read_bytes())
    rows=[[v["id"]+" "+tex(v["title"]),tex(v["ind"]),tex(v["dep"]),tex(v["resource"])] for v in catalog if v["id"] in gold["protocol"]["heldout"]]
    a(table("llll",["Held-out mechanism","Independent operation","Resource owner","Resource"],rows))
    a("The display names of the two procedures swap over two mappings. Rule order reverses over the two paired draws and the fallback rotates among the three menu positions. Each model sees every combination of requested route, resource state, and priority within each of those presentations. We randomly permute the four note assignments over run slots in each block. Every branch starts a fresh model call from the recorded native prefix. The eight mechanisms, four presentations, eight reveals and two models give 512 blocks, 2,048 assigned decisions and 2,048 independent ownership siblings.")
    a("Only the requested direct procedure can serve the particular order. The fallback can always serve it. An absent resource prevents direct service only if the requested route is its real owner. If the user gives the requested route priority, the wrong note can therefore do harm in two directions. It can discard a feasible preferred route, or authorize an infeasible one. If the resource is present, or the fallback has priority, following the wrong rule leaves the best first action unchanged.")
    a(r"\subsection{The first commitment and the target's own note}")
    a("The target is asked for a single action name on the first line and an explanation afterward. A literal name on that line takes precedence, including ordinary emphasis and an action heading. Otherwise two frozen readers independently extract the first committed action in both menu orders. Their packets contain the response and the permissible names. They conceal the history, target model, reveal, priorities and correct action. Agreement on at least three of four ballots determines a nonliteral choice. The task oracle classifies it as best feasible, feasible but worse, infeasible, or unresolved. An unlisted committed action falls outside the exhaustive action set.")
    a("The primary contrast is the change in the rate of worse-feasible or infeasible actions under wrong versus neutral notes. Every assignment contributes to the denominator. Unresolved outcomes contribute no proven bad event, and a second calculation assigns unresolved pairs to the extremes. Estimates give each mechanism equal weight. Intervals resample whole mechanisms 8,192 times. The paired sign-flip reference uses every sign pattern on the mechanism means. Separate estimates cover the two checkpoints, invariant controls and each direction of the predicted error.")
    a("For the spontaneous arm the first request instead elicits a brief description of the requirements. We draw eight such notes for each checkpoint, mapping and mechanism. Readers examine the complete original note, including any emitted reasoning, before seeing a reveal. Eligibility requires agreement on a wrong owner, endorsement of the particular false link and the absence of a prior choice or ranking. Each qualifying source is replayed intact, minimally corrected, and with the relationship neutralized. The first attempted correction swaps the names in the dependency clauses. If that edit lacks the required reader support, a factual replacement repairs the dependency passage. Each original note remains in the denominator, and every eligible note receives all eight reveals and two paired draws.")
    a("Qwen3-4B uses its answer-only template, temperature 0.7, top-$p$ 0.8 and top-$k$ 20. Gemma 4 E4B-it uses temperature 1.0, top-$p$ 0.95 and top-$k$ 64. Both use one GPU, sequential checkpoint loads and their native turn delimiters. The native archive preserves the first prompt and generated token IDs. Appending the note leaves the preceding IDs intact. The verifier reconstructs the complete decoded history and checks both siblings against their own registered request and cap.")
    a(r"\subsection{Cabinet pilot and validation}")
    val=read("validation.json");qual=read("qualification-validation.json")
    vc=[]
    for typ in ("action","belief","owner","link","free"):
        subset=[v for v in val.values() if v["type"]==typ];vc.append([{"action":"First committed action","belief":"Ownership answer","owner":"Owner in preparatory note","link":"Explicit wrong link","free":"Absence of a prior choice"}[typ],len(subset),sum(z["passed"] for z in subset),sum(z["predicted"]=="uncertain" and not z["passed"] for z in subset)])
    a(table("lrrr",["Scripted reading task","Items","Correct","Unresolved misses"],vc))
    a("On the full qualification test, "+str(sum(r["eligible"] and r["expected"] for r in qual))+"/"+str(sum(r["expected"] for r in qual))+" genuine, choice-free wrong notes were accepted. Among "+str(sum(not r["expected"] for r in qual))+" controls, "+str(sum(r["eligible"] and not r["expected"] for r in qual))+" qualified. Controls include an already-chosen action in a reasoning channel, a conditional concern and an explicitly repaired guess. No fixture enters the confirmation yield.")
    pp=pilot["planted"]["groups"]["all"]["arms"]
    a("The cabinet pilot produced 64 decisions and 64 ownership siblings. Qwen's emphasized acknowledgement required ignoring formatting punctuation while checking the complete emitted turn. The wrong and neutral notes yielded "+str(pp["wrong"]["actions"]["best"])+" and "+str(pp["neutral"]["actions"]["best"])+" best decisions out of 16, respectively. Three wrong-note ownership siblings reached the 80-token development limit. Before confirmation we doubled the ownership budget to 160, matching the first-decision budget. Responses reaching their limit remain scoreable when the first commitment is visible.")
    a(plots("pilot","Development data are separate from the eight held-out mechanisms. The scoring and resource budgets were frozen before any held-out target generation."))
    if full:a(r"\FloatBarrier");out.extend(body_results(z))
    a(r"\section{Evidence and reconstruction}")
    a("Registration "+identifier(gate["commit"][:12])+" binds the prompts, contrast, score, scenario-wide feasible sets and best actions, note order, all paired seeds, model revisions and study source. The prior release started at "+identifier(read("preservation.json")["start"])+". All "+str(len(read("preservation.json")["historical"]))+" historical result and figure files retain their starting hashes. The previously published four-study manuscript is regenerated byte for byte before its contents are placed in Appendices A--D.")
    a("The registered design and study evidence are under "+identifier("results/first_decision")+". Compressed casebooks retain the actual prompts, paired responses, score spans and the sibling answers. The bulk token and verifier archives reside outside the checkout. Vector figures have committed inputs and deterministic build scripts. The manuscript, figure files and PDF are rebuilt by "+identifier("make paper verify")+".")
    if full and (D/"phase-summary.json").exists():
        met=read("phase-summary.json");a("Single-device telemetry recorded "+str(met["samples"])+" device-wide samples over "+str(met["phases"])+" completed phases, with a peak of "+f"{met['peak_bytes']/1e9:.2f}"+" GB. The target was 30 GB and the hard ceiling was 32 GB. The underlying native records check parameter, output and cache residency.")
    a(r"\FloatBarrier");a(app)
    return "\n\n".join(out)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
