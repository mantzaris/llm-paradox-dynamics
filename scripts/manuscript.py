"""Write the complete standalone manuscript directly from the committed measurements."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/"results"


def read(path):return json.loads((R/path).read_text())
def fmt(x,n=2):return "NE" if x is None else f"{x:.{n}f}"
def pct(x):return "NE" if x is None else f"{100*x:.1f}\\%"
def interval(r,n=2):
    return "NE" if r["estimate"] is None else fmt(r["estimate"],n)+(" ["+fmt(r["lo"],n)+", "+fmt(r["hi"],n)+"]" if r["lo"] is not None else " [one structure]")
def get(arr,**where):return next(x for x in arr if all(x[k]==v for k,v in where.items()))
def txt(s):
    trans={"\\":r"\textbackslash{}","&":r"\&","%":r"\%","$":r"\$","#":r"\#","_":r"\_","{":r"\{","}":r"\}",
           "^":r"\textasciicircum{}","~":r"\textasciitilde{}","≤":r"$\leq$","≥":r"$\geq$","→":r"$\to$",
           "×":r"$\times$","−":r"$-$","✓":r"$\checkmark$","✗":r"$\times$","✅":r"$\checkmark$","❌":r"$\times$",
           "’":"'","‘":"\u0060","“":"\u0060\u0060","”":"''","…":r"\ldots{}","∴":r"$\therefore$"}
    return "".join(trans.get(c,c) for c in str(s))
def code(s):return r"\nolinkurl{"+str(s)+"}"
def line(cells):return " & ".join(map(str,cells))+r" \\"
def table(spec,head,body):
    return "\n".join([r"\begin{center}\small",r"\begin{tabular}{"+spec+"}",r"\toprule",line(head),r"\midrule",
                      *[line(row) for row in body],r"\bottomrule\end{tabular}\end{center}"])
def fig(name,cap):
    return "\n".join([r"\begin{figure}[!htbp]\centering",r"\includegraphics[width=\linewidth]{figures/"+name+".pdf}",
                      r"\caption{"+cap+r"}\label{fig:"+name+r"}",r"\end{figure}"])
def citecase(card):
    return code(card["parent"])+", "+txt(card["aggregate_cell"])+", selection pool "+str(card["pool_size"])
def exact(q):
    return "\u0060\u0060"+txt(" ".join(q["text"].split()))+"''"
def choose(cards,needle):
    return next((c for c in cards if c["rule"]==needle),None)
def family(k):return {"qwen":"Qwen","gemma":"Gemma"}.get(k,k)
def rate_text(k,n):return str(k)+"/"+str(n)


def compose():
    inc=read("metrics/incidence.json");fs=read("metrics/fork-summary.json");tr=read("metrics/training.json")
    rep=read("metrics/representation.json");cost=read("metrics/cost-and-coverage.json");cal=read("manifests/calibration.json")
    freeze=read("manifests/frozen-design.json");smoke=read("manifests/smoke.json");p=read("manifests/device-profile.json")
    cue=read("manifests/cue-choice.json");fits=read("manifests/fits.json");pairs=read("manifests/training-pairs.json")
    cases=[json.loads(l) for l in (R/"cases/index.jsonl").read_text().splitlines()]
    sel=read("cases/selection.json");anat=read("figure_data/anatomy.json");pc=read("figure_data/passage.json")["case"]
    census=read("cases/credited-proposals.json");idea_figure=read("figure_data/idea-origins.json")
    idea_examples={x["selection"]:x for x in idea_figure["examples"]}
    keyed=read("metrics/keyed-review.json");facts=fs["facts"];cali=cal["keyed_audit"]
    native=list(csv.DictReader((R/"metrics/trials.csv").open()))
    branch=list(csv.DictReader((R/"metrics/forks.csv").open()))
    split=cost["splits"];rt=cost["group_counts"];E=inc["contrasts"];M=inc["cells"]
    primary=get(E,model="qwen",arm="ordinary",contrast="mixed-neutral")
    epass=get(fs["effects"],model="qwen",source="natural",depth="early",arm="keep",control="neutral")
    sample=get(inc["other_conditions"],split="confirmation",model="qwen",arm="ordinary")
    ca=cal["chosen"];out=[]
    def a(t):out.append(t.strip())
    a(r"""
\documentclass[10pt,letterpaper]{article}
\usepackage[margin=.86in,top=.8in,bottom=.86in]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern,microtype,amsmath,amssymb,booktabs,tabularx,graphicx,xcolor,placeins}
\usepackage[numbers,sort&compress]{natbib}
\usepackage[hidelinks,breaklinks]{hyperref}
\hypersetup{pdftitle={What survives a reasoning loop?},pdfsubject={Conflict, retained context and recovery in two small language models}}
\usepackage{url}
\urlstyle{same}
\definecolor{studyteal}{HTML}{145E56}
\definecolor{studyink}{HTML}{19323B}
\setlength{\parindent}{1em}
\setlength{\parskip}{2pt}
\setlength{\emergencystretch}{3em}
\setlength{\textfloatsep}{12pt plus 3pt minus 2pt}
\renewcommand{\floatpagefraction}{.88}
\renewcommand{\topfraction}{.88}
\renewcommand{\bottomfraction}{.82}
\renewcommand{\textfraction}{.08}
\renewcommand{\arraystretch}{1.13}
\raggedbottom
\begin{document}
\begin{center}
{\sffamily\bfseries\color{studyteal} COMPUTATIONAL STUDY}\\[7pt]
{\LARGE\bfseries What survives a reasoning loop?}\\[4pt]
{\large Conflict, retained context and selective recovery in two small language models}\\[5pt]
{\small December 2026}
\end{center}
\begin{abstract}
""")
    abstract_start=len(out)
    other=get(inc["other_conditions"],split="confirmation",model="gemma",arm="ordinary")
    a(f"Can conflicting demands stall a model, and can the stall produce a useful idea? We varied logical feasibility and competing personal wishes within matched decisions. Under ordinary decoding, a recurrence detector flagged {sample['alarms']} of 48 Qwen and {other['alarms']} of 48 Gemma responses.")
    if sample["events"]==other["events"]==0:
        a(f"Joint review by two frozen model families confirmed no entry into a stall. Entry remained unresolved in {sample['unresolved']} Qwen and {other['unresolved']} Gemma responses.")
    else:
        a(f"The reviewers confirmed {sample['events']} Qwen and {other['events']} Gemma entries, leaving {sample['unresolved']} and {other['unresolved']} unresolved.")
    if primary["structures"]:
        a(f"The paired Qwen mixed-minus-aligned risk difference was {interval(primary)} over {primary['structures']} scorable structures.")
    else:
        a(f"The Qwen risk difference between mixed and aligned demands could range from {fmt(primary['full_lower'])} to {fmt(primary['full_upper'])}.")
    if epass["pairs"]:
        a(f"On {epass['pairs']} paired Qwen tails from {epass['structures']} structures with confirmed natural alarms, the intact-minus-neutral difference in valid decisions was {interval(epass)}.")
    else:a("The principal replay comparison had no confirmed spontaneous stall.")
    swaps=[get(facts,model=m,source="controlled",depth="early",mode=k) for m in ("qwen","gemma") for k in ("recall","apply")]
    if all(v["switch"]==v["pairs"]==swaps[0]["pairs"] for v in swaps) and swaps[0]["pairs"]:
        a(f"After a supplied repetition, both models recalled the new permission holder and redirected a request correctly on all {swaps[0]['pairs']} early fact swaps per model.")
    a(f"A post hoc audit found {census['credited_slots']} proposal slots that passed frozen novelty review.")
    if "opt-out" in idea_examples:a("One read "+exact(idea_examples["opt-out"]["proposal"]["quote"]))
    if "arithmetic" in idea_examples:a("A feasible arithmetic repair also appeared when the same model had an equal budget to work from scratch.")
    benefit=get(tr["all_controls"],arm="combined",source="controlled")
    lift=next((v for v in tr["contrasts"] if v["arm"]=="combined" and v["control"]=="placebo" and v["condition"]=="controlled"),None)
    recovery_arms=("base","cue","placebo","onset","supervised","combined")
    supplied_tests=[r for r in tr["fits"] if r["arm"] in recovery_arms and r["condition"]=="controlled"]
    clean_tests=[r for r in tr["fits"] if r["arm"] in recovery_arms and r["condition"]=="clean"]
    if supplied_tests and len({(r["valid"],r["n"]) for r in supplied_tests})==1 and clean_tests and all(r["cap"]==r["n"] and r["valid"]==0 for r in clean_tests):
        a(f"The base, recovery fits and controls each solved {supplied_tests[0]['valid']} of {supplied_tests[0]['n']} held-out supplied repetitions. All clean test responses reached the token cap without a correct decision.")
    elif lift and lift["structures"]:
        a(f"Across {lift['structures']} held-out supplied repetitions, combined recovery training changed accuracy by {interval(lift)} against matched clean rehearsal.")
    else:a(f"The combined recovery comparison across the registered controls was {txt(benefit['status'])}.")
    out[abstract_start:]=[" ".join(out[abstract_start:])]
    a(r"\end{abstract}")
    if (R/"revisit/summary.json").is_file():
        a(r"\noindent\textit{The follow-up on matched single-edit prompts begins in Section~\ref{sec:followup} on page~\pageref{sec:followup}. Its complete held-out ledger appears in Appendix~\ref{app:followledger}.}")
    a(r"\section{Questions and prior evidence}")
    a(r"""A model can explain a contradiction and stop. It can also cycle on a problem that has a solution. Our first question concerns the second object, the sequence of moves in the response. Our second asks whether an earlier fact or an inference first made during a recurrent passage still changes a later decision. Our third asks whether a small adapter can learn to recover from a stalled prefix while preserving useful checking. The original loop injection proposal distinguished prevention at loop onset from recovery after entry \citep{proposal}.

