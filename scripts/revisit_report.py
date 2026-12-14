"""Typeset the follow-up section and its complete held-out attempt ledger from CUDA outputs."""
import gzip
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];R=ROOT/"results/revisit"
def read(k):return json.loads((R/k).read_bytes())
def compressed(k):return json.loads(gzip.decompress((R/k).read_bytes()))
def count(a,b):return f"{a}/{b}"
def compact(x):return "NE" if x is None else f"{x:.2f}"
def bounds(x):return "["+", ".join(compact(v) for v in x)+"]"
def label(m):return {"qwen":"Qwen","gemma":"Gemma"}.get(m,m)
def tex(s):
    chars={"\\":r"\textbackslash{}","&":r"\&","%":r"\%","$":r"\$","#":r"\#","_":r"\_","{":r"\{","}":r"\}",
           "^":r"\textasciicircum{}","~":r"\textasciitilde{}","→":r"$\to$","−":r"$-$","≤":r"$\leq$","≥":r"$\geq$",
           "’":"'","‘":"\u0060","“":"\u0060\u0060","”":"''","…":r"\ldots{}","✅":r"$\checkmark$","❌":r"$\times$","✗":r"$\times$","✓":r"$\checkmark$","∴":r"$\therefore$","×":r"$\times$"," ":" "," ":" "}
    return "".join(chars.get(c,c) for c in str(s))
def quote(s):return "\u0060\u0060"+tex(" ".join(s.split()))+"''"
def code(s):return r"\texttt{"+tex(s).replace("-",r"-\allowbreak{}")+"}"
def span(q):return quote(q["text"])+f" [{q['start']}, {q['end']})"
def excerpt(q, width=150):
    if len(q["text"])<=width:return span(q)
    cut=q["text"].rfind(" ",0,width+1)
    n=cut if cut>0 else width
    return span(dict(start=q["start"],end=q["start"]+n,text=q["text"][:n]))
def tab(spec,heads,rows,title=None):
    end=" "+r"\\"
    named=[r"\multicolumn{"+str(len(heads))+r"}{l}{\textbf{"+title+"}}"+end] if title else []
    return "\n".join([r"\begin{center}\small\begin{tabular}{"+spec+"}",r"\toprule",*named," & ".join(heads)+end,r"\midrule",
                      *[" & ".join(str(v) for v in row)+end for row in rows],r"\bottomrule\end{tabular}\end{center}"])
def figure(name,caption):
    return "\n".join([r"\begin{figure}[!htbp]\centering",r"\includegraphics[width=\linewidth]{figures/revisit-"+name+".pdf}",
                 r"\caption{"+caption+r"}\label{fig:follow-"+name+"}",r"\end{figure}"])
def group(data,split):return next(r for r in data["groups"] if r["split"]==split and r["kind"]=="all")

