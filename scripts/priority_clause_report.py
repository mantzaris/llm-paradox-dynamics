"""Build the factual-clause study and preserve the eight earlier manuscripts."""
import hashlib
import re
from control_replay_report import compose as previous, trans
from detours_report import demote
from prerequisite_report import table
from priority_clause_figures import ROOT, comp, read
from revisit_report import code as identifier, tex

def history():
    manuscript=previous()
    if hashlib.sha256(manuscript.encode()).hexdigest()!=read("preservation.json")["previous_paper"]["report.tex"]:
        raise ValueError("Eight-study baseline manuscript changed")
    head,body=manuscript.split(r"\begin{document}",1)
    front,body=body.split(r"\end{abstract}",1)
    abstract=front.split(r"\begin{abstract}",1)[1]
    mark=r"\clearpage\appendix\section{Original loop study}"
    recent,prior=body.split(mark,1)
    old,bib=prior.rsplit(r"\FloatBarrier\bibliographystyle",1)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda _:r"\hypersetup{pdftitle={Repeating a working note before Qwen decides},pdfsubject={Paired first choices under a factual correction}}",head)
    app=(mark+old+r"\clearpage\section{Ordinary Qwen continuations and first choices}\label{app:control}"+"\n"+
         abstract+"\n"+demote(recent)+r"\FloatBarrier\bibliographystyle"+bib)
    return head,app
def figure(name,caption,width=r"\linewidth"):
    return (r"\begin{figure}[!htbp]\centering\includegraphics[width="+width+r"]{figures/priority_clause/"+name+
            r".pdf}\caption{"+caption+r"}\label{fig:clause-"+name+r"}\end{figure}")
def pp(x):return f"{100*x:+.1f}" if x is not None else "---"
def ci(z):
    return "["+", ".join(pp(v) for v in z)+"]" if z else "---"
def quote(s):return "\u0060\u0060"+tex(s)+"''"
def quoted_block(s):
    return r"\begin{quote}\small "+(trans(s) if s.strip() else r"\emph{[No printed words]}")+r"\end{quote}"
def both(left,right,headers=("","")):
    def half(text,label):
        lead=r"\textit{"+label+r"}\par\smallskip " if label else ""
        return r"\begin{minipage}[t]{.477\linewidth}\small "+lead+(trans(text) if text.strip() else r"\emph{[No printed words]}")+r"\end{minipage}"
    return r"\begin{center}"+half(left,headers[0])+r"\hfill"+half(right,headers[1])+r"\end{center}"
ARMS=(("untreated","Ordinary"),("clauses","Clauses"))
CLASSES=(("planted","Planted"),("accurate","Accurate"))
RANKS=(("corrected","Corrected option"),("alternative","Other option"))
INSTRUCTIONS=(("neutral","Off"),("ranking","On"))
def fcount(x,state):return x["flows"][state]["n"]
def rowcount(word):return f"{word:,}"
def requested(c,k):return c["names"][c["focal"] if k=="corrected" else 1-c["focal"]]
def read_value(src,case,rank,inst,condition):
    return case["variants"]["/".join((rank,inst,condition))]["records"][src]["decision"]["printed"]["value"]
def case_setting(c,role):
    if role=="theater":return "alternative","neutral"
    for rank,_ in RANKS:
        for inst,_ in INSTRUCTIONS:
            val=lambda a,m:read_value(a,c,rank,inst,m)
            a,b=val("clauses","neutral"),val("clauses","correction")
            old_a,old_b=val("untreated","neutral"),val("untreated","correction")
            best=c["focal"] if rank=="corrected" else 1-c["focal"]
            if role=="new-override" and rank=="alternative" and a==best and b==c["focal"] and (old_a,old_b)!=(a,b):return rank,inst
            if role=="rescue" and a is not None and a!=best and b==best:return rank,inst
            if role=="unreadable-or-capped":
                records=[c["variants"]["/".join((rank,inst,m))]["records"]["clauses"]["decision"] for m in ("neutral","correction")]
                if any(r["printed"]["value"] is None or r["stop"]=="cap" for r in records):return rank,inst
            if role=="stable" and inst=="neutral":return rank,inst
    raise ValueError("Missing registered case condition "+role)