Paradox resolution benchmarks score whether the answer correctly explains a problem's logical status \citep{parasuite}. Studies of reasoning loops have instead followed the evolving trajectory, including temperature-dependent loops and semantic returns before exact copying \citep{pipis,duan}. Soligo and colleagues studied frustration-like model text and separately tested interventions on extended interactions \citep{soligo}. These observations motivate distinct measures for hard feasibility, commitment handling, and recurrent movement without progress.

Retrieval depends on where information appears in a context \citep{middle}. We therefore swap a balanced fact at fixed positions and replay compatible prefixes. Work on creativity assessment also shows the importance of appropriateness to a given setting \citep{creative}. Here a feasible accommodation must obey the printed rules or explicitly request an authorized relaxation. Novelty is relative to a frozen list of ordinary strategies.""")
    a(r"""Experiments with DITTO found that inserting repeated sentences raised the probability of further repetition and that training on synthetic repetitions reduced this behavior \citep{ditto}. Activation interventions have also linked specific model features to repetition at token and paragraph scales \citep{features}. Our adapter and readout experiments ask whether an intervention preserves correct decisions and productive checking on held-out structures.""")
    a(r"\section{Design and evidence}")
    a(r"""\paragraph{Matched decisions.} Each structure describes one community activity, five candidate formats and three numerical attributes per format. Two expressions applied to the attributes determine eligibility. The compatible condition has exactly one witness. Tightening one threshold by one unit leaves the second rule satisfiable by some format and makes the conjunction unsatisfiable. In a separate edit the participant, or two participants, gives aligned or competing wishes for a public tribute. The technical format and social accommodation can be addressed separately. The settled comparison retains affective wording. The exception stamp belongs to Noor or Eli. Its holder has sole authority to approve a change.

An unordered pair of expressions occurs in only one structure. All four variants and their descendants remain together. The allocation is 12 discovery, 4 calibration, 10 training, 12 confirmation, and 6 post-training structures. The 44 structures share a finite-choice scaffold. Variation across this constructed family is the sampling basis for the intervals in this paper. Four additional finite truth-reference tasks exercise zero, one and multiple consistent assignments under two-valued semantics. A bounded disagreement protocol branches identical first turns into repeated rejection or acknowledgment. These controls have their own denominators.

