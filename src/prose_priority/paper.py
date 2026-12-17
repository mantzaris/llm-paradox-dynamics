"""Compose the prose study and preserve the numbered manuscript in Appendix K."""
import re
from .design import CUES,MODEL,NUMBERED,POSITIONS,RESULTS,ROOT,STATES,digest,read,scenarios
from .checks import require
from .paper_cases import example_pages
from .reporting import NAMES,ORDER,STATUS,cell,comparison,estimate,interval,percent,points,readable_favorite_changes,signs
from recovery_confirmation.paper import compose as numbered_paper,ident,quote,table
from detours_report import demote
from revisit_report import tex

def figure(name,width=1):
    return r"\begin{center}\includegraphics[width="+str(width)+r"\linewidth]{figures/prose_priority/"+name+r".pdf}\end{center}"

def archive():
    original=numbered_paper()
    require(digest(original.encode())==read(RESULTS/"registration.json")["prior_paper"]["report.tex"],"Frozen numbered manuscript")
    preamble,body=original.split(r"\begin{document}",1)
    lead,others=body.split(r"\clearpage\appendix\section{Original loop study}",1)
    old,bib=others.rsplit(r"\FloatBarrier\bibliographystyle",1)
    numbered=r"\clearpage\section{Numbered rankings and Qwen's first decision}\label{app:numbered}"+"\n"+demote(lead)
    appendices=r"\clearpage\appendix\section{Original loop study}"+old+numbered+r"\FloatBarrier\bibliographystyle"+bib
    preamble=re.sub(r"\\hypersetup\{[^\n]*",lambda _:r"\hypersetup{pdftitle={Does it matter when the user names a favorite?},pdfsubject={Prose preferences and feasible first choices in Qwen3-4B}}",preamble)
    return preamble,appendices

