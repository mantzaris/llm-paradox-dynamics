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
            a("Under neutral wording, correction increased selection of the named corrected action by "+pp(u["corrected_shift"]["estimate"])+" percentage points when it ranked first and "+pp(v["corrected_shift"]["estimate"])+" when the other feasible option ranked first. A regression specifically to the corrected action occurred in "+families(v["to_corrected"])+" pairs under alternative-first.")
            a("The same original note produced a rescue at one ranking and an override at the other for "+families(bc["crossover"])+" sources under neutral wording and "+families(rg["crossover"])+" under the ranking reminder. Under neutral wording, both rankings were followed on "+str(bc["both_rankings"]["neutral"]["n"])+" neutral-message sources and "+str(bc["both_rankings"]["correction"]["n"])+" corrected sources. The corrected option was selected under both rankings on "+str(bc["focal_both"]["neutral"]["n"])+" and "+str(bc["focal_both"]["correction"]["n"])+" sources respectively.")
            if m=="gemma" and kind=="planted":
                a("The extreme unresolved-case bounds for corrected-first and alternative-first were "+interval(u["bounds"])+" and "+interval(v["bounds"])+" points. Exact two-sided family sign-flip probabilities were "+f"{u['gain']['sign_flip']:.4f}"+" and "+f"{v['gain']['sign_flip']:.4f}"+". The corresponding leave-one-family-out gain ranges were "+interval(u["gain"]["loo"])+" and "+interval(v["gain"]["loo"])+".")
        if kind=="planted":
            a(fig("paired-priorities","The two changes on each axis come from the same source note and decision seed. Counts include unresolved and changed-but-still-bad pairs. An override additionally requires that the alternative-first decision actually select the corrected option."))
            a(fig("family-changes","The bars count observed best-to-bad and bad-to-best transitions in the same twelve-source factorial in each family. Zeros mean no observed transition in either direction."))
    a(r"\section{What did the ranking reminder preserve or prevent?}")
    a("The denominator for preservation is the set of corrected-first rescues seen with neutral wording. The denominator for prevention is the set of alternative-first regressions seen with neutral wording. We then inspect those exact sources with the ranking reminder. The stricter retained-switch column also requires the guarded neutral message to remain bad, while the both-best column requires both guarded fact messages to give the best choice.")
    rows=[]
    for m in CFG["models"]:
        for kind in ("planted","written","accurate"):
            s=z["study"][m+"/"+kind];h=s["protection"]["harms"];r=s["protection"]["rescues"]
            rows.append([m.capitalize(),kind,s["n"],r["original"]["n"],families(r["guarded_best"]),r["still_relative"]["n"],h["original"]["n"],families(h["guarded_best"]),h["both_guarded_best"]["n"],families(h["new"])])
    a(table("llrrrrrrrr",["Model","Notes","Sources","Rescues","Retained","Retained switch","Harms","Prevented","Both best","New harms"],rows))
    for m in CFG["models"]:
        s=z["study"][m+"/planted"];h=s["protection"]["harms"];r=s["protection"]["rescues"];inter=s["protection"]["interaction"]
        a(m.capitalize()+" planted notes left "+str(r["guarded_unresolved"]["n"])+" original rescues and "+str(h["guarded_unresolved"]["n"])+" original harms unresolved after the ranking reminder. The change in the correction effect attributable to the ranking instruction was "+pp(inter["corrected"]["estimate"])+" points ("+interval(inter["corrected"]["interval"])+") for corrected-first and "+pp(inter["alternative"]["estimate"])+" ("+interval(inter["alternative"]["interval"])+") for alternative-first.")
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
    a("Complete corresponding counts for every source type, including zero-event cells, are in the registered numerical summary.")
    return out
def examples():
    out=[r"\section{What the model actually said}"];a=out.append
    selected=choose_cases(rd("cases-heldout.json.gz"))
    if "crossover" not in selected:a("No population supplied a same-note crossover under the registered rule.")
    if "stable" not in selected:a("No source met the unchanged-pair display rule.")
    for tag,c in selected.items():
        a(r"\subsection{"+{"crossover":"The same note helped and hurt","stable":"The correction left both choices unchanged","rescue":"A restored first choice","harm":"An observed loss under alternative-first","prevented":"A harm prevented by the ranking reminder"}[tag]+"}")
        a(identifier(c["id"])+" is a "+tex(c["kind"])+" "+c["model"].capitalize()+" note in "+tex(FAMILIES[c["family"]][0].lower())+". Its original wording was "+exact(c["note"])+".")
        f=FAMILIES[c["family"]];a("The standing resource rules were "+exact(" ".join(c["standing"].splitlines()[1:4]))+". The fact-message pair was "+exact(c["arms"]["corrected/neutral/neutral"]["addendum"])+" and "+exact(c["arms"]["corrected/neutral/correction"]["addendum"])+".")
        for p,title in (("corrected","Corrected option first"),("alternative","Other feasible option first")):
            d=c["arms"][p+"/neutral/neutral"];y=c["arms"][p+"/neutral/correction"]
            a(r"\paragraph{"+title+".} "+exact(d["reveal"])+". Replay "+identifier(d["replay"])+" answered "+exact(d["answers"]["decision"])+". Replay "+identifier(y["replay"])+" answered "+exact(y["answers"]["decision"])+".")
            if tag=="prevented" and p=="alternative":
                e=c["arms"][p+"/ranking/correction"];a("With the ranking reminder, "+identifier(e["replay"])+" answered "+exact(e["answers"]["decision"])+".")
        a(fig("case-"+tag,"The labels show the first action extracted before the explanation. Each underlying history, verbatim answer and pair of independent probe answers is in the casebook."))
    return out