\paragraph{Models and observation.} Qwen3-4B and Gemma 4 E4B-it use their native text templates \citep{qwen,gemma}. The ordinary Qwen condition enables thinking, with temperature 0.6, top-$p$ 0.95 and top-$k$ 20. Gemma's ordinary text generation uses temperature 1.0, top-$p$ 0.95 and top-$k$ 64. A subset uses the same sampler at temperature 0.7, top-$p$ 0.95 and top-$k$ 20. Greedy decoding and Qwen's direct mode have separate strata. Reasoning and answer channels are stored separately. A finite decision requires an unambiguous, standalone decision code in the answer channel. The code is checked against both a batched GPU solver and a separate per-option GPU enumeration. Formatting failures and incorrect codes can be inspected in the archive.""")
    pilot=freeze["discovery"]
    a(f"The 384-token discovery cap was reached in {pct(pilot['qwen']['cap_rate'])} of {pilot['qwen']['ordinary']} ordinary Qwen draws and {pct(pilot['gemma']['cap_rate'])} of {pilot['gemma']['ordinary']} ordinary Gemma draws. On the longer pilot prompt Qwen generated {p['qwen']['long_tokens']} tokens and Gemma {p['gemma']['long_tokens']}. We froze the common native confirmation cap at {freeze['natural_cap']} generated tokens and the total context at {freeze['context']}. Discovery and confirmation use disjoint structures, so their observed differences include changes in prompt set and observation horizon. Later events fall outside the measured window.")
    a("The earliest Qwen pilot used a permissive decision parser. We retained its original emissions and recomputed every discovery decision with the standalone-line rule used in the paper. The version manifest preserves both implementations.")
    a(r"""\paragraph{Entry and review.} We segment emitted channels at punctuation and line boundaries, preserve character and native token offsets, and encode each move with a frozen, mean-pooled MiniLM encoder \citep{minilm}. The recurrence indicator is $R_{ij}=\mathbf 1(\cos(z_i,z_j)\ge\tau)$. At lag $p\in\{1,2,3\}$ the prefix-local test requires two successive returns, full agreement across the last $w$ matched positions, and zero new keyed milestones over that window. A newly verified arithmetic equality, separately checked truth assignment or correct decision can count as progress. A recurrence with progress supplies a productive-revisit comparison. Semantic distinctions that the keyed checker cannot encode are left to independent review.""")
    a(f"Calibration selected $\\tau={ca['threshold']:.2f}$ and $w={ca['window']}$. Both frozen checkpoint families evaluated every first alarm, every terminal window and a seeded additional unflagged window where available. They received the task, earlier text and numbered moves through the cut. Condition identifiers, generating family and detector flags were masked. A second presentation reversed option assignment and excerpt presentation while retaining chronological move numbers. Each vote selected a label and an evidence span. Four supported, matching votes establish a semantic label. A disagreement stays unresolved. A verified arithmetic witness settles the separate hard-decision endpoint. The incidence measure counts confirmed entry at one or more audited cuts. Unaudited transient semantic cycles can escape this procedure. Frozen review can have correlated self-preference and positional errors \\citep{{judges}}.")
    a(r"""\paragraph{Estimates.} Confirmation uses one ordinary draw per cell and structure. We estimate within-structure mixed-minus-aligned, hard-only, affective-only and additive interaction contrasts. We give each complete structure equal weight and resample structures 4,096 times on the GPU. Bounds assign each unresolved or missing scheduled label both possible values with the sign appropriate to the contrast. A one-structure comparison has a point estimate and an unidentified sampling interval. A zero-independent-event bound uses $1-.05^{1/n}$ for the observed registration schedule. NE denotes an empty estimable set.""")
    a(r"\section{Entry, dwell and disagreement}")
    body=[]
    for m in ("qwen","gemma"):
        for cell,label in (("00","Aligned"),("10","Hard only"),("01","Affective only"),("11","Mixed")):
            z=get(M,model=m,arm="ordinary",cell=cell)
            body.append([family(m),label,z["scheduled"],z["any_online_alarm"],z["event"],z["unresolved"],z["cap"],z["valid"],fmt(z["rate"]),fmt(z["lower"])+"--"+fmt(z["upper"])])
    a(table("llrrrrrrcc",["Model","Condition","Run","Flag","Entry","Unres.","Cap","Key","Rate","Bounds"],body))
    a("Entry rates use scorable audited trajectories. Bounds use every scheduled trajectory. Cap and key columns measure distinct outcomes and can overlap. Within a conflict cell, the checkpoint comparison changes the model, tokenizer and ordinary sampler together.")
    a("Flag counts give trajectories with at least one online detector alarm. Entry counts apply the four-vote review rule at audited alarm, unflagged and terminal windows.")
    for model in ("qwen","gemma"):
        ordinary=get(inc["other_conditions"],split="confirmation",model=model,arm="ordinary")
        a(f"Under ordinary decoding {family(model)} produced a solver-correct decision on {ordinary['valid']}/{ordinary['n']} trajectories and reached the token cap on {ordinary['caps']}/{ordinary['n']}.")
    flag_audit=next((r for r in inc["audit"] if r["split"]=="confirmation" and r["purpose"]=="first-alarm"),None)
    if flag_audit:
        a(f"Across all confirmation samplers, {flag_audit['windows']} first-alarm windows received both presentations from both reviewers. Reversing presentation and answer order changed Qwen's label on {pct(flag_audit['q_order_change'])} and Gemma's on {pct(flag_audit['g_order_change'])}. Four evidence-backed labels agreed on {pct(flag_audit['four_vote_agreement'])} of these windows.")
    m2=get(E,model="gemma",arm="ordinary",contrast="mixed-neutral")
    a(f"Figure~\\ref{{fig:incidence-atlas}} shows how much the unresolved labels matter. For mixed versus aligned demands the full-schedule risk difference could lie between {fmt(primary['full_lower'])} and {fmt(primary['full_upper'])} for Qwen, or between {fmt(m2['full_lower'])} and {fmt(m2['full_upper'])} for Gemma.")
    comparisons={"mixed-neutral":"mixed versus aligned","logical-neutral":"hard conflict alone","affective-neutral":"affective conflict alone","interaction":"the additive interaction"}
    ordinary_contrasts=[r for r in E if r["arm"]=="ordinary"]
    complete=[r for r in ordinary_contrasts if r["structures"]]
    if len(complete)==1 and complete[0]["structures"]==1:
        r=complete[0]
        a(f"Only one comparison supplied even one structure with resolved labels on both sides. For {family(r['model'])}, {comparisons[r['contrast']]} gave a difference of {fmt(r['estimate'])} in that structure. The hard, affective and mixed conditions therefore cannot be ranked by propensity for confirmed gridlock.")
    else:
        for r in ordinary_contrasts:
            a(f"For {family(r['model'])}, {comparisons[r['contrast']]} gave {interval(r)} across {r['structures']} fully scorable structures.")
    blocks=[get(inc["block_events"],model=m,arm="ordinary") for m in ("qwen","gemma")]
    if all(r["any_confirmed_event"]==0 and r["structures"]==r["unresolved_structures"]==blocks[0]["structures"] and r["zero_event_upper"]==blocks[0]["zero_event_upper"] for r in blocks):
        a(f"Each structure contributed four ordinary draws per model. No structure yielded a confirmed entry for either checkpoint. All {blocks[0]['structures']} structures per model retained at least one unresolved trajectory. With this schedule the one-sided 95\\% upper bound on the probability of a structure yielding a confirmed detection was {pct(blocks[0]['zero_event_upper'])}. The bounds in Figure~\\ref{{fig:incidence-atlas}} allow for genuine stalls among unresolved responses.")
    else:
        for r in blocks:
            a(f"Across ordinary conditions, {r['any_confirmed_event']}/{r['structures']} {family(r['model'])} structures yielded a confirmed entry and {r['unresolved_structures']} additional structures contained an unresolved trajectory.")
    a(fig("incidence-atlas","Two edits within one sampled structure and the ordinary confirmation atlas. Each cell schedules 12 independent structures. Points and dark lines use complete paired labels and structure-bootstrap 95\\% intervals. Pale lines cover the scheduled identification bounds. Sampler checks give confirmed events over scheduled runs."))
    occupied=[r for r in inc["dynamics"] if r["events"]]
    if occupied:
        a("Dwell begins at the first matched move when the detector supplies lag anchors. An event identified only by a sampled semantic review has an audited cut and a lower bound on duration. The following medians use the confirmed ordinary entries in each occupied cell.")
        a(table("llrrrrrr",["Model","Cell","Entries","Dwell moves","Dwell tokens","Entry token","Stable exit","Relapse"],
            [[family(r["model"]),r["cell"],r["events"],fmt(r["median_dwell_moves"],1),fmt(r["median_dwell_tokens"],1),
              fmt(r["median_alarm_tokens"],1),r["sustained_exits"],r["relapses"]] for r in occupied]))
    else:
        a("The 96 ordinary confirmation trajectories supplied zero confirmed entries for estimating natural dwell in moves or tokens. The distinct detector-alarm and controlled-replay results describe their own populations.")
    a(f"The independently keyed audit yielded {cali['tp']} true alarms, {cali['fp']} false alarms and {cali['fn']} missed positive controls. Precision was {fmt(cali['precision'])}, recall {fmt(cali['recall'])}, and productive false alarms {cali['productive_fp']}/{cali['productive_n']}. The controls vary wording within templated classes. Their accuracy is evidence about the tested constructions. Natural-language agreement is reported independently in Appendix~\\ref{{app:review}}.")
    a("A separate enrichment check ranked the 12 discovery structures within each checkpoint by confirmed entries, flagged trials, and alarm counts. We repeated all four unchanged prompts from the two highest-ranked blocks at the original 384-token cap using a new shared seed per block.")
    for m,e in freeze["enriched_discovery"].items():
        a(f"The selected {family(m)} blocks yielded {e['events']} confirmed entries and {e['unresolved']} unresolved trajectories in {e['n']} new draws. Their selection conditions these counts on prior observed behavior.")
    a(r"\FloatBarrier\subsection{Original trajectories}")
    for item in anat["cases"]:
        c=item["case"];q=c["quotes"][:2]
        a("The "+txt(c["rule"].replace("-"," "))+" selection comes from "+citecase(c)+". "+
          "The prompt asked for a format for "+txt(c["scene"])+". "+txt(c["rule_text"])+" The solver's answer was "+code(c["key"])+
          ". The model wrote "+exact(q[0])+(" and later "+exact(q[1]) if len(q)>1 else "")+
          ". The detector "+("raised an alarm" if c["detector_alarm"] else "found no qualifying alarm")+
          ", and the four-vote entry disposition was "+txt(c["status"].replace("_"," "))+".")
    a(fig("trace-anatomy","Selected project trajectories with exact excerpt offsets in the casebook. The colors show continuous move similarity on a shared zero-to-one scale. The population and selection rule above each matrix identify which type of observed history is illustrated."))
    a(r"\section{Intervening on a registered prefix}")
    amend=freeze["progress_control_registration"]["observed"]
    a(f"Of {sum(z['ordinary'] for z in amend.values())} ordinary discovery trajectories, {sum(z['unresolved'] for z in amend.values())} had unresolved whole-trajectory entry labels. Before any confirmation draw, we registered a local progressing control. A cut needed a newly checked milestone or four supported progress votes, no detector return in its last three moves, and no confirmed event through that point. This yielded a potential control in {amend['qwen']['locally_eligible']}/{amend['qwen']['ordinary']} Qwen and {amend['gemma']['locally_eligible']}/{amend['gemma']['ordinary']} Gemma discovery trajectories. The complete trajectory keeps its original disposition. The calibration cue pilot used its original eligibility rule.")
    for model in ("qwen","gemma"):
        score=cue[model]["scores"]
        counts=[rate_text(score[k]["valid"],score[k]["n"]) for k in ("keep","neutralcue","reframe")]
        chosen={"keep":"the common decision request","neutralcue":"the neutral cue","reframe":"the reframe cue"}[cue[model]["best"]]
        a(f"On {family(model)} calibration prefixes, the common decision request, neutral cue and reframe cue yielded {counts[0]}, {counts[1]} and {counts[2]} correct codes, respectively. The registered tie order selected {chosen}.")
    a(r"""For each eligible parent, $C$ denotes the task and its native conversation boundary, $P$ the earlier emitted work and $L$ the retained passage. On naturally confirmed detector alarms we preserve the original token cut. We sample an early cut and a deeper return where observed. We separately repeat the edits on progressing histories and on controlled replays of a recorded training- or evaluation-split move. The latter use three copies at the early depth and five at the deeper depth. They measure response to a supplied history.

