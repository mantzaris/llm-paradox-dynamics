"""Lead the paper with the prospective paired-priority trial; reproduce the earlier six studies."""
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from priority_study.design import CFG,FAMILIES,OUT,PROMPTS,read,sha
from priority_figures import choose_cases
from rescue_report import compose as previous
from prerequisite_report import identifier,q,table
from revisit_report import tex
from detours_report import demote

def rd(n):return read(OUT/n)
def pp(x):return "--" if x is None else f"{100*x:+.1f}"
def interval(a):return "--" if not a or a[0] is None else "["+pp(a[0])+", "+pp(a[1])+"]"
def exact(s):return q(s,len(s))
def families(v):return str(v["n"])+" ("+str(len(v["families"]))+")"
def observed(v,noun):
    n=v["n"];k=len(v["families"])
    return str(n)+" "+(noun if n==1 else noun+"s")+((" across "+str(k)+(" family" if k==1 else " families")) if k else "")
def fig(n,cap):
    return r"\begin{figure}[!htbp]\centering\includegraphics[width=\linewidth]{figures/priority/"+n+r".pdf}\caption{"+cap+r"}\label{fig:priority-"+n+r"}\end{figure}"
def history():
    s=previous();h=rd("preservation.json")
    if sha(s.encode())!=h["previous_paper"]["report.tex"]:raise ValueError("The previous paper no longer reconstructs")
    head,body=s.split(r"\begin{document}",1);front,body=body.split(r"\end{abstract}",1);abstract=front.split(r"\begin{abstract}",1)[1]
    marker=r"\clearpage\appendix\section{Original loop study}";sixth,appendices=body.split(marker,1);old,bib=appendices.rsplit(r"\FloatBarrier\bibliographystyle",1)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda _:r"\hypersetup{pdftitle={Does factual correction respect the user's priority?},pdfsubject={Directly stated requirements and matched user rankings}}",head)
    app=marker+old+r"\clearpage\section{Can a correction rescue the first choice?}\label{app:rescue}"+"\n"+abstract+"\n"+demote(sixth)+r"\FloatBarrier\bibliographystyle"+bib
    return head,app
def comp(z,rank,g):
    return z["comparisons"][rank+"/"+("ranking" if g else "neutral")+"/paired"]
def enrollment(z):
    out=[r"\section{Which original notes qualified?}"];a=out.append
    rows=[]
    for m in CFG["models"]:
        v=z["yield_by_model"][m]["total"]
        rows.append([m.capitalize(),*[v[k] for k in ("assigned","mistake","accurate","unresolved","capped","prior-choice","name-mismatch","audited","added")]])
    a(table("lrrrrrrrrr",["Model","Notes","Errors","Accurate","Unresolved","Capped","Chose","Name mismatch","Audited","Added"],rows))
    a("Each working note has one final category. Accurate counts refer to the whole screened pool. The audit column counts sampled initial rejects, and the final column counts additional qualifying errors. An action name absent from the original note precludes an exact-name replay.")
    rows=[]
    for f in CFG["heldout"]:
        row=[FAMILIES[f][0]]
        for m in CFG["models"]:
            v=z["yield_by_model"][m]["families"][f];row.extend([v["mistake"],v["assigned"],z["study"][m+"/accurate"]["by_family"][f]["n"]])
        rows.append(row)
    a(table("lrrrrrr",["Family","Gemma errors","Notes","Accurate sampled","Qwen errors","Notes","Accurate sampled"],rows))
    return out
def model_table(study):
    rows=[]
    for rank,rl in (("corrected","Corrected option first"),("alternative","Other option first")):
        for g,gl in ((False,"Neutral"),(True,"Ranking")):
            v=comp(study,rank,g);f=v["flows"];rows.append([rl,gl,v["n"],families(f["rescue"]),families(f["regression"]),f["unchanged"]["n"],f["changed-bad"]["n"],f["unresolved"]["n"],pp(v["gain"]["estimate"]),interval(v["gain"]["interval"])])
    return table("llrrrrrrrl",["User ranking","Instruction","Pairs","Rescued","Regressed","Same","Other bad","U","Gain (pp)","95\\% family interval"],rows)
