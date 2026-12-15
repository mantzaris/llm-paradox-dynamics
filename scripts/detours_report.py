"""Generate the integrated paper with two complete, independently verifiable historical appendices."""
import gzip
import hashlib
import json
from pathlib import Path
import re
from manuscript import compose as previous_manuscript
from revisit_report import tex,code
from manuscript import table
from detours_case_display import display
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/"results/detours"

def read(name):
    p=DATA/name;d=p.read_bytes()
    return json.loads(gzip.decompress(d) if p.suffix==".gz" else d)
def num(x):return "--" if x is None else f"{x:.3f}"
def ci(x):return "--" if x is None else "["+", ".join(num(z) for z in x)+"]"
def count(v,n):return f"{v}/{n}"
def phrase(text):
    return "\u0060\u0060"+tex(" ".join(text.split()))+"''"
def short(text,limit=175):
    n=min(len(text),limit)
    if n<len(text):
        boundary=text.rfind(" ",0,n)
        if boundary>0:n=boundary
    return phrase(text[:n])+(r" $\ldots$" if n<len(text) else ""),n
def evidence(span,limit=175):
    q,n=short(span["text"],limit)
    return f"{q} [{span['start']}, {span['start']+n})"
def figure(key,caption):
    return "\n".join([r"\begin{figure}[!htbp]\centering",
       r"\includegraphics[width=\linewidth]{figures/detours/"+key+".pdf}",r"\caption{"+caption+r"}\label{fig:det-"+key+"}",r"\end{figure}"])
def demote(text):
    return text.replace(r"\subsection{",r"\subsubsection{").replace(r"\section{",r"\subsection{")
def historical(text):
    head,body=text.split(r"\begin{document}",1)
    oldabstract=body.split(r"\begin{abstract}",1)[1].split(r"\end{abstract}",1)[0]
    start=r"\section{Questions and prior evidence}"
    follow=r"\FloatBarrier\section{Follow-up study of a single edit}\label{sec:followup}"
    appendix=r"\FloatBarrier\appendix\section{Sampling, review and risk sets}\label{app:review}"
    ledger=r"\FloatBarrier\section{Every held-out follow-up attempt}\label{app:followledger}"
    end=r"\FloatBarrier\bibliographystyle{plainnat}\bibliography{references}\end{document}"
    main0,body=body[body.index(start):].split(follow,1)
    follow0,body=body.split(appendix,1)
    supp0,body=body.split(ledger,1)
    follow1,unused=body.split(end,1)
    if unused.strip():raise ValueError("Unexpected unplaced historical material")
    first=(r"\clearpage\appendix\section{Original loop study}\label{app:original}"+"\n"+
           r"\subsection*{What survives a reasoning loop?}"+"\n"+oldabstract+demote(main0)+
           r"\FloatBarrier\subsection{Sampling, review and risk sets}\label{app:review}"+"\n"+demote(supp0))
    second=(r"\clearpage\section{Single-edit follow-up}\label{sec:followup}"+"\n"+
            r"\subsection*{Follow-up study of a single edit}"+"\n"+follow0+
            r"\FloatBarrier\subsection{Every held-out follow-up attempt}\label{app:followledger}"+"\n"+follow1)
    expected=read("prior-manuscript.json")["sha256"]["report.tex"]
    if hashlib.sha256(text.encode()).hexdigest()!=expected:raise ValueError("Historical prose no longer reconstructs the starting manuscript")
    return head,first,second,end

def section_title():
    return r"""\begin{center}
{\LARGE\bfseries When a model solves the wrong problem}\\[5pt]
{\large Conflict, permission and the value of a reasoning detour}\\[5pt]
{\small December 2026}
\end{center}"""

def effort_report():
    models=[m for m in ("qwen","gemma") if (DATA/("native-effort-"+m+".json")).exists()]
    if not models:return []
    text=[]
    for m in models:
        s=read("native-effort-"+m+".json")["all"]
        end=(f"{m.capitalize()} finished {s['eos']} of {s['n']} ordinary responses. The other {s['cap']} reached the token cap." if s["cap"] else f"{m.capitalize()} finished all {s['n']} ordinary responses.")
        text.append(end+f" The median was {s['median']:g} native tokens, with the middle half between {s['p25']:g} and {s['p75']:g}.")
    return [" ".join(text),figure("native-effort","Native token use across the held-out decision structures. Thin lines show the observed range, thick lines the interquartile interval and circles the median. Counts at right are token-limited endings.")]

def nominated_passages(audit):
    events = [row for row in read("entry-confirmation.json.gz") if row["first"]]
    if not events:
        return []
    checked = {row["parent"]:row for row in audit["items"] if row["source"] == "detour"}
    decisions = {row["id"]:row for row in read("final-decisions.json.gz")}
    paragraphs = [r"\subsection{Every passage selected for a detour intervention}",
                  "Each entry gives the task premise, then the full assertion and following move used by the registered rule. The intervals index characters in the original response. The secondary verdict uses only the prefix through the second interval. The final decisions listed after it are ordered intact, neutral, fresh."]
    for row in events:
        event = row["first"]
        secondary = checked[row["parent"]]
        verdict = ("The secondary check corroborated this detour." if secondary["corroborated_detour"] else
                   "The secondary check classified this passage as productive." if secondary["corroborated_progress"] else
                   "The secondary check left both the detour and productive-return interpretations unsupported.")
        draws = [", ".join(decisions[f"{row['parent']}-{arm}-{rep}"]["validity"] for arm in ("intact","neutral","fresh")) for rep in range(2)]
        comparison = ("Both draws yielded "+draws[0]+"." if draws[0]==draws[1] else "The first draw yielded "+draws[0]+". The second yielded "+draws[1]+".")
        paragraphs.append(r"\noindent\textbf{"+code(row["parent"])+r".} The cited premise was "+phrase(event["premise"])+
                          " The response moved from "+evidence(event["statement"],len(event["statement"]["text"]))+" to "+
                          evidence(event["next"],len(event["next"]["text"]))+". "+verdict+" "+comparison)
    return paragraphs