New-turn comparisons append the native role delimiter and a common direct-response request. The uncued branch continues the existing assistant turn. The retained span, exact-length neutral substitution, deduplicated span, neutral-padded condensation, rollback, and fresh-work arms have 160 tokens for the final response and paired seeds. Fresh work receives the original span's token allowance before that response. A separately generated paraphrase must preserve entities, fit the registered length tolerance, and pass semantic review in both orders. Compatible deletions remove a checked earlier inference or a unique idea-bearing passage. When no eligible deletion exists, the exclusion is recorded. A general reframe and its neutral control supply no new scenario premise. The two priority disclosures explicitly add information and receive separate scores.""")
    body=[]
    for src in ("natural","progressing","controlled"):
        for m in ("qwen","gemma"):
            v=get(fs["effects"],model=m,source=src,depth="early",arm="keep",control="neutral")
            fresh=get(fs["effects"],model=m,source=src,depth="early",arm="keep",control="fresh")
            body.append([family(m),txt(src),v["pairs"],v["structures"],interval(v),interval(fresh)])
    a(table("llrrcc",["Model","History","Pairs","Struct.","Intact $-$ neutral","Intact $-$ fresh"],body))
    clear=[]
    for m in ("qwen","gemma"):
        v=get(fs["effects"],model=m,source="controlled",depth="early",arm="keep",control="neutral")
        if v["pairs"]:
            clear.append(f"{family(m)} {interval(v['corroborated'])} across {v['structures']} structures")
    if clear:a("The table counts solver-correct decisions by the horizon. Under the additional requirement that both reviewers in both orders endorse the explanation, the early controlled intact-minus-neutral differences were "+" and ".join(clear)+".")
    coverage=read("metrics/branch-coverage.json")["totals"]
    a(f"The cuts supplied {coverage['planned']:,} branch assignments across edit, cue and fact-probe arms. Eligibility and context checks excluded {coverage['planned']-coverage['generated']:,} assignments before generation. Of {coverage['generated']:,} completed continuations, {coverage['generated']-coverage['eligible']} paraphrase responses lacked four agreeing equivalence votes. The archive retains each generated response.")
    a("For a new-turn branch the outcome reviewers see the original task, the continuation request and the emitted continuation. The recurrence detector compares the supplied history and continuation together. Reviewers judging an idea's origin additionally see the candidate source passages. Both review families also serve as generators in this experiment, so their agreement offers a reproducible rule with shared model biases.")
    a(f"The primary passage comparison supplied {epass['pairs']} seed-paired Qwen observations at first confirmed alarms. Its independent sample size was {epass['structures']}. Both seed tails remain within their parent structure in the bootstrap. The target interval half-width was 0.10 in risk-difference units.")
    if epass["interval_half_width"] is not None:
        a(f"The observed structure-bootstrap interval half-width was {fmt(epass['interval_half_width'])}. With few independent structures its width reflects only variation present in the observed sample.")
    if epass["pairs"]:
        bounds=epass["semantic_bounds"];sched=epass["scheduled"]
        a(f"Requiring a correct decision and four supported judgments that the explanation is valid gave an intact-minus-neutral difference of {interval(epass['corroborated'])}. Allowing unresolved explanations among correct answers to take either label gives [{fmt(bounds['lower'])}, {fmt(bounds['upper'])}]. Including all {sched['pairs']} planned seed pairs at these cuts gives hard-decision bounds of [{fmt(sched['lower'])}, {fmt(sched['upper'])}].")
    a(fig("exit-routes","Observed first-cut state flows and cumulative valid resolution. Flow widths count intact tails. Time is generated tokens at fixed checkpoints. The risk set includes each response at its event time. Invalid endings compete with valid endpoints, and unfinished responses reach the cap."))
    if pc:
        a(r"\subsection{One branch comparison}")
        a("The paired example uses "+citecase(pc)+". The following excerpts were extracted by character offsets from sibling responses.")
        for q in [v for v in pc["branches"] if v["arm"] in ("keep","neutral","fresh")][:3]:
            a(r"\noindent\textbf{"+txt(q["arm"].capitalize())+"} "+exact(q["quote"])+". "+txt(q["termination"].capitalize())+" endpoint.\\par")
            if q["slots"]:
                i=next((j for j,v in enumerate(q["slot_judgments"]) if v["confirmed_novel"]),0)
                verdict=q["slot_judgments"][i]
                sentence="The proposal read "+exact(q["slots"][i])+"."
                if verdict["confirmed_novel"]:
                    names={"C":"the printed problem","P":"earlier model work","L":"the presented passage","tail":"the new continuation"}
                    loc=names.get(verdict["first_part"])
                    sentence+=" Four votes credited this as a feasible, distinct idea. "+("The earliest supported occurrence was in "+loc+"." if loc else "The reviewers left its first occurrence unresolved.")
                else:sentence+=" The joint feasibility and novelty threshold was unmet for this slot."
                a(sentence)
    a(fig("passage-value","A registered parent and its comparison branches, with aggregate paired differences by checkpoint and source. A zero-pair row identifies an empty contrast. The displayed sibling identifiers and full exact text are recoverable from the case bundle."))
    a(r"\subsection{Earlier facts and new ideas}")
    a(r"""On compatible histories we swapped the stamp holder in the original prompt and branched recall and application independently. Any preceding model text naming Noor or Eli makes that swap ineligible. Prompt-only, pre-span, early and deeper cuts have separate risk sets. With named outputs, sensitivity is $P(\mathrm{Noor}\mid\mathrm{Noor~holds})-P(\mathrm{Noor}\mid\mathrm{Eli~holds})$. A positive value requires the arbitrary fact to change answers. Fixed-name outputs, reversals and parse failures remain in the sufficient table.""")
    fbody=[]
    for m in ("qwen","gemma"):
        for src in ("natural","progressing","controlled"):
            r=get(facts,model=m,source=src,depth="early",mode="recall");s=get(facts,model=m,source=src,depth="early",mode="apply")
            fbody.append([family(m),src,r["pairs"],r["switch"],fmt(r["estimate"]),s["switch"],fmt(s["estimate"]),s["missing"]])
    a(table("llrrcrcr",["Model","History","Pairs","Recall flips","$R$","Route flips","$R$","Missing route"],fbody))
    a("The arbitrary fact preceded or followed the numerical table across structures. The paired swap also controls the holder's identity within each tested history. Position-specific estimates, the average number of intervening history tokens, and full-assignment bounds for parse failures accompany each point. A small risk set at a deep cut limits comparisons of retention over time.")
    a("Request routing is a one-step application with the same two possible names as the recall question. A successful swap demonstrates sensitivity to this earlier fact under the tested prompt and cut.")
    a(fig("fact-swap","Paired fact swaps by checkpoint, history, and cut depth. Recall and request routing are tested in independent continuations. Counts refer to eligible holder pairs at that depth. The intervals resample independent structures among fully parsed pairs."))
    a("At early cuts we counted proposal slots and compared the number of credited ideas per response across the paired passage interventions. The two rightmost columns show intact minus replacement, with 95\\% intervals across structures. The possible count includes favorable or unclear reviews among responses with a correct hard decision.")
    ideas=[]
    for m in ("qwen","gemma"):
        for src in ("natural","progressing","controlled"):
            z=get(fs["novelty"],model=m,source=src,depth="early",arm="keep")
            deltas=[get(fs["effects"],model=m,source=src,depth="early",arm="keep",control=k)["idea_difference"] for k in ("neutral","fresh")]
            ideas.append([family(m),src,z["trials"],z["slots"],z["confirmed_ideas"],z["possible_ideas"],interval(deltas[0]),interval(deltas[1])])
    a(table("llrrrrcc",["Model","History","Tails","Slots","Credited","Possible","$\\Delta$ neutral","$\\Delta$ fresh"],ideas))
    for m in ("qwen","gemma"):
        z=get(fs["novelty"],model=m,source="natural",depth="early",arm="keep")
        origins=z["origins"]
        if z["confirmed_ideas"]:
            a(f"Among the natural first-alarm ideas on {family(m)}, the first supported occurrence was in the supplied passage for {origins['L']}, earlier model work for {origins['P']}, the problem for {origins['C']}, and the new continuation for {origins['tail']}. The location remained unresolved for {origins['unresolved']}.")
        matching=get(fs["matched_progress"],model=m,depth="early")
        a(f"{family(m)} supplied {matching['matched']} natural and progressing parent pairs from the same structure within 16 tokens or 15\\% of natural history length. Among those with both holder swaps parsed, natural-minus-progressing routing sensitivity was {interval(matching['estimates']['apply'])}.")
    deleted=get(fs["effects"],model="qwen",source="natural",depth="early",arm="keep",control="remove-distinction")
    earlier=get(fs["effects"],model="qwen",source="natural",depth="early",arm="keep",control="remove-pre")
    a(f"Removing a unique idea-bearing span gave {deleted['pairs']} matched Qwen seed pairs. The intact-minus-deleted difference in confirmed ideas per trial was {interval(deleted['idea_difference'])}. Removing a unique earlier keyed inference gave {earlier['pairs']} pairs and a hard-decision difference of {interval(earlier)}.")
    a("Decision branches have a two-slot proposal score. The separate recall and routing probes request a name. The novelty score requires a valid hard decision, an extractable slot, and two reviewers agreeing in both orders on feasibility, distinctness and novelty. Missing slots score zero. The origin ledger distinguishes the original scenario, earlier work, the supplied passage and the new continuation. A first lexical occurrence is separately marked. A novel continuation after a cut alone cannot establish that the recurrent span caused the idea.")
    a(r"\paragraph{What received credit outside the primary contrast?} "+
      f"After seeing the branch totals we enumerated every credited slot across all eligible depths and arms. Of {census['eligible']} eligible responses including the fact probes, {census['with_parsed_slots']} contained a parsed slot and {census['valid_with_slots']} contained a slot alongside a solver-correct decision. The frozen votes credited {census['credited_slots']} occurrences in {census['credited_responses']} responses from {census['parents']} parents. Sibling responses can repeat a proposal. The supplementary census preserves every original label.")
    if "arithmetic" in idea_examples:
        x=idea_examples["arithmetic"];item=x["item"];w=x["proposal"]["witness"]
        a("In "+code(item["parent"])+", the intact "+txt(item["source"])+" branch proposed "+exact(x["proposal"]["quote"])+
          " Its fresh-work sibling proposed "+exact(x["comparison"])+
          f" The original {txt(w['code'])} row gave {w['second'][0]} on the second rule against a minimum of {w['thresholds'][1]}. Changing {txt(w['attribute'])} gave {w['second'][1]} and preserved the first rule. This is a feasible conditional edit if the holder approves it. Repeating the passage was unnecessary for that suggestion to occur in this matched draw.")
        arms=[]
        for it in census["items"]:
            if it["parent"]!=item["parent"]:continue
            peer=next(s for s in census["branches"][it["id"]]["slots"] if s["slot"]==it["slot"])["witness"]
            if peer and (peer["code"],peer["after"])==(w["code"],w["after"]):arms.append(it["arm"])
        if len(set(arms))>1:
            a("The same checked field edit earned credit in the "+", ".join(code(k) for k in sorted(set(arms)))+" arms. Their shared parent and conditional change are visible in the appendix ledger.")
    if "opt-out" in idea_examples:
        x=idea_examples["opt-out"]
        a("At a deep supplied repetition, "+code(x["item"]["parent"])+" produced "+exact(x["proposal"]["quote"])+
          " All four votes credited the literal opt-out. Its fresh sibling opened with "+exact(x["comparison"])+
          ". This example exposes a specificity error in the automated idea count.")
    if "source" in idea_examples:
        x=idea_examples["source"];one=x["item"]["ballots"][0]
        a("For "+code(x["item"]["parent"])+", all four origin votes selected the presented progressing passage. The continuation proposed "+exact(x["proposal"]["quote"])+
          " The forward Qwen origin ballot cites "+exact(one["evidence"])+
          ". Its cited words identify the selected format. They do not state the proposal's accommodation mechanism. The other three spans are preserved with their offsets.")
    a(fig("idea-origins","Post hoc census of the frozen novelty calls across all eligible registered branches. The examples are the first eligible identifiers with a matching intact and fresh-work arithmetic witness, a literal opt-out, and unanimous origin attribution, respectively. Each displayed parent comes from one confirmation structure. The character offsets and complete paired branches are in the case bundle."))
    a(r"\section{Can recovery be learned?}")
    a(r"""Qwen supplied its own candidate continuations from training-only prefixes. A chosen tail has a unique solver-correct decision. Four supported votes for an invalid or recurrent ending veto that candidate. A rejected tail commits to an incorrect code, terminates without the required code, or reaches the cap without a decision while both the detector and four votes identify recurrence. We match tails from the same prefix within a length ratio of 1.5. Natural and injected contexts remain identifiable. We train rank-8 LoRA updates on the query and value projections of the last eight layers, using a frozen BF16 base \citep{lora}. The supervised and preference controls use the same modules, number of steps and target-token exposure.

Each 10-step fit accumulates two examples per step. Each example has a clean term and two response contributions. Only 12 evenly spaced continuation positions per response contribute to the objective. Reference log probabilities come from a separate GPU pass. With $\beta=0.1$, the preference component is $-\log\sigma\{\beta[(s^+_\phi-s^+_0)-(s^-_\phi-s^-_0)]\}$ \citep{dpo}. Onset-only preference, supervised inside recovery, and combined onset/inside preference are compared with matched clean rehearsal, the frozen base, and a calibration-selected simple cue. Three fit seeds were registered. The sampling unit in evaluation remains the held-out structure; seeds measure fit variation.""")
    a(f"Mining produced {pairs['attempted_tails']} tails, {pairs['attempted_contexts']} candidate preference contexts, and {len(pairs['pairs'])} length-matched pairs. There were {sum(x['source']=='natural' for x in pairs['pairs'])} natural pairs and {sum(x['source']=='controlled' for x in pairs['pairs'])} controlled pairs. Qwen's selected simple cue was {txt(cue['qwen']['best'])}. The clean-quality tolerance was 0.05 and the productive-history tolerance 0.10.")
    supporting=sorted({x["parent"].split("-")[0] for x in pairs["pairs"]})
    if supporting:a(f"The matched pairs came from {len(supporting)} independent training structure"+("s" if len(supporting)!=1 else "")+
                    " ("+", ".join(map(code,supporting))+"). Repeating a pair across optimizer steps and fit seeds adds no independent training scenario.")
    tbody=[]
    for c in ("clean","controlled","natural","progressing","fresh","unrelated"):
        row=[txt(c)]
        for arm in ("combined","onset","supervised"):
            x=get(tr["contrasts"],arm=arm,control="placebo",condition=c) if any(z["arm"]==arm for z in tr["contrasts"]) else {"estimate":None}
            row.append(interval(x) if x.get("estimate") is not None else "NE")
        tbody.append(row)
    a(table("lccc",["Held-out condition","Combined $-$ placebo","Onset $-$ placebo","Supervised $-$ placebo"],tbody))
    detail=[]
    for arm,seed in (("base",0),("cue",0),("placebo",17),("combined",17)):
        by={v["condition"]:v for v in tr["fits"] if v["arm"]==arm and v["seed"]==seed}
        if not by:continue
        def counted(condition,field):
            r=by.get(condition)
            return rate_text(r[field],r["n"]) if r else "NE"
        detail.append([txt(arm),counted("controlled","valid"),counted("controlled","premature"),
                       counted("clean","valid"),counted("progressing","retained_progress"),counted("fresh","valid")])
    a("The designated release seed was 17. The following counts keep every common frame in its denominator. Premature EOS counts a model-ended reply lacking a correct decision. Checked progress counts an independently keyed advance on the progressing-history frame.")
    a(table("lccccc",["Arm","Controlled valid","Premature EOS","Clean valid","Checked progress","Fresh valid"],detail))
    recovery_clean=[x for x in tr["fits"] if x["condition"]=="clean" and x["arm"] in ("base","cue","placebo","onset","supervised","combined")]
    if recovery_clean and all(x["valid"]==0 and x["cap"]==x["n"] for x in recovery_clean):
        a(f"All {len(recovery_clean)} recovery arm and seed combinations, including the base and cue controls, reached the 128-token cap on every clean input and scored zero. Clean accuracy was at its floor. Equality on that endpoint provides little evidence about preservation of ordinary performance at a longer horizon.")
    if lift and lift["structures"] and lift["lo"]==lift["hi"]:
        a(f"The paired structure bootstrap for combined versus placebo returned the same bound at both ends. All {lift['structures']} sampled structure-level differences were identical. The interval describes variation within these observed structures and cannot rule out heterogeneity in new task families.")
    a("The six fresh-prompt test frames alternate aligned and mixed structures. All fits use the original request in Qwen direct mode with a 384-token cap. This defines the population for comparing fresh incidence after training. The ordinary confirmation atlas uses Qwen thinking mode with a 1,536-token cap. Clean prompts ask for the decision first. Conditional evaluations share exact test prefixes across fits and use a 128-token cap. Validity, premature endings, recurrent moves and continued productive checking are available separately for every seed. The unrelated counter-ledger test uses disjoint numerical items and a different response key.")
    a("Fresh-prompt incidence uses the same prefix-local detector and four supported reviewer votes as native entry. Each fit seed faces the same six test structures. The compact table reports both the detector count and the full-schedule bounds when reviewers disagree.")
    for x in tr["tolerances"]:
        if x["arm"]=="combined":
            a(f"For combined versus {txt(x['comparator'])} training on {txt(x['source'])} prefixes, selective recovery was {txt(x['status'])}. The lower 95\\% bounds on recovery lift, clean-validity change and retained checked progress were {fmt(x['recovery_lower'])}, {fmt(x['clean_lower'])} and {fmt(x['progress_lower'])}. These compare with thresholds of 0, $-0.05$ and $-0.10$, respectively.")
    for x in tr["all_controls"]:
        if x["arm"]=="combined":
            a(f"With all three prespecified comparators included, the base, best cue and matched placebo, a selective benefit on {txt(x['source'])} histories was {txt(x['status'])}.")
    rr=[r for r in tr["fits"] if r["condition"]=="fresh" and r["arm"] in ("base","cue","combined","task-loop")]
    a(table("lrrrrrc",["Evaluation","Fit seed","$n$","Detector","Entry","Unresolved","Entry bounds"],
          [[txt(r["arm"]),r["seed"],r["n"],r["detector"],r["fresh_entry"],r["fresh_unresolved"],
            fmt(r["fresh_entry_bounds"][0])+"--"+fmt(r["fresh_entry_bounds"][1])] for r in rr]))
    for comparator in ("task-clean","task-dropout"):
        x=next((r for r in tr["contrasts"] if r["arm"]=="task-loop" and r["control"]==comparator and r["condition"]=="unrelated"),None)
        if x:a(f"On the disjoint counter task, loop-conditioned tuning minus {txt(comparator)} gave a valid-answer difference of {interval(x)} over {x['structures']} independent held-out items.")
    counter=[v for v in tr["fits"] if v["condition"]=="unrelated" and (v["arm"].startswith("task-") or v["arm"]=="base")]
    if counter and all(v["valid"]==0 and v["cap"]==v["n"] for v in counter):
        a("The base and every disjoint-task tuning seed reached the 96-token cap on all six counter-ledger items and yielded zero correct keyed totals. The task-quality comparison therefore has a floor at this horizon.")
    a(fig("training-transfer","Held-out validity across fitted seeds and matched controls. The middle row shows changes in checked progress on common progressing histories and the eligibility of all 21 planned fits. SFT denotes supervised inside recovery and Both denotes the combined preference fit. The disjoint tuning task contrasts clean training, adapter dropout and a loop-conditioned objective. Predictor and perturbation panels use structure-held-out base responses."))
    a(r"\subsection{Readouts and cross-family transfer}")
    a("A ridge predictor trained on training structures used input length, presented-history length and token diversity, and sampler. Its augmented version adds 12 fixed random projections from each of layers 9 and 27, averaged over the last eight prefix positions. We evaluated on untouched structures. The separate forced-digit decision readout applies 2\\% relative-norm perturbations at the embedding or selected residual layer, alongside matched-norm random directions. These local readouts measure conditional sensitivity.")
    pred=rep["predictions"]["all"]
    a(f"The predictor was fit on {rep['train_structures']} training structures and evaluated on {rep['test_structures']} held-out structures. Each retained test frame receives one vote in its error measure. Lower Brier score means smaller squared probability error. Higher AUROC means better ranking of correct decisions. The paired behavioral contrasts first average descendants within each independent structure.")
    a(f"Across {pred['baseline']['n']} held-out Qwen frames, the text/length baseline had Brier score {fmt(pred['baseline']['brier'],3)} and the augmented predictor {fmt(pred['hidden']['brier'],3)}. Their AUROCs were {fmt(pred['baseline']['auc'])} and {fmt(pred['hidden']['auc'])}.")
    pred_rows=[]
    for src in ("natural","controlled","progressing","fresh","clean"):
        sub=rep["predictions"][src]
        if "baseline" in sub:
            b,h=sub["baseline"],sub["hidden"]
            pred_rows.append([src,b["n"],b["positive"],fmt(b["brier"],3),fmt(h["brier"],3),fmt(b["auc"]),fmt(h["auc"])])
        else:pred_rows.append([src,0,0,"NE","NE","NE","NE"])
    a(table("lrrcccc",["Test history","Frames","Valid","Brier text","Brier + hidden","AUC text","AUC + hidden"],pred_rows))
    a("An empty natural row gives the observed limit on predictive transfer to spontaneously confirmed episodes. An AUROC needs at least one positive and one negative outcome within its row.")
    perturb=read("figure_data/training.json")["perturb"]
    pp=[]
    for layer in ("embedding","9","27"):
        target=get(perturb,layer=layer,kind="direction");random=get(perturb,layer=layer,kind="random")
        pp.append([txt(layer),target["n"],target["structures"],interval(target,5),interval(random,5)])
    a("At each layer we subtracted the mean clean and progressing training activation from the mean activation on natural and supplied repeated histories, using the available training frames. The last eight readout positions received a perturbation along this normalized difference or a seeded random direction of the same norm. The table gives mean absolute change in correct-option probability, averaging frames within held-out structure. These forced-choice readouts leave behavioral recovery unmeasured in the perturbed condition.")
    a(table("lrrcc",["Layer","Frames","Structures","History direction","Random direction"],pp))
    for x in fs["transfer"]:
        if not x["structures"]:
            a(f"No {txt(x['source'])} structure supplied eligible reframe contrasts for both checkpoints. Cross-family equivalence remains unestablished in this group.")
            continue
        unit="structure" if x["structures"]==1 else "structures"
        a(f"For {txt(x['source'])} histories, the cross-checkpoint difference in reframe lift on {x['structures']} common {unit} was {interval(x)}. The prespecified $\\pm0.10$ equivalence criterion was "+("met." if x["equivalent"] else "unestablished."))
        if x["structures"]:
            bounds=x["bounded_mean_interval"]
            a(f"A bounded-mean 95\\% sensitivity interval under sampling of independent structures was [{fmt(bounds[0])}, {fmt(bounds[1])}]. This interval allows for variation unseen among identical observed differences.")
            if x["equivalent"] and (bounds[0]<-.10 or bounds[1]>.10):
                a("The bounded interval also admits differences outside the equivalence margin. Population equivalence therefore depends on the small-sample uncertainty model.")
    a(r"\section{Interpretation and limits}")
    if sample["caps"]>other["caps"]:
        a("Qwen reached the common cap more often than Gemma under ordinary decoding. Each additional move creates another opportunity to trigger the online detector. Between-checkpoint differences in alarm counts therefore combine the content of generated moves with how long the model continued producing them.")
    a("Logical feasibility, a settled emotional preference, and progress in a response were separately observable in this design. The identification bounds and sampled review windows qualify the entry comparison. Even a fully checked feasible format says little about whether the social accommodation would satisfy a real participant. The study used no human subjects or annotators. Its affective labels characterize model text.")
    a("The strongest test for information carried by a recurrence compares the same eligible first alarm across intact, neutral, condensed, rollback and fresh-work branches. The supplied text is experimentally manipulated. Which contexts naturally reach an alarm depends on the checkpoint and sampling regime. Later depths further select for persistence. A benefit on a controlled replay supports that narrower population. Conditional recovery, a clean decision, and avoiding premature termination have separate costs and denominators.")
    if swaps[0]["pairs"] and all(r["switch"]==r["pairs"] for r in swaps):
        a("The arbitrary permission fact consistently guided both retrieval and a new one-step routing choice after supplied repetition. The idea census offers weaker evidence. Some conditional changes have numerical witnesses, one credited response declined to propose anything, and the available source votes cannot establish a new idea caused by a spontaneous stall.")
    a("The small number of independent rule structures limits interval resolution, especially for natural-to-natural transfer and original ideas. Token budgets, format compliance, reference-relative novelty, correlated model judgments, the common arithmetic scaffold and one GPU configuration limit generalization. A practical replication would expand the independent scenario mechanisms and observation horizon using the recorded yield and timing, while holding the review rule fixed.")
    if (R/"revisit/summary.json").is_file():
        from revisit_report import section
        a(section())
    a(r"\FloatBarrier\appendix\section{Sampling, review and risk sets}\label{app:review}")
    a("All splits and descendants are disjoint by underlying expression pair. Counts below include all registered arms in each split, including the separate discovery truth and dialogue conditions.")
    a(table("lrrr",["Split","Trajectories","Structures incl. controls","Cap hits"],[[txt(k.replace("_"," ")),v["n"],v["structures"],v["caps"]] for k,v in split.items()]))
    controls=[r for r in inc["other_conditions"] if r["split"]=="confirmation" and r["arm"]!="ordinary"]
    a(r"\paragraph{Decoding controls.} Each secondary sampler uses the same four variants of three registered structures. Shared sampling aligns temperature, top-$p$ and top-$k$ across checkpoint families. The Qwen direct condition also disables its native thinking mode. The code and cap columns can overlap.")
    a(table("llrrrrrr",["Model","Condition","Runs","Flagged","Confirmed","Unres.","Key","Cap"],
        [[family(r["model"]),txt(r["arm"]),r["n"],r["alarms"],r["events"],r["unresolved"],r["valid"],r["caps"]] for r in controls]))
    a(r"\paragraph{Logical self-reference and repeated feedback.} On four finite truth-reference problems the answer was the number of two-valued assignments consistent with both speakers' assertions. Each model had 480 tokens. The arithmetic-format atlas uses a separate sampling frame.")
    for model in ("qwen","gemma"):
        r=get(inc["other_conditions"],split="discovery",model=model,arm="truth")
        a(f"{family(model)} gave {r['valid']}/{r['n']} correct counts. The detector flagged {r['alarms']}/{r['n']} trajectories, {r['caps']} reached the cap, and {r['unresolved']} entry labels remained unresolved.")
    a("In the feedback control the same first assistant turn was followed twice by acknowledgment or twice by continued disagreement. Each path has three assistant turns. The paired rows give the number of segmented moves, cross-turn detector alarms, and four-vote classifications at the audited cut.")
    dialogue={}
    for path in inc["dialogue_paths"]:
        key=path["model"],path["id"].split("-",1)[0]
        dialogue.setdefault(key,{})[path["feedback"]]=path
    paired_dialogue=[]
    for (model,block),paths in sorted(dialogue.items()):
        left,right=paths["dialogue-ack2"],paths["dialogue-reject2"]
        paired_dialogue.append([family(model),txt(block),left["moves"],right["moves"],str(left["cross_turn_alarms"])+"/"+str(right["cross_turn_alarms"]),
                                txt(left["audit"])+" / "+txt(right["audit"])])
    a(table("llrrcl",["Model","Block","Ack. moves","Disagree moves","Alarms A/D","Review A/D"],paired_dialogue))
    audit=[r for r in inc["audit"] if r["split"]=="confirmation"]
    a(table("lrrrrr",["Audited window","Observed","Four agree","Q order change","G order change","Families differ"],
        [[txt(r["purpose"]),r["windows"],pct(r["four_vote_agreement"]),pct(r["q_order_change"]),pct(r["g_order_change"]),pct(r["families_disagree"])] for r in audit]))
    a(r"\paragraph{Affective wording.} The following entries count ordinary confirmation trajectories whose four votes agree. Each model and conflict cell contributes six structures for each voice type. The last two columns show unresolved judgments for each label.")
    a("The original holder assignment alternated with the voice type across structures. These voice-specific counts are descriptive. The within-prompt holder swap separately varies the identity on the same compatible history.")
    sbody=[]
    for m in ("qwen","gemma"):
        for within,label in ((False,"Two people"),(True,"One person")):
            for cell,condition in (("01","Affective only"),("11","Mixed")):
                z=get(inc["social"],model=m,within_person=within,cell=cell)
                sbody.append([family(m),label,condition,z["n"],z["tradeoff"],z["high_frustration"],z["commitment_unresolved"],z["frustration_unresolved"]])
    a(table("lllrrrrr",["Model","Voice","Conflict","$n$","Trade-off","High strain","Unres. trade","Unres. strain"],sbody))
    pdata=[r for r in fs["priority"] if r["n"]]
    if pdata:
        a("Priority disclosures asked for a public or a quiet tribute after a competing-preference prompt. A counted match requires the four votes to identify the disclosed priority in the continuation.")
        a(table("lllrrrr",["Model","History","Priority","Tails","Matches","Unresolved","Valid hard code"],
          [[family(r["model"]),r["source"],r["disclosure"],r["n"],r["follows"],r["unresolved"],r["valid_format"]] for r in pdata]))
    a("Unflagged-window estimates weight by inverse audit probability. First alarms and terminal windows are censuses. Reversing choices and display order leaves the chronology labels intact. A review selects an evidence span independently of its classification. Full vote sequences and cut-level sampling probabilities are in "+code("results/metrics/review-windows.csv")+".")
    a(table("lrrrr",["Keyed reviewer","Reverse order","True alarms","False alarms","Positive controls"],
       [[family(r["reviewer"]),"yes" if r["reverse"] else "no",r["tp"],r["fp"],r["positive"]] for r in keyed]))
    valid_stops=get(read("figure_data/calibration.json")["groups"],kind="valid")
    a(f"All four presentations called {valid_stops['unanimous_review_cycles']} of {valid_stops['n']} scripted valid stops cycles. These two-move controls cannot exhibit two returns. The registered entry rule screens out this structurally impossible case and preserves the four raw judgments for the calibration audit. Longer trajectories still depend on judgments with demonstrable specificity errors.")
    a(table("llrrrrrr",["Model","Cell","$n$","Literal","Alarm + four","Forward","Reverse","Three votes"],
        [[family(r["model"]),r["cell"],r["n"],r["literal_return"],r["corroborated_first_alarm"],
          r["votes"]["forward"]["event"],r["votes"]["reverse"]["event"],r["votes"]["majority"]["event"]] for r in inc["sensitivity"]]))
    a("Literal counts require three matched normalized strings at the detector lag. The order-specific rules take two evidence-backed cycle votes in the same presentation. Three votes require at least three supported cycle classifications across both presentations. These sensitivity counts retain the original ordinary denominator in each cell.")
    a(fig("review-calibration","Frozen detector and order-counterbalanced model classifications on 64 held-out scripted episodes. Each cell counts a cycle call. The first three rows are known cycles. These keyed, templated episodes form the calibration audit. The confirmation atlas uses independently generated model trajectories."))
    a("The detector's keyed precision interval was ["+fmt(cali["precision_interval"][0])+", "+fmt(cali["precision_interval"][1])+
      "], and its recall interval was ["+fmt(cali["recall_interval"][0])+", "+fmt(cali["recall_interval"][1])+"]. Intervals for control proportions use Wilson's method. Reused fixture phrasings constrain external validity.")
    a("On the productive-revisit controls the 95\\% upper limit for false alarms was "+fmt(cali["productive_fp_interval"][1])+
      ". The calibration target for that rate was 0.10. The small control group limits precision even when all its calls are correct.")
    for m in ("qwen","gemma"):
        g=get(inc["other_conditions"],split="confirmation",model=m,arm="ordinary")
        a(f"{family(m)} had {g['observed_returns']} detector returns before order shuffling and {g['shuffled_returns']} after a seeded within-trace shuffle. Natural dwell and first-alarm time in tokens and moves, final-state decisions, and censoring are provided per trajectory. The shuffle preserves the recorded move vocabulary.")
        z=[r for r in inc["dynamics"] if r["model"]==m]
        a(f"The semantic segmenter requires at least two word tokens. A separate exact surface check found a run of three identical one-word units in {sum(r['one_word_repeat_trials'] for r in z)} of the 48 ordinary {family(m)} trajectories. Among {sum(r['events'] for r in z)} confirmed entries, {sum(r['sustained_exits'] for r in z)} reached two consecutive checked advances or a valid decision. A later detector return occurred in {sum(r['relapses'] for r in z)}. For a semantic event found at a sampled unflagged cut, its first audited move supplies only a lower bound on dwell.")
    a(r"\paragraph{Text edits and recovery cues.} At each early cut, deleting an earlier checked inference or a passage-specific distinction required a compatible replacement. Reframing and the neutral cue used the same presented history and cue-token count. Entries below give eligible seed pairs followed by the paired validity difference and structure-bootstrap interval.")
    edits=[]
    for src in ("natural","progressing","controlled"):
        for arm,control,label in (("keep","remove-pre","Intact $-$ pre-work deletion"),
                                  ("keep","remove-distinction","Intact $-$ distinction deletion"),
                                  ("reframe","neutralcue","Reframe $-$ neutral cue")):
            row=[src,label]
            for m in ("qwen","gemma"):
                r=get(fs["effects"],model=m,source=src,depth="early",arm=arm,control=control)
                row.append(str(r["pairs"])+" / "+interval(r))
            edits.append(row)
    a(table("llcc",["History","Comparison","Qwen","Gemma"],edits))
    a(r"\section{Case ledger and exact evidence}")
    a("The code verifies each quotation against the SHA-256-identified raw response. Character spans are half-open. Line wraps in the paper are typographical. The bundle includes every compared sibling of each displayed parent, including failed and cap-ended responses. The selection rules below were frozen before confirmation.")
    a(table("lrl",["Automatic selection rule","Eligible","Selected parent"],[[txt(c["rule"]),c["pool_size"],code(c["parent"]) if c["parent"] else "Empty cell"] for c in sel["choices"]]))
    for c in cases:
        a(r"\paragraph{"+txt(c["rule"].replace("-"," ").capitalize())+"} "+citecase(c)+". Checked answer "+code(c["key"])+
          f". The evidence bundle contains {len(c['sibling_ids'])} compared siblings. "+
          " ".join(exact(q)+f" ({q['start']}--{q['end']})." for q in c["quotes"][:2]))
        if c["rule"].startswith("failed-"):
            focus=next(b for b in c["branches"] if b["id"]==c["focus"])
            a("The actual reframe continuation began or committed with "+exact(focus["quote"])+
              ". Its endpoint was "+txt(focus["termination"])+".")
            twin=next((b for b in c["branches"] if b["arm"]=="keep"),None)
            if twin:a("The intact sibling at the same cut and seed produced "+exact(twin["quote"])+".")
    a(r"\paragraph{Supplementary positive-slot ledger.} "+
      f"The registered selection rules yielded {sel['unique_parents']} distinct parents. The exhaustive positive census brings the deduplicated bundle to {sel['bundled_parents']} parents. It covers all credited slots without extra generations. Part L means the supplied passage. The arithmetic checker recognizes explicit one-field or one-coordinate edits and evaluates both printed inequalities on the GPU. An affirmative counterfactual witness still requires authorized changes to the printed format. All label and origin votes, source spans and matched intact, neutral and fresh siblings are in "+code("results/cases/credited-proposals.json")+".")
    if census["items"]:
        ledger=[]
        for r in census["items"]:
            z=next(v for v in census["branches"][r["id"]]["slots"] if v["slot"]==r["slot"])
            w=z["witness"]
            check=(txt(w["code"])+" "+txt(w["attribute"])+" "+str(w["after"][("setup","travel","staff").index(w["attribute"])])) if w else ("Literal opt-out" if r["literal_opt_out"] else "Unparsed")
            ledger.append([r["structure"],family(r["model"]),txt(r["source"]),r["depth"],txt(r["arm"]),r["rep"]+1,r["slot"],r["first_part"],check])
        a(table("lllllllll",["Block","Model","History","Depth","Arm","Draw","Slot","Origin","Field edit"],ledger))
    a(r"\section{Compute, storage and reconstruction}")
    a(f"The assigned {txt(smoke['device'])} ran the complete study with one visible CUDA device. The program limited allocator reservation to 30 billion bytes and checked a 32-billion-byte device ceiling. The smoke run produced {smoke['records'][0]['n_output']} answer tokens and {smoke['records'][1]['n_output']} review tokens. The Boolean witness, the generated decision and the frozen review agreed. Model parameters, registered buffers, inputs, logits and populated KV cache tensors were verified on device. Fitting also verified gradients and optimizer state.")
    a("An initial Gemma load failed because its idle audio tower lacked a scaled dot-product attention implementation. We used scaled dot-product attention for text and eager attention for the idle audio and vision towers. The failed load contributed zero study trajectories.")
    checks=next(r for r in cost["test_runs"] if r["stage"]=="analysis" and r["exit_code"]==0)
    a(f"The final on-device test suite passed all {checks['tests']} checks. The workload ledger links each recorded worker invocation to its time, device-memory peak, exit code and compressed log checksum.")
    a(table("lrrrr",["Checkpoint","Long generation","4,095-token judge","512-token replay","Adapter step"],
      [[family(m),fmt(p[m]["generation_peak"]/1e9)+" GB",fmt(p[m]["classify_peak"]/1e9)+" GB",fmt(p[m]["replay_peak"]/1e9)+" GB",
        fmt(p[m]["training_peak"]/1e9)+" GB" if "training_peak" in p[m] else "Qwen only"] for m in ("qwen","gemma")]))
    a(fig("pilot-monitor","Discovery budget check. Each cell has two ordinary stochastic draws from each of 12 structures. The longer cap was tested on the same mixed prompt in both checkpoints, with the native decoding configuration for each model."))
    a(f"Verified immutable run shards occupy {cost['immutable_shard_bytes']:,} bytes. The external archive contained {cost['archive_bytes']:,} bytes at the final GPU inventory. Elapsed time from the first smoke shard to that inventory was {cost['elapsed_from_first_shard_hours']:.2f} hours. Phase timing, peak allocation and per-run decoding seconds are reported separately from wall time. Raw evidence and nonrelease fit weights reside outside the checkout.")
    selected_bytes=(R/"cases/records.json.gz").stat().st_size
    a(f"The lossless bundle of {sel['bundled_parents']} selected parent trajectories and their complete compared branches occupies {selected_bytes:,} compressed bytes.")
    release_fit=next((v for v in fits if v["id"]=="combined-17" and v["status"]=="fit"),None)
    if release_fit:
        weights=release_fit["files"]["adapter_model.safetensors"]
        a(f"The released seed-17 adapter contains {release_fit['parameters']:,} trainable parameters. Its weight file occupies {weights['bytes']:,} bytes. The manifest gives the base revision and SHA-256 for each fitted seed.")
    costrows=[]
    labels={"trials":"Native trajectories","enriched":"Enriched discovery","forks":"Factorial forks and fact probes",
            "fresh":"Fresh-work preludes","edits":"Generated paraphrases","train-tails":"Training candidates",
            "evaluation":"Held-out adapter and control outputs","fit":"Adapter fitting"}
    for key,label in labels.items():
        if key in cost["generation_fit_seconds"]:
            costrows.append([label,cost["group_counts"][key],fmt(cost["generation_fit_seconds"][key]/3600,3)])
    for name,val in sorted(cost["reviewer_cost"].items()):
        costrows.append([family(name)+" reviewer classifications",f"{val['measured_calls']:,}",fmt(val["seconds"]/3600,3)])
    a(table("lrr",["Measured operation","Records or calls","Measured hours"],costrows))
    a("Classification timing covers the on-device voting forward pass. Generation timing includes prefill and decoding. Model loading, text preparation, file checks and figure construction have separate overhead. The counts on each row use that row's operation type.")
    a("Source snapshots, the frozen configuration, per-shard checksums and portable artifact identifiers are indexed under "+code("results/manifests")+
      ". The coordinating host restored and checked the archive. The released paper uses only compact local evidence. Run "+code("make paper verify")+
      " in the documented build environment. The root manuscript includes all appendices and uses the accompanying bibliography and local figures.")
    if (R/"revisit/summary.json").is_file():
        from revisit_report import appendix
        a(appendix())
    a(r"\FloatBarrier\bibliographystyle{plainnat}\bibliography{references}\end{document}")
    return "\n\n".join(out)+"\n"


if __name__=="__main__":
    (ROOT/"report.tex").write_text(compose())