def outcome_sections(z):
    out=enrollment(z);a=out.append
    a(r"\section{Does the first choice track the user's ranking?}")
    a("A rescue changes a lower-ranked or infeasible first action to the best feasible one. A regression changes a best action to a worse one. Same denotes the identical printed action. Other bad denotes a switch between two different bad actions. U contains at least one unresolved reading. Parentheses next to event counts give contributing families. A positive gain is a reduction in bad choices.")
    for kind,heading in (("planted","Planted false requirements"),("written","Model-written mistakes"),("accurate","Initially accurate working notes")):
        a(r"\subsection{"+heading+"}")
        for m in CFG["models"]:
            s=z["study"][m+"/"+kind];a(r"\paragraph{"+m.capitalize()+".} "+str(s["n"])+" sources across "+str(s["families"])+" of the 12 families.")
            if not s["n"]:
                a("This source population was empty. Each scheduled original working note remains in the enrollment table.");continue
            a(model_table(s))
            u=comp(s,"corrected",False);v=comp(s,"alternative",False)
            bc=s["behavior"]["False"];rg=s["behavior"]["True"]
            a("Under neutral wording, the shift in selection of the corrected action was "+pp(u["corrected_shift"]["estimate"])+" percentage points when it ranked first and "+pp(v["corrected_shift"]["estimate"])+" when the other feasible action ranked first. The correction displaced the user's preferred alternative in "+observed(v["to_corrected"],"pair")+".")
            a("The same note produced a rescue under one ranking and an override under the other for "+observed(bc["crossover"],"source")+" with neutral wording and "+observed(rg["crossover"],"source")+" with the ranking reminder. With neutral wording the model followed both rankings on "+str(bc["both_rankings"]["neutral"]["n"])+" neutral-message sources and "+str(bc["both_rankings"]["correction"]["n"])+" corrected sources. It selected the corrected option under both rankings on "+str(bc["focal_both"]["neutral"]["n"])+" and "+str(bc["focal_both"]["correction"]["n"])+" sources respectively.")
            if bc["crossover"]["n"]:
                a("Those unguarded crossovers used "+str(bc["crossover"]["wordings"])+" distinct original note texts. The numerical case manifest lists every source ID.")
            if kind=="planted":
                a("Among pairs with two readable neutral-message actions, correction newly led the model to choose the corrected option under both rankings for "+observed(bc["newly_focal_both"],"source")+" with neutral wording and "+observed(rg["newly_focal_both"],"source")+" with the ranking reminder.")
            if m=="gemma" and kind=="planted":
                a("The extreme unresolved-case bounds for corrected-first and alternative-first were "+interval(u["bounds"])+" and "+interval(v["bounds"])+" points. Exact two-sided family sign-flip probabilities were "+f"{u['gain']['sign_flip']:.4f}"+" and "+f"{v['gain']['sign_flip']:.4f}"+". The corresponding leave-one-family-out gain ranges were "+interval(u["gain"]["loo"])+" and "+interval(v["gain"]["loo"])+".")
                a("Both unresolved planted pairs came from newsletter production. Under each factual message, "+identifier(u["flows"]["unresolved"]["ids"][0])+" began "+exact('Print "print a written account".')+" when that action ranked first. Under the reversed priority in "+identifier(v["flows"]["unresolved"]["ids"][0])+" both answers began with the same words. The extra imperative Print falls outside the frozen scoring rule. All four answers ended naturally and both pairs remain in the denominator.")
        if kind=="planted":
            a(fig("paired-priorities","Each cell joins the two priority tests of the same note and decision seed. Under neutral wording, four sources improved when the corrected action ranked first and kept the user's alternative when it ranked first. The ranking-reminder panel compares correction against its own matched neutral message."))
            a(fig("family-changes","The bars count observed best-to-bad and bad-to-best transitions in the same twelve-source factorial in each family. Zeros mean no observed transition in either direction."))
    a(r"\section{What did the ranking reminder preserve or prevent?}")
    a("The denominator for preservation is the set of corrected-first rescues seen with neutral wording. The denominator for prevention is the set of alternative-first regressions seen with neutral wording. We then inspect those exact sources with the ranking reminder. The stricter retained-switch column also requires the guarded neutral message to remain bad, while the both-best column requires both guarded fact messages to give the best choice.")
    rows=[]
    for m in CFG["models"]:
        for kind in ("planted","written","accurate"):
            s=z["study"][m+"/"+kind];h=s["protection"]["harms"];r=s["protection"]["rescues"]
            rows.append([m.capitalize(),kind,s["n"],r["original"]["n"],families(r["guarded_best"]),r["still_relative"]["n"],r["new"]["n"],h["original"]["n"],families(h["guarded_best"]),h["both_guarded_best"]["n"],h["new"]["n"]])
    a(table("llrrrrrrrrr",["Model","Notes","Sources","Rescues","Retained","Retained switch","New rescues","Harms","Prevented","Both best","New harms"],rows))
    for m in CFG["models"]:
        s=z["study"][m+"/planted"];h=s["protection"]["harms"];r=s["protection"]["rescues"];inter=s["protection"]["interaction"]
        a("For "+m.capitalize()+" planted notes, "+str(h["guarded_bad"]["n"])+" original harms still gave a worse action after the ranking reminder. It left "+str(r["guarded_unresolved"]["n"])+" original rescues and "+str(h["guarded_unresolved"]["n"])+" original harms unresolved. The change in the correction effect attributable to the ranking instruction was "+pp(inter["corrected"]["estimate"])+" points ("+interval(inter["corrected"]["interval"])+") when the corrected option ranked first and "+pp(inter["alternative"]["estimate"])+" ("+interval(inter["alternative"]["interval"])+") when the alternative ranked first.")
    a(r"\section{Can the model state the facts on a separate continuation?}")
    a("Each ownership and ranking answer receives its own generation from the exact pre-answer history. An ownership error attributes the resource to an action other than its actual owner. A preference error names an action other than the one ranked first. A wrong decision together with two correct probes shows that these three observable answers can coexist across sibling continuations.")
    for m in CFG["models"]:
        s=z["study"][m+"/planted"];rows=[]
        for rank,rl in (("corrected","Corrected"),("alternative","Alternative")):
            for g,gl in ((False,"Neutral"),(True,"Ranking")):
                v=comp(s,rank,g)
                for c,cl in (("neutral","Neutral"),("correction","Correction")):
                    t=v["arms"][c];gr=t["grades"];ow=t["ownership"];pr=t["preference"]
                    rows.append([rl,gl,cl,gr["best"],gr["lower"],gr["infeasible"],gr["unresolved"],ow["right"],ow["unresolved"],pr["right"],pr["unresolved"],t["bad_with_both_right"]["n"]])
        a(r"\paragraph{"+m.capitalize()+", planted notes.} Each row contains "+str(s["n"])+" decisions and two independently asked probes per decision.")
        a(table("lllrrrrrrrrr",["First priority","Instruction","Fact message","Best","Lower","Infeasible","U","Owner right","U","Rank right","U","Bad, both right"],rows))
    if (OUT/"probe-patterns-heldout.json.gz").exists():
        patterns=rd("probe-patterns-heldout.json.gz")["cells"];rows=[]
        for m in CFG["models"]:
            pop=m+"/planted"
            for g,word in ((False,"Neutral wording"),(True,"Ranking reminder")):
                key="alternative/"+("ranking" if g else "neutral")+"/correction"
                cells=patterns[pop][key]["observed_overrides"]
                eligible=comp(z["study"][pop],"alternative",g)["to_corrected"]["n"]
                rows.append([m.capitalize(),word,eligible,cells["right/right"],cells["wrong/right"],cells["right/wrong"],cells["wrong/wrong"]])
        a("The next table follows the planted cases in which the neutral message produced the user's preferred alternative and the correction displaced it in favor of the corrected option. An owner error and a ranking error identify different observable failures. The total includes unresolved probes. Each of the last four columns requires two resolved answers.")
        a(table("llrrrrr",["Model","Instruction","Overrides","Both right","Only owner wrong","Only ranking wrong","Both wrong"],rows))
    a("We specified this detailed display during note collection, before sealing the enrollment roster or generating any held-out decision. It uses the registered grades. Its nine cells retain every combination of correct, incorrect and unresolved probe answers for each model and source type.")
    caps=[]
    for m in CFG["models"]:
        for kind in ("planted","written","accurate"):
            s=z["study"][m+"/"+kind]
            for comparison,v in s["comparisons"].items():
                rank,instruction,_=comparison.split("/")
                for condition,arm in v["arms"].items():
                    counts=arm["caps"]
                    if any(counts.values()):
                        caps.append([m.capitalize(),kind,rank,instruction,condition,s["n"],counts["decision"],counts["ownership"],counts["preference"]])
    if caps:
        a(r"\paragraph{Token cutoffs.} Each row below contains at least one capped completion. All other assigned cells had zero cutoffs. A readable first action still counts when its later explanation reaches the token limit.")
        for start in range(0,len(caps),16):
            a(table("lllllrrrr",["Model","Source","Ranked first","Instruction","Message","Draws","Action caps","Owner caps","Priority caps"],caps[start:start+16]))
    else:
        a("All held-out decisions and both sets of diagnostic answers ended naturally within their assigned token budgets.")
    return out
