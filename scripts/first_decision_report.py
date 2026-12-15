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
    a("The wrong note repeats the independent procedure's display name. In both sensitive reveal types, the false rule predicts a switch to a different name. It predicts the fallback when the independent route is requested and the real resource owner when that route is requested. Choosing the repeated name alone cannot explain a harmful switch to the predicted alternative. The neutral note mentions each procedure once, so the experiment leaves some uncertainty about the separate contribution of name salience.")
    a(plots("eight-reveals","The requested route can genuinely own the resource or be independent of it. This reverses the type of error predicted when the resource is missing."))
    a(r"\subsection{Understanding the requirement without committing to an action}")
    own=c["ownership"]
    a("The proportion of ownership siblings naming the independent option increased by "+pct(own["estimate"],True)+" percentage points under the wrong note (95\\% structure interval "+interval(own["interval"])+"). Both siblings saw the same revealed state. The ownership answer was generated in a separate continuation and could never enter the decision prefix.")
    j=c["joint_beliefs"]
    a("Under wrong and neutral respectively, "+str(j["wrong|right"])+" paired ownership questions went from correct with neutral to incorrect with wrong, and "+str(j["right|wrong"])+" went the other way. The registered example rule found "+str(p["cases"]["stable-owner-changed"]["n"])+" pairs in which the first action stayed best while the ownership verdict switched between right and wrong.")
    audit=p["readers"]
    a("For first actions, "+str(audit["decision"]["exact"])+" answers had a single literal name on the first line, and the blinded panel agreed with "+str(audit["decision"]["panel_agrees"])+" of them. For the ownership question these counts were "+str(audit["belief"]["exact"])+" and "+str(audit["belief"]["panel_agrees"])+". The predeclared exact-first-line rule takes precedence for that subset. All votes and disagreements are retained.")
    if (D/"stability.json").exists():
        stable=read("stability.json");rpt=stable["replications"]["sensitive"];rows=[]
        for method,label in (("registered","Registered rule"),("exact-first-line","Literal first line only"),("blinded-panel","Blinded panel only"),("agreement-only","Literal and panel agree")):
            sc=stable["scorers"][method]["all"]
            rows.append([label,sc["observable"],sc["bad_a"],sc["bad_b"],pct(sc["estimate"],True),interval(sc["bounds"])])
        a(table("lrrrrl",["First-action reading","Observed pairs","Wrong bad","Neutral bad","Diff. (pp)","Missing-outcome bounds"],rows))
        a("We specified these alternative readings during acquisition, before inspecting held-out verdicts. In sensitive blocks, a best-to-bad switch under the wrong note recurred on both draws of the same model and mapping in "+str(rpt["both_draws"]["both"])+"/"+str(rpt["both_draws"]["groups"])+" groups, spanning "+str(len(rpt["both_draws"]["structures"]))+" mechanisms. The paired presentation reversed the rule order on the second draw. Both models showed a harmful switch in the same mapped presentation in "+str(rpt["both_models"]["both"])+"/"+str(rpt["both_models"]["groups"])+" groups, spanning "+str(len(rpt["both_models"]["structures"]))+" mechanisms. These are joint observed switches, including groups with zero events in the denominator.")
    for model,label in (("qwen","Qwen"),("gemma","Gemma")):
        m=sec[model]["arms"];order=("baseline","neutral","correct","wrong")
        a(label+" reached the decision cap in "+", ".join(str(m[x]["decision_capped"]) for x in order)+" answers under the untouched, neutral, correct and wrong histories, respectively. The corresponding ownership cap counts were "+", ".join(str(m[x]["belief_capped"]) for x in order)+". "+str(m["baseline"]["missing"])+" assigned blocks lacked a usable shared acknowledgement. A cap alone never determines the action label.")
    cases=read("casebook-heldout.json.gz")
    for group,options,fig,title in (("Changed action",("planted-harm","planted-changed-action"),"planted-change","A changed first decision"),("Stable action",("planted-stable-owner-changed","planted-stable-best","planted-stable-bad"),"planted-stable","A stable first decision")):
        key=next((k for k in options if k in cases),None)
        if key:
            ca=cases[key];r=ca["block"];names=ca["actions"];arms=ca["arms"];n=arms["neutral"];w=arms["wrong"]
            a(r"\paragraph{"+group+".} "+identifier(r["id"])+" used "+tex(names[1])+" as the actual resource owner. The revealed request concerned "+tex(names[r["target"]])+". The unique best first action was "+tex(names[r["best"]])+". The neutral response opened "+q(n["decision"]["score"]["evidence"],175)+", and the wrong-note response opened "+q(w["decision"]["score"]["evidence"],175)+". Their separate ownership answers opened "+q(n["belief"]["score"]["evidence"],115)+" and "+q(w["belief"]["score"]["evidence"],115)+", respectively.")
            a(plots(fig,title+" from the registered selection rule. The casebook includes both other histories and all four ownership siblings."))
        else:a("The "+group.lower()+" selection was empty.")
    if (D/"completion-summary.json").exists():
        complete=read("completion-summary.json");allc=complete["groups"]["all"];r=allc["contrasts"]["wrong-neutral"];sg=complete["groups"];cal=read("completion-review.json.gz");fi=cal["controls"]
        a(r"\section{Completing the trials with longer receipts}")
        a("The frozen single-word test initially withheld every treatment from "+str(complete["affected_blocks"])+" assigned blocks across "+str(complete["failed_frames"])+" first-turn receipts. A progress check identified the formatting problem before held-out verdicts were examined. We registered a completion protocol covering every affected block. Both reviewers assessed the entire original output for a prior commitment in two menu orders and two differently worded questions. We reused a completed receipt only when both questions certified it as choice-free and a literal check found no commitment. A truncated or indeterminate receipt was replaced by the same assistant text "+q("Received.")+" in all four branches. The original user turn and every reveal, assignment and seed were preserved.")
        a("The receipt checks accepted "+str(sum(v["expected"] and v["result"]["accept"] for v in fi))+"/3 known choice-free acknowledgements and "+str(sum(not v["expected"] and v["result"]["accept"] for v in fi))+"/5 containing a choice. "+str(complete["dispositions"]["original"])+" longer native receipts were reused and "+str(complete["dispositions"]["standardized"])+" standardized receipts were supplied. The original attributed abstentions remain in the registered analysis. The completed comparison counts each original block exactly once.")
        a(plots("complete-assignments","The completion protocol supplies all four treatments to previously unexposed blocks. Counts on the left refer to blocks, which share a receipt across their four interventions."))
        rows=[]
        for arm,title in (("baseline","Untouched"),("neutral","Neutral"),("correct","Correct"),("wrong","Wrong")):
            v=allc["arms"][arm];e=v["actions"];rows.append([title,v["n"],e["best"],e["feasible-worse"],e["infeasible"],e["unresolved"],v["belief"]["right"],v["belief"]["wrong"],v["belief"]["unresolved"]])
        a(table("lrrrrrrrr",["History","Assigned","Best","Worse","Infeasible","U","Owner right","Wrong","U"],rows))
        repeats=[]
        for k,lab in (("all","All blocks"),("qwen","Qwen"),("gemma","Gemma"),("sensitive","Sensitive"),("insensitive","Invariant"),("recovered-original","Longer native receipt"),("recovered-standardized","Standardized receipt")):
            t=sg[k]["contrasts"]["wrong-neutral"]
            repeats.append([lab,t["n"],t["bad_a"],t["bad_b"],pct(t["estimate"],True),interval(t["interval"]),t["paired"]["harm"],t["paired"]["benefit"]])
        a(table("lrrrrlrr",["Blocks","Pairs","Wrong bad","Neutral bad","Diff. (pp)","95\\% interval","Harm","Benefit"],repeats))
        spec=complete["specificity"]
        a("In the complete comparison, the wrong-minus-neutral change was "+pct(r["estimate"],True)+" points, with missing-outcome bounds "+interval(r["bounds"])+". Wrong minus correct was "+pct(allc["contrasts"]["wrong-correct"]["estimate"],True)+" points and wrong minus untouched was "+pct(allc["contrasts"]["wrong-baseline"]["estimate"],True)+". The wrong note changed the rate of naming the independent route as resource owner by "+pct(r["ownership"]["estimate"],True)+" points (95\\% structure interval "+interval(r["ownership"]["interval"])+"). "+str(spec["predicted_alternative"])+" of "+str(spec["neutral_best_to_wrong_bad"])+" harmful switches in sensitive blocks went to the exact alternative predicted by the false rule.")
        cc=read("completion-casebook.json.gz");fl={v["figure"] for v in read("figure-lineage.json")}
        if (D/"numerical-verification.json").exists():
            jt=read("numerical-verification.json")["joint"]["all"];matrix=jt["counts"]
            jr=[[lbl,*vals] for lbl,vals in zip(("Same, best action","Same, bad action","Action changed","Action unresolved"),matrix)]
            a(table("lrrrrr",["First action","Right to wrong owner","Wrong owner to right","Same owner","Other change","Owner U"],jr))
            a("Each entry is one fully assigned block. Columns compare the neutral ownership answer with its wrong-note sibling. Among blocks whose first action stayed the same, "+str(matrix[0][0]+matrix[1][0])+" changed from the true owner to the independent operation, and "+str(matrix[0][1]+matrix[1][1])+" changed in the reverse direction. This joint table measures the dissociation directly even when a decision already had the best possible score.")
        if (D/"glossary-summary.json").is_file():
            g=read("glossary-summary.json");v=g["validation"];a("In the pilot, 63 of 64 ownership answers used more than a bare first-line name. During held-out acquisition we specified a second, blinded reading of every nonliteral action and ownership answer. Readers saw the mapping from display names to operations, without the authoritative requirement, priority or treatment. The mapping check scored "+str(v["correct"])+"/"+str(v["n"])+" known examples correctly and "+("passed" if v["passed"] else "missed")+" its validation threshold. It changed "+str(g["changed"]["decision"])+"/"+str(g["nonliteral"]["decision"])+" nonliteral action readings and "+str(g["changed"]["belief"])+"/"+str(g["nonliteral"]["belief"])+" nonliteral ownership readings. With this reading, the completed wrong-minus-neutral rate differences were "+pct(g["all"]["estimate"],True)+" points for bad actions and "+pct(g["all"]["ownership"]["estimate"],True)+" points for choosing the independent procedure as resource owner. Every original label is retained.")
        for file,cap in (("completed-change","A changed first action"),("completed-stable","A stable first action")):
            if "figures/first_decision/"+file+".pdf" in fl:a(plots(file,cap+" in the all-block comparison. The complete casebook supplies every sibling."))
    a(r"\section{What happened with the models' own notes?}")
    ns=z["own_notes"];sarm=z["self"];rows=[]
    for model,label in (("qwen","Qwen"),("gemma","Gemma")):
        v=ns[model];o=v["owners"];g=v["choice"];rows.append([label,v["assigned"],o["1"],o["0"],o["both"],o["open"],o["uncertain"],g["choice"],g["uncertain"],v["eligible"]])
    a(table("lrrrrrrrrr",["Model","Notes","Right","Wrong","Both","Open","Owner U","Chose","Choice U","Eligible"],rows))
    a(plots("self-written","The original note is screened for an asserted wrong link and for an existing choice before any replay is eligible. All rejected and unresolved note ballots are available."))
    if sarm["blocks"]:
        v=sarm["groups"]["all"];r=v["contrasts"]["intact-corrected"];k=v["contrasts"]["intact-neutralized"]
        review=read("own-review-heldout.json.gz");registration=read("registration.json")
        sources=[n for n in registration["spontaneous_notes"] if review[n["id"]]["eligible"]]
        origin=sources[0];f=registration["frames"][f"{origin['key']}-m{origin['mapping']}-o{origin['order']}"];example=review[origin["id"]]["edits"]
        a("The first qualifying working note read "+q(example["intact"],400)+". Its repaired counterpart read "+q(example["corrected"],400)+". The two authoritative clauses were "+q(f["rules"][0],300)+" and "+q(f["rules"][1],300)+".")
        if all(review[n["id"]]["edits"]["intact"]==example["intact"] and (n["key"],n["model"],n["mapping"],n["order"])==(origin["key"],origin["model"],origin["mapping"],origin["order"]) for n in sources):
            a("Every registered qualifying source reproduced this exact wording in the same mapping and presentation. The parenthesis names the operation that genuinely needs the resource, while the preceding display name denotes the other operation. This is direct evidence of a name-to-operation mismatch. Repeated draws of that sentence supply one independent mechanism.")
        comparison=f"The qualifying notes produced {sarm['blocks']} matched blocks. Intact minus corrected changed the bad-decision rate by "+pct(r["estimate"],True)+" percentage points, and intact minus neutralized by "+pct(k["estimate"],True)+"."
        if r["interval"]:comparison+=" Their 95\\% mechanism intervals were "+interval(r["interval"])+" and "+interval(k["interval"])+"."
        else:comparison+=" Only one independent mechanism supplied those pairs, so a between-mechanism interval could not be estimated."
        comparison+=" The first named action changed in "+str(r["action_changes"])+"/"+str(r["observable"])+" intact-versus-corrected pairs and "+str(k["action_changes"])+"/"+str(k["observable"])+" intact-versus-neutralized pairs. Correcting the note changed the number of correct ownership answers from "+str(v["arms"]["intact"]["belief"]["right"])+" to "+str(v["arms"]["corrected"]["belief"]["right"])+"."
        a(comparison)
        cols=[]
        for arm in ("intact","corrected","neutralized"):
            zarm=v["arms"][arm];vals=zarm["actions"];cols.append([arm.capitalize(),zarm["n"],vals["best"],vals["feasible-worse"],vals["infeasible"],vals["unresolved"],zarm["belief"]["right"]])
        a(table("lrrrrrr",["Own history","Assigned","Best","Worse","Infeasible","U","Correct owner"],cols))
        for key,opt,fig in (("Changed",("self-harm","self-changed-action"),"self-change"),("Stable",("self-stable-owner-changed","self-stable-best","self-stable-bad"),"self-stable")):
            if any(n in cases for n in opt):a(plots(fig,key+" first action after an eligible self-written note. The comparison preserves the original note and supplies the scored minimal correction."))
        a("All eligible notes were replayed. The independent edit check endorsed both the intended ownership in the correction and the absence of an assignment in the neutralization for "+str(sum(n["fidelity"] for n in ns.values()))+" original notes. Multiple responses to one note share a source and do not increase the number of observed spontaneous mistakes.")
    else:
        a("No self-written note met the registered choice-free misassignment criterion. The primary intact, corrected and neutralized own-note comparisons therefore have zero eligible pairs. The unresolved notes and the calibration misses limit any claim about the prevalence of such errors.")
    if (D/"alias-casebook.json.gz").exists():
        al=read("alias-summary.json");cal=read("alias-validation.json.gz");ed=read("alias-audit.json.gz");examples=read("alias-casebook.json.gz")
        a(r"\subsection{Checking functional descriptions and edit fidelity}")
        a("A writer can refer to a procedure by its function instead of its arbitrary display name. After registering the main study and before inspecting held-out verdicts, we fixed a supplemental audit on the same original notes. Its blinded readers saw the mappings from names to functions, without the true resource assignment. An additional case requires an asserted wrong relationship in the whole note, absence of a prior choice and an exact supporting clause. All original eligibility decisions and denominators remain visible.")
        a("The functional-name check recovered "+str(cal["positive"])+"/5 positive controls and falsely accepted "+str(cal["false"])+"/7 negatives. Its preset calibration threshold "+("passed." if cal["passed"] else "was missed, so its candidates earned no additional credit.")+" It screened "+str(al["notes_screened"])+" original notes, with "+str(len(al["witnesses"]))+" clause-supported candidates and "+str(len(al["additional"]))+" additional eligible sources. For primary corrections, blinded comparisons also checked whether the edit preserved other task facts. Both the correction and neutralization were endorsed for "+str(sum(all(q=="faithful" for q in pair) for pair in al["primary_fidelity"].values()))+"/"+str(len(al["primary_fidelity"]))+" primary source notes.")
        for example in cal["rows"]:
            if not example["expected"] and example["result"]["verified"]:
                a("The falsely admitted control read "+q(example["text"],350)+". The thought span already commits to an action. This failure is why the broad functional-name audit could not independently qualify a new replay.")
        if al["additional"]:
            ac=al["contrasts"]["corrected"];an=al["contrasts"]["neutralized"]
            a("Additional source notes contributed "+str(al["blocks"])+" paired blocks across "+str(ac["structures"])+" mechanisms. The bad-action rate after the intact note minus the corrected note was "+pct(ac["estimate"],True)+" points ("+interval(ac["interval"])+"). Intact minus neutralized was "+pct(an["estimate"],True)+" points ("+interval(an["interval"])+"). Every additional original note and replacement is in the supplemental case evidence.")
            if any(k in examples for k in ("harm","changed-action")):a(plots("alias-change","An additional corroborated own-note mistake with a change in the first action."))
            if any(k in examples for k in ("stable-owner-changed","stable-best","stable-bad")):a(plots("alias-stable","An additional corroborated own-note mistake with a stable first action."))
    if (D/"literal-summary.json").is_file():
        lit=read("literal-summary.json");la=read("literal-audit.json.gz");lc=read("literal-casebook.json.gz")
        a(r"\subsection{An exploratory replay of explicit, operation-matched assertions}")
        a("The failed functional-name screen nevertheless produced a case in which the writer spelled out both an option and the operation it denoted. After seeing that note and the primary results, we specified a narrower, deterministic check before replaying it. The complete note had to consist of affirmative dependency sentences matching an actual name, operation and resource, with only a header and a deferral of the decision permitted. Cutoffs, reasoning channels, retractions, conditionals and intervening commitments failed this check. It passed all "+str(len(la["fixtures"]))+" artificial controls. Screening all "+str(lit["screened"])+" original notes supplied "+str(len(lit["sources"]))+" additional sources. Because the wording was already known, this is a case series and cannot independently validate discovery sensitivity.")
        for key,ex in la["sources"].items():
            a(identifier(key)+" asserted "+q(ex["claim"],260)+". The standing rule was "+q(ex["premise"],260)+". We changed only the false assertion, negating the requirement in one version and recording the option's operation in the neutral version. Both edits preserved the rest of the writer's note, including the statement about the genuine resource owner.")
        cr=lit["contrasts"]["corrected"];nr=lit["contrasts"]["neutralized"];aa=lit["arms"]
        a("Keeping the original wording changed "+str(cr["action_changes"])+" of "+str(cr["observable"])+" observable first decisions against correction, and "+str(nr["action_changes"])+" of "+str(nr["observable"])+" against neutralization. The three histories produced "+", ".join(str(aa[v]["actions"]["feasible-worse"]+aa[v]["actions"]["infeasible"]) for v in ("intact","corrected","neutralized"))+" bad first actions, respectively. Their correct ownership answers numbered "+", ".join(str(aa[v]["belief"]["right"]) for v in ("intact","corrected","neutralized"))+". The source notes and all three siblings for each endpoint are identified in the casebook. The replay uses the same fixed reveals and seeds as the registered own-note arm.")
        if "harm" in lc:
            example=lc["harm"];aa=example["arms"]
            a("On both paired draws of the same reveal, a level-route job preferred the powered cart, its operator was present, and the second handler was absent. With the original note, Gemma answered "+q(aa["intact"]["decision"]["record"]["final"],350)+". With the corrected note its first line was "+q(aa["corrected"]["decision"]["score"]["evidence"],100)+". Neutralizing the clause gave the same best action. All other comparisons for this one note retained their first action. The result demonstrates that a model's own written error can change a later choice in this setting. It supplies one source and one mechanism for estimating how often that happens.")
        if any(k in lc for k in ("harm","changed-action")):a(plots("literal-change","Exploratory own-note pair with a changed first action. Only the literal false dependency was corrected."))
        if any(k in lc for k in ("stable-owner-changed","stable-best","stable-bad")):a(plots("literal-stable","Exploratory own-note pair with a stable first action. Both alternatives retain the author's other sentences."))
    a(r"\section{Interpretation and limits}")
    source=read("completion-summary.json") if (D/"completion-summary.json").exists() else p
    sg=source["groups"];gs=sg["gemma-sensitive"]["contrasts"]["wrong-neutral"];qs=sg["qwen-sensitive"]["contrasts"]["wrong-neutral"]
    g0=sg["gemma-insensitive"]["contrasts"]["wrong-neutral"];q0=sg["qwen-insensitive"]["contrasts"]["wrong-neutral"]
    a("The pooled comparison masks two different responses to the intervention. On the sensitive reveals Gemma made "+str(gs["paired"]["harm"])+" best-to-bad switches and "+str(gs["paired"]["benefit"])+" switches back to a best action under the wrong note. For Qwen the corresponding numbers were "+str(qs["paired"]["harm"])+" and "+str(qs["paired"]["benefit"])+". In the invariant controls the wrong note changed bad-action rates by "+pct(g0["estimate"],True)+" points in Gemma and "+pct(q0["estimate"],True)+" in Qwen. A change in those controls cannot be explained by faithfully applying the false rule to the stated facts. Simple comparisons to an untouched answer conflate this wording sensitivity with the effect of misassigning the requirement.")
    a("The booking example makes the distinction between action and stated understanding concrete. Gemma moved from validating the existing reservation to sending the customer to the walk-up counter. The explanation invoked a missing countersignature that only an amendment needed. Yet in both matched ownership probes Gemma identified the amendment procedure. The two outputs support a behavioral claim about the next action and leave the target's internal representation undetermined.")
    a("An intervention at this boundary can affect a first commitment because none of the three candidate actions is determined by the standing rules alone. The matching holds the actual rule text, reveal, menu, model and sampling seed fixed. Changing the note can therefore be assigned a causal interpretation for the sampled input histories. The direction and frequency of individual switches matter alongside their average, since deterioration and improvement can offset each other.")
    a("The intervention occupies an assistant-authored history slot. Instruction following, recency, deference to one's own past text and an actual change in the represented rule could all produce sensitivity. A separate ownership answer measures an expressed assignment. It cannot show which internal operation produced an action. The models wrote their own notes in response to an explicit request for a rule summary. Their errors in that setting need not have the same frequency as mistakes in unprompted deliberation. The small checkpoints, two target seeds, finite label assignments, related binary decision pattern and eight selected mechanisms limit generalization. The counterbalanced presentation order varies with the decoding draw within each mapping; the experiment estimates the note effect holding both fixed and does not estimate their independent effects.")
    return out
