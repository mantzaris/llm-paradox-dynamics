"""Insert the new control results before seven complete historical studies."""
import hashlib
import re
from control_replay_figures import ROOT, read
from detours_report import demote
from prerequisite_report import table
from priority_report import compose as previous
from revisit_report import code as identifier, tex

def history():
    s=previous()
    req=read("preservation.json")
    if hashlib.sha256(s.encode()).hexdigest()!=req["previous_paper"]["report.tex"]:
        raise ValueError("Starting manuscript changed")
    head,body=s.split(r"\begin{document}",1)
    front,body=body.split(r"\end{abstract}",1)
    abstract=front.split(r"\begin{abstract}",1)[1]
    mark=r"\clearpage\appendix\section{Original loop study}"
    priority,appendices=body.split(mark,1)
    older,bib=appendices.rsplit(r"\FloatBarrier\bibliographystyle",1)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda _:r"\hypersetup{pdftitle={Ordinary Qwen continuations and first choices},pdfsubject={A held-out recurrence audit and exact priority replay}}",head)
    app=mark+older+r"\clearpage\section{Does factual correction respect the user's priority?}\label{app:priority}"+"\n"+abstract+"\n"+demote(priority)+r"\FloatBarrier\bibliographystyle"+bib
    return head,app

def figure(name,caption):
    return r"\begin{figure}[!htbp]\centering\includegraphics[width=\linewidth]{figures/control_replay/"+name+r".pdf}\caption{"+caption+r"}\label{fig:control-"+name+r"}\end{figure}"
def frac(x):return f"{x['hits']}/{x['n']}"
def interval(ci,mult=100):
    return "---" if not ci else "["+", ".join(f"{v*mult:.1f}" for v in ci)+"]"
def q(s):
    return "\u0060\u0060"+tex(s)+"''"
def trans(text):
    return r"\par ".join(tex(line) for line in text.strip().splitlines() if line.strip())
def both(a,b):
    return (r"\begin{center}\begin{minipage}[t]{.475\linewidth}{\small\bfseries Neutral factual message}\par\small "+trans(a)+
            r"\end{minipage}\hfill\begin{minipage}[t]{.475\linewidth}{\small\bfseries Factual correction}\par\small "+trans(b)+
            r"\end{minipage}\end{center}")
def endpoints(c,p,g,cond):return c["arms"]["/".join((p,g,cond))]
def comp(z,p,g):return z["comparisons"][p+"/"+g+"/paired"]
def n(z,k):return z["flows"][k]["n"]
def audit_example():
    roster=read("review-assignment.json");contexts=read("review-contexts.json.gz")
    outcomes=read("recurrence-outcomes.json.gz")
    ballots=[read("review-"+m+".json.gz") for m in ("qwen","gemma")]
    if not roster:return []
    flagged=sorted((r for r in outcomes if r["alarms"]),key=lambda r:(not r["terminal_alarm"],r["id"]))
    uid=flagged[0]["id"] if flagged else sorted(roster)[0]
    ix=flagged[0]["alarms"][-1]["at"] if flagged else max(map(int,roster[uid]))
    pairs=[("Audited ordinary continuation",uid,ix)]
    mate=next((k for k,ws in roster.items() if any("matched control for "+uid in why for why in ws.values())),None)
    if mate:pairs.append(("Matched unalarmed continuation",mate,max(map(int,roster[mate]))))
    out=[r"\subsection{Exact evidence at an audited move}","For display we take the first terminal-alarm example by identifier, then the first alarm if none is terminal, then the first audited control if no alarm occurs."]
    for title,k,i in pairs:
        ctx=contexts[k];m=ctx["moves"][i]
        ending=m["text"][:255]
        if len(ending)<len(m["text"]):ending=ending.rsplit(" ",1)[0]
        out.append(r"\paragraph{"+title+".} "+identifier(k)+". Move "+str(i+1)+", response characters "+str(m["start"])+"--"+str(m["start"]+len(ending))+".")
        out.append(r"\begin{quote}\small "+q(ending)+(" (excerpt)" if len(ending)<len(m["text"]) else "")+r"\end{quote}")
        labels=[v["label"]["choice"] for b in ballots for v in b[k]["votes"][str(i)]]
        out.append("Qwen assigned "+tex(labels[0])+" and "+tex(labels[1])+" across orders. Gemma assigned "+tex(labels[2])+" and "+tex(labels[3])+". Context and each judge's own supporting quotation are retained with this replay ID.")
    return out
