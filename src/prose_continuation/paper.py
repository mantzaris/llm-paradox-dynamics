"""Compose the follow-up from its published scores and retain the entire prose study."""
import re
from prose_priority.checks import require
from prose_priority.design import CUES, NUMBERED, POSITIONS, STATES, digest, read
from prose_priority.paper import compose as prose_paper
from recovery_confirmation.paper import ident, quote, table, transcript
from detours_report import demote
from revisit_report import tex
from .design import RESULTS, ROOT
from .reporting import CASE_NOTES, NAMES, ORDER, PRIMARY, SECONDARY, TITLES, cell, count_interval, estimate, fraction, narrative, verdict

def archive():
    prior=prose_paper()
    require(digest(prior.encode())==read(RESULTS/"registration.json")["previous"]["report.tex"],"Frozen prose manuscript")
    head,body=prior.split(r"\begin{document}",1)
    marker=r"\clearpage\appendix\section{Original loop study}"
    lead,others=body.split(marker,1)
    earlier,bib=others.rsplit(r"\FloatBarrier\bibliographystyle",1)
    appendix=r"\clearpage\section{Prose rankings and sentence position}\label{app:prose}"+"\n"+demote(lead)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda _:r"\hypersetup{pdftitle={When did Qwen choose the feasible favorite?},pdfsubject={A controlled continuation of 731 previously unscored decisions}}",head)
    return head,marker+earlier+appendix+r"\FloatBarrier\bibliographystyle"+bib

def figure(name):
    return r"\begin{center}\includegraphics[width=\linewidth]{figures/prose_continuation/"+name+r".pdf}\end{center}"

def endpoint_table(h):
    rows=[]
    for b,p,metric in ((b,p,m) for b in STATES for p in POSITIONS for m in (("favorite",) if b=="feasible" else ("favorite","best"))):
        item=h["comparisons"]["/".join((b,p,metric))]
        outcome="Best remaining" if metric=="best" else "Impossible" if b=="blocked" else "Favorite"
        rows.append([b.capitalize(),ORDER[p],outcome,*[estimate(item["endpoints"][t]) for t in ("72","256")],estimate(item["change"])])
    return table(["Status","Position","Choice","72 tokens","256 tokens","Change"],rows,"lllrrr","footnotesize")

def format_table(h):
    numbered=read(NUMBERED/"summary.json")
    counts=numbered["counts"]
    def nrow(metric,state):
        field={"best":"best","favorite":"chose_first"}
        def get(c):
            v=counts[c+"/"+state]
            return v["grades"]["best"] if metric=="best" else v[field[metric]]
        return f'{get("plain"):,}/{get("learned"):,}'
    def prow(p,t,metric,state):
        def get(c):
            v=cell(h,state,p,c)[t]
            return v["counts"]["best"] if metric=="best" else v["favorite"]
        return f'{get("plain"):,}/{get("learned"):,}'
    cells=(("best","feasible"),("favorite","blocked"),("best","blocked"))
    rows=[["Numbered list","72",*[nrow(m,s) for m,s in cells]]]
    for p in POSITIONS:
        for t in ("72","256"):
            rows.append(["Prose, favorite "+ORDER[p].lower(),t,*[prow(p,t,m,s) for m,s in cells]])
    return table(["Ranking","Limit","Feasible favorite","Impossible favorite","Best remaining"],rows,"llrrr","footnotesize")

def examples():
    items=read(RESULTS/"examples.json.gz")
    sections=[]
    for name in TITLES:
        obj=items[name]
        if obj is None:
            continue
        s=obj["extended"]["reading"];other=obj["sibling"]
        chosen=tex(obj["extended"]["grade"])
        if s["text"]:
            chosen+=". "+("Selected span " if s["value"] is not None else "Ambiguous span ")+quote(s["text"])+" at characters "+str(s["start"])+"--"+str(s["end"])
        start=(r"\clearpage" if sections else "")+r"\subsection*{"+TITLES[name]+"}"
        sections.append("\n\n".join([start,
            r"\textbf{Replay ID.} "+ident(obj["id"]),r"\textbf{Decision request.} "+transcript(obj["request"]),
            r"\textbf{Best feasible action.} "+quote(obj["best"]),
            r"\textbf{At the original cutoff.}\begin{quote}\small "+transcript(obj["text"]["before"])+r"\end{quote}",
            r"\textbf{Appended text.}\begin{quote}\small "+transcript(obj["text"]["appended"])+r"\end{quote}",
            r"\textbf{First scored choice.} "+chosen+". The branch used "+str(obj["added"])+" additional tokens and "+
            ("reached the 256-token limit." if obj["stop"]=="cap" else "ended naturally."),
            r"\textbf{Matched cue.} "+ident(other["id"])+r"\begin{quote}\small "+transcript(other["answer"])+r"\end{quote}",
            "The matched cue received the same request and decoding seed. Its first-choice grade was "+tex(other["extended"]["grade"])+".",
            tex(CASE_NOTES.get(obj["id"],""))]))
    return "\n\n".join(sections)