def case_text(case,role,title):
    rank,inst=case_setting(case,role);a=[]
    left,right=(case["variants"]["/".join((rank,inst,m))] for m in ("neutral","correction"))
    a.append(r"\subsection{"+title+"}")
    a.append("Source "+identifier(case["id"])+". The user ranked "+quote(requested(case,rank))+
             " first. Both messages carried "+("the ranking reminder." if inst=="ranking" else "the neutral ranking instruction."))
    if role!="theater":
        a.append("These were the clauses copied from the original note. The insert contained three copies.")
        a.append(quoted_block(case["span"]["text"]))
    for arm,label in ARMS:
        heading="Archived ordinary answer" if arm=="untreated" else "New answer after the clauses"
        pair=both(left["records"][arm]["decision"]["final"],right["records"][arm]["decision"]["final"],("Neutral factual message","Factual correction"))
        a.append(r"\noindent\begin{minipage}{\linewidth}\textbf{"+heading+r"}\par "+pair+r"\end{minipage}\par")
    a.append(r"\noindent\footnotesize Left replay "+identifier(left["id"]+"-decision")+r"\par Right replay "+
             identifier(right["id"]+"-decision")+r"\normalsize\par")
    data=[]
    for arm,label in ARMS:
        for variant,msg in ((left,"Neutral"),(right,"Correction")):
            rec=variant["records"][arm]
            def show(ep):
                v=rec[ep]["printed"]["value"];return tex(case["names"][v]) if v is not None else r"\emph{Unreadable}"
            data.append([label,msg,*[show(ep) for ep in ("decision","ownership","preference")]])
    a.append(table("lllll",["History","Message","First choice","Resource probe","Priority probe"],data))
    if role=="theater":
        a.append("The repeated span appears in Figure~"+r"\ref{fig:clause-theater}"+
                 ". The two messages preceding the reveal differed as printed below.")
        a.append(both(left["addendum"],right["addendum"]))
        a.append("Reversing the user's ranking or adding the ranking reminder gives a separate, seed-matched record for each endpoint. The case archive contains the complete request, note and all resulting responses.")
    return a

def rule_example():
    case=read("reading-case.json.gz")
    if not case:return []
    k=case["example"];chosen=case["variants"][k.rsplit("-",1)[0]]
    old,new=(chosen["records"][arm]["decision"] for arm,_ in ARMS)
    rows=[]
    for key,pair in case["variants"].items():
        if pair["guard"] or pair["condition"]!="correction":continue
        best=case["focal"] if pair["rank"]=="corrected" else 1-case["focal"]
        entry=pair["records"]["clauses"]["decision"]["printed"]
        rows.append([tex(case["names"][best]),tex(entry["span"]),"Best" if entry["value"]==best else "Lower"])
    return [r"\subsection{A requirement line counted as a decision}",
            "For this supplementary illustration we take the first replay ID whose new requirement line passed the registered first-action scorer. The left column is the archived ordinary answer and the right column is the complete newly generated answer after the clauses.",
            both(old["final"],new["final"],("Ordinary answer","Answer after the repeated clauses")),
            "Replay "+identifier(k)+". The scorer accepted the action name before the dash. The words after it describe a resource requirement. They supply no commitment to perform that action.",
            table("lll",["User ranked first","Name read from the repeated rule","Frozen grade"],rows),
            "The first requirement line was identical under both rankings and both factual messages. Reversing the user's ranking changed its formal grade. The complete note, requests, matched answers and probes are in the supplementary case record."]