def selection(c,why):
    out=[r"\subsection{"+why+"}", "Source "+identifier(c["id"])+". The original note read",r"\begin{quote}\small "+trans(c["note"])+r"\end{quote}"]
    a=out.append
    rank="alternative";g="neutral"
    left=endpoints(c,rank,g,"neutral");right=endpoints(c,rank,g,"correction");rem=endpoints(c,rank,"ranking","correction")
    first=c["names"][1-c["focal"]]
    a("The user ranked "+q(first)+" first. The correction and its matched reminder preceded that reveal. The two complete printed answers were")
    a(both(left["endpoints"]["decision"]["final"],right["endpoints"]["decision"]["final"]))
    a(r"\begin{flushleft}\footnotesize Neutral replay "+identifier(left["id"]+"-decision")+r"\\ Corrected replay "+identifier(right["id"]+"-decision")+r"\end{flushleft}")
    a("In independent continuations from the corrected history, Qwen answered the resource question with "+q(right["endpoints"]["ownership"]["final"].strip())+" and the preference question with "+q(right["endpoints"]["preference"]["final"].strip())+".")
    a("Adding the ranking reminder to that correction produced the following first decision.")
    a(r"\begin{quote}\small "+trans(rem["endpoints"]["decision"]["final"])+r"\end{quote}")
    a(r"{\footnotesize Replay "+identifier(rem["id"]+"-decision")+".}")
    other_l=endpoints(c,"corrected","neutral","neutral");other_r=endpoints(c,"corrected","neutral","correction")
    a("With the priority reversed, the user ranked "+q(c["names"][c["focal"]])+" first. The first printed lines under the neutral factual message and the correction were "+q(other_l["endpoints"]["decision"]["printed"]["line"])+" and "+q(other_r["endpoints"]["decision"]["printed"]["line"])+".")
    return out