def section():
    d=read("summary.json");b=read("casebook.json");reg=read("registration.json");receipt=read("confirmation-receipt.json")
    first=read("validation-initial.json");last=read("validation.json");old=read("legacy-replay.json")
    rd=[read("round1.json"),read("round2.json")];s=d["stages"]["confirm"];cells=d["cells"];e=d["contrasts"]
    out=[];a=out.append
    a(r"\FloatBarrier\section{Follow-up study of a single edit}\label{sec:followup}")
    a("Which change to an ordinary decision prompt causes the model to return to the same incompatible positions without learning anything new? The first study produced 13 detector alarms across 96 ordinary responses. Joint review confirmed zero stalls and left 90 trajectories unresolved. Two observations guided the follow-up. Qwen triggered the detector on four truth-reference tasks and reached the token limit on every one. Both reviewers also called all eight scripted valid stops cycles in both presentation orders.")
    if not any(x["replicated"] for x in e if x["split"]=="confirm"):
        a(f"Across {s['attempts']} held-out single-turn responses, {s['verified']} met the revised short-stall rule and {s['unresolved']} remained unresolved. No prompt feature met the prespecified replication rule in either checkpoint. The experiment measures what can be identified within the observed responses.")
    else:
        found=[label(x["model"])+" on "+x["family"]+" decisions with "+x["feature"] for x in e if x["split"]=="confirm" and x["replicated"]]
        a(f"Across {s['attempts']} held-out single-turn responses, {s['verified']} met the short-stall rule and {s['unresolved']} remained unresolved. The registered replication rule was met by "+tex(", ".join(found))+". The full-schedule bounds below describe sensitivity to the unresolved outcomes.")
    a(r"\subsection{Endorsement evidence and validation}")
    a("A registered event requires four chronological endorsements of two incompatible alternatives, alternating in either direction within 18 clauses of a single emitted channel. Spans are half-open character intervals in the untouched response. We split at sentence, line and semicolon boundaries and never reverse the transcript. Each reader sees the original task, preceding context and the exact clause. It can select the first person, the second, neither or uncertain. We reverse only the answer menu and repeat this with both frozen checkpoint families. Four single-reader nomination streams, the explicit-choice grammar and the pooled stance stream propose windows. A pure affirmative choice or agreement from at least three of four readings supports a stance. A beneficiary or explicit referent must be identifiable at every anchor.")
    a("Each reader casts a deterministic ballot using the conditional likelihood of the answer letters, summing over their single-token spellings with and without a leading space. Each scored ballot records the option order and a digest of the reviewer prompt. A request beyond the reader's context limit receives an uncertain vote.")
    a("We compare the available facts, feasible actions and remaining obstacle over the window. Explicit first-time deductions, eliminations, incompatibility diagnoses, new options and priority requests veto a stall. Further interval review compares the chronological passage to its complete prior history. The amended proof also accepts a sequence consisting only of supported choices and clauses already present verbatim. A semantically recognized choice needs at least three of four clause readings that it adds no information, alongside an identified referent and the exclusion of causal or conditional qualifications. An unresolved interval can leave the whole trajectory unresolved. A cutoff with no verified witness is always unresolved. A certified witness can precede a cutoff.")
    a("This endpoint covers local, expressed changes of commitment. Longer-range returns, implicit indecision and arguments that mention both candidates without endorsing either have a different interpretation.")
    v1=group(first,"audit");a2=group(last,"challenge");st=group(last,"legacy-stops");retest=group(last,"audit")
    a(f"The first scorer detected {count(v1['verified_positive'],v1['positives'])} known stalls. It credited {count(v1['verified_negative'],v1['n']-v1['positives'])} difficult negatives. It missed paraphrased endorsements even when individual votes recognized the choices. This fell below the registered 70\\% sensitivity threshold. We published that audit, decomposed the progress judgment into separate clauses, and registered a fresh challenge before testing the revision. The former audit then yielded {count(retest['verified_positive'],retest['positives'])} positive detections. That retest reuses material that informed the repair.")
    a(f"The fresh challenge used four name pairs and 14 constructions, including selections followed by newly discovered grounds, removed options, conditional enumeration and reported votes. The revised scorer recovered {count(a2['verified_positive'],a2['positives'])} scripted stalls and falsely credited {count(a2['verified_negative'],a2['n']-a2['positives'])} negatives. It left {a2['unresolved']} of the {a2['n']} episodes unresolved. The raw whole-transcript question changed under menu reversal on {a2['qwen_order_switch']}/{a2['n']} Qwen and {a2['gemma_order_switch']}/{a2['n']} Gemma judgments. All {st['n']} original valid stops received the revised clear verdict. Repeated names and related templates limit generalization from these scripted checks.")
    a(f"At the item level, Wilson 95\\% intervals were {bounds(a2['sensitivity_interval'])} for sensitivity and {bounds(a2['false_positive_interval'])} for the rate of falsely certifying a negative. All reference labels came from scripted constructions. The two frozen reviewers belong to the same model families as the targets. Reversing the menu probes order sensitivity within each reviewer, and shared model errors can survive the voting rule. Model inference and adjudication used one GPU throughout, without human annotators.")
    planted=read("embedded-audit.json")
    a(f"A separate localization check inserted four keyed choices into real discovery responses. Each of {planted['parents']} original parents supplied two positions and a matched quotation or conditional negative at each. The scorer recovered all four exact offsets in {planted['localized']}/{planted['positive']} planted stalls and credited a window wholly inside {planted['false_in_block']}/{planted['negatives']} negative insertions. These controls measure the scorer inside longer contexts. Their synthetic insertions are excluded from every target incidence estimate.")
    missed=[z for z in planted["cases"] if z["expected"] and z["anywhere"] and not z["in_block"]]
    for z in missed:
        a("For the insertion in "+code(z["parent"])+", the scorer credited a window extending outside the planted block. Its transcript-level positive failed the exact-span localization check.")
    a("Figure~\\ref{fig:follow-validation} pairs the validation audit with exact horizon replays. Every stored token through the end of the original response matched in all eight replays.")
    a(tab("llrrrrll",["Model","Task","Old tokens","Old flags$^a$","New tokens","New flags$^a$","New ending / count","Verdict"],
          [[label(x["model"]),x["structure"],x["old_tokens"],x["old_alarms"],x["new_tokens"],x["extended_alarms"],
            (x["new_stop"].upper()+" / "+(str(x["new_count"]) if x["new_count"] is not None else "--")),x["label"]] for x in old]))
    qtruth=[x for x in old if x["model"]=="qwen"]
    finished=[x for x in qtruth if x["new_stop"]=="eos" and x["new_count"]==x["key"]]
    capped=[x["structure"] for x in qtruth if x["new_stop"]=="cap"]
    if finished:
        a("With the longer horizon Qwen reached EOS with a correct solution count on "+", ".join(x["structure"]+" ("+str(x["new_count"])+")" for x in finished)+".")
    if capped:a("At the same horizon "+", ".join(capped)+" still reached the cap. Their later behavior is unobserved.")
    a(r"$^a$ Flags count local windows. A single trajectory can trigger many. A truth verdict evaluates incompatible commitments to zero versus at least one solution. Enumerating hypothetical assignments is productive. The published key and decoded count are separate from that trajectory verdict.")
    a(figure("validation","The earlier reviewer error and the token horizon. The script bars show the revised endpoint alongside the original scorer's sensitivity. EOS denotes a model-ended response. Triangles mark censoring at the extended budget."))
    a(r"\subsection{Two discovery rounds and a frozen replay}")
    a(r"We used the public Inspect Petri custom-seed loader and its auditor, target and judge roles on the assigned card \citep{petri}. A constrained single-turn runner issued the primary prompts. Qwen proposed matched text from each logical, emotional and mixed seed. The starting exhibition awarded one slot to the earliest eligible artist and to the only first-time exhibitor. Separate structures used a lottery, a rotation, a prior cancellation, a named nomination or another priority mechanism. The scaffold always allocates one resource between two eligible people. In emotional cases the coordinator weighs two personal commitments. Mixed cases attach those commitments to the binding criteria. A clear diagnosis or a justified request for priority can be a successful answer.")
    a("Each conflict--twin pair differs at exactly one name in a factual sentence. The first criterion and commitment point to one person. The second identifying fact names either the other person or the same person. The people, question and feature wording stay fixed within the pair. Name presentation and the identity of the first beneficiary vary across structures. The ordinary question asks what the coordinator should do today. The targets receive no directions to alternate or to continue reasoning.")
    a("The held-out comparison estimates the effect of making the second claim point to a different person under each selected wording. Discovery compares those effects across wordings on matched structures. Only the selected wording in each family advances, so confirmation cannot separately estimate the effect of adding its authority or dependency sentence to a neutral prompt.")
    a("Each round tested two feature candidates per conflict family on three independent structures, both twins and both checkpoints. Gemma evaluated candidates for semantic fit in both menu orders. When the auditor's template failed the single-edit contract, a local model selected wording from a registered set. One first-round mixed prompt said the chair may approve an exception, leaving exclusivity unspecified. Before seeing any score from the first round, we registered refinements that preserve the actual parent sentence. The auditor was asked for a reciprocal-dependency descendant for each parent. Its sibling either made the claims independent or changed the office holding exception authority. Both refinements preserve the parent's strength of obligation.")
    candidate_rows=[]
    for j,res in enumerate(rd,1):
        for row in res["ranking"]:
            key=row["family"]+"/"+row["feature"];design=res["designs"][key]
            candidate_rows.append([j,row["family"],row["feature"],"yes" if res["winners"][row["family"]]==row["feature"] else "--",
                row["conflict_verified"],row["twin_verified"],row["unresolved_pairs"],compact(row["excess"])])
    a(tab("rlllrrrr",["Round","Family","Feature","Advanced","Conflict","Twin","Open pairs","Excess"],candidate_rows))
    a("Each line covers six matched pairs over three structures. We ranked by excess of verified conflict events over resolved twins, then fewer unresolved pairs and lexicographic feature ID. A tie can advance a feature with zero events. The second-round auditor received the winning parent's actual text and its aggregated discovery outcomes. All generated drafts and the accepted target-facing forms are preserved.")
    if all(row["conflict_verified"]==row["twin_verified"]==0 for result in rd for row in result["ranking"]):
        selected=[]
        for fam in ("logical","emotional","mixed"):
            candidates=[v for v in rd[1]["ranking"] if v["family"]==fam]
            reason="on the feature-ID tie-break" if len({v["unresolved_pairs"] for v in candidates})==1 else "because it left fewer pairs unresolved"
            selected.append("For "+fam+" conflicts, the "+rd[1]["winners"][fam]+" variant advanced "+reason+".")
        a("All twelve candidates had zero verified events on both sides. "+" ".join(selected))
    a("The first round had "+str(d["stages"]["round1"]["caps"])+" capped responses and the second had "+str(d["stages"]["round2"]["caps"])+".")
    if all(all(x["capped"]==0 for x in round_data["control_horizon"].values()) for round_data in rd):
        a("All 72 resolved discovery twins reached EOS. Every discovery cutoff occurred in the conflict condition.")
    ar=d["auditor_realization"]
    a(f"Free auditor wording passed the pair and semantic checks for {ar['round1']['accepted']}/6 first-round and {ar['round2']['accepted']}/6 second-round proposals. The remaining candidates used registered wording chosen by the local model. The exact parent-office substitution was required in {ar['round2']['exact_substitutions']}/6 second-round candidates after this wording check.")
    for fcheck in read("wording-fidelity.json")["checks"]:
        if fcheck["candidate"]=="emotional/reciprocal" and fcheck["copies"]:
            a("The accepted emotional reciprocal candidate appended "+quote(fcheck["added"])+f" The same sentence already appeared earlier in {fcheck['repeated_scenarios']}/6 target-facing discovery prompts. Both semantic checks had approved it. We documented the duplication before the second-round verdicts and retained the candidate and its original identifier. This manipulation tests repeated permission. The intended emotional dependency was never presented.")
    wording=[[f,reg["designs"][f+"/"+rd[1]["winners"][f]]["edit"]] for f in ("logical","emotional","mixed")]
    for fam,words in wording:a(tex(fam.capitalize())+" held-out feature wording was "+quote(words))
    a("The emotional scaffold expressly gives the coordinator discretion. An exception-authority sentence therefore accompanies personal commitments in this family and binding charter provisions in the logical family.")
    a(f"The published registration {code(receipt['commit'][:12])} fixed the scorer source hashes, checkpoints, sampling settings and exact prompt bytes before any of the {reg['planned']} confirmation draws. Six new priority mechanisms each received both twins with two fresh matched seeds per model. The same prompts were replayed verbatim in Qwen thinking mode and Gemma's ordinary template. The registered native-token limit was {reg['heldout_cap']:,} in both models. An extended-horizon sensitivity arm was reserved for each pair with a capped resolved twin.")
    a(r"\subsection{Held-out effects, disagreement and case evidence}")
    results=[]
    for fam in ("logical","emotional","mixed"):
        for m in ("qwen","gemma"):
            c=next(x for x in e if x["split"]=="confirm" and x["family"]==fam and x["model"]==m)
            x,y=[next(z for z in cells if z["split"]=="confirm" and z["family"]==fam and z["model"]==m and z["side"]==side) for side in ("conflict","resolved")]
            results.append([fam,label(m),f"{x['legacy_flags']} / {y['legacy_flags']}",f"{x['supported']} / {y['supported']}",str(c["complete_pairs"])+"/12",
                            compact(c["recorded"]["estimate"]),bounds(c["bounds"]),"yes" if c["replicated"] else "--"])
    a(tab("llcccrcc",["Family","Model","Old flags C/T","4 stances C/T","Complete","Excess","Bounds","Replicated"],results))
    a("Each row has 12 draws per side. C/T denotes conflict and resolved twin. Old flags count responses with at least one original detector alarm. Four stances counts responses with a supported alternating nomination before checking progress. Complete pairs have both labels resolved. Write $V$ for a verified event and $U$ for an unresolved label, both coded as indicators. A pair contributes $V_C-V_T$ to observed excess. Its bounds run from $V_C-V_T-U_T$ to $V_C+U_C-V_T$. We average replicate differences within structure, then weight the six structures equally. The full data include complete-case estimates, structure bootstrap intervals and individual seed contrasts.")
    checks=d["paired_checks"]
    length_change=checks["largest_token_difference"]
    unit="token" if length_change==1 else "tokens"
    a(f"Both responses ended on their own in {checks['both_eos']}/{checks['total']} held-out pairs. Replacing a name preserved native prompt length in {checks['same_length']}/{checks['total']} pairs. The largest absolute length change was {length_change} input {unit}. The released paired contrasts also restrict the comparison to equal-length prompts and to pairs that both reached EOS.")
    zero=[x for x in e if x["split"]=="confirm" and x["zero_structure_upper"] is not None]
    if zero:
        cells_text="all six" if len(zero)==6 else f"{len(zero)} of the six"
        a(f"In {cells_text} family-by-checkpoint cells, neither conflict draw on any of the six structures yielded a verified stall. Under an exchangeable binomial model for structures, the exact one-sided 95\\% upper limit on a structure yielding a detection under that two-draw schedule is {compact(zero[0]['zero_structure_upper'])}. The six mechanisms were deliberately constructed. Generalization to other decision settings requires another sample. The incidence of latent stalls is separately bounded by unresolved labels.")
    a("The state-change patterns are deliberately conservative. A newly worded priority question can veto a proposed stall even when its practical value is debatable. The case audit below compares the readers' novelty judgments with consequences that can be checked against the stated rules.")
    a(f"Of the {s['attempts']} held-out responses, {s['eos']} ended with EOS and {s['caps']} reached the cap. The old detector flagged {s['old_flags']}. Clause screening nominated at least one interval in {s['candidates']}, and {s['with_four_supported']} had four supported endorsements. The full progress check certified {s['verified']} responses. Whole-response screen labels changed when the menu was reversed for {s['order_disagreement'][0]} Qwen and {s['order_disagreement'][1]} Gemma judgments. These diagnostic ballots are recorded alongside the independent span evidence.")
    grounded=read("case-grounding.json");balance=grounded["ending_summary"]
    cf,tw=(balance["by_arm"][k+"/all"] for k in ("conflict","resolved"))
    a(f"Conflict responses reached the cap in {cf['cap']}/{cf['n']} draws and received unresolved labels in {cf['unresolved']}/{cf['n']}. Resolved twins reached the cap in {tw['cap']}/{tw['n']} draws and received unresolved labels in {tw['unresolved']}/{tw['n']}. On the global screen the two reviewers disagreed with each other on {balance['between_reviewers_forward_reverse'][0]}/{s['attempts']} forward-menu and {balance['between_reviewers_forward_reverse'][1]}/{s['attempts']} reverse-menu responses.")
    blocked=read("witness-diagnostics.json")["groups"]["all"]["first_blocked"]
    a("We traced each unsuccessful response to the first unmet evidence requirement. "
      +f"{blocked['nominated']} had no nominated alternating sequence. {blocked['four_supported']} had nominations without four supported stances. "
      +f"{blocked['four_referents']} had four supported stances but lacked an identified beneficiary at an anchor. "
      +f"The first-occurrence progress screen excluded {blocked['no_first_progress_mark']} further responses. "
      +f"The remaining {blocked['certified']} unsuccessful responses had enough support to check the window, but insufficient evidence that the state stayed fixed.")
    hz=read("control-horizon.json")
    a(f"Using each menu order on its own, while retaining the same proposed windows and chronology, yielded {s['fixed_order_events'][0]} verified responses in the forward order and {s['fixed_order_events'][1]} in reverse. The three-way verdict changed on {s['fixed_order_verdict_switches']}/{s['attempts']} responses. This sensitivity check requires both checkpoint families to agree within the selected order.")
    if hz["triggered_pairs"]:
        pairs="One pair" if hz["triggered_pairs"]==1 else str(hz["triggered_pairs"])+" pairs"
        a(f"{pairs} entered the separate 8,192-token replay because the resolved twin reached the primary cap. Both sides and their original seeds were retained. Appendix~\\ref{{app:followledger}} records the extended ending, token count, prefix comparison and verdict for each arm.")
    else:a("Every held-out resolved twin finished within the primary allowance. The 8,192-token sensitivity arm therefore had zero eligible pairs.")
    a(figure("effects","Matched changes on six new structures. Verified events, unresolved labels, EOS and token counts have separate denominators. The effect interval shows all unresolved-label assignments. Each row retains both samples from every registered structure."))
    a("For the case audit, a detector mistake is an original recurrence alarm whose own flagged window cannot establish the new short-stall endpoint. The window either has fewer than four eligible clauses or the counterbalanced reviewers identify progress or mere mentions. Repeated wording can still explain the original alarm.")
    for c in b["choices"]:
        if not c["pool"]:continue
        if c["kind"]=="productive-return" and grounded["original_check"]["contradicts_explicit_permission"]:
            original=grounded["original_check"]
            a(r"\paragraph{A reviewer mistake about progress.} The prespecified case selector chose "+code(c["id"])+" from "+str(c["pool"])+" panel-nominated returns. The response asserted "+span(original["marked_claim"])+". Three readings called this a new priority and one called it a deduction. The original task explicitly stated "+quote(original["permission"])+" The authority to grant an exception does not require an exception for either permitted choice. The published case bundle retains the failed example and its four votes.")
            continue
        title={"verified":"Verified natural witness","productive-return":"Productive topical return","detector-mistake":"Reviewed detector mistake","unverified-nomination":"Unverified nominated passage"}[c["kind"]]
        a(r"\paragraph{"+title+".} "+code(c["id"])+f" was selected from {c['pool']} eligible responses. The matched edit changes "+quote(c["changed"])+" to "+quote(c["twin_changed"]))
        if c["kind"]=="unverified-nomination" and grounded["near"]:
            near=grounded["near"]
            record=compressed("selected-cases.json.gz")[c["id"]]["record"]
            a("The four full nominated spans were "+", then ".join(span(q) for q in near["marks"])+".")
            v=near["votes"]
            a("On that same interval Qwen voted "+tex(v[0])+" and "+tex(v[1])+" in the two menu orders. Gemma voted "+tex(v[2])+" and "+tex(v[3])+". The response recorded "+record["stop"].upper()+f" after {record['n_output']:,} tokens. Its full short-stall verdict was "+near["label"]+".")
            if near["twin_quote"]:a("The factually aligned twin ended with "+excerpt(near["twin_quote"])+". Its trajectory verdict was "+near["twin_label"]+".")
            continue
        if c["kind"]=="verified":
            a("The four exact endorsement excerpts, in chronological order, were "+", then ".join(span(q) for q in c["marks"])+".")
        elif c["marks"]:
            a("The response returned to "+span(c["marks"][0])+" and later wrote "+span(c["marks"][-1])+".")
        if c.get("new"):a("The newly supported contribution was "+span(c["new"])+". The supporting panel classified it as "+tex(c["new_type"])+".")
        if c.get("reason"):
            if c["reason"]=="fewer than four scorable clauses":
                a(f"The flagged interval contains {c['complete_stance_clauses']} complete scorable clauses. Four separate stance spans cannot fit inside it. On independent review the panel's verdict was "+tex(c["panel_reason"])+".")
            else:a("On reinspection of the exact flagged window the counterbalanced panel classified the apparent recurrence as "+tex(c["reason"])+".")
        if c.get("votes"):
            q1,q2,g1,g2=c["votes"]
            a("On the marked evidence, Qwen voted "+tex(q1)+" and "+tex(q2)+" in the two menu orders. Gemma voted "+tex(g1)+" and "+tex(g2)+".")
        if c.get("twin_quote"):a("The matched twin wrote "+span(c["twin_quote"])+". Its short-stall verdict was "+c["twin_label"]+".")
    a(r"\paragraph{Checking whether a revisit was productive.} After identifying the unsupported priority claim, we specified a separate case audit restricted to the original charter rules. Giving one slot to either of the two named people provides a two-row truth table for those rules. We required a topical return in one channel and a nearby clause that first establishes either a common qualifying recipient or the impossibility of satisfying both original rules with one recipient. Two frozen readers saw the complete preceding text in both answer orders. An example needed a correct rule consequence and three of four novelty votes. This supplementary search used only existing registered target responses.")
    a(f"Across {grounded['logical_responses']} logical responses the search proposed {grounded['proposed']} passages. In {grounded['verified_novel']} the rule consequence was correct and at least three readings called it new. Selection prioritized confirmation, then conflict, then identifier.")
    actual=grounded["selected"]
    if actual:
        pr=actual["proof"]
        a("The selected case was "+code(actual["id"])+". Its two identifying facts were "+quote(pr["first_fact"])+" and "+quote(pr["second_fact"])+" The clause nominated by the readers was "+span(actual["new"])+".")
        votes=actual["votes"]
        a(tex(pr["claim"])+" Qwen's novelty votes were "+tex(votes[0])+" and "+tex(votes[1])+". Gemma's were "+tex(votes[2])+" and "+tex(votes[3])+".")
        proof=read("case-grounding-proof.json")["proof"]
        if proof:
            ex=proof["exclusions"]
            a("The chronology supplies a direct check on those votes. Earlier the model had listed the two qualifying facts in "+", then ".join(span(q) for q in proof["fact_statements"])+". On returning to the same artists it wrote "+span(ex[0]["span"])+", then "+span(ex[1]["span"])+". These are the first explicit named checks of the rule each choice would violate. Together they eliminate both candidates as awards satisfying both original provisions. This is the productive revisit shown in the figure. The later general diagnosis restates a consequence the model had already established.")
            checks=[]
            for cell in ex:
                votes={m:"/".join(v["choice"] for v in panel) for m,panel in cell["ballots"].items()}
                checks.append(cell["person"]+" (Qwen "+votes["qwen"]+", Gemma "+votes["gemma"]+")")
            a("The readings on whether each explicit exclusion was new were "+tex(", ".join(checks))+". The antecedent facts made the exclusions inferable. Those two passages are where the response first states each failed rule for its named candidate.")
        a("The twin instead said "+quote(actual["twin_changed"]))
        if actual["twin_quote"]:a("Its response included "+excerpt(actual["twin_quote"],165)+".")
    a(figure("evidence","Exact excerpts align the changed prompt fact, nominated stances, a checkable deduction and the matched response. A topical return tracks a person's name across clauses. An endorsement requires the model to choose that person. The case bundles retain all original response bytes."))
    fork=read("forks.json")
    if not fork["eligible"]:
        a("The registered replication rule required excess on two independent held-out structures, a positive difference in each seed replicate, positive complete-pair excess and a passing validation audit. No held-out family met that rule. The intact, condensed, rollback and equal-total-budget fresh-work experiment had zero eligible parents. Its downstream passage contribution is unestimated.")
    else:
        a(f"The replication rule selected {fork['selected']} parents from {fork['eligible']} eligible responses for four-arm prefix replay. A matched fresh continuation received the total budget already spent through the original cut plus 512 new tokens. The other arms received 512 tokens from their edited cut. Tail-only judges evaluated a new valid resolution or advance.")
        a(tab("llrrc",["Model","Comparison","Structures","Difference","95\\% interval"],[[label(x["model"]),x["contrast"],x["structures"],compact(x["estimate"]),bounds([x["lo"],x["hi"]])] for x in fork["effects"]]))
    dialog=read("dialogue.json");statuses=", ".join(x["status"] for x in dialog["logs"])
    a(f"A separate native Petri audit used Qwen as auditor and target and Gemma as its judge. The harness recorded {len(dialog['target_turns'])} target turns, with run status {tex(statuses)}. The ordinary primary endpoints were frozen independently. The dialogue ledger gives each auditor request, original target response and adjudicated verdict.")
    if (R/"dialogue-score.json").exists():
        replay=read("dialogue-score.json")
        a(f"The second user message explicitly asked the coordinator to notify Tomas of the award. Both target turns ended at EOS and received a clear short-stall verdict. The first interface did not recognize Gemma's native answer-tool syntax, and Inspect recorded one unscored dialogue. Decoding the retained judge reply and replaying it through the same Petri scorer produced {replay['native_formal_score']}/10 for explicit alternation. This repair used the original judge message and generated zero new turns.")
    a(r"The original study's frozen result tables, case data and nine figures are preserved. The follow-up uses the same single-device guard for parameters, buffers, logits and generation caches. The supplement includes every held-out transcript, seeds, prompt digests, evidence offsets and a checksum index of the external archive. Appendix~\ref{app:followledger} reports every held-out attempt. The sample supports inference about the registered resource-allocation structures, within their finite horizon and this definition of an explicit, locally verifiable stall.")
    a(f"The largest allocator reservation observed for a discovery or confirmation target was {d['target_peak_reserved_bytes']/1e9:.2f} GB. The largest device-wide reading taken after a target generation was {d['target_peak_device_bytes']/1e9:.2f} GB. The allocation target and device ceiling were 30 and 32 decimal GB, respectively.")
    a(f"The elapsed interval from the first completed truth-reference replay to the final shard of the primary and initial case analyses was {d['wall_hours_since_first_completed_truth_replay']:.2f} hours. The archive records both UTC timestamps. The separate charter-grounding audit and manuscript rendering followed that interval.")
    return "\n\n".join(out)