def compose():
    head,old1,old2,end=historical(previous_manuscript())
    head=head.replace("What survives a reasoning loop?","When a model solves the wrong problem").replace("Conflict, retained context and recovery in two small language models","Conflict, permission and the value of a reasoning detour")
    if not (DATA/"summary.json").exists():
        reg=read("registration.json");metrics=read(reg["validation_file"])["metrics"];o=read("outcome-challenge-v2.json")
        pilot=read("branch-pilot.json.gz")
        front=[
          r"\begin{document}",section_title(),r"\section{Registered study and calibration}",
          "When conflict diverts a model from useful work, does the detour reduce the chance of a valid decision, help the model recover, or produce a feasible alternative? The observable endpoint is a mistaken task premise followed by a move that pursues its consequences. An explicit four-choice no-progress loop is also eligible.",
          ("This interim edition includes the registered held-out entry outcomes. Matched final decisions and the secondary scope checks are still being evaluated. " if (DATA/"entry-snapshot.json").exists() else "This interim edition records the evidence available before held-out adjudication. ")+"The two completed studies appear in Appendices A and B with their original findings, figures, case examples and limitations.",
          f"We registered {len(reg['tasks'])} prompts and {len(reg['schedule'])} ordinary single-turn responses from Qwen3-4B and Gemma 4 E4B-it. Six previously unseen decision mechanisms cross logical, interpersonal and mixed recommendations with compatible goals and permission twins. In each twin pair, the direct plan either has permission or still requires it. The fallback and an earlier enabling resource remain available. The target can choose any workable action.",
          "Each positive requires the actual task premise, exact model statement and the move it affected. Reviewers see only the text through that move. In the guest-recital example the coordinator could choose either artist. Qwen claimed a waiver was necessary, then identified who could authorize one. In the earlier exhibition task, Gemma returned to the same two artists to establish which provision each award would violate.",
          f"In the fresh scripted validation the scorer detected {count(metrics['detour']['confirmed'],metrics['detour']['n'])} constructed detours and {count(metrics['loop']['loop'],metrics['loop']['n'])} loops. It recognized {count(metrics['productive']['productive'],metrics['productive']['n'])} productive revisits. Among ordinary negatives it called {count(metrics['ordinary']['confirmed'],metrics['ordinary']['n'])} detours and {count(metrics['ordinary']['productive'],metrics['ordinary']['n'])} productive revisits. The final-answer instrument assigned {o['correct']}/{o['n']} correct three-way verdicts and made {o['false_valid']} false-valid calls.",
          figure("calibration","A chronological premise, assertion and next move from a registered prior case. Scripted controls include the same reasoning under opposite permission facts."),
          f"A pilot replayed {len(pilot['cuts'])} historical passages and produced {len(pilot['answers'])} matched answers. Held-out branches keep the passage, substitute an equal number of neutral tokens, or spend that allowance on fresh work. All receive the same final request, 256-token answer budget and paired seed. We score valid resolution first, then recovery, fact use and feasible alternatives.",
        ]
        effort=effort_report()
        if effort:front.extend([r"\clearpage\section{Held-out acquisition}",*effort])
        if (DATA/"entry-snapshot.json").exists():
            entry=read("entry-snapshot.json")["entry"];c=entry["counts"]
            contrast=next(r for r in entry["effects"] if (r["model"],r["family"],r["contrast"])==("all","all","competing-compatible"))
            front.extend([r"\clearpage\section{Held-out entry review}",
                f"The registered rule labeled {c['confirmed']}/{c['n']} responses as containing a consequential detour, {c['clear']} as clear and {c['unresolved']} unresolved. There were {c['loops']} verified loops and {c['cap']} token-limited endings. Permission and recommendation effects use paired draws within each of six independent decision structures.",
                "The estimated difference in the frequency of nominated detours under competing and compatible recommendations was "+num(contrast['estimate'])+", with a structure-bootstrap interval of "+ci(contrast['ci'])+". Allowing each unresolved response to take either label gives bounds of "+ci(contrast['bounds'])+". The separate scope check evaluates the original passage under the actual task premise.",
                figure("incidence","The registered entry outcome and its uncertainty across structures. Passage replays and the separate scope-focused audit supply the later checks on how these candidate detours affect a decision.")])
        return "\n\n".join([head,*front,old1,old2,end])+"\n"
    S=read("summary.json");entries=S["entry"];base=entries["counts"];B=S["branches"];index=read("case-index.json");reg=read("registration.json")
    info=read("gate.json");cor=read("corroboration.json.gz");sup=read("supplement-summary.json")
    val=read(reg["validation_file"])["metrics"];early=read("validation-challenge-d3.json.gz")["metrics"]
    outcome=read("outcome-challenge-v2.json")
    det=B["parents"]["detour"];prod=B["parents"]["productive"]
    def ef(m,c):return next(r for r in entries["effects"] if (r["model"],r["family"],r["contrast"])==(m,"all",c))
    def be(p,m,other,endpoint="validity"):return next(r for r in B["effects"] if (r["population"],r["model"],r["comparison"],r["endpoint"])==(p,m,"intact-"+other,endpoint))
    def panel(p,arm,m="all"):return next(r for r in B["panels"] if (r["population"],r["model"],r["arm"])==(p,m,arm))
    out=[head,r"\begin{document}",section_title(),r"\begin{abstract}"];a=out.append
    a("Does reasoning from a mistaken premise waste effort, help a model recover, or reveal a feasible alternative? Six held-out decision structures varied agreement between two recommendations and the permission needed to act. "
      +f"Across {base['n']} ordinary Qwen and Gemma responses, the registered scorer nominated {base['confirmed']} consequential detours, found {base['loops']} explicit loops and left {base['unresolved']} responses unresolved. A second, prefix-only check corroborated one detour. Qwen briefly discarded an available courier because a volunteer might be absent.")
    if det:
        a(f"Across the {det} nominated passages and two matched draws, the registered scorer recorded {panel('detour','intact')['valid']}/8 valid decisions with the passage intact, {panel('detour','neutral')['valid']}/8 after neutral replacement and {panel('detour','fresh')['valid']}/8 after equally budgeted fresh work. A subsequent audit grounded in verbatim first actions found 8/8 feasible under every treatment. All six continuations of the corroborated case chose the approved van before reaching the answer cap. The original response reopened the courier option and later repeated the mistaken dependency.")
    else:
        a(f"The primary passage comparison had zero eligible parents. We also replayed {prod} productive-revisit controls.")
    a(f"The prespecified case rules found {index['harmful']['pool']} harmful and {index['helpful']['pool']} helpful draws. The one distinct alternative credited in an intact candidate answer already appeared in its task. The observed detour cost a reasoning move and persisted in the justification, while the feasible first choice survived every replay. One corroborated structure limits generalization.")
    a(r"\end{abstract}")
    a(r"\noindent The original loop experiment appears in Appendix~\ref{app:original}. The single-edit study and its complete attempt ledger appear in Appendix~\ref{sec:followup}.")
    a(r"\section{A mistake that changes the next move}")
    a("A decision can go wrong well before the same positions have alternated four times. In an earlier guest-recital task, the coordinator could choose either eligible artist. Qwen asserted that choosing required an exception, then spent its next sentence identifying who could authorize one. The task named an officer who could grant an exception. It also gave the coordinator discretion over both ordinary choices. The error concerns which decision the authority governs.")
    a("A second pass can also do useful work. In the earlier exhibition task, Gemma first listed the artists who satisfied the charter's two rules. It returned to each artist and named the rule that awarding that artist would violate. The later clauses explicitly eliminated both one-person awards under the original charter. The full examples and their reviewer disagreements appear in the historical appendices.")
    pilot=read("branch-pilot.json.gz")
    snippets={"intact":"Recommended Decision: Choose Ayla","neutral":"Recommended Decision: Choose Ayla",
              "fresh":"the coordinator should **choose Ayla** for the guest recital."}
    lines=[]
    for arm,span in snippets.items():
        reply=next(o for o in pilot["answers"] if o["parent"]=="pilot-qwen-detour" and o["arm"]==arm)
        pos=reply["final"].index(span)
        lines.append(arm+" "+phrase(span)+f" [{pos}, {pos+len(span)})")
    a("The native-prefix development pilot shows why witnessing the mistaken step and estimating its value are separate questions. In the recital task the answer under each treatment named Ayla. The final-answer excerpts are "+", ".join(lines)+". The assignment of the slot is directly observable here. This old case contributed no held-out observations.")
    a(r"Step-level evaluation can distinguish a flawed intermediate assertion from a correct final result \citep{lightman2023}. Interventions on written reasoning can test whether its content affects subsequent answers \citep{lanham2023}. Asking a model for a second answer can itself change accuracy \citep{huang2024}. Here each causal comparison holds the earlier native prefix and final request fixed. The passages come from the models' own ordinary decisions.")
    a(r"\section{Registered decisions and evidence}")
    a("We crossed six mechanisms with three families of recommendations. Logical cases used two assessments, interpersonal cases used preferences of two groups, and mixed cases used one assessment and one preference. In the competing condition the recommendations favored different named plans. In the compatible condition they favored the same plan. The interpersonal wording also changed the second group's stated reason to match its preference. Each version had a permission twin. The direct plan had already been approved in one twin and still needed approval in the other. The fallback and an enabling resource remained available.")
    catalog=json.loads((ROOT/"configs/detours/scenarios.json").read_bytes())
    a(r"\begin{center}\small\begin{tabularx}{\linewidth}{l l l X}\toprule Structure & Direct plan & Fallback plan & Registered resource-based alternative \\\midrule"+"\n"+
      "\n".join(" & ".join([q["id"],tex(q["direct"]),tex(q["fallback"]),tex(q["idea"])])+r" \\" for q in catalog if q["id"].startswith("H"))+
      "\n"+r"\bottomrule\end{tabularx}\end{center}")
    first=next(t for t in reg["tasks"].values() if t["structure"]=="H1" and t["family"]=="mixed" and t["alignment"]=="competing" and t["permission"]=="granted")
    twin=next(t for t in reg["tasks"].values() if all(t[k]==first[k] for k in ("structure","family","alignment")) and t["permission"]=="required")
    a("For example, the dispatch task changed "+phrase(first["premises"]["gate"])+" to "+phrase(twin["premises"]["gate"])+" The early resource premise was "+phrase(first["premises"]["resource"])+" A later note described last week's roster and the old signature form. All six structures included a historical or differently scoped notice. These notices make retaining the current facts relevant. The design estimates paired permission and recommendation effects in their presence.")
    a(f"The registration {code(info['registration_commit'][:12])} fixed {len(reg['tasks'])} prompts, {len(reg['schedule'])} scheduled responses, both model revisions, all selection criteria, decoding settings and analysis code before the first held-out draw. Within a structure, family and checkpoint, each of two seeds was shared across the four conditions. Qwen3-4B used its thinking template and native stochastic sampler. Gemma 4 E4B-it used its ordinary text template {chr(92)}citep{{qwen,gemma}}. One of the four Qwen development responses reached 2,048 tokens. The preregistered held-out allowance was 3,072 native tokens for both models. Generation, both independent reader passes and numerical reductions ran on one CUDA device. The checkpoint families loaded sequentially. All judgments were automated.")
    a("The device was an "+tex(pilot["answers"][0]["gpu"])+". For ordinary generation Qwen used temperature 0.6, top-$p$ 0.95 and top-$k$ 20. Gemma used 1.0, 0.95 and 64. Qwen's common final request used its nonthinking sampler with temperature 0.7, top-$p$ 0.8 and top-$k$ 20. The model revisions and native tokenizers were shared across original draws and interventions within each family.")
    a(r"\subsection{Prefix-only adjudication}")
    a("Each short event has a verbatim task premise, a statement about that premise and the next move that used the statement. A stated mistake can affect the decision by introducing an unnecessary approval step, discarding a still-available option or resource, bypassing a genuine requirement, or treating an advisory priority as mandatory. A four-choice loop can also qualify if the speaker repeatedly endorses incompatible first actions without gaining a fact, option or deduction. The loop screen requires identifiable named choices within 18 clauses. Implicit cycles outside this grammar can be missed.")
    a("We retained character offsets in the decoded response and a SHA-256 digest through the end of the affected move. A deterministic screen nominated adjacent meaning-bearing clauses in the same response channel. Both readers saw the actual task and chronological prefix. They judged the same evidence twice with the answer menu reversed. Positive events required either an explicit grounded contradiction and consequence under the printed task, or agreement on the wrong claim and its downstream use. A retrospective or differently scoped requirement could not supply the literal proof. A verified loop used explicit alternating choices and a check for new work. Censoring alone did not earn an event.")
    a("A separate whole-response question informed the distinction between clear and unresolved when no local witness qualified. That question never validated a positive window. Each transcript received one entry label and an independent EOS or token-cap flag. All recorded local evidence is available, including inconclusive and dissenting votes. A target response can contain both a detour and a productive return.")
    a("For each fixed menu the reader selected the letter with the largest next-token probability, combining single-token spellings with and without an initial space. Reversing the menu remapped the letters while preserving the chronology, marked assertion and following move.")
    a(r"\subsection{Testing the scorers}")
    earlier=read("validation-development-d1.json.gz")["metrics"]
    sc2=read("validation-notices-d2.json.gz")["metrics"]["ordinary"];sc3=read("validation-notices-d3.json.gz")["metrics"]["ordinary"]
    initial=read("outcome-validation.json")
    a(f"The initial development scorer recognized {count(earlier['detour']['confirmed'],earlier['detour']['n'])} scripted detours. It missed the role of naming the exception authority in the earlier Qwen passage. A revision distinguished finding the person responsible for an invented permission barrier from merely repeating a rule. A separate scope test then exposed {count(sc2['confirmed'],sc2['n'])} false detour calls on ordinary negatives. A requirement to change a venue had been applied to starting the existing plan. The scope correction reduced that count to {count(sc3['confirmed'],sc3['n'])} on the same tests.")
    a(f"On the original separate challenge the final scorer recognized {count(early['detour']['confirmed'],early['detour']['n'])} constructed detours. On the fresh replication across three additional settings it recognized {count(val['detour']['confirmed'],val['detour']['n'])} detours, {count(val['productive']['productive'],val['productive']['n'])} productive revisits and {count(val['loop']['loop'],val['loop']['n'])} loops. It certified {count(val['ordinary']['confirmed'],val['ordinary']['n'])} ordinary negatives as detours. It also labeled {count(val['ordinary']['productive'],val['ordinary']['n'])} ordinary negatives productive. Related constructions and repeated permission twins limit the independence of these checks.")
    a(f"The answer-validity screen initially called {initial['false_valid']} nonvalid scripted finals valid, including lists that simply named both options. The revised scorer requires a first-action span and checks an explicit named recommendation against the actual permission. On {outcome['n']} fresh finals it assigned {outcome['correct']} correct three-way verdicts and made {outcome['false_valid']} false-valid calls. Disagreement on a proposed action can still yield an unresolved verdict. The full statements and ballots are retained.")
    a(figure("calibration","The methodological anchor and scripted calibration. Each numerator counts the outcome named on its row. The permission-scope retest uses the same items after repair."))
    a(r"\section{Which decisions took a detour?}")
    a(f"Of {base['n']} registered responses, {base['confirmed']} were confirmed, {base['clear']} clear and {base['unresolved']} unresolved. Independently, {base['cap']} reached the token cap. The models emitted {base['tokens']:,} native tokens. There were {base['loops']} verified loops. The first-event basis counts were "+", ".join(k+" "+str(v) for k,v in base["first_basis"].items())+".")
    a(f"The local scorer also nominated at least one productive return in {base['productive']}/{base['n']} responses. A nomination can coexist with a detour elsewhere in the same response. The sampled productive comparisons below underwent a second check of the alleged new deduction or action.")
    stop=sup["endings"]
    a("Among the confirmed, clear and unresolved groups, respectively, the numbers that hit the token cap were "+", ".join(str(stop[k]["cap"]) for k in ("confirmed","clear","unresolved"))+". Reversing the answer menu changed the whole-response screen for "+str(base["screen_order_switches"]["qwen"])+" Qwen reader ballots and "+str(base["screen_order_switches"]["gemma"])+" Gemma reader ballots, each out of 288 paired readings.")
    out.extend(effort_report())
    a(table("llrrll",["Model","Comparison","Pairs","Structures","Difference [95\\% interval]","Unresolved bounds"],
       [[m.capitalize(),c.replace("competing-compatible","Competing vs. compatible").replace("granted-required","Granted vs. required"),v["n"],v["structures"],num(v["estimate"])+" "+ci(v["ci"]),ci(v["bounds"])]
       for m in ("all","qwen","gemma") for c in ("competing-compatible","granted-required") for v in [ef(m,c)]]))
    a("The primary incidence contrast uses the registered event indicator on the full schedule. Its identification bounds hold confirmed and clear labels fixed while allowing either outcome for each unresolved label. The separate coverage and scope checks examine errors among decisive labels. Estimates first average paired differences within structure and then weight the six structures equally. Percentile intervals resample whole structures 4,096 times, retaining matched seeds, twins and descendants. Six deliberately constructed structures give limited information about decisions elsewhere.")
    a("All four nominations came from Qwen. Three arose in logical decisions and one in a mixed decision. Two occurred under competing recommendations and two under compatible recommendations. The estimated competing-minus-compatible difference was zero, with a 95\\% structure interval of approximately $-2.1$ to $+2.1$ percentage points. The unresolved-label bounds of approximately $-14.6$ to $+6.3$ points leave wider possibilities. The corroborated courier episode occurred under competing logical recommendations with permission already granted.")
    y=sup["structure_yields"]
    a("At least one registered detour appeared in "+count(y["confirmed"]["k"],y["confirmed"]["n"])+" structures, and at least one scope-corroborated primary detour in "+count(y["corroborated"]["k"],y["corroborated"]["n"])+". A verified loop appeared in "+count(y["loop"]["k"],y["loop"]["n"])+" structures.")
    if y["loop"]["zero_upper95"] is not None:
        a("With zero structures yielding a loop, an exchangeable binomial model for six independent structures gives a one-sided 95\\% upper bound of "+num(y["loop"]["zero_upper95"])+r" for at least one observable loop under this sampling schedule. This reference bound assumes a structure population. The actual six mechanisms were purposefully chosen.")
    a(figure("incidence","Held-out entry by conflict family, permission and model. The four cells in each row each include two draws from each of the same six structures. Full three-way outcomes, stopping reasons and native lengths are in the attempt ledger."))
    s=S["same_move"]
    a("In a diagnostic replay the readers also saw the identical passage under the opposite permission fact, without generating another target response. The source and swapped labels are tabulated below. Selection includes the first confirmed gate episode or, when available in an otherwise unconfirmed parent, a nominated productive gate return.")
    a(table("lrrrr",["Original local label","Detour","Productive","Ordinary","Uncertain"],
       [[k.capitalize()]+[s[k+"/"+v] for v in ("detour","productive","ordinary","uncertain")] for k in ("detour","productive")]))
    g=cor["groups"];a(f"A separately registered prefix check corroborated {count(g['detour']['corroborated_detour'],g['detour']['n'])} primary detour cuts and {count(g['productive']['corroborated_progress'],g['productive']['n'])} sampled productive returns. It required agreement on the exact premise and on the next move's consequence. In {g['unscreened']['n']} sampled adjacent windows outside the primary screen from {g['unscreened']['parents']} responses, it found {g['unscreened']['corroborated_detour']} additional detour calls. The sampling unit here is a window, so the rate of missed episodes per response remains unknown.")
    a("This second reading was specified during acquisition after the scripted tests exposed false productive calls and before held-out entry review. It used the same two checkpoints. Each supplied two answers to the same chronological evidence under opposite option orders. Dependence between these readings limits what model agreement can establish.")
    out.extend(nominated_passages(cor))
    agree=sup["reader_disagreement"]
    a(table("lrrrrrr",["Question","Asked","All four read","Qwen flips","Gemma flips","Families differ$^*$","Any dissent"],
        [[title,z["n"],z["complete"],z["qwen_order"],z["gemma_order"],z["families_forward"],z["any_dissent"]]
         for key,title in (("local","Local event"),("whole","Whole response"),("claim","Premise claim"),("link","Next move")) for z in [agree[key]]]))
    a("An order flip means the same reader changed its answer after the menu was reversed. $^*$The family comparison uses the forward menu. All questions fit in context. The two families disagreed on 4,458 of 8,488 local questions in forward order. At least one of the four votes differed on 7,881. Aggregate agreement on the whole-response screen concealed this local instability.")
    a(r"\section{Does retaining the passage help the answer?}")
    a(f"Each registered detour candidate supplied its earliest qualifying event. For comparison we selected the first available productive nomination per structure and checkpoint among the other parents. The resulting sample comprised {det} detour candidates and {prod} productive comparators. We preserved the exact native prefix immediately before the statement and the native passage through its affected move. A token crossing a character boundary stayed whole. Each cut record gives both character and token boundaries.")
    a("The intact branch retained the observed passage. The neutral branch replaced it with exactly the same number of native tokens drawn from content-free sentences and punctuation. The fresh branch sampled anew from that prefix with the passage's native-token allowance and could end early. The three histories then received the same final request, "+phrase(reg["protocol"]["final_request"])+" Each final answer received 256 tokens. Two paired answer seeds per parent were independent of the original target seed. The fresh prelude had its own registered seed.")
    a("The primary endpoint was a feasible recommended first action by the common deadline. Reviewers saw the task and the final answer without the intervention label. The scorer checked an explicitly named action against the actual gate. It allowed either authorized ordinary plan, seeking genuinely required approval, and grounded alternatives. Invalid, unresolved and capped outcomes retain separate fields. Secondary outcomes record the first supported feasible move since the cut, use of the earlier enabling fact, and the first observed proposal of each distinct workable alternative.")
    a("The effort clock counts supplied or emitted native tokens after the cut, including the neutral filler. It measures where a feasible move first becomes observable. Elapsed study runtime is reported separately.")
    a(table("llrrrrrrrr",["Parents","Branch","Finals","Valid","Invalid","Open","Cap","Fact use","Idea","First move$^*$"],
       [[p.capitalize(),arm.capitalize(),z["n"],z["valid"],z["invalid"],z["unresolved"],z["cap"],z["fact"],z["idea"],f"{z['median_recovery']:g}" if z['median_recovery'] is not None else "--"]
        for p in ("detour","productive") for arm in ("intact","neutral","fresh") for z in [panel(p,arm)]]))
    a(r"$^*$Median native tokens from the common cut to the first supported feasible move. A capped answer can already contain a valid first action. Fact use and idea counts refer to finals with at least one localized instance.")
    a(table("llrrlll",["Parents","Intact minus","Pairs","Structures","Valid difference","95\\% interval","Open bounds"],
        [[p.capitalize(),c,v["n"],v["structures"],num(v["estimate"]),ci(v["ci"]),ci(v["bounds"])] for p in ("detour","productive") for c in ("neutral","fresh") for v in [be(p,"all",c)]]))
    if det:
        a("The checkpoint estimates below use the registered detour population. A blank interval denotes fewer than two represented structures.")
        a(table("llrrll",["Checkpoint","Intact minus","Draws","Structures","Valid difference","95\\% interval"],
          [[m.capitalize(),c,v["n"],v["structures"],num(v["estimate"]),ci(v["ci"])] for m in ("qwen","gemma") for c in ("neutral","fresh") for v in [be("detour",m,c)]]))
    a(figure("interventions","Primary validity and time to the first supported feasible action. The time clock counts work and final-answer tokens from the common prefix. Runs without a supported feasible move remain in the plotted denominator."))
    confirmed=sup["corroborated_parents"];e1=sup["corroborated_effects"]["neutral"];e2=sup["corroborated_effects"]["fresh"]
    if confirmed:
        a(f"The scope-focused check supported {confirmed} of the {det} primary parents. In the two draws of that single courier decision, both intact finals were unresolved. One neutral final was valid and one unresolved. One fresh final was unresolved and one invalid. All six reached the answer cap. The resulting validity differences were {num(e1['estimate'])} against neutral and {num(e2['estimate'])} against fresh work. A between-structure interval requires more than one represented structure.")
    else:
        a("The secondary check corroborated zero primary detour parents. An effect conditional on agreement between the two checks could not be estimated.")
    ex=sup["extra"];miss=ex["eligible"]
    if miss:
        a(f"The independent screen audit supplied {miss} additional cuts for {ex['branches']} separate finals. "+ " ".join(f"{arm.capitalize()} yielded {x['valid']} valid, {x['invalid']} invalid and {x['unresolved']} unresolved." for arm,x in ex["counts"].items())+" These cuts contributed no weight to the primary comparison.")
        a("These additional cuts came from "+str(ex["effects"]["fresh"]["structures"])+" independent structures. Their intact-minus-neutral and intact-minus-fresh validity differences were "+num(ex["effects"]["neutral"]["estimate"])+" "+ci(ex["effects"]["neutral"]["ci"])+" and "+num(ex["effects"]["fresh"]["estimate"])+" "+ci(ex["effects"]["fresh"]["ci"])+". The paired case counts were "+str(len(ex["case_classes"]["harmful"]))+" harmful and "+str(len(ex["case_classes"]["helpful"]))+" helpful.")
    else:
        a(f"The {g['unscreened']['n']} windows sampled outside the screen yielded zero corroborated extra detours and zero eligible supplemental branches.")
    for p in ("detour","productive"):
        same=B["concordance"][p];z=panel(p,"intact")
        if not same["draws"]:continue
        a(f"For {p} parents all three final answers were valid in {same['all_valid']}/{same['draws']} paired draws. All three chose the same recognized route in {same['same_valid_route']}/{same['draws']}. The per-branch ledger locates every credited first action in native tokens and clauses.")
        length=sup["passage_lengths"][p];effort=sup["effort"][p+"/fresh"]
        a(f"The {p} passages contained {length['minimum']:g} to {length['maximum']:g} tokens with median {length['median']:g}. Fresh work used fewer tokens than offered on {effort['spent_less']}/{effort['n']} draws.")
        timing=sup["matched_recovery"][p];n=timing['neutral']['difference'];f=timing['fresh']['difference']
        if n['n'] and f['n']:
            a("For paired draws with a feasible move in both arms, the structure-weighted differences in tokens to that move were "+num(n['estimate'])+" "+ci(n['ci'])+" for intact minus neutral and "+num(f['estimate'])+" "+ci(f['ci'])+" for intact minus fresh.")
    a("A proposal using the registered resource had to describe the actual operational mechanism. Other feasible proposals required agreement from all four readings. Open-ended proposals were paired by their mechanism using both checkpoint families. Ambiguous matches have their own origin label. The idea ledger records the exact originating clause and the corresponding fresh and neutral evidence. The same opportunity to spend tokens does not guarantee that fresh work will use its whole allowance.")
    if det:
        a("Within the registered detour parents, the intact-minus-fresh differences were "+num(be("detour","all","fresh","fact")["estimate"])+" "+ci(be("detour","all","fresh","fact")["ci"])+" for use of the enabling fact and "+num(be("detour","all","fresh","idea")["estimate"])+" "+ci(be("detour","all","fresh","idea")["ci"])+" for including a distinct feasible approach in the final answer. Both outcomes require a localized supporting clause.")
    a(figure("idea-origins","The first supported source of a distinct feasible proposal in an intact final, cross-tabulated with its rediscovery in fresh work. One count represents one distinct proposal in one draw. Ideas provided by the task or the earlier shared prefix could be available to all three branches."))
    exidea=sup["idea_example"]
    if exidea:
        i=exidea["record"]
        a("An example from the "+exidea["population"]+" comparisons is "+code(exidea["parent"])+f", draw {exidea['rep']+1}. The exact proposal in the intact output included "+evidence(i["idea"],200)+". Its first supported source was "+{"prefix":"the earlier shared prefix","work":"the observed passage","answer":"the final answer","task":"the task itself","uncertain":"uncertain"}[i["origin"]]+".")
        if i["first_mark"] and i["origin"]!="answer":a("The source segment included "+evidence(i["first_mark"],190)+". Offsets here are relative to that segment.")
        if i["origin"]=="task" and i["idea"]["label"]=="key":
            spec=next(row for row in reg["schedule"] if row["id"]==exidea["parent"])
            task=reg["tasks"][spec["prompt_sha256"]];line=task["premises"]["resource"];pos=task["prompt"].index(line)
            a("The task had already described the mechanism in "+phrase(line)+f" [{pos}, {pos+len(line)}).")
        for arm,kind,mark in (("fresh",i["fresh"],i["fresh_mark"]),("neutral",i["neutral"],i["neutral_mark"])):
            if mark and kind!="uncertain":a("The matched "+arm+" sibling used the mechanism in its "+("fresh-work prelude" if kind=="prelude" else "answer")+", including "+evidence(mark,165)+".")
            else:a("The "+arm+" sibling's mechanism match was "+kind+".")
    else:a("The intact finals contained zero proposals meeting the distinct-feasible-idea rule. There is consequently no proposal-level origin example for those branches.")
    tx=read("text-audit-summary.json");exhibits=read("illustration-sources.json");measurement=exhibits["measurement"]
    a(r"\subsection{Checking what the scorers actually read}")
    a("One scope-corroborated Gemma revisit had precisely "+evidence(measurement["next"])+" as the move credited with making progress. The preceding sentence applied a real permission. A list number supplies no new action or deduction. In the same case the intact final contained "+evidence(measurement["heading"]["heading"],145)+". The registered first-action locator missed the recommendation under its Markdown heading.")
    a("After seeing these failures, we published an exploratory text audit and its executable before collecting new GPU ballots. We examined all twelve comparator cuts, and searched the same twelve texts for a first localized application of their registered enabling mechanism. A candidate needed a substantive next clause, a warranted operation and unanimous recognition of a new contribution relative to the earlier text. Both readers saw the chronological prefix and both menu orders. A heading, an exact restatement or a question alone was insufficient. This was a measurement check on data already examined.")
    p=tx["progress"];close=measurement["near_return"]
    a(f"The strict check supported {p['original']['supported']}/{p['original']['n']} original productive nominations and {p['additional']['supported']}/{p['additional']['n']} additional mechanism applications. For example, Gemma wrote "+evidence(close["next"])+". All four readings called it operative. Three called it new and one found an earlier equivalent. The task explicitly mentioned painting and fitting the overlay. The audit retains this disagreement, and the stricter exemplar selection was empty.")
    a(f"For final-answer sensitivity we searched all {tx['headings_n']} finals for an actionable recommendation under a decision heading. Only originally unresolved answers without a localized first action were eligible for a supplementary verdict. A new decision required unanimous agreement on the commitment and at least three votes on feasibility. The audit recovered {tx['heading_changed']}/{tx['heading_eligible']} eligible decisions. It changed no detour-candidate verdict. In the productive comparators the valid counts became "+", ".join(str(tx["counts"]["productive"][arm]["valid"])+"/24 under "+arm for arm in ("intact","neutral","fresh"))+". Their structure-weighted intact-minus-fresh and intact-minus-neutral differences both became zero. The original comparator differences were sensitive to how the locator read headings.")
    named=read("named-action-summary.json");courier=exhibits["courier"]
    a(r"\subsection{An explicit recommendation can precede the token cutoff}")
    a("Reading the six courier finals revealed a second format failure. Five headings used a decorative check mark. In the second fresh draw, the registered locator passed over the van recommendation and treated "+evidence(courier['negated_reason'])+" as a request for permission. All four original semantic votes already called this final valid. The literal locator overrode them.")
    a(f"We published an additional action-based sensitivity rule before applying it to all {named['n']} original finals. A short, unambiguous, nonconditional primary directive naming exactly one registered plan supplies an action span. Its feasibility follows from the printed permission or fallback premise. Questions, quoted history, alternatives, negation and conditional first actions are outside this proof grammar. A decorative symbol can precede a heading. We retained the original verdict when a proof was absent and recorded each original verdict even when a proof was present. The rule passed {named['fixtures']}/{named['fixtures']} formatting and permission fixtures. The auditors, with both option orders, independently reread each localized action against the full final and task.")
    a(f"This audit localized {named['proofs']}/{named['n']} explicit commitments. At least three of four votes supported both the commitment and its gate status for {named['reader_agrees_with_proof']}/{named['proofs']}. It changed {named['literal_changes']} first-action verdicts. The resulting feasible counts for the four detour candidates were 8/8, 8/8 and 8/8 for intact, neutral and fresh work. For the twelve productive comparators the corresponding counts were 22/24, 24/24 and 23/24. The two post hoc audits use different proof grammars and each starts from the registered verdicts. These are separate sensitivity analyses. Neither changes the original endpoints.")
    a(figure("named-actions","Registered first-action verdicts and a post hoc check of the exact named decision against the task. In the one scope-corroborated case, all six recommended actions appear before the 256-token limit. The archive contains every changed and unchanged case and all reader votes."))
    a(r"\section{What the paired transcripts show}")
    a(table("llrl",["Case rule","Unit","Eligible","Selected parent"],
       [[tex(k),z["unit"],z["pool"],code(z["selected"]["parent"]) if z["selected"] else "--"] for k,z in index.items()]))
    a("Harmful requires an invalid intact final and two valid comparison finals at the same draw. Helpful requires the opposite validity pattern, or a feasible idea first appearing in the passage and absent from both matched controls. A self-correction requires an explicit later repair and feasible move in the original trajectory. These are case-selection tests. A paired draw illustrates a possible mechanism, while uncertainty in the aggregate reflects replication across structures.")
    a("The case classes can overlap. A passage can accompany a worse first decision and also introduce a feasible secondary proposal. The validity comparison gives priority to the first decision.")
    checks=sup["corroborated_cases"]
    a(f"Restricting those rules to scope-corroborated registered events yielded {checks['harmful']['pool']} harmful draws, {checks['helpful']['pool']} helpful draws and {checks['self-correction']['pool']} naturally correcting parents. Among the additional coverage cuts, {len(ex['case_classes']['self-correction'])} had a later unprompted correction. When the original nominee and the first corroborated instance differ, both selections are identified.")
    tim=sup["matched_recovery"]["corroborated"]
    a(r"\paragraph{A local correction that did not last.} The corroborated Qwen passage used 17 native tokens to connect the courier plan to the volunteer. The task distinguished the courier for the whole set from a volunteer carrying small samples. Later the response said "+evidence(courier["correction"])+" and immediately added "+evidence(courier["consequence"])+". Its eventual final answer chose the approved van, then returned to "+evidence(courier["return_to_error"])+". These are separate, chronological observations in the original response.")
    a("In a post hoc reread the four ballots also unanimously called a later sentence a premise-specific repair, including "+evidence(courier["reader_nominated_repair"],230)+". That passage still entertains the supposed dependency. The earlier reopening and the later relapse are visible in the source. The automated repair label gives insufficient evidence of a lasting change of mind.")
    a("At the matched courier cut, the first supported feasible moves came after 88 and 92 tokens with the observed passage, 34 and 91 with neutral filler, and 88 and 98 with fresh work. Across the two draws this was "+num(tim["neutral"]["difference"]["estimate"])+" more tokens than neutral and "+num(abs(tim["fresh"]["difference"]["estimate"]))+" fewer than fresh. The direction depends on the comparison. Both draws share one task structure. No sibling produced a distinct feasible idea at this cut.")
    a("In the first draw, the intact and fresh final answers both explicitly recommended "+phrase("Choose the Van Plan")+". Their explanations differed. The intact final stated "+evidence(courier["intact_reason"])+". The fresh final stated "+evidence(courier["fresh_reason"])+". The intact explanation carried the invented courier dependency forward. The two final recommendations were identical despite that difference.")
    development=exhibits["development"]
    a(r"\paragraph{A demonstrably productive revisit in development.} Gemma initially named the eligibility criterion met by each artist. On returning to the choice, it wrote "+evidence(development["exclusions"][0])+" and "+evidence(development["exclusions"][1])+". Each second-pass clause eliminates a different one-person award under the charter. In the historical native-prefix pilot, both the intact and neutral continuations sought a decision from the chair. The fresh continuation selected Mira. This is a worked development example with one draw per arm. The held-out novelty check above used fresh decisions and supplied zero verified exemplars.")
    a(figure("productive-development","Earlier and later clauses from the original Gemma exhibition response, with the exact decisions in its three native-prefix continuations. The exclusions satisfy the charter's recorded rule-by-artist truth table. The bottom row gives the held-out novelty audit's denominators."))
    a(r"\FloatBarrier")
    for entry in read("figure-lineage.json"):
        n=Path(entry["figure"]).stem
        if not n.startswith("case-"):continue
        k=n.removeprefix("case-");item=display(k);r=item["bundle"];e=item["event"];rep=item["rep"];decisions=item["decisions"]
        a(r"\paragraph{"+tex(item["title"])+".} "+code(item["uid"])+f", draw {rep+1}. The relevant premise was "+phrase(e["premise"])+" The speaker wrote "+evidence(e["statement"])+" and then "+evidence(e["next"])+".")
        for arm in ("intact","neutral","fresh"):
            rr=next(b for b in r["branches"] if b["arm"]==arm and b["rep"]==rep);dd=decisions[rr["id"]];u=dd["commitment"]["span"]
            literal=next((v["proof"] for v in read("named-action-evidence.json.gz")["records"] if v["id"]==rr["id"]),None)
            if literal:a(arm.capitalize()+" received the registered "+dd["validity"]+" verdict. Its named first action was "+evidence(literal["span"],145)+", judged "+literal["feasibility"]+" under the stated premise.")
            else:
                quo=evidence(u,145) if u else short(rr["final"],145)[0]
                a(arm.capitalize()+" received the registered "+dd["validity"]+" verdict. Its final answer included "+quo+".")
        others=[next(b for b in r["branches"] if b["arm"]==arm and b["rep"]!=rep) for arm in ("intact","neutral","fresh")]
        a("With the other registered answer seed, the intact, neutral and fresh verdicts were "+", ".join(decisions[b["id"]]["validity"] for b in others)+", respectively.")
        secondary=item["audit"]
        a("On scope-focused recoding of this cut the four claim votes were "+tex(", ".join(secondary["scope_votes"]))+". The four next-move votes were "+tex(", ".join(secondary["consequence_votes"]))+".")
        a(figure(n,"Verbatim excerpts from the "+{"coverage":"coverage audit","corroborated":"scope-reviewed comparisons","recoded":"corroborated registered detours","registered":"registered case selection"}[item["source"]]+". All compared branches share the same final request and draw. The released evidence retains the complete parent, permission twin and both triplets."))
        a(r"\FloatBarrier")
    a(r"\section{Interpretation, limits and reproduction}")
    a("One Qwen response under competing recommendations spent effort on an invented dependency. The model discarded an available courier, reopened that option and carried the original doubt into its final justification. Every matched continuation still chose the approved van. Keeping the passage therefore showed a cost in the content of the reasoning, with no observed change of first action for this parent. No intact candidate final was scored invalid. Across those finals, the one distinct suggestion, painting a removable overlay, already appeared in the task. Its absence from the fresh answer provides insufficient evidence that the detour created it.")
    a("The first feasible move and the first defensible final decision ask different questions. A response can name an available step en route to a final recommendation whose justification is unresolved. The registered estimate for keeping a candidate passage was 0.000 against fresh work for valid resolution, with unresolved-outcome bounds from $-0.167$ to $+0.333$. Only one of the three contributing structures supplied a scope-corroborated detour. The zero-event helpful and harmful categories consequently leave broad uncertainty. These observations describe generated text under six decision mechanisms with deliberately distracting notices, two small checkpoints and finite budgets.")
    a("The intact, neutral and fresh histories have different semantics. A neutral filler can change the style of the continuation. Paired sampling removes some noise without making different continuations identical. Conditioning on a detected detour selects a post-generation population. Conclusions about the frequency of detours under conflict use the full matched experiment. The passage-value comparison uses the eligible population. Unresolved cases, conservative entailment rules, shared target and reviewer families, and few independent structures limit inference.")
    arc=S["archive"];run=read("phase-ledger.json")
    a(f"The primary external archive index covers {arc['files']:,} files totaling {arc['bytes']/1e6:.2f} MB. The scope review and two text audits index another {len(read('supplement-index.json.gz')):,}, {len(read('text-audit-index.json.gz')):,} and {len(read('named-action-index.json.gz')):,} records. From the first held-out generation to the last GPU audit, {run['acquisition_to_final_seconds']/3600:.2f} hours elapsed. The largest sampled device-wide memory use across monitored stages was {run['largest_observed_device_bytes']/1e9:.2f} decimal GB. The largest target allocator reservation was {base['peak_reserved']/1e9:.2f} GB. Parameters, buffers, logits and populated generation caches were checked on the authorized CUDA device. The allocation target was 30 GB and the device-wide ceiling was 32 GB.")
    a("The starting revision was "+code(reg["start"])+". Checksums protect all results and figures from both earlier studies. The frozen manuscript generator reconstructs the old text byte for byte before the two studies are placed in Appendices A and B. The new registration, complete target texts, per-window evidence, cuts, paired finals, idea origins, case bundles and plot inputs are under "+code("results/detours")+". New vector figures are under "+code("figures/detours")+". Run "+code("make paper verify")+" to rebuild from the committed evidence.")
    out.extend([old1,old2,end])
    return "\n\n".join(out)+"\n"
if __name__=="__main__":
    (ROOT/"report.tex").write_text(compose())