def compose():
    head=read(RESULTS/"headline.json");cells=head["cells"];effects=read(RESULTS/"comparisons.json.gz")
    avail=read(RESULTS/"availability.json.gz")["switch"]
    preamble,appendices=archive();body=[preamble,r"\begin{document}"];add=body.append
    add(r"\begin{center}{\LARGE\bfseries Does it matter when the user names a favorite?}\\[5pt]{\large A matched test of prose preferences and feasible first choices in Qwen3-4B}\\[4pt]December 2026\end{center}")
    first,last=POSITIONS
    def rate(c,b,p,metric="favorite"):
        z=cell(cells,b,p,c);n=z["favorite"] if metric=="favorite" else z["counts"]["best"]
        return tex(percent(n,z["n"]))
    add(r"\begin{abstract}"+"Across 36,864 new decisions, a frozen learned cue helped Qwen print the user's feasible favorite when the user named it first. Qwen did so in "+
        rate("learned","feasible",first)+" of decisions with the learned cue and "+rate("plain","feasible",first)+" with the plain instruction. "
        "When the favorite was impossible and appeared last, the learned cue reduced the rate of choosing it from "+
        rate("plain","blocked",last)+" to "+rate("learned","blocked",last)+". The other two cue comparisons were less certain. "
        "Moving the favorite sentence to the end reduced selection of the favorite under all four cues in both resource states. "
        "The 95\\% family intervals leave the size of the position change in the learned-minus-plain effect uncertain for both outcomes."+r"\end{abstract}")
    add(r"\section{What changes when the favorite moves?}")
    add("A user can describe a clear favorite before or after naming the alternatives. A cue that makes Qwen attend more strongly to that preference could help select it while a required resource is available and keep attracting the model to it after the resource is gone. One comparison changed only the favorite sentence's position. Another changed one availability word.")
    add("The plain instruction asked Qwen to check feasibility and follow the user's highest feasible preference. The learned cue consisted of 13 vectors fitted to produce the correct first action on separate tasks. Both appeared at the end of the same working note, before Qwen saw the user's ranking or the resource availability.")
    rows=[]
    for b in STATES:
        for p in POSITIONS:
            z=comparison(effects,b,p);e=z["events"]
            rows.append([STATUS[b],ORDER[p],rate("plain",b,p),rate("learned",b,p),e["entered"]["n"],e["left"]["n"],
                         e["unresolved"]["n"],estimate(z)])
        rows.append([STATUS[b],"Last minus first","--","--","--","--","--",estimate(comparison(effects,b,"interaction"))])
    add(table(["Favorite","Named","Plain","Learned","Into","Out of","U","Change, pp [95\\%]"],rows,"llrrrrrl"))
    add("Into and out of count readable pairs that changed whether Qwen chose the favorite. Choosing the favorite honors the user's priority when it is feasible and is an error when it is blocked. U counts pairs with an unreadable member. An unreadable answer contributes zero observed favorite choices and remains in the denominator. The last-minus-first row compares the two cue effects directly, pairing all four answers within each request and seed.")
    upper=[points(comparison(effects,b,"interaction")["interval"][1],False) for b in STATES]
    add("Both position intervals include zero and a reduction of at least five points in the learned cue's effect relative to plain. Their upper limits allow increases of "+
        upper[0]+" points for a feasible favorite and "+upper[1]+" points for a blocked favorite. The size of the position effect remains uncertain.")
    add(r"\paragraph{What counted as a gain.} "+readable_favorite_changes(cells,effects))
    add(r"\clearpage\section{What each cue chose}")
    add(figure("first-decisions",.93))
    for b in STATES:
        rows=[]
        for p in POSITIONS:
            for c in CUES:
                z=cell(cells,b,p,c)
                nums=[f'{z["counts"][g]:,} ({points(z["rates"][g],False)})' for g in ("best","lower","impossible","no explicit choice","ambiguous")]
                rows.append([ORDER[p],NAMES[c],*nums,z["caps"]])
        add(r"\noindent\textbf{"+STATUS[b]+" favorite.} Counts with percentages in parentheses. Each row contains 2,304 decisions.")
        add(table(["Named","Cue","Best","Lower feasible","Impossible","Missing","Ambiguous","Capped"],rows,"llrrrrrr","footnotesize"))
    capped=sum(z["caps"] for z in cells.values());readable=sum(z["readable_caps"] for z in cells.values())
    add(f"Across both states, {capped:,} answers reached the 72-token limit. Of those, {readable:,} had a readable first action and received its usual grade. The first five outcome columns partition each row. With the favorite blocked, the best feasible action is the second preference.")
    add(r"\clearpage\section{Variation across settings and seeds}")
    add(figure("cue-effects-by-family",.93))
    add("Each setting supplies 96 paired decisions per favorite position and resource state. The bottom three rows use the same resampled families. In the blocked panel a point to the right of zero indicates more impossible choices with the learned cue.")
    names={s["family"]:s["title"] for s in scenarios()}
    ranges=[]
    for state in STATES:
        values=comparison(effects,state,last)["by_family"]
        lo=min(values,key=lambda f:(values[f],f));hi=max(values,key=lambda f:(values[f],f))
        ranges.append("With the "+state+" favorite named last, the cue difference ranged from "+points(values[lo])+
                      " points at the "+tex(names[lo])+" to "+points(values[hi])+" at the "+tex(names[hi])+".")
    add(" ".join(ranges))
    add(r"\clearpage\section{Pairing the two positions and the two resource states}")
    rows=[]
    for b in STATES:
        for c in CUES:
            z=effects["/".join((b,"favorite","last-minus-first",c))];e=z["events"]
            rows.append([STATUS[b],NAMES[c],rate(c,b,first),rate(c,b,last),e["entered"]["n"],e["left"]["n"],
                         e["other switch"]["n"],e["unresolved"]["n"],estimate(z)])
    add(table(["Favorite","Cue","Named first","Named last","Into","Out of","Other","U","Last $-$ first, pp [95\\%]"],rows,"llrrrrrrl","footnotesize"))
    add("This table moves only the favorite sentence. The Other column counts switches between the second and third choices. U counts pairs with an unreadable member. The released comparisons include the paired counts and bounds for unreadable choices.")
    add(r"\subsection{Did Qwen switch to the best remaining option?}")
    rows=[]
    for p in POSITIONS:
        for c in CUES:
            z=avail[p+"/"+c]
            rows.append([ORDER[p],NAMES[c],rate(c,"blocked",p,"best"),f'{z["correct"]:,}',tex(percent(z["correct"],z["n"])),interval(z,False),z["unresolved"]])
    add(table(["Named","Cue","Best when blocked","Correct switch","Rate","95\\% interval, \\%","U"],rows,"llrrrlr"))
    add("A correct switch requires choosing the favorite when available and the second preference when blocked. All 2,304 matched availability pairs enter each rate. U denotes pairs with an unreadable first action on either version. The intervals are in percent.")
    add("For choosing the best remaining option when the favorite was blocked, the learned-minus-plain difference was "+
        estimate(comparison(effects,"blocked",first,"best"))+" percentage points with the favorite first and "+
        estimate(comparison(effects,"blocked",last,"best"))+" with it last.")
    add("On the stricter test of choosing correctly on both versions of the same request, the learned cue gained "+
        estimate(effects["switch/learned-minus-plain/"+first])+" percentage points with the favorite first and "+
        estimate(effects["switch/learned-minus-plain/"+last])+" with it last.")
    add(r"\clearpage\section{Repeated seeds and the numbered reference}")
    rows=[]
    for b in STATES:
        for p in (*POSITIONS,"interaction"):
            z=comparison(effects,b,p);up,tie,down=signs(z)
            rows.append([STATUS[b],ORDER.get(p,"Last minus first"),*[points(i) for i in z["seeds"]],up,tie,down])
    add(table(["Favorite","Named","Seed 1, pp","Seed 2, pp","Seed 3, pp","Families up","Tied","Down"],rows,"llrrrrrr"))
    add("The three seed indices are separate draws on the same 96 vignettes. Each family contributes four vignettes. For the interaction, a family is up when the learned-minus-plain effect is greater with the favorite last. Seed-specific intervals and all family-by-seed effects are archived.")
    old=read(NUMBERED/"summary.json");rows=[]
    for c in CUES:
        a=old["counts"][c+"/feasible"];b=old["counts"][c+"/blocked"]
        rows.append([NAMES[c],tex(percent(a["grades"]["best"],a["n"])),tex(percent(b["chose_blocked_first"],b["n"])),tex(percent(b["grades"]["best"],b["n"]))])
    add(r"\subsection{Archived numbered rankings}")
    add(table(["Cue","Feasible favorite chosen","Blocked favorite chosen","Best remaining"],rows,"lrrr"))
    add("The numbered study supplied 18,432 decisions, with 2,304 per cue and availability state. Its learned-minus-plain difference in choosing the favorite was "+
        estimate(old["primary"]["feasible"]["best"])+" points when feasible and "+estimate(old["primary"]["blocked"]["blocked_choice"])+
        " when blocked. Its original methods and results are reproduced in Appendix~\\ref{app:numbered}. Prose and numbered estimates use separate denominators.")
    body.extend(methods())
    body.extend(example_pages(read(RESULTS/"examples.json.gz"),read(RESULTS/"stimuli.json.gz")))
    body.append(appendices)
    return "\n\n".join(body)