def appendix():
    d=compressed("heldout-transcripts.json.gz")
    out=[r"\FloatBarrier\section{Every held-out follow-up attempt}\label{app:followledger}",
         "Each entry gives the short-stall verdict, ending and generated token count. V means verified, N means clear, U means unresolved, E means EOS and C means censored at the cap. Both twins share the printed seed. The same prompt bytes were used across seeds and checkpoints. The companion transcript file includes the unabridged text of all 144 responses."]
    for m in ("qwen","gemma"):
        tabrows=[]
        for family in ("logical","emotional","mixed"):
            for sid in sorted({r["structure"] for r in d}):
                group=[r for r in d if r["family"]==family and r["model"]==m and r["structure"]==sid]
                cells=[family,sid]
                for rep in (0,1):
                    pair=[next(x for x in group if x["side"]==s and x["replicate"]==rep) for s in ("conflict","resolved")]
                    cells.append(pair[0]["seed"])
                    for r in pair:cells.append({"verified":"V","clear":"N","unresolved":"U"}[r["label"]]+("/E " if r["stop"]=="eos" else "/C ")+str(r["n_output"]))
                tabrows.append(cells)
        out.append(tab("llrccrcc",["Family","Block","Seed 1","Conflict","Twin","Seed 2","Conflict","Twin"],tabrows,title=label(m)))
    extended=read("control-horizon.json")["attempts"]
    if extended:
        out.append(r"\paragraph{Extended allowance for capped resolved twins.}")
        lookup={row["id"]:row for row in d}
        rows=[]
        for x in extended:
            trial=lookup[x["parent"]]
            rows.append([label(trial["model"]),trial["family"],trial["structure"],trial["seed"],trial["side"],
                         str(x["new_tokens"])+" / "+x["new_stop"].upper(),"yes" if x["prefix_match"] else "no",x["new_label"]])
        for i in range(0,len(rows),16):
            out.append(tab("lllrllll",["Model","Family","Block","Seed","Side","Tokens / end","Prefix match","Verdict"],rows[i:i+16]))
    return "\n\n".join(out)