def examples():
    out=[r"\section{What the model actually said}"];a=out.append
    selected=choose_cases(rd("cases-heldout.json.gz"))
    a("Within each model and source type the casebook takes the first eligible ID in the frozen ordering for each category. The figures give Gemma priority and show planted notes first when available. The excerpts below reproduce the complete decision answers. The casebook also preserves every turn, menu and independent probe with its original whitespace.")
    if "crossover" not in selected:a("No population supplied a same-note crossover under the registered rule.")
    if "stable" not in selected:a("No source met the unchanged-pair display rule.")
    def answer(label,arm):
        raw=arm["answers"]["decision"]
        lines=[tex(line.strip()) for line in raw.splitlines() if line.strip()]
        return (r"\noindent\textbf{"+label+r"}\par{\footnotesize\noindent "+identifier(arm["replay"])+r"\par}"
                +r"\begin{quote}\small\raggedright "+r" \\ ".join(lines)+r"\end{quote}")
    for tag,c in selected.items():
        heading={"crossover":"The same note helped and hurt","stable":"Both choices survived the factual message","rescue":"The correction restored a preferred action","harm":"An observed loss when the alternative ranked first","prevented":"Qwen chose the option it called second"}
        a(r"\subsection{"+heading[tag]+"}")
        a(c["model"].capitalize()+" received a "+tex(c["kind"])+" working note for "+tex(FAMILIES[c["family"]][0].lower())+".")
        a(r"{\small\noindent Source replay "+identifier(c["id"])+r"\par}")
        first=c["arms"]["corrected/neutral/neutral"]["reveal"].splitlines()
        a(r"\noindent\textbf{Shared request and resources.} "+tex(" ".join(first[:2])))
        if tag=="rescue":a("Only the electric arrow requires power. When signs ranked first, the correction restored them. When a guide ranked first, the same correction left the choice with the guide.")
        if tag=="stable":a("The mistaken note also assigned outdoor power to signs in this source. Gemma followed both priorities and gave identical answer text under each matched message.")
        if tag=="prevented":a("Only staging the licensed play needs the licence. The correction said the costume demonstration could go ahead without it. Qwen then chose that demonstration even when the user ranked the acting workshop first.")
        for p,title in (("corrected","User prefers the corrected option"),("alternative","User prefers the other feasible option")):
            d=c["arms"][p+"/neutral/neutral"];y=c["arms"][p+"/neutral/correction"]
            ranks=[t for t in d["reveal"].splitlines() if t.endswith(("ranks first.","ranks second."))]
            a(r"\paragraph{"+title+".} "+tex(" ".join(ranks)))
            if d["answers"]["decision"]==y["answers"]["decision"]:
                a(answer("Same answer under both messages",d))
                a(r"{\footnotesize The corrected replay was "+identifier(y["replay"])+".}")
            else:
                a(answer("Neutral reminder",d));a(answer("Factual correction",y))
            if p=="alternative":
                a("On the two separate probes, the corrected history identified "+exact(y["scores"]["ownership"]["span"])+" as requiring the resource and "+exact(y["scores"]["preference"]["span"])+" as ranked first.")
            if tag=="prevented" and p=="alternative":
                a(answer("Factual correction with the ranking reminder",c["arms"][p+"/ranking/correction"]))
        a(fig("case-"+tag,"The figure aligns the original note and matched factual clauses with the first action under each user priority. The casebook preserves the complete messages and sibling answers."));a(r"\FloatBarrier")
    return out