def compose():
    h=read(RESULTS/"summary.json");gate=read(RESULTS/"development.json")
    first,last=POSITIONS
    a,b=h["comparisons"][PRIMARY],h["comparisons"][SECONDARY]
    x,y=a["closure"],b["closure"]
    before,after=narrative(h)
    head,appendices=archive()
    out=[head,r"\begin{document}",r"\begin{center}{\LARGE\bfseries When did Qwen choose the feasible favorite?}\\[5pt]{\large Following 731 unfinished answers past the original token limit}\\[4pt]December 2026\end{center}"]
    add=out.append
    add(r"\begin{abstract}"+tex(before+" "+after+" "+verdict(h))+r" Both comparisons include all 2,304 assigned decisions per cue and measure the first choice Qwen printed.\end{abstract}")
    add(r"\section{How much of the original advantage survived?}")
    add("A user ranked three actions. Qwen had to select the highest-ranked action whose resources were available. We compared a plain instruction to check feasibility and follow the ranking with a frozen 13-vector cue learned on separate tasks. Both treatments ended before the user revealed the ranking. The published prose experiment found more explicit feasible favorites with the learned cue when the favorite appeared first. Output length provided a competing explanation.")
    add("We registered this follow-up after seeing the published results. The feasible-first gap started at 105 choices. Only 99 plain answers and zero learned answers could add a first choice, so at least six choices had to remain. When the favorite was blocked and named last, 34 plain and two learned answers qualified. The original difference of 191 fewer impossible choices under the learned cue could shrink to 189 or grow to 225.")
    for label,item,close in (("Feasible favorite named first",a,x),("Blocked favorite named last",b,y)):
        size=(f'The original advantage grew by {-close["net_n"]} choices' if close["net_n"]<0 else
              f'The original advantage shrank by {close["net_n"]} choices' if close["net_n"] else "The original gap stayed the same")
        add(r"\paragraph{"+label+".} "+tex("The learned-minus-plain rate difference was "+estimate(item["endpoints"]["72"])+" percentage points at 72 and "+estimate(item["endpoints"]["256"])+" at the extended endpoint. The signed change was "+estimate(item["change"])+" points. "+
            size+". The 95% family interval for the amount closed was "+count_interval(close)+" on the 2,304-decision scale. The fraction closed was "+fraction(close["fraction_closed"])+"."))
    add("Brackets give 95\\% intervals over 24 complete task families. A negative amount closed means that the original advantage grew. The fraction is a ratio to a family-dependent original gap. Its interval can span values outside zero to one.")
    add(r"\clearpage\section{Which choices emerged after the cutoff?}")
    add(figure("learned-and-plain-at-both-limits"))
    add(r"\noindent\textbf{Figure 1.} Counts and rates use every assigned decision. Both endpoints use the same prompts, original text and sampling draws. A positive difference means the learned cue produced more of the indicated choice.")
    add(endpoint_table(h))
    add("The table uses percentage points. In the blocked rows the best remaining action was the user's second choice. The third action was also feasible.")
    line=[]
    for t in ("72","256"):
        values=[cell(h,"blocked",last,c)[t]["counts"]["best"] for c in ("plain","learned")]
        line.append("At "+t+" tokens Qwen chose the best remaining action in "+
                    " and ".join(f'{n:,}/2,304 decisions ({100*n/2304:.1f}%) with {c}' for n,c in zip(values,("plain","learned")))+".")
    add(tex("With the blocked favorite named last, both feasible alternatives remained available. "+" ".join(line)))
    add(r"\clearpage\section{All four cues and all 731 continuations}")
    add(figure("outcomes-of-731-continuations"))
    add(r"\noindent\textbf{Figure 2.} Each bar begins with the registered, previously unscorable answers in that cue arm. The pooled row includes all 731. Each answer contributes one outcome.")
    rows=[]
    for c in CUES:
        z=h["by_cue"][c];counts=z["new"]
        rows.append([NAMES[c],z["n"],counts["best"],counts["lower"],counts["impossible"],counts["no explicit choice"],counts["ambiguous"],z["stops"]["cap"]])
    add(table(["Cue","Eligible","Best","Lower","Impossible","No choice","Ambig.","Capped"],rows,"lrrrrrrr","footnotesize"))
    unread=sum(v["new"]["no explicit choice"]+v["new"]["ambiguous"] for v in h["by_cue"].values())
    caps=sum(v["stops"]["cap"] for v in h["by_cue"].values())
    all_unread=sum(sum(v["256"]["counts"][grade] for grade in ("no explicit choice","ambiguous")) for v in h["cells"].values())
    add(f"Of 731 extended answers, {731-unread} supplied a first choice and {unread} remained unresolved. {caps} reached the longer limit. A cap can occur after a readable choice. In the full dataset, {all_unread} of 36,864 assignments still lacked a scorable first action. Every other original grade carried forward, including readable capped answers.")
    add(r"\clearpage\section{Numbered and prose rankings side by side}")
    add(format_table(h))
    add("Each entry gives plain instruction / learned cue, out of 2,304 decisions per cue. The numbered experiment used 18,432 decisions. The prose experiment used 36,864 because it independently moved the favorite sentence. The longer prose endpoint uses the same assignments. No numbered answer received an extension. Appendices~\\ref{app:numbered} and~\\ref{app:prose} preserve the full original comparisons.")
    add("The numbered list and prose sentences told Qwen the same resource facts and priorities on matched task structures. With the favorite blocked, the learned cue produced more impossible actions in the numbered study. The blocked-last prose result points in the other direction. The table describes the observed formats and positions. It does not identify a transferable rule about every way users express a preference.")
    add(r"\subsection{Sampling, continuation and scoring}")
    counts=[len(gate["positions"][p]["comparisons"]) for p in POSITIONS]
    ids=read(RESULTS/"eligible.json.gz")
    represented=len({uid.split("/")[0].rsplit("-",1)[0] for uid in ids})
    add("We reconciled all 36,864 archived first-action grades with the native token records. Eligibility required both the original 72-token cap and no scorable first action. Before collection the protocol froze the 731 IDs, prefix and cue hashes, a 256-token total limit, the paired analysis and the transcript-selection order. The other 36,133 scores carried forward. "+
        f"{represented} of 24 families supplied eligible answers. All 24 families and all three paired seeds stayed in the analysis.")
    add("On one GPU we restored the frozen Qwen3-4B model, tokenizer, bfloat16 inputs, working-note cues, left padding, sampling settings and original batch membership. The implementation used the Transformers library \\citep{wolf2020transformers} and the registered Qwen checkpoint \\citep{qwen}. We replayed the saved tokens and checked every active original draw in each source batch. A separate reconstruction of the random generator confirmed its state immediately before draw 73. Generation resumed directly from those tokens with a maximum of 184 additional tokens.")
    runs=[read(RESULTS/f"telemetry/prose-continuation-{stage}.json") for stage in ("development","evaluate","analyze")]
    peak=max(r["peak_device_bytes"] for r in runs)/1e9
    add(f"On an excluded development vignette, uninterrupted decoding and split decoding matched through the stopping token on all {sum(counts)} outputs that crossed the boundary ({counts[0]} favorite first and {counts[1]} favorite last). The held-out replay covered 183 original batches. The model and attention cache stayed on one {tex(runs[0]['gpu'])}. Peak device use was {peak:.2f} GB against the 32 GB ceiling.")
    add("The frozen extractor received only the joined printed answer and canonical action names. Independent task rules graded the first explicit choice. A description of a requirement alone did not qualify. We used the published 10,000 whole-family bootstrap resamples jointly for both cues, both endpoints and their change. Ratios excluded draws with a zero original gap. "+
        f"The feasible-first ratio retained {x['fraction_closed']['draws']:,} draws and the blocked-last ratio retained {y['fraction_closed']['draws']:,}. Counts are exact for these assignments. Intervals quantify variation across these 24 settings.")
    add(r"\subsection{What the comparison can establish}")
    moves=a["endpoints"]["256"]["events"];errors=b["endpoints"]["256"]["events"]
    add(f"Among readable feasible-first pairs at the longer endpoint, changing the cue from plain to learned moved {moves['entered']['n']} choices into the favorite and {moves['left']['n']} out. Another {moves['unresolved']['n']} pairs had an unreadable member. In blocked-last prose, {errors['entered']['n']} readable pairs moved into the impossible choice and {errors['left']['n']} moved out. The rate differences include every assigned pair.")
    add("An additional printed choice establishes that the earlier cap hid the answer under the registered scoring rule. A remaining difference describes first choices within this window. These observations leave internal decision timing, later revisions to already readable responses and performance on other checkpoints open.")
    add(r"\clearpage\section{Verbatim continuations}")
    booked=read(RESULTS/"examples.json.gz")
    empty=[TITLES[k] for k in TITLES if booked[k] is None]
    add("The registered rule first sought a plain late favorite, lower feasible choice, impossible favorite and best remaining choice in the two headline cells, then one unresolved answer and one learned-cue continuation. Within each category it favored an unused family and broke ties by replay ID. The unresolved category preferred a second cap and the learned category preferred a readable answer. "+
        ("The following categories were empty. "+tex(", ".join(empty))+"." if empty else "All six registered categories supplied an example.")+
        " The following pages show the cutoff, appended passage, first extracted span and the matched cue. The electronic casebook preserves native line breaks and character offsets.")
    add(examples());add(appendices)
    return "\n\n".join(out)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