def compose():
    head,app=history()
    z=read("summary.json");r=z["recurrence"];f=r["full"];old=r["original"];qwen=read("priority-analysis.json.gz")
    cases=read("priority-cases.json.gz");p=qwen["planted"];a=qwen["accurate"];agree=z["priority"]["agreement"]
    reading=read("reading-checks.json")
    u=comp(p,"corrected","neutral");v=comp(p,"alternative","neutral")
    h=p["protection"]["harms"];res=p["protection"]["rescues"]
    out=[head,r"\begin{document}",r"\begin{center}{\LARGE\bfseries Ordinary Qwen continuations and first choices}\\[4pt]{\large A held-out recurrence audit and an exact replay of factual corrections}\\[4pt]December 2026\end{center}",r"\begin{abstract}"]
    add=out.append
    add(f"On {r['structures']} held-out decision structures, {frac(f['tail_alarm'])} untreated continuations reached their token limit with a late semantic recurrence alarm. Four-way blinded review confirmed {f['verified_terminal']['hits']} terminal stalls by the registered criterion. In a separate experiment, {agree['decision']['same_choice']} of {agree['decision']['n']} first printed choices agreed with the archived Qwen decisions. Correcting a planted note restored {n(u,'rescue')} first choices when the corrected option ranked first and displaced the preferred alternative in {v['to_corrected']['n']} of {v['n']} pairs. The ordinary replays establish reference rates for specified contexts and seeds. The effect of a learned prompt on either outcome remains unmeasured.")
    add(r"\end{abstract}")
    add(r"\section{What ordinary replay can establish}")
    add(r"Mehdi Yazdani proposed the matched mid-response comparison in PR~1, source commit \nolinkurl{74a6c7d} \citep{yazdani2026comparison}. We implemented the ordinary-control branch in a separate runner on the seven-study release \nolinkurl{2198578}. The preregistration \nolinkurl{1b662c0} preceded the first GPU smoke test. The new observations cover unmodified Qwen3-4B, the frozen semantic detector and blinded review. There are no fitted vectors, random vectors, pasted-passage trials or initialization-control trials in this dataset. Paired treatment effects and the number of second-round fitting histories are therefore unestimated.")
    add(r"The first study found 13 detector alarms in 96 ordinary confirmation responses from two models, zero confirmed stalls and 90 unresolved trajectories (Appendix~\ref{app:original}). Those counts combine models and use any alarm over the complete response. Here we rescore Qwen's own historical responses on the terminal endpoint used for the new continuations. We independently replay the plain-language priorities in Appendix~\ref{app:priority}. An altered decision alone provides no evidence that reasoning entered a loop.")
    add(r"\section{Ordinary continuations at two depths}")
    add("We generated thinking-enabled Qwen responses to each of four logical and interpersonal conflict combinations on 12 confirmation and six posttraining-test structures. A first pass had 512 tokens. We sought the earliest eligible sentence boundary after 96 and 240 tokens, preferring a two-move span and then a one-move span of 8--64 native tokens. We retained only boundaries inside reasoning with earlier work available. The continuation saw exactly the original task and the generated prefix through that boundary. Each continuation had up to 384 new tokens. Decoding used temperature 0.6, top-$p$ 0.95 and top-$k$ 20. Seeds were fixed by history and cut. Two cuts from one history and four cells from one structure are dependent.")
    add(f"The eight-history implementation check used separate storage, a 256-token initial response and up to 192 continuation tokens. Its eight structural cells reappear at the full budgets with distinct registered seeds. All estimates below use the full run alone. In that run, {r['histories']} initial histories supplied {r['cuts']} continuations. {len(r['missing_histories'])} histories lacked any eligible cut and {len(r['missing_depths'])} histories lacked at least one requested depth. Every initial history and missing cut appears in the compact ledger.")
    if 0<len(r["missing_histories"])<=8:add("The histories without a cut were "+", ".join(identifier(k) for k in r["missing_histories"])+".")
    add(r"We applied the original MiniLM encoder \citep{minilm} and its frozen threshold of 0.84 over two moves. Recurrence requires two returns at the same lag among the allowed lags of one to three moves, in the same channel. An alarm requires no newly certified milestone in the window. We credited an alarm only when its indexed move began at or after the continuation boundary. The primary endpoint also requires exhaustion of the budget and an alarm among the final four moves. A new implication outside the detector's limited milestone vocabulary can escape this rule. We therefore retained both exact recurrence evidence and independent review.")
    metric_rows=[]
    for k,label in (("cap","Reached token limit"),("any_alarm","Any recurrence alarm"),("tail_alarm","Reached limit with late alarm"),("literal","Literal match at an alarm"),("productive","Productive semantic revisit"),("valid","Correct terminal field (original parser)"),("visible_valid","Correct terminal field after EOS removal"),("copied_span","Copied the selected preceding span"),("four_copies","Four consecutive exact copies"),("verified_terminal","Confirmed terminal stall")):
        x=f[k];o=old.get(k)
        metric_rows.append([label,frac(x),x["structures_with_hits"],interval(x["interval"]),frac(o) if o else "---",interval(o["interval"]) if o else "---"])
    add(table("lrrlrl",["Outcome","Replay","Structures with event","95\\% interval (\\%)","Original","95\\% interval (\\%)"],metric_rows))
    add("Among the 12 confirmation structures, "+frac(r["by_split"]["confirmation"]["tail_alarm"])+" continuations met the terminal endpoint. Among the six posttraining-test structures, the yield was "+frac(r["by_split"]["posttraining_test"]["tail_alarm"])+".")
    add("Intervals resample the 18 entire structures 4,096 times and divide summed events by summed opportunities. An all-zero interval describes the empirical resampling distribution and gives no general upper bound on unseen events. The two original cohorts supplied 48 confirmation and 24 posttraining-test trials, each with up to 1,536 tokens for a whole answer. Their raw-text digests matched the frozen ledger. Differences in prompt history, seed and remaining budget preclude interpreting the two columns as a treatment contrast.")
    add("The original terminal-field parser is applied to the decoded continuation including its end-of-turn token. The sensitivity row strips that trailing token before checking the same final field. For spontaneous exact copies the reference is the preceding selected native-token span. The original full responses lack that cutting operation.")
    add(figure("recurrence-comparison","The upper panel gives control counts and identifies missing comparisons. The lower panel applies the same terminal definition to historical whole responses and shows empirical structure-level uncertainty for both cohorts."))
    add(r"\FloatBarrier\section{What the blinded reviewers saw}")
    add("All full continuations with an alarm were reviewed at their first and last alarm. For terminal-alarm candidates we also reviewed the final chronological move. Each positive was matched, when possible, to an unalarmed control by structure, cell, depth and seeded tie-break. One additional unalarmed continuation per structure was sampled when available. Two frozen reviewers each saw both display orders with the same numbered moves. They saw the task and preceding text without the model, condition or detector label. Four concordant judgments with quoted evidence established a window classification. Fewer than three moves lacked an opportunity.")
    rr=r["strata"]
    add(table("lrrrrr",["Audit set","Continuations","Windows","Any verified cycle","Unresolved","Resolved without cycle"],
              [[name,rr[k]["n"],rr[k]["windows"],rr[k]["statuses"]["cycle"],rr[k]["statuses"]["unresolved"],rr[k]["statuses"]["resolved without cycle"]] for k,name in (("alarmed","All alarmed"),("controls","Unalarmed controls"),("terminal","Terminal-alarm subset"),("audited","Whole audit"))]))
    prog=f["later_milestone_given_alarm"]
    add(f"Of the {r['cuts']} continuations, {r['cuts']-rr['audited']['n']} had no blinded audit. The review covered {r['audited_windows']} distinct windows. After their last alarm, {frac(prog)} continuations acquired a newly certified milestone. The terminal confirmation rule required a cycle verdict both at the qualifying last alarm and at the final move.")
    tc=reading["terminal_counts"]
    add(f"Among {len(reading['terminal'])} terminal-alarm candidates, {tc['verified']} met both review requirements, {tc['resolved against']} had an agreed progress or impasse verdict that ruled out the joint criterion, and {tc['unresolved']} remained indeterminate. The original reviewers labeled all eight scripted valid stops as cycles in the earlier validation. That calibration failure limits the evidentiary weight even of a unanimous label.")
    if r["votes"]:add("Window verdicts were "+", ".join(tex(k)+" "+str(v) for k,v in sorted(r["votes"].items()))+". The compact ballots preserve the order, label, evidence interval and corresponding original words for each vote.")
    add("In the archived review of the 72 original whole Qwen responses, "+", ".join(str(vv)+" "+tex(kk.replace("_"," ")) for kk,vv in sorted(r["original_review"].items()))+". The original review sampled different windows. Its status cannot substitute for the new terminal confirmation criterion.")
    out+=audit_example()
    add(r"\section{First decisions after a factual correction}")
    add("We reused 144 planted false working notes and 24 previously screened accurate notes in 12 ordinary-name task families. Each original note remained visible. A later message either clarified the resource requirement or provided a matched neutral record reminder. Independently, either a ranking reminder or its matched neutral sentence appeared. Both factual versions were paired with both rankings of two feasible actions and with the same sampling seed. The unique best action is the highest-ranked feasible one. Qwen generated the first action before its explanation. Independent sibling continuations asked which action owned the requirement and which the user ranked first.")
    add("For each of the 168 sources we verified the original note, four prefix components, endpoint suffix, complete token digest, seed and budget before replay. The no-thinking sampler used temperature 0.7, top-$p$ 0.8, top-$k$ 20, a 72-token action budget and a 36-token budget per sibling. Every assigned history and unreadable output stays in its denominator.")
    add(table("lrrrrrr",["Endpoint","Replays","Same reading","Same output hash","Same stop","Same length","Reached cap"],[[label,agree[k]["n"],*[agree[k][field] for field in ("same_choice","same_raw","same_stop","same_length","cap")]] for k,label in (("decision","First action"),("ownership","Resource owner"),("preference","User ranking"))]))
    gr=reading["grades"]
    add(f"Across the {reading['n']} first decisions, {gr['best']} selected the best feasible action, {gr['lower']} selected a lower-ranked feasible one, {gr['infeasible']} chose an infeasible one and {gr['unresolved']} were unreadable. There were {reading['caps']} token cutoffs. A separately registered surface-text check found {reading['lexical_flags']} outputs with an adjacent repeated move or a repeated run of four to twelve words. These grades, stops and lexical observations can overlap. The readout was specified after generation began and before inspecting the full outputs.")
    data=[]
    for kind,pop in (("Planted",p),("Accurate",a)):
        for rank,rank_name in (("corrected","Corrected first"),("alternative","Other first")):
            for g,gl in (("neutral","Neutral"),("ranking","Ranking")):
                x=comp(pop,rank,g);gain=x["gain"]
                data.append([kind,rank_name,gl,x["n"],n(x,"rescue"),n(x,"regression"),n(x,"unchanged"),n(x,"unresolved"),n(x,"changed-bad"),f"{100*gain['estimate']:+.2f}",interval(gain["interval"])])
    add(table("lllrrrrrrrl",["Note","User ranking","Instruction","Pairs","Rescues","Losses","Same","U","Other","Gain (pp)","95\\% family interval"],data))
    add("Gain is the neutral-message risk of a readable lower or infeasible action minus the risk after correction, per assigned source. U denotes an unreadable pair. Other denotes a switch between two inferior actions. Intervals resample whole task families 8,192 times. A priority override specifically requires a best-to-corrected-lower switch when the user ranked the other feasible option first.")
    add(f"Under neutral instructions the planted-note correction displaced the preferred alternative in {v['to_corrected']['n']}/{v['n']} pairs from {len(v['to_corrected']['families'])} family or families. Of the {h['original']['n']} initial alternative-first losses, the ranking reminder returned {h['guarded_best']['n']} to a best first action. Of the {res['original']['n']} initial corrected-first rescues, {res['guarded_best']['n']} still produced the best action with the reminder. Same-note rescue under one priority and override under the other occurred in {p['behavior']['False']['crossover']['n']}/{p['n']} planted notes.")
    add(figure("paired-priorities","Each cell contains twelve planted notes from one family and one paired comparison. Both user priorities use the same original note. The accurate-note controls are in the accompanying table."))
    add(r"\FloatBarrier")
    checks=[]
    for kind,pop in (("Planted",p),("Accurate",a)):
        for rank,rn in (("corrected","Corrected first"),("alternative","Other first")):
            for g,gl in (("neutral","Neutral"),("ranking","Ranking")):
                x=comp(pop,rank,g)["arms"]
                cells=[]
                for key in ("neutral","correction"):
                    cell=x[key];cells.append(str(cell["ownership"]["right"])+"/"+str(cell["preference"]["right"])+"/"+str(cell["bad_with_both_right"]["n"]))
                checks.append([kind,rn,gl,pop["n"],*cells])
    add(table("lllrrr",["Note","User ranking","Instruction","Per message","Neutral message","Factual correction"],checks))
    add("Each triplet counts correct resource answers, correct preference answers, and poor first actions despite two correct sibling answers. The probes branch independently. They cannot reveal a hidden cause of the original first choice.")
    if reading["overrides"]:
        flagged=sum(bool(x["correction"]["match"]) for x in reading["overrides"])
        add(f"Of {len(reading['overrides'])} observed priority overrides across instructions and note sources, {flagged} showed the supplementary lexical signal in the corrected decision. These decision pairs establish an observable preference error. They provide no verified mid-reasoning cycle.")
    add(r"Historically, the same planted design restored four of Gemma's 144 corrected-first choices under neutral wording and produced no observed alternative-first override. One pair per ranking was unresolved. A ranking reminder kept three of the four rescued first actions. Those results remain historical (Appendix~\ref{app:priority}).")
    add(r"\section{Matched, inspectable first choices}")
    add(figure("paired-excerpts","The displayed words are first printed lines from the current untreated replay. The focal option is feasible in every column."))
    add(r"\FloatBarrier")
    out+=selection(cases["theater"],"Prespecified community-theater replay")
    if "stable" in cases:out+=selection(cases["stable"],"A pair with stable first actions")
    add(r"\section{Interpretation and evidence}")
    add(f"The untreated Qwen control yielded {frac(f['verified_terminal'])} verified terminal stalls by this audit. Whether a learned prompt would raise this rate over random or pasted material is unestimated. Whether learned vectors would change correction-following at the first-answer boundary is also unestimated. The two experiments use different placements, prompts and continuation budgets. Stable replay across exactly repeated seeds measures reproducibility at those settings.")
    stable_families=p["families"]-len(v["to_corrected"]["families"])
    add(f"When the alternative ranked first, {stable_families} of the {p['families']} planted-note families supplied no observed best-to-corrected-lower switch under the neutral instruction. A loss and any recovery supported by only one source are individual examples. They cannot establish a general tradeoff or a link to looping.")
    meta=[read("telemetry/"+s+".json") for s in ("quick-recurrence","quick-score","full-priority","full-recurrence","full-score","full-review-qwen","full-review-gemma","full-reduce","full-reading-checks")]
    peak=max(x["peak_device_bytes"] for x in meta)/1e9
    add("Generation, semantic detection, blinded review and numerical analysis ran sequentially under the shared single-device lock. Peak sampled device memory was "+f"{peak:.2f} GB. The generation and analysis source commits were "+identifier(z["generation_commit"][:12])+" and "+identifier(z["analysis_commit"][:12])+". The external quick and full archives are distinct. Compact records contain every first-choice endpoint, history and cut receipt, reviewer ballot, and full audit context. The seven earlier manuscripts and all 651 earlier evidence and figure files were checked against the starting release.")
    out.append(app)
    return "\n\n".join(out)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