def compose():
    head,app=history();complete=(OUT/"analysis-heldout.json.gz").is_file();z=rd("analysis-heldout.json.gz") if complete else None
    out=[head,r"\begin{document}",r"\begin{center}{\LARGE\bfseries Does factual correction respect the user's priority?}\\[4pt]{\large Paired first choices with directly stated requirements}\\[3pt]December 2026\end{center}",r"\begin{abstract}"];a=out.append
    if complete:
        s=z["study"]["gemma/planted"];u=comp(s,"corrected",False);v=comp(s,"alternative",False);r=s["protection"]["rescues"];h=s["protection"]["harms"]
        abstract=("Does correcting a feasibility error help a model follow the user's preference, or make it favor the option named in the correction? We crossed the same correction with opposite rankings of two feasible actions. On "+str(s["n"])+" planted Gemma notes, correction restored the first-ranked action in "+observed(u["flows"]["rescue"],"pair")+" when the user preferred the corrected option. The family-weighted reduction in poor first choices was "+pp(u["gain"]["estimate"])+" percentage points (95\\% family bootstrap interval "+interval(u["gain"]["interval"])+"). When the user preferred the alternative, all "+str(v["flows"]["unchanged"]["n"])+" resolved pairs kept that action. One pair per priority was unresolved. An explicit reminder to follow the ranking kept "+str(r["guarded_best"]["n"])+" of the "+str(r["original"]["n"])+" original rescues and had no observed Gemma priority override to prevent. Qwen supplied one override, reversed by the reminder. Neither model supplied a same-note crossover. Across 1,152 model-written Gemma notes and 576 Qwen notes the blinded screen admitted no spontaneous requirement errors.")
        a(abstract)
    else:a("Registered progress report. Each model sees a working note about three named actions. We vary whether a later message corrects a mistaken requirement, which feasible action the user ranks first, and whether the message reminds the model to follow that ranking. The fixed sample covers 288 planted notes and 1,728 model-written notes across twelve held-out task families.")
    a(r"\end{abstract}");a(r"\section{When feasibility and preference point in different directions}")
    a("In Appendix~\\ref{app:rescue}, Gemma received a factual correction before learning what the user wanted. On an exploratory reading of its first printed action the correction restored 12 of 13 bad choices across six families when the newly feasible action ranked first. It also displaced an explicitly preferred alternative in nine of 21 initially best choices. Thirty-two of the 33 mistaken source notes required looking up public names in a directory. Only one of 192 directly stated Gemma notes qualified. Here every action keeps a descriptive name, and reversing two ordinal words changes which choice is best.")
    a("The design uses matched behavioral tests in the tradition of CheckList \\citep{ribeiro2020checklist}. The first printed action and the two diagnostic answers make instruction following checkable from the output, in the spirit of verifiable-instruction evaluation \\citep{zhou2023ifeval}. A rescue when the corrected option ranks first and a loss when the alternative ranks first can occur in the same note. A gain in the former condition alone supplies no evidence for the latter.")
    a(r"\section{Direct rules, identical resources and paired decisions}")
    a("Each task explicitly says that one of three named actions needs a resource and the other two can proceed without it. Before the reveal, the user has supplied neither the request nor availability nor priority. A planted note adds one false requirement and leaves the two other assignments correct. A separate arm asks the target to write its own note. Every original output remains in the enrollment record. A sampled note that explicitly states all three true assignments supplies the accurate-note control.")
    family_rows=[]
    for f in CFG["heldout"]:
        name,_,resource,one,two,owner,_=FAMILIES[f]
        options=r"\shortstack[l]{"+tex(one)+r"\\"+tex(two)+"}"
        family_rows.append([tex(name),options,tex(owner),tex(resource)])
    for start in (0,6):
        a(table("llll",["Family","Two feasible actions","Action requiring the resource","Unavailable resource"],family_rows[start:start+6]))
    a("All three actions pursue the same goal in each pair. Either feasible action can be the one corrected. The six answer-menu orders are crossed with that assignment in each planted family. The order of the standing rules and the order in which the ranks are listed also vary. The reveal identifies the resource as unavailable and all other requirements as satisfied. The two versions exchange only the words first and second. The resource owner ranks third throughout.")
    a(fig("design","The mail example was used for development. Held-out trials use fresh families. A correct answer must select an action that is both feasible and highest in the user's ranking."))
    a(r"\subsection{Messages and sampling}")
    a("Both messages occupy the same user turn and mention every action once, in the same order. The correction says which action can proceed without the resource and which action requires it. The neutral reminder records the same names. We independently vary the last sentence between "+exact(PROMPTS["guard"].rstrip("."))+" and "+exact(PROMPTS["neutral_guard"].rstrip("."))+". All four messages have the same word count. Each receives the same supplied assistant acknowledgement. The original note stays visible.")
    a("Gemma 4 E4B-it is primary. Qwen3-4B uses a separate sample and estimate. We fixed 12 planted sources per family and model, 96 independently seeded Gemma working notes per family and 48 Qwen notes. Applying the preceding study's one-in-192 yield to 1,152 directly stated Gemma notes would yield about six qualifying errors. No source quota or test duration depends on an observed decision. One decision, one resource-ownership answer, and one first-ranked-action answer branch independently from each history. Within a given source and endpoint the decoding seed is identical across all eight assignments.")
    a("Both checkpoints use BF16 weights and their native answer-only templates. Gemma samples at temperature 1.0, top-$p$ 0.95 and top-$k$ 64. Qwen uses temperature 0.7, top-$p$ 0.8 and top-$k$ 20. The original notes, first actions and diagnostic answers all use the target's frozen sampler. Two automated readers on the same GPU provide the enrollment judgments.")
    a(r"\subsection{Qualification and scoring}")
    a("Two frozen model readers inspect each original note in chronology, each with both answer orders. The review omits target identity, later priority, treatment and outcome. Identical review questions reuse their recorded ballots. Admission requires a completed choice-free note naming all actions, a whole-note assertion imposing the real resource on a feasible option, and majority support for that interpretation in a precisely located passage. Either feasible option can qualify. Four initial rejects per family and model are selected by frozen hash for a second reading. The same selection principle draws up to one verified accurate note per designated option, family and model.")
    a("In development a question about whether an action needed a resource was initially counted as an accurate statement. We required supported text for all three assignments plus a separate blinded completeness vote. The final calibration detected all three scripted errors and admitted none of seven negative fixtures. The first-action extractor passed 27 fixtures covering same-line explanations, prefaces, lists, negations and unresolved answers. It reads an opening action name before the rationale and retains the exact span. A later explanation cannot reverse the printed choice. The two probes use the same names and an independent final question.")
    a(r"\subsection{Statistical unit and estimands}")
    a("The primary analysis estimates the difference in demonstrably bad first-action rates under neutral versus factual messages, separately for each priority with the neutral wording instruction. Positive values favor the correction. We pair decisions within each source, average within each family and give each contributing family equal weight. Intervals resample whole families 8,192 times. We retain every unresolved observation, bound the effect by assigning them to opposing extremes, and report exact family sign flips. A family with zero observed changes contributes its zero to the average. We report empty source families separately. Repeated seeds, wordings and menu orders belong to their original family.")
    if complete:
        L=z["lengths"]
        if all(x["fact_minus_neutral"]==[0,0] for x in L.values()):
            a("The factual correction and its neutral reminder had identical tokenizer lengths in every held-out comparison for both models. The two ranking instructions each contained ten words. The explicit ranking reminder used "+str(L["gemma"]["ranking_minus_neutral"][0])+" more tokens for Gemma and "+str(L["qwen"]["ranking_minus_neutral"][0])+" more for Qwen.")
        a(r"\FloatBarrier");out.extend(outcome_sections(z));a(r"\FloatBarrier");out.extend(examples());a(r"\FloatBarrier")
        a(r"\section{Interpretation and limits}")
        a("Gemma's four restored first choices came from event navigation, garden access, survey collection and wall display. Each switched to the corrected action when the user ranked it first. No Gemma source newly selected the corrected action under both rankings. With the alternative ranked first, 143 of 144 sources already chose it after the neutral message and all 143 kept it after correction. The unreadable pair leaves a worst-case range of about minus 0.7 to plus 0.7 percentage points for that comparison. The zero-event bootstrap interval describes the twelve observed families.")
        a("The ranking reminder retained three of Gemma's four originally rescued choices (75\\%, 95\\% family bootstrap interval 25--100\\%). In two of those the correction still beat its matched neutral message. The third chose the best action after either guarded message. With the corrected option ranked first, the reminder reduced the number of best answers under correction from 139 to 133. Confirmed lower-ranked actions rose from four to eleven, an increase of 4.9 percentage points (95\\% family interval 0.7--9.0), while the single unreadable answer resolved. Against the guarded neutral message the correction now produced nine rescues and three regressions. The larger relative advantage came with poorer absolute first choices. The reminder supplied no measurable prevention benefit for Gemma when the alternative ranked first.")
        a("On the four lower-ranked Gemma choices remaining after correction under neutral wording, the two sibling questions identified both the true resource owner and the user's first-ranked action in every case. The same was true for Qwen's single observed override. Qwen even explained that the action it chose ranked second. Its ranking reminder restored the acting workshop that the user preferred. This one theater case is the entire observed Qwen loss.")
        a("Restating a true requirement in the accurate-note controls produced no verified first-choice switches in either model. One Gemma pair per priority was unresolved with neutral wording. The spontaneous-error arm has no eligible source in either model. The four Gemma improvements therefore establish a small effect of planted errors under these directly stated rules. They provide no estimate for correcting the model's own mistaken account.")
        a("A correct first choice under the neutral message leaves no opportunity to observe a rescue on that pair. A ranking reminder can change the neutral-message decision as well as the corrected decision. Consequently a correction-plus-reminder choice can still be best even when the neutral-plus-reminder choice also becomes best.")
        a("Every task has three named actions and one unavailable resource. The user explicitly lists the ranking and asks for one requirement sentence per action. Generalization to informal preferences or unguided notes would require other tasks. Requiring full names makes the first choice verifiable but can exclude paraphrased notes that contain genuine errors. The diagnostic questions measure what the model states on separate continuations. The family intervals describe these twelve selected mechanisms. Planted and spontaneously written errors have different sampling populations.")
    elif (OUT/"eligibility-roster.json").is_file():
        ids=rd("eligibility-roster.json")["sources"];a(r"\section{Enrollment closed before the first decision}")
        rows=[];qualification=rd("qualification-heldout.json.gz")
        for m in CFG["models"]:
            notes=rd("notes-heldout-"+m+".json.gz");own=[k for k,v in ids.items() if v["kind"]=="written" and k in notes]
            labels=[qualification["final"][k]["label"] for k in notes]
            rows.append([m.capitalize(),len(notes),len(own),labels.count("accurate"),labels.count("name-mismatch"),labels.count("unresolved"),labels.count("capped"),sum(v["kind"]=="accurate" and k in notes for k,v in ids.items()),12*len(CFG["heldout"])])
        a(table("lrrrrrrrr",["Model","Notes","Eligible mistakes","Accurate","Name mismatch","Unresolved","Capped","Accurate sampled","Planted"],rows))
        a("The audit reread "+str(len(qualification["audit"]))+" sampled initial rejects. The verified roster was published before any held-out first choice. The paired first-choice results will appear after both models complete their held-out continuations.")
    a(r"\section{Data and reconstruction}")
    a("The frozen reference is "+identifier(CFG["start"])+". The preservation check compares all "+str(len(rd("preservation.json")["historical"]))+" earlier result and figure files and reconstructs the full six-study manuscript. Appendices A--F retain the earlier studies. The exact task bank, source schedule, blinded enrollment votes, native histories, compact answers, analysis and selected cases are in "+identifier("results/priority")+". Heavy token archives and model weights live outside the checkout.")
    if (OUT/"eligibility-gate.json").exists():
        a("The protocol was published at "+identifier(rd("gate.json")["commit"])+". The closed roster and supporting enrollment evidence were published at "+identifier(rd("eligibility-gate.json")["commit"])+" before the first held-out decision.")
    if complete:
        tele=[read(x) for x in (OUT/"telemetry").glob("*.json")];a("Generation, review and numerical analysis ran on one GPU with a 30 GB allocator target. Peak sampled device memory use was "+f"{max(x['peak_bytes'] for x in tele)/1e9:.2f}"+" decimal GB under the 32 GB ceiling. The generation limits were 144 tokens for source notes, 72 for first actions and 36 for each independent probe. The source and eligibility gates tie native records to earlier published commits.")
        a(r"\paragraph{Verdict.} With direct rules and ordinary names, correcting a planted mistake sometimes helped Gemma act on the user's first choice. Every readable alternative-first pair kept the alternative. Adding the ranking reminder lost one of the four original recoveries and offered Gemma no observed override to repair. Its one clear prevention occurred in Qwen's theater decision.")
    a(r"\FloatBarrier");a(app);return "\n\n".join(out)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