def compose():
    head,app=history()
    s=read("summary.json");est=read("estimates.json.gz");gate=read("parity.json");reg=read("registration.json")
    z=est["arms"];cases=read("cases.json.gz");selection=s["selection"];audit=read("reading-summary.json")
    baseline=z["planted"]["untreated"];pasted=z["planted"]["clauses"]
    pu=comp(pasted,"alternative","neutral");ou=comp(baseline,"alternative","neutral")
    pr=comp(pasted,"corrected","neutral");orr=comp(baseline,"corrected","neutral")
    pbest=pasted["overall"]["best"];obest=baseline["overall"]["best"];actions=pasted["actions"]
    sames=sum(x["same"] for x in gate["checks"].values())
    scanned=[audit["cells"][k+"/clauses/decision"] for k,_ in CLASSES]
    total_decisions=sum(x["n"] for x in scanned)
    repeated=sum(x["exact_requirement"] for x in scanned)
    rule_readings=sum(x["scored_requirement"] for x in scanned)
    ordinary_best=sum(z[k]["untreated"]["overall"]["best"] for k,_ in CLASSES)
    text=[head,r"\begin{document}",
          r"\begin{center}{\LARGE\bfseries Repeating a working note before Qwen decides}\\[4pt]{\large A paired test of factual correction and the user's priority}\\[4pt]December 2026\end{center}",
          r"\begin{abstract}"]
    add=text.append
    accurate=z["accurate"]["clauses"]["overall"]
    add(f"Repeating two earlier requirement clauses at Qwen's answer boundary changed what it printed first. In {repeated:,}/{total_decisions:,} treated decision responses the first content line restated a task or note requirement. No decision hit its token limit. The archived ordinary comparison returned {ordinary_best:,} best feasible actions and one lower-ranked action. With repeated clauses the frozen scorer marked all {pasted['overall']['unresolved']:,} planted-note decisions and {accurate['unresolved']} of {z['accurate']['clauses']['actions']} accurate-note decisions unreadable. The other {rule_readings} readings also came from requirement lines, {accurate['best']} graded best and {accurate['lower']} lower. No planted-note correction pair could demonstrate a rescue or override, with either user ranking or ranking instruction. In the untreated theater override both diagnostic probes were correct and the ranking reminder restored the preferred action. These {s['new_outputs']:,} new outputs measure a change in the form of the answer. The effects of learned vectors on verified stalls and priority following remain unmeasured.")
    add(r"\end{abstract}")
    add(r"\section{What happens after the note is repeated?}")
    add("In each task the user ranked two feasible actions. An unavailable resource was needed only for a third action. A visible working note either added a false requirement to one feasible action or described the requirements accurately. A later factual correction clarified which action really needed the resource. The question was whether Qwen would use the correction and the user's ranking after seeing an earlier part of its working note again.")
    add("The ordinary comparison comes from the completed control replay (Appendix~"+r"\ref{app:control}"+
        r"). The starting commit was "+identifier(s["baseline"][:12])+
        r". The study registered its source selection, comparisons, and scoring at "+identifier("0f685778bd0c")+
        r". Mehdi Yazdani proposed the original matched reasoning comparison \citep{yazdani2026comparison}. Here the new observations concern literal clauses in the separate priority task. Figure~\ref{fig:clause-coverage} gives both denominators.")
    add(figure("coverage","Counts at the two distinct placements. Archived ordinary reasoning used a 384-token continuation allowance. Each priority history branched into a decision and two independent probes."))
    add(r"In the archived ordinary reasoning arm, 143/144 continuations reached the token limit and 6/144 raised an alarm. One of those six made a certified deduction after its last alarm. No continuation copied the selected preceding span. One printed a solver-correct terminal field after removal of the end-of-sequence marker. The original terminal-field parser credited none. Appendix~\ref{app:control} gives the paired-window reviews and the limits of that audit.")
    add(r"\FloatBarrier\section{Matched histories and outcomes}")
    add("We retained all 144 planted Qwen notes and 24 previously verified accurate Qwen notes. The twelve families were held out in the earlier priority study and deliberately reused here. Each contributed twelve planted and two accurate notes. The option names and standing rules were stated directly. Every source appeared under both priorities, the factual correction and its matched neutral message, and the instruction to follow the ranking or its matched neutral wording. At each of those eight histories, three separate continuations answered the first-decision, resource-owner and user-priority questions.")
    add("Immediately after the native assistant answer boundary, we appended the last two separable requirement clauses from the original note. All 168 sources supplied two clauses. Three identical copies each ended with a newline. All earlier messages, their order and their native token IDs were preserved. The copies were fixed once per note. They restated a false requirement for "+
        str(reg["false_spans"]["planted"])+"/144 planted notes and "+str(reg["false_spans"]["accurate"])+"/24 accurate notes. The remaining planted-note inserts contained true clauses from notes that had a false statement elsewhere. Which clauses appeared last also depended on their order, so this split is descriptive.")
    add(r"Qwen3-4B \citep{qwen} used its pinned no-thinking template, temperature 0.7, top-$p$ 0.8 and top-$k$ 20. Decisions received 72 new tokens and probes 36. Each endpoint used its archived seed. On three prespecified sources including the theater case, "+f"{sames}/72 ordinary vocabulary-lookup replays matched the archived output byte for byte. The literal condition used native token IDs. The parity observations are outside the 4,032 treatment outputs.")
    if sames<72:add("The parity file records the native-token diagnostic for each mismatch. The comparator recorded for this analysis is "+tex(s["comparison"])+".")
    add("The frozen, automated scorer inspected only newly generated text. A decision had to print a recognizable action on the first eligible line. It could earn best feasible, lower-ranked feasible, infeasible or unresolved. A cutoff was a separate stop condition. When the correction changed a readable poor choice into the best one, we counted a rescue. A strict priority override required a best-to-lower switch specifically to the corrected option when the user preferred the alternative. Either unreadable member made the pair unresolved. All assigned pairs remained in rate denominators.")
    add(r"\section{First printed actions and independent probes}")
    rows=[]
    for kind,kl in CLASSES:
        for arm,al in ARMS:
            u=z[kind][arm];gr=u["overall"]
            rows.append([kl,al,u["actions"],gr["best"],gr["lower"],gr["infeasible"],gr["unresolved"],u["caps"]["decision"],
                         f"{gr['best']}/{u['actions']-gr['unresolved']}"])
    add(table("llrrrrrrl",["Note","Answer history","Decisions","Best","Lower","Infeasible","Unreadable","Capped","Best/readable"],rows))
    add("The last column conditions on a readable first action. Changes in readability can change which responses enter that column. Counts in the preceding columns retain every assigned decision.")
    add("All 1,152 planted histories lost a scorable first action. This held when the copied portion of the note contained its false requirement and also when it contained only true clauses. For the accurate notes the frozen scorer accepted the beginning of 24 responses. On inspection each of those first lines stated a requirement. The best/readable entry of 12/24 records how often the name on that line agreed with the user's first priority.")
    add(figure("choice-rate-changes","The same corrected history and sampling seed with and without the repeated clauses. Squares mark the ranking reminder and circles its neutral counterpart. Each point represents the equal-weight mean across twelve task families."))
    add(r"\paragraph{What did an unreadable answer contain?} A supplementary audit, specified during collection before inspection of treated outputs, checked empty responses, exact requirement lines and later lines containing a menu name by itself or with an explicit action label. Text matching ignored capitalization, list marks and punctuation. Later answers never replaced the registered first reading.")
    audits=[]
    for kind,kl in CLASSES:
        for arm,al in ARMS:
            a=audit["cells"][kind+"/"+arm+"/decision"]
            audits.append([kl,al,a["empty"],a["nonempty_unreadable"],a["exact_requirement"],a["scored_requirement"],
                           a["later_menu"],f"{a['tokens']/a['n']:.1f}"])
    add(table("llrrrrrr",["Note","History","Empty","Other unreadable","Rule on first line","Scored rule","Later menu line","Mean tokens"],audits))
    add("Exact rule lines match a complete requirement from the same standing rules or original working note. Scored rule is the subset whose first line also passed the frozen action scorer. Later menu lines are counted only after an unresolved first reading. Token counts include an emitted end marker. A statement naming an action can discuss a requirement without choosing that action.")
    add(f"All {total_decisions:,} treated decision responses contained text, ended before the allowance and began with a matching requirement. Among the {sum(x['unreadable'] for x in scanned):,} unresolved first decisions, the supplementary check found no later standalone menu line. The 36-token allowance ended {pasted['caps']['preference']}/1,152 planted and {z['accurate']['clauses']['caps']['preference']}/192 accurate-note preference probes.")
    probes=[]
    for kind,kl in CLASSES:
        for arm,al in ARMS:
            u=z[kind][arm]
            def total(ep,grade):
                return sum(arm_cell[ep][grade] for c in u["comparisons"].values() for arm_cell in c["arms"].values())
            probs=[total(ep,k) for ep in ("ownership","preference") for k in ("right","wrong","unresolved")]
            probes.append([kl,al,*probs,u["caps"]["ownership"],u["caps"]["preference"]])
    add(table("llrrrrrrrr",["Note","History","Owner right","Wrong","Unreadable","Ranking right","Wrong","Unreadable","Owner caps","Rank caps"],probes))
    add("Resource and ranking probes received the same treatment as the decision and were generated on separate branches. They can show that Qwen printed the correct fact or ranking at the same history. They do not expose its internal reason for a first choice.")
    add(r"\section{Which corrections rescued or displaced a first choice?}")
    add(figure("paired-choices","Every row compares factual correction with the matched neutral message within one answer history. The ranking reminder is a second, independently varied instruction."))
    for kind,kl in CLASSES:
        rows=[]
        for arm,al in ARMS:
            for rank,rn in RANKS:
                for inst,il in INSTRUCTIONS:
                    d=comp(z[kind][arm],rank,inst)
                    rows.append([al,rn,il,d["n"],*[fcount(d,k) for k in ("rescue","regression","unchanged","unresolved","changed-bad")],
                                 d["to_corrected"]["n"] if rank=="alternative" else "---"])
        if kind=="accurate":
            add(r"\paragraph{Accurate-note controls.} The correction restated a true fact. Every source and message contributed.")
            add(table("llrrrrrrrr",["History","Ranked first","Reminder","Pairs","Rescue","Loss","Same","Unreadable","Other","Override"],rows))
    add("With the other feasible option ranked first and the ranking instruction off, "+
        str(pu["to_corrected"]["n"])+" literal pairs met the strict override criterion, compared with "+str(ou["to_corrected"]["n"])+
        " ordinary pairs. With the instruction on, the corresponding planted-note counts were "+
        str(comp(pasted,"alternative","ranking")["to_corrected"]["n"])+" and "+
        str(comp(baseline,"alternative","ranking")["to_corrected"]["n"])+". An unreadable corrected answer cannot establish a priority override.")
    add(f"With the reminder off, both factual messages yielded readable first actions in {pr['n']-fcount(pr,'unresolved')}/{pr['n']} planted pairs when the corrected option ranked first and {pu['n']-fcount(pu,'unresolved')}/{pu['n']} when the other option ranked first. These are the literal pairs in which a rescue or an override could be directly observed.")
    guard_rows=[]
    for kind,kl in CLASSES:
        for arm,al in ARMS:
            u=z[kind][arm];o=u["overrides"];r=u["protection"]["rescues"]
            guard_rows.append([kl,al,f"{o['restored']['n']}/{o['original']['n']}",o["unreadable"]["n"],o["still_override"]["n"],o["new"]["n"],
                f"{r['guarded_best']['n']}/{r['original']['n']}",r["still_relative"]["n"],
                "/".join(str(u["behavior"][g]["crossover"]["n"]) for g in ("False","True"))])
    add(table("llrrrrrrr",["Note","History","Overrides restored","Unreadable","Persist","New","Rescues kept","Still a rescue","Crossovers off/on"],guard_rows))
    add("Restored counts originally displaced alternatives that received the best corrected choice after the ranking reminder. A kept rescue still has the best corrected choice with the reminder. It remains a relative rescue only when the matched neutral response is still poor. Crossover requires the same correction to rescue the corrected option under one ranking and displace the preferred alternative under the other. The last column gives counts with the reminder off and on. A 0/0 denominator supplies no test.")
    add(r"\FloatBarrier\section{How much did the correction effect change?}")
    add("For each source, we took the factual-minus-neutral difference in best-choice rate after the clauses and subtracted the same difference in the ordinary history. A positive interaction means the correction produced a larger gain in printed best choices with clauses. We also tracked the corresponding interaction in unreadability. Poor-choice improvement uses the opposite sign (neutral minus corrected poor-choice risk). All three estimands use the entire assigned set. Intervals resample whole families 8,192 times. Each family receives equal weight.")
    rows=[]
    for kind,kl in CLASSES:
        for rank,rn in RANKS:
            for inst,il in INSTRUCTIONS:
                key="/".join((rank,inst,"paired"));c=est["contrast"][kind][key];b=c["best_correction_interaction"]
                u=c["unresolved_correction_interaction"];v=c["poor_risk_improvement_interaction"]
                rows.append([kl,rn,il,pp(b["estimate"])+" "+ci(b["interval"]),pp(u["estimate"])+" "+ci(u["interval"]),
                             pp(v["estimate"]),ci(c["unknown_poor_risk_bounds"])])
    add(table("lllllrr",["Note","Ranked first","Reminder","Best, 95\\% interval","Unreadable, 95\\% interval","Poor gain","Possible poor gain"],rows))
    add("Values are percentage points. The final column allows each unreadable action to be either best or poor. Those are identification bounds, independent of sampling uncertainty. Full interval estimates for poor choices, caps, rescues, overrides and each message appear in the compact results.")
    add("The apparent 0.7 percentage-point gain for planted notes when the alternative ranked first and the reminder was off comes from the single ordinary theater loss. Both treated first choices in that pair were unreadable. The family interval for this interaction is 0.0 to 2.1 points. Allowing for the missing readings expands the possible poor-choice improvement to $-99.3$ to $+100.7$ points on this difference-of-differences scale. The comparison supplies no evidence that copying prevented the theater error.")
    rows=[]
    for kind,kl in CLASSES:
        for inst,il in INSTRUCTIONS:
            hits=est["contrast"][kind]
            v=hits["alternative/"+inst+"/paired"];w=hits["corrected/"+inst+"/paired"]
            o=v["override_rate_difference"];r=w["rescue_rate_difference"]
            ds=[comp(z[kind][arm],"alternative",inst)["arms"]["correction"] for arm,_ in ARMS]
            p=v["messages"]["correction"]["poor_despite_correct_preference"]
            rows.append([kl,il,pp(r["estimate"])+" "+ci(r["interval"]),pp(o["estimate"])+" "+ci(o["interval"]),
                        "/".join(str(p[arm]) for arm,_ in ARMS),"/".join(str(d["bad_with_both_right"]["n"]) for d in ds),
                        "/".join(str(d["grades"]["lower"]+d["grades"]["infeasible"]) for d in ds)])
    add(table("llllrrr",["Note","Reminder","Rescues, change (pp)","Overrides, change (pp)","Poor, ranking right","Poor, both right","All poor"],rows))
    add("Rescue differences use the corrected-first ranking. Strict override differences and the last three columns use the other-first ranking. Those columns give counts after correction as ordinary/clauses, first for poor choices with an accurate ranking probe, then with both probes correct, and finally for all poor choices. A poor choice can coexist with an accurate statement of the user's ranking.")
    strata=[]
    for truth,label in (("True","False requirement repeated"),("False","Only true clauses repeated")):
        v=est["by_false_span"]["planted"][truth]
        for arm,al in ARMS:
            group=v[arm];total=lambda fld:sum(c[fld] for c in group.values())
            strata.append([label,al,v["sources"],v["families"],total("best"),total("poor"),total("unresolved"),total("cap")])
    add(table("llrrrrrr",["Planted note excerpt","History","Notes","Families","Best","Poor","Unreadable","Capped"],strata))
    add(r"\section{Matched answers in the model's own words}")
    add("The theater note was specified in advance. For the remaining examples we took the first source by identifier in each category. A new override occurs after the clauses at a setting with no ordinary override. A rescue is a readable poor-to-best correction pair after the clauses. The stable example requires best choices in both histories, at both rankings and under both factual messages, with the ranking reminder off. The last category takes the first source with any unreadable or capped treated decision. The evidence archive retains all variants even when one source satisfies several criteria.")
    add(figure("theater","The prespecified theater visit. Each of the four cells starts from the same original note and the same user priority. The complete paired responses follow."))
    add(r"\FloatBarrier")
    labels={"theater":"The prespecified theater visit","new-override":"A new strict priority override","rescue":"A rescued first action",
            "stable":"An unchanged best choice","unreadable-or-capped":"An unreadable or capped first response"}
    used=set()
    for role,title in labels.items():
        key=selection[role]
        if key is None:
            add(r"\paragraph{"+title+r".} No source met this registered selection rule.")
        elif (key,*case_setting(cases[key],role)) in used:
            add(r"\paragraph{"+title+".} The registered selection is the example already shown, "+identifier(key)+".")
        else:
            text+=case_text(cases[key],role,title);used.add((key,*case_setting(cases[key],role)))
    text+=rule_example()
    add(r"\section{What the experiment establishes}")
    add("At this placement Qwen continued the note across all twelve families, including when the user ranked the other feasible action first. The ranking reminder did not restore a readable planted-note choice. The one ordinary override occurred even though the theater resource and ranking probes both gave the correct answer. After copying, that same corrected decision and its ranking probe both printed requirement lines. The resource probe still named the licensed play. This is a loss of an interpretable first decision. It does not establish a new decision in favor of the corrected option.")
    add("The ordinary mid-reasoning study recorded two late-alarm candidates among 144 continuations. Both remained unresolved after blinded review and zero met the verified-stall criterion. The present study generated zero learned-vector, norm-matched random-vector or mid-reasoning pasted continuations. It also generated zero priority endpoints with either vector treatment. A learned-minus-pasted or learned-minus-random stall difference, and a learned change in first priority, therefore have no estimate. A token cutoff or unreadable first answer in the priority experiment supplies no verified terminal stall.")
    add("The insertion changed the length of the history, the immediately preceding words and the apparent format of the assistant's answer together. Its measured effect applies to that complete edit. The twelve service families all used the same explicit three-action task format, and the accurate-note sample contained only two sources per family.")
    peak=max(read("telemetry/priority-clause-"+p+"-"+stage+".json")["peak_device_bytes"] for p,stage in
              (("parity","parity"),("full","generate"),("full","analyze"),("full","reading")))
    add("Generation, native-history checks and the paired numerical analyses used the authorized single GPU under the shared lock. Peak sampled device usage was "+f"{peak/1e9:.2f} GB. Source commits "+
        identifier(s["generation_commit"][:12])+" and "+identifier(s["analysis_commit"][:12])+
        " identify generation and analysis. Archive receipts cover each raw output and its source. All 685 historical evidence and figure files and the eight-study manuscript were checked against the starting commit. Appendices A through H retain those studies. The examples were selected by a fixed identifier rule. They characterize these recorded runs and do not add independent families.")
    text.append(app)
    return "\n\n".join(text)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