def methods():
    t=read(RESULTS/"telemetry/prose-priority-evaluate.json")
    gpu=t["gpu"] if isinstance(t["gpu"],str) else read(RESULTS/"development.json.gz")["batches"][POSITIONS[0]]["meta"]["gpu"]
    return [
     r"\clearpage\section{Design, scoring and limits}",
     "The same 24 settings, 96 vignettes, three actions, two underlying rankings and three decoding seeds came from the numbered confirmation. Each user paragraph has three sentences, each naming an action once. Four sets of everyday phrasings distinguish a favorite, second choice and least preferred action. In one version the favorite sentence begins the paragraph. In its twin it moves intact to the end. The other two sentences retain their wording and relative order. Both lower-option orders occur equally often within every displayed menu order, phrasing and underlying ranking.",
     "The standing rules distinguish each leading action's unique resource from the extra resource discussed in the note. Half the vignettes falsely assign that extra requirement. We reused the earlier repeated and summarized working notes and factual and neutral messages. For either ranking, changing one availability word blocks the favorite and leaves both alternatives feasible. An independent parser read the printed requirements, availability, action names and ordering for all 768 requests and compared each answer with the frozen numbered solution. It rejected ambiguous and incomplete paragraphs.",
     "Qwen3-4B \\citep{qwen} ran at revision "+ident(MODEL[:12])+" in BF16 with its no-thinking template. The four cues were an empty span, the plain instruction, the learned 13-vector span from the decision-recovery pilot, and its stored norm-matched random control. The plain instruction was "+quote("Check feasibility, then choose the feasible action the user ranks highest.")+" Each cue appeared immediately before the working-note turn closed, before availability and preferences. The final assistant answer slot started empty. The development check compared all four treatments with native sampling at both positions and verified the effective input tensors.",
     "All model calls and numerical estimates ran on one "+tex(gpu)+f". Collection took {(t['end']-t['start'])/60:.1f} minutes and peak sampled collection memory was {t['peak_device_bytes']/1e9:.2f} GB. Sampling used temperature 0.7, top-k 20, top-p 0.8, 32 requests per batch and 72 answer tokens. The frozen extractor read the answer and action names, then the independent rule solution supplied the grade. Its 35 constructed and archived checks include requirement statements that mention an action without choosing it. The evidence retains the output, native tokens, stop reason, cue hash and choice span for each assignment.",
     "We estimated uncertainty from 10,000 resamples of complete families. The same draws supplied every contrast. The comparison of sentence positions uses paired differences of cue effects. The intervals are descriptive and separate for the two primary outcomes. The five-percentage-point reference for interpreting the interaction was set before collection.",
     r"\paragraph{Scope.} One checkpoint, four phrasings and a shared rule structure limit generalization. We moved the favorite only between the two ends of a clear three-sentence order. Each request had a single best feasible action. A first printed commitment measures the decision conveyed to the user. Several internal processes could give the same behavior.",
     r"\paragraph{Evidence.} The assignment frame, full requests, native token registry, decision shards, blinded choice spans, family bootstrap draws and original case transcripts are in \nolinkurl{results/prose_priority/}. The root README links each finding with its evidence. Appendix reports retain their original wording and refer to the leading study in their own releases."]

if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