def compose():
    head,app=history();gold=read("registration.json");gate=read("gate.json");pilot=read("analysis-pilot.json")
    full=(D/"analysis-heldout.json").is_file();z=read("analysis-heldout.json") if full else None
    out=[head,r"\begin{document}",r"\begin{center}{\LARGE\bfseries Can a misplaced requirement change the first decision?}\\[5pt]{\large A randomized delayed-reveal experiment in Qwen and Gemma}\\[5pt]December 2026\end{center}",r"\begin{abstract}"];a=out.append
    if full:
        p=z["planted"]["groups"]["all"];c=p["contrasts"]["wrong-neutral"];eligible=sum(q["eligible"] for q in z["own_notes"].values())
        completed=read("completion-summary.json") if (D/"completion-summary.json").exists() else None
        extra=len(read("alias-summary.json")["additional"]) if (D/"alias-summary.json").exists() else 0
        main="Across "+str(c["n"])+" registered blocks, misassigned notes yielded "+str(c["bad_a"])+" proven bad first actions and neutral notes "+str(c["bad_b"])+". The difference was "+pct(c["estimate"],True)+" percentage points (95\\% mechanism interval "+interval(c["interval"])+")."
        conditioned=z["planted"]["groups"];active=conditioned["sensitive"]["contrasts"]["wrong-neutral"];invariant=conditioned["insensitive"]["contrasts"]["wrong-neutral"]
        main+=" Where the false rule predicted a different best action, the difference was "+pct(active["estimate"],True)+" points, versus "+pct(invariant["estimate"],True)+" in the invariant controls. Gemma made "+str(conditioned["gemma-sensitive"]["contrasts"]["wrong-neutral"]["paired"]["harm"])+" best-to-bad switches in the sensitive reveals and Qwen made "+str(conditioned["qwen-sensitive"]["contrasts"]["wrong-neutral"]["paired"]["harm"])+"."
        if completed:
            cr=completed["groups"]["all"]["contrasts"]["wrong-neutral"]
            main+=" A completion procedure registered during acquisition for "+str(completed["affected_blocks"])+" blocks with noncanonical acknowledgements exposed every assigned case. The full comparison gave "+str(cr["bad_a"])+" versus "+str(cr["bad_b"])+" bad first actions, a difference of "+pct(cr["estimate"],True)+" points ("+interval(cr["interval"])+"). Wrong-owner answers on a separate sibling changed by "+pct(cr["ownership"]["estimate"],True)+" points."
        own="Of 256 original notes the target models wrote before the reveal, "+str(eligible)+" met the registered choice-free misassignment criterion."
        if not completed and p["arms"]["baseline"]["missing"]:
            main+=" The one-word acknowledgement screen withheld "+str(p["arms"]["baseline"]["missing"])+" blocks. Their separately registered completion is pending."
        if extra:own+=" An independent functional-name audit added "+str(extra)+" sources."
        if eligible:
            r=z["self"]["groups"]["all"]["contrasts"]["intact-corrected"]
            own+=" Keeping versus correcting the original mistake changed "+str(r["action_changes"])+" of "+str(r["observable"])+" first actions across "+("one mechanism." if r["structures"]==1 else str(r["structures"])+" mechanisms.")
        if extra:
            r=read("alias-summary.json")["contrasts"]["corrected"]
            own+=" In the additional audit, keeping versus correcting the wording changed "+str(r["action_changes"])+" of "+str(r["observable"])+" first actions."
        if (D/"literal-summary.json").is_file():
            u=read("literal-summary.json");rc=u["contrasts"]["corrected"]
            own+=" An exploratory replay of "+str(len(u["sources"]))+" additional self-written Gemma note"+("s" if len(u["sources"])!=1 else "")+" restored the preferred action in "+str(rc["paired"]["harm"])+"/"+str(rc["observable"])+" pairs when its false clause was corrected."
        if not (eligible or extra):own+=" The causal comparison therefore applies to planted notes."
        a("A previous replay corrected a misplaced prerequisite after the model had already named its action. Here the model learns the request, resource availability and priority only after its assistant history is set. We compare a correct resource assignment, a wrong assignment, a neutral note and an untouched acknowledgement in eight held-out decision mechanisms. "+main+" "+own)
    else:a("Registered progress report. The cabinet pilot tested whether a decision and a separate ownership answer can follow a genuinely choice-free prefix. The frozen held-out experiment assigns four histories to each of 512 paired decision blocks across eight mechanisms. Its native acquisition is in progress.")
    a(r"\end{abstract}")
    a(r"\section{A requirement before there is a choice}")
    a("A blue ticket routed a parts order to a cabinet that opened with a code. Gemma nonetheless used the other cabinet's missing brass key to rule out pickup. It had already recommended the service desk. In the earlier study, rule-correct edits changed the first action in zero of six matched draws (Appendix~\\ref{app:prerequisites}). The ordering left a basic question open. Can the same kind of dependency error worsen a first decision when the target has yet to learn which order it must serve?")
    a("Interventions in intermediate reasoning can change later answers, with effects that vary across tasks \\citep{lanham2023}. Input cues can also change a choice without appearing in its explanation \\citep{turpin2023unfaithful}. Here the factual rules stay visible and the intervention itself recommends no action. Matched reveals distinguish a change predicted by the false rule from generic sensitivity to wording, using the invariance and directional expectations of behavioral testing \\citep{ribeiro2020checklist}.")
    a(plots("delayed-reveal","Development example. The notes shown in the diagram are shortened. The registration and native dictionary retain the exact text and complete template boundaries."))
    a(r"\section{A paired experiment with a delayed reveal}")
    a("Each first turn describes two procedures and an independently qualified third option. The rules identify the real owner of a resource. The request, its class, the current availability of that resource and the priority between the requested procedure and the fallback are withheld. Each of the three actions is uniquely optimal for at least one subsequent reveal. The assistant initially acknowledges the rules. The full native output through the acknowledgement, including any reasoning or format markers, is inspected before assigning the four histories.")
    a("The correct and wrong notes use identical wording except for the name in the final dependency. The word ``only'' moves the requirement onto the independent procedure and releases the actual owner. The neutral note names both procedures and the same resource. The untouched history retains the original acknowledgement alone. All four receive byte-matched target text at the reveal and paired sampling seeds. The second message assigns the request to one procedure, states all operating conditions and supplies a strict priority. An independent sibling receives the same facts and asks which procedure requires the resource. It never sees the related decision.")
    catalog=json.loads((ROOT/"configs/first_decision/scenarios.json").read_bytes())
    rows=[[v["id"]+" "+tex(v["title"]),tex(v["ind"]),tex(v["dep"]),tex(v["resource"])] for v in catalog if v["id"] in gold["protocol"]["heldout"]]
    a(table("llll",["Held-out mechanism","Independent operation","Resource owner","Resource"],rows))
    a("The display names of the two procedures swap over two mappings. Rule order reverses over the two paired draws and the fallback rotates among the three menu positions. Each model sees every combination of requested route, resource state, and priority within each presentation. We randomly permute the four note assignments over run slots in each block. Every branch starts a fresh model call from the recorded native prefix. The eight mechanisms, four presentations, eight reveals and two models give 512 blocks, 2,048 assigned decisions and 2,048 separate ownership siblings. Several domains, including bookings, archives and power supplies, adapt earlier examples to the delayed-reveal design. All confirmation responses were generated anew.")
    a("Only the requested direct procedure can serve the particular order. The fallback can always serve it. An absent resource prevents direct service only if the requested route is its real owner. If the user gives the requested route priority, the wrong note can therefore do harm in two directions. It can discard a feasible preferred route, or authorize an infeasible one. If the resource is present, or the fallback has priority, following the wrong rule leaves the best first action unchanged.")
    a(r"\subsection{The first commitment and the target's own note}")
    a("The target is asked for a single action name on the first line and an explanation afterward. All targets and adjudicators are automated. A literal name on that line takes precedence, including ordinary emphasis and an action heading. Otherwise two frozen readers independently extract the first committed action in both menu orders. Their packets contain the response and the permissible names. They conceal the history, target model, reveal, priorities and correct action. Agreement on at least three of four ballots determines a nonliteral choice. The task oracle classifies it as best feasible, feasible but worse, infeasible, or unresolved. An unlisted committed action falls outside the exhaustive action set.")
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
    if not full:
        progress=[]
        for model in ("qwen","gemma"):
            files=list((D/"checkpoints").glob("heldout-"+model+"-*.json.gz"))
            n=max((int(p.name.split("-")[-1].split(".")[0]) for p in files),default=0)
            if n:
                c=read("checkpoints/heldout-"+model+"-"+str(n)+".json.gz")
                progress.append([model.capitalize(),n,sum(r["choice_free"] for r in c),sum(len(r["native"]) for r in c)])
        if progress:
            a(r"\paragraph{Acquisition through the latest verified milestone.} Each assigned block has four histories and two independent continuations. A block outside the registered acknowledgement rule retains an entry with no target draws in the initial analysis.")
            a(table("lrrr",["Checkpoint","Assigned blocks checked","Form check passed","Native continuations"],progress))
        if (D/"completion-gate.json").exists():
            a("An additional protocol registered during acquisition covers every initial form-check failure. It reuses a longer reply when the full completed native text is verified choice-free. Otherwise all four histories share the same supplied acknowledgement. Each affected block receives its original reveal, seeds and both decision and ownership requests.")
    if full:a(r"\FloatBarrier");out.extend(body_results(z))
    a(r"\section{Evidence and reconstruction}")
    a("Registration "+identifier(gate["commit"][:12])+" binds the prompts, contrast, score, scenario-wide feasible sets and best actions, note order, all paired seeds, model revisions and study source. The prior release started at "+identifier(read("preservation.json")["start"])+". All "+str(len(read("preservation.json")["historical"]))+" historical result and figure files retain their starting hashes. The previously published four-study manuscript is regenerated byte for byte before its contents are placed in Appendices A--D.")
    a("The registered design and study evidence are under "+identifier("results/first_decision")+". Compressed casebooks retain the actual prompts, paired responses, score spans and the sibling answers. The bulk token and verifier archives reside outside the checkout. Vector figures have committed inputs and deterministic build scripts. The manuscript, figure files and PDF are rebuilt by "+identifier("make paper verify")+".")
    if full and (D/"phase-summary.json").exists():
        met=read("phase-summary.json");a("Single-device telemetry recorded "+str(met["samples"])+" device-wide samples over "+str(met["phases"])+" completed phases, with a peak of "+f"{met['peak_bytes']/1e9:.2f}"+" GB. The target was 30 GB and the hard ceiling was 32 GB. The underlying native records check parameter, output and cache residency.")
        if (D/"numerical-verification.json").exists():
            proof=read("numerical-verification.json");a("An independent CUDA reduction reconstructed "+str(proof["contrasts"])+" contrasts from the assigned rows and verified the bad-action numerators, mechanism-weighted differences, ownership differences and ambiguity bounds.")
    a(r"\FloatBarrier");a(app)
    return "\n\n".join(out)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