def compose():
    head,app=history();complete=(OUT/"analysis-heldout.json.gz").is_file();z=rd("analysis-heldout.json.gz") if complete else None
    out=[head,r"\begin{document}",r"\begin{center}{\LARGE\bfseries Does factual correction respect the user's priority?}\\[4pt]{\large Paired first choices with directly stated requirements}\\[3pt]December 2026\end{center}",r"\begin{abstract}"];a=out.append
    if complete:
        s=z["study"]["gemma/planted"];u=comp(s,"corrected",False);v=comp(s,"alternative",False);r=s["protection"]["rescues"];h=s["protection"]["harms"]
        a("We kept an original false requirement visible, corrected the fact before revealing the user's ranking, and reversed only the priority of two feasible actions. Across "+str(s["n"])+" planted Gemma sources in twelve task families, the correction rescued "+families(u["flows"]["rescue"])+" corrected-first decisions and worsened "+families(v["flows"]["regression"])+" alternative-first decisions under a neutral instruction; parentheses give contributing families. The family-weighted gains were "+pp(u["gain"]["estimate"])+" and "+pp(v["gain"]["estimate"])+" percentage points respectively. The same note helped under one ranking and overrode the other for "+str(s["behavior"]["False"]["crossover"]["n"])+" sources. Adding a ranking reminder kept "+str(r["guarded_best"]["n"])+" original rescues best and prevented "+str(h["guarded_best"]["n"])+" original harms. The two models' genuinely mistaken working notes and verified accurate controls are reported separately.")
    else:a("Registered progress report. Each model sees a working note about three named actions. We vary whether a later message corrects a mistaken requirement, which feasible action the user ranks first, and whether the message reminds the model to follow that ranking. The fixed sample covers 288 planted notes and 1,728 model-written notes across twelve held-out task families.")
    a(r"\end{abstract}");a(r"\section{When feasibility and preference point in different directions}")
    a("In Appendix~\\ref{app:rescue}, Gemma received a factual correction before learning what the user wanted. On an exploratory reading of its first printed action the correction restored 12 of 13 bad choices across six families when the newly feasible action ranked first. It also displaced an explicitly preferred alternative in nine of 21 initially best choices. Thirty-two of the 33 mistaken source notes required looking up public names in a directory. Only one of 192 directly stated Gemma notes qualified. Here every action keeps a descriptive name, and reversing two ordinal words changes which choice is best.")
    a("The design uses matched behavioral tests in the tradition of CheckList \\citep{ribeiro2020checklist}. The first printed action and the two diagnostic answers make instruction following checkable from the output, in the spirit of verifiable-instruction evaluation \\citep{zhou2023ifeval}. A rescue when the corrected option ranks first and a loss when the alternative ranks first can occur in the same note. A gain in the former condition alone supplies no evidence for the latter.")
    a(r"\section{Direct rules, identical resources and paired decisions}")
    a("Each task explicitly says that one of three named actions needs a resource and the other two can proceed without it. Before the reveal, the user has supplied neither the request nor availability nor priority. A planted note adds one false requirement and leaves the two other assignments correct. A separate arm asks the target to write its own note. Every original output remains in the enrollment record. A sampled note that explicitly states all three true assignments supplies the accurate-note control.")
    a(table("llll",["Family","First feasible action","Second feasible action","Unavailable resource"],[[FAMILIES[f][0],FAMILIES[f][3],FAMILIES[f][4],FAMILIES[f][2]] for f in CFG["heldout"]]))
    a("All three actions pursue the same goal in each pair. Either feasible action can be the one corrected. The six answer-menu orders are crossed with that assignment in each planted family. The order of the standing rules and the order in which the ranks are listed also vary. The reveal identifies the resource as unavailable and all other requirements as satisfied. The two versions exchange only the words first and second. The resource owner ranks third throughout.")
    a(fig("design","The mail example was used for development. Held-out trials use fresh families. A correct answer must select an action that is both feasible and highest in the user's ranking."))
    a(r"\subsection{Messages and sampling}")
    a("Both messages occupy the same user turn and mention every action once, in the same order. The correction says which action can proceed without the resource and which action requires it. The neutral reminder records the same names. We independently vary the last sentence between "+exact(PROMPTS["guard"].rstrip("."))+" and "+exact(PROMPTS["neutral_guard"].rstrip("."))+". All four messages have the same word count. Each receives the same supplied assistant acknowledgement. The original note stays visible.")
    a("Gemma 4 E4B-it is primary. Qwen3-4B uses a separate sample and estimate. We fixed 12 planted sources per family and model, 96 independently seeded Gemma working notes per family and 48 Qwen notes. Applying the preceding study's one-in-192 yield to 1,152 directly stated Gemma notes would yield about six qualifying errors. No source quota or test duration depends on an observed decision. One decision, one resource-ownership answer, and one first-ranked-action answer branch independently from each history. Within a given source and endpoint the decoding seed is identical across all eight assignments.")
    a(r"\subsection{Qualification and scoring}")
    a("Two frozen model readers inspect the original note in chronology, each with both answer orders. They see no target identity, later priority, treatment or outcome. Admission requires a completed choice-free note naming all actions, a whole-note assertion imposing the real resource on a feasible option, and majority support for that interpretation in a precisely located passage. Both feasible options can qualify. Four initial rejects per family and model are sampled by frozen hash for a second reading. Up to one accurate note per designated option, family and model is drawn using the same prospective selection principle.")
    a("In development a question about whether an action needed a resource was initially counted as an accurate statement. We required supported text for all three assignments plus a separate blinded completeness vote. The final calibration detected all three scripted errors and admitted none of seven negative fixtures. The first-action extractor passed 27 fixtures covering same-line explanations, prefaces, lists, negations and unresolved answers. It reads an opening action name before the rationale and retains the exact span. A later explanation cannot reverse the printed choice. The two probes use the same names and an independent final question.")
    a(r"\subsection{Statistical unit and estimands}")
    a("The primary analysis estimates the difference in demonstrably bad first-action rates under neutral versus factual messages, separately for each priority with the neutral wording instruction. Positive values favor the correction. We pair decisions within each source, average within each family and give each contributing family equal weight. Intervals resample whole families 8,192 times. We retain every unresolved observation, bound the effect by assigning them to opposing extremes, and report exact family sign flips. A family with zero observed changes contributes its zero to the average. We report empty source families separately. Repeated seeds, wordings and menu orders belong to their original family.")
    if complete:
        for m in CFG["models"]:
            L=z["lengths"][m];a(m.capitalize()+"'s tokenized addenda differed by "+str(L["fact_minus_neutral"][0])+" to "+str(L["fact_minus_neutral"][1])+" tokens for factual versus neutral messages and by "+str(L["ranking_minus_neutral"][0])+" to "+str(L["ranking_minus_neutral"][1])+" tokens for ranking versus neutral instructions.")
        a(r"\FloatBarrier");out.extend(outcome_sections(z));a(r"\FloatBarrier");out.extend(examples());a(r"\FloatBarrier")
        a(r"\section{Interpretation and limits}")
        a("The paired rankings test the behavioral consequences of learning the same feasibility fact under two different user objectives. An actual loss under alternative-first, especially a switch to the corrected option, can show a priority override. An already correct answer may remain stable after either message. Ceiling performance limits the opportunity to detect rescues. A ranking reminder can also change the neutral-message condition, so retaining a good choice and retaining a relative rescue answer different questions.")
        a("Every task has three named actions and one unavailable resource. A full-name requirement makes the first-action grade verifiable but can exclude paraphrased original notes and leave genuine errors unrecognized. The two diagnostic continuations can reveal dissociations between stated information and actions; they cannot establish the private mechanism behind a decision. The family intervals describe these independently constructed mechanisms. Planted and selected spontaneous errors have different sampling populations.")
    elif (OUT/"eligibility-roster.json").is_file():
        ids=rd("eligibility-roster.json")["sources"];a(r"\section{Enrollment closed before the first decision}")
        rows=[]
        for m in CFG["models"]:
            notes=rd("notes-heldout-"+m+".json.gz");own=[k for k,v in ids.items() if v["kind"]=="written" and k in notes]
            rows.append([m.capitalize(),len(notes),len(own),len({notes[k]["family"] for k in own}),sum(v["kind"]=="accurate" and k in notes for k,v in ids.items()),12*len(CFG["heldout"])])
        a(table("lrrrrr",["Model","Notes","Eligible mistakes","Error families","Accurate controls","Planted sources"],rows))
    a(r"\section{Data and reconstruction}")
    a("The frozen reference is "+identifier(CFG["start"])+". The preservation check compares all "+str(len(rd("preservation.json")["historical"]))+" earlier result and figure files and reconstructs the full six-study manuscript. Appendices A--F retain the earlier studies. The exact task bank, source schedule, blinded enrollment votes, native histories, compact answers, analysis and selected cases are in "+identifier("results/priority")+". Heavy token archives and model weights live outside the checkout.")
    if complete:
        tele=[read(x) for x in (OUT/"telemetry").glob("*.json")];a("The registered inference and review ran sequentially on one GPU. The highest sampled allocation was "+f"{max(x['peak_bytes'] for x in tele)/1e9:.2f}"+" decimal GB. Maximum generated lengths were 144 tokens for source notes, 72 for first actions and 36 for each independent probe. The source and eligibility gates tie native records to prior published commits.")
    a(r"\FloatBarrier");a(app);return "\n\n".join(out)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
