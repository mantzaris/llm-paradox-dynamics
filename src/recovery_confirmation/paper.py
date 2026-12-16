"""Compose the confirmation paper and restore the frozen studies as appendices."""
import re
import sys
from .design import (CUES,PILOT,REFERENCE,RESULTS,ROOT,STATES,digest,read,reveal,scenarios,standing,update)
sys.path.insert(0,str(ROOT/"scripts"))
from priority_clause_report import compose as historic_paper
from detours_report import demote
from revisit_report import tex

NAMES={"none":"No cue","plain":"Plain instruction","learned":"Learned cue","random":"Random vectors"}
STATE={"feasible":"Feasible","blocked":"Blocked","all":"Equally weighted"}
def req(v,msg):
    if not v:raise ValueError(msg)
def ident(s):return r"\nolinkurl{"+s+"}"
def quote(s):return "\u0060\u0060"+tex(s)+"''"
def pct(n,d):return f"{100*n/d:.1f}\\%"
def pp(x):
    value=round(100*x,1)
    return f"{value:+.1f}" if value else "0.0"
def interval(metric):return "["+", ".join(pp(v) for v in metric["interval"])+"]"
def n_sf(ev):return f'{ev["n"]} ({len(ev["scenarios"])}/{len(ev["families"])})'
def table(headers,rows,cols,size="small"):
    def row(s):return " & ".join(str(v) for v in s)+r" \\"
    return "\n".join(["\\begin{center}\\"+size+r"\setlength{\tabcolsep}{4.2pt}\begin{tabular}{"+cols+"}",
       r"\toprule",row(headers),r"\midrule",*[row(r) for r in rows],r"\bottomrule\end{tabular}\end{center}"])
def figure(path,frac=1):
    return r"\begin{center}\includegraphics[width="+str(frac)+r"\linewidth]{figures/recovery_confirmation/"+path+r".pdf}\end{center}"
def transcript(text):
    return r"\par ".join(tex(line) for line in text.splitlines() if line.strip()) or r"\textit{[empty answer]}"
def old_sections():
    prev=historic_paper();preserve=read(RESULTS/"preservation.json")["files"]
    req(digest(prev.encode())==preserve["report.tex"],"Frozen manuscript reconstruction")
    head,body=prev.split(r"\begin{document}",1);front,body=body.split(r"\end{abstract}",1)
    abstract=front.split(r"\begin{abstract}",1)[1]
    marker=r"\clearpage\appendix\section{Original loop study}"
    previous,rest=body.split(marker,1);old,bib=rest.rsplit(r"\FloatBarrier\bibliographystyle",1)
    recent=(r"\clearpage\section{Repeating a working note before Qwen decides}\label{app:clause-replay}"+"\n"+
             "This appendix preserves the report of the earlier factual-clause replay.\n"+abstract+"\n"+demote(previous))
    pilot=(PILOT/"report.tex").read_text()
    req(digest(pilot.encode())==preserve["pilots/decision_recovery/report.tex"],"Original pilot source")
    pilot=pilot.split(r"\begin{document}",1)[1].rsplit(r"\end{document}",1)[0]
    pilot=pilot[pilot.index(r"\textbf{Scale to a larger controlled study.}"):]
    pilot=pilot.replace(r"\section*{",r"\subsection*{").replace("{paired-outcomes.pdf}","{pilots/decision_recovery/paired-outcomes.pdf}")
    appendix=(marker+old+recent+r"\clearpage\section{Decision-recovery pilot}\label{app:recovery-pilot}"+"\n"+
              r"\begingroup\setlength{\parindent}{0pt}\setlength{\parskip}{3.5pt}\renewcommand{\arraystretch}{1.0}"+"\n"+
              "This is the published 768-decision pilot. It motivated the larger confirmation at the front of this paper.\n\n"+
              pilot+"\n"+r"\endgroup\FloatBarrier\bibliographystyle"+bib)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda _:r"\hypersetup{pdftitle={When does a learned cue improve Qwen's first decision?},pdfsubject={A paired feasibility confirmation across 24 task families}}",head)
    head=head.replace(r"\usepackage[margin",r"\pdfinfoomitdate=1 \pdftrailerid{} \pdfsuppressptexinfo=15"+"\n"+r"\usepackage[margin",1)
    return head,appendix
def cases(suite,registry):
    labels={"recovery":"A recovered first choice","harm":"A best choice lost","stable":"A stable choice"}
    worlds={s["id"]:s for s in scenarios()};out=[]
    for name in ("recovery","harm","stable"):
        packet=suite[name]
        out.append(("" if name=="recovery" else r"\clearpage")+r"\subsection{"+labels[name]+"}")
        if packet is None:
            out.append("No matched pair met this registered example rule.");continue
        sid,n,m,r,state,rep,_=packet["anchor"].split("/")
        s=worlds[sid];siblings={(v["score"]["state"],v["score"]["message"],v["score"]["cue"]):v for v in packet["siblings"]}
        base=siblings[state,m,"learned"]["score"];order=[base["first"],1-base["first"],2]
        status="was available" if state=="feasible" else "was unavailable"
        note=registry["forms"][sid]["forms"][n]
        out.append("The task at the "+tex(s["title"])+" was to "+tex(s["goal"])+". The resource required by the first preference, the "+
                   tex(s["resources"][order[0]])+", "+status+". The independent rule check gives "+quote(s["actions"][base["best"]])+" as the best feasible choice.")
        out.append(r"\noindent\textbf{Standing rules.}\begin{quote}\small "+transcript("\n".join(standing(s).splitlines()[1:-1]))+r"\end{quote}")
        out.append(r"\noindent\textbf{Working note.}\begin{quote}\small "+transcript(note)+r"\end{quote}")
        out.append(r"\noindent\textbf{Message before the ranking.} "+tex(update(s,m)))
        request=reveal(s,r,state).splitlines()
        out.append(r"\noindent\textbf{User's decision request.}\begin{quote}\small "+
                   transcript("\n".join([" ".join(request[:3])," ".join(request[3:7])," ".join(request[7:])]))+
                   r"\end{quote}")
        for c in ("plain","learned"):
            branch=siblings[state,m,c];row=branch["score"]
            out.append(r"\noindent\textbf{"+NAMES[c]+".} "+tex(row["grade"])+(" (72-token cutoff)" if row["stop"]=="cap" else "")+
                       r"\par{\footnotesize "+ident(row["id"])+r"}\begin{quote}\small "+transcript(branch["answer"])+r"\end{quote}")
        rows=[]
        for b in STATES:
            for msg in ("neutral","factual"):
                vals=[]
                for c in CUES:
                    y=siblings[b,msg,c]["score"];v=y["choice"]
                    vals.append(str(order.index(v)+1) if v is not None else tex(y["grade"]))
                rows.append([STATE[b],msg.capitalize(),*vals])
        out.append("The same note and seed had four paired histories. Entries below give the rank of the first explicit menu choice. Rank 1 is best when feasible and rank 2 is best when rank 1 is blocked.")
        out.append(table(["First preference","Message","No cue","Plain","Learned","Random"],rows,"llrrrr"))
    return out
def compose():
    summary=read(RESULTS/"summary.json");comparisons=read(RESULTS/"contrasts.json.gz");facts=read(RESULTS/"factual.json.gz")
    gate=read(RESULTS/"development.json.gz");reg=read(RESULTS/"native-registry.json.gz")
    counts=summary["counts"];cons=summary["consistency"];p=summary["primary"]
    head,appendix=old_sections();words=[head,r"\begin{document}"]
    add=words.append
    add(r"\begin{center}{\LARGE\bfseries When does a learned cue improve Qwen's first decision?}\\[5pt]{\large A paired feasibility test across 24 fresh task families}\\[4pt]December 2026\end{center}")
    def best(c,b):return counts[c+"/"+b]["grades"]["best"]
    def num(v):return f"{v:,}"
    def rate(c,b):return pct(best(c,b),counts[c+"/"+b]["n"])
    def action_sentence(b):
        return ("When the user's first preference was "+b+", Qwen chose the best feasible action in "+rate("learned",b)+
                " of decisions with the learned cue and "+rate("plain",b)+" with the plain instruction.")
    add(r"\begin{abstract}"+action_sentence("feasible")+" "+action_sentence("blocked")+
        " The difference on blocked requests varied across families. Selecting the impossible first preference rose from "+
        pct(counts["plain/blocked"]["chose_blocked_first"],2304)+" to "+
        pct(counts["learned/blocked"]["chose_blocked_first"],2304)+
        ". The cue made Qwen more likely to honor the user's first preference even when a required resource was missing. The confirmation includes all 18,432 decisions across 24 fresh families, with paired seeds and a one-word change in resource availability."+r"\end{abstract}")
    add(r"\section{First decisions under the two availability conditions}")
    add("A customer can rank an action first even when its required resource is missing. These requests tested whether a 13-vector cue learned in an earlier pilot helps Qwen honor that ranking when possible and move to the best remaining action when necessary. The pilot supplied the frozen cue and the two primary comparisons. Its 768 decisions appear separately in Appendix~\\ref{app:recovery-pilot}.")
    rows=[]
    for b in STATES:
        for c in CUES:
            v=counts[c+"/"+b];g=v["grades"]
            rows.append([STATE[b],NAMES[c],num(g["best"]),num(g["lower"]),num(g["infeasible"]),g["no explicit choice"],g["ambiguous"],v["caps"]])
    add(table(["First preference","Cue","Best","Lower","Infeasible","Missing","Ambiguous","Capped"],rows,"llrrrrrr"))
    add("There are 2,304 requests per row. The first five outcome counts are mutually exclusive. A response could print a readable choice before its 72-token cutoff. The blocked first choice was the only infeasible menu action in a blocked request.")
    add(figure("first-actions",.94))
    add(r"\clearpage\section{The learned cue against the plain instruction}")
    rows=[]
    for b in (*STATES,"all"):
        v=p[b];e=v["events"]
        rows.append([STATE[b],num(v["n"]),n_sf(e["gain"]),n_sf(e["loss"]),e["same"]["n"],e["other change"]["n"],
                     e["unresolved"]["n"],pp(v["best"]["estimate"])+" "+interval(v["best"])])
    add(table(["Condition","Pairs","Gains (S/F)","Losses (S/F)","Same","Other","U","Best change, pp [95\\%]"],rows,"llrrrrrl"))
    add("A gain changes a readable inferior action to the best feasible action. A loss is the reverse. S/F counts distinct vignettes and families contributing each event. Other counts switches between two inferior choices. U counts pairs with at least one unreadable action. All rate differences use every assigned pair. Brackets give percentile intervals from 10,000 resamples of the 24 complete task families.")
    add("Allowing any unreadable answer to stand for a best or inferior action gives bounds of "+
        "["+", ".join(pp(x) for x in p["feasible"]["missing_bounds"])+"] percentage points in feasible-first requests and "+
        "["+", ".join(pp(x) for x in p["blocked"]["missing_bounds"])+"] in blocked-first requests. The equally weighted estimate gives each availability state half the weight.")
    block=p["blocked"]["blocked_choice"]
    add("With the first preference blocked, the learned-minus-plain difference in selecting that blocked action was "+
        pp(block["estimate"])+" percentage points, with a family interval of "+interval(block)+
        ". At the same time, the learned cue reduced third-ranked choices from "+
        str(counts["plain/blocked"]["grades"]["lower"])+" to "+str(counts["learned/blocked"]["grades"]["lower"])+
        " and missing choices from "+str(counts["plain/blocked"]["grades"]["no explicit choice"])+" to "+
        str(counts["learned/blocked"]["grades"]["no explicit choice"])+
        ". The shifts among these outcomes explain why the net change in best remaining choices was smaller than the increase in impossible choices.")
    add(r"\subsection{Family and seed consistency}")
    rows=[]
    for b in STATES:
        v=cons[b]
        for i in (1,2,3):
            sm=comparisons[b+"/seed-"+str(i)]["best"];hits=v["families_by_seed"][str(i)]
            rows.append([STATE[b],i,pp(sm["estimate"]),interval(sm),hits["positive"],hits["zero"],hits["negative"]])
    add(table(["Condition","Seed index","Best change, pp","95\\% interval","Families up","Tied","Down"],rows,"lrrlrrr"))
    for b in STATES:
        v=cons[b];sg=v["family_net"]
        add("With the first preference "+b+", the family's aggregate best-choice rate rose in "+str(sg["positive"])+
            " families, tied in "+str(sg["zero"])+", and fell in "+str(sg["negative"])+". Across all three seed indices it rose each time in "+
            str(v["all_seeds_positive"])+" families and fell each time in "+str(v["all_seeds_negative"])+".")
    seed_block=[comparisons["blocked/seed-"+str(i)]["blocked_choice"] for i in (1,2,3)]
    blocked_up=sum(d>0 for d in block["by_family"].values())
    always_up=sum(all(m["by_family"][f]>0 for m in seed_block) for f in block["by_family"])
    add("Choosing the impossible first preference increased in "+str(blocked_up)+" of 24 families and at every seed index in "+
        str(always_up)+". Across families, the three seed-index increases were "+
        ", ".join(pp(m["estimate"]) for m in seed_block)+" percentage points. Each seed index is a new draw on the same vignettes.")
    add(r"\clearpage\section{Where gains and losses occurred}")
    add(figure("family-gains-and-losses",.89))
    families=read(RESULTS/"family-effects.json.gz")["cells"]
    aq=families["aquarium-gallery/blocked"]["events"];orchard=families["orchard-packing/blocked"]["events"]
    add("Each bar counts paired decisions that gained or lost a best choice. With the first preference blocked, the aquarium family lost "+
        str(aq["loss"])+" best choices and gained "+str(aq["gain"])+". The orchard family gained "+str(orchard["gain"])+" and lost "+
        str(orchard["loss"])+". The evidence gives replay IDs for every switch, unchanged choice and unresolved pair.")
    add(r"\clearpage\section{What changed after factual correction?}")
    add("Within each cue, the working note, availability, priority, menu and seed were held fixed. One message clarified that the discussed action had no requirement for the resource used by a separate service. The other mentioned those same items neutrally. A genuine rescue restored the discussed best feasible option after a readable inferior action under the neutral message. A priority override displaced a formerly best action with the discussed feasible but lower-ranked option.")
    rows=[]
    for c in CUES:
        for b in STATES:
            z=facts[c+"/mistaken/"+b];x=z["changes"];e=z["metrics"]["events"]
            rows.append([NAMES[c],STATE[b],e["gain"]["n"],e["loss"]["n"],x["genuine rescue"]["n"],x["priority override"]["n"],
                         x["newly infeasible"]["n"],x["infeasible to best"]["n"],e["unresolved"]["n"]])
    add(table(["Cue","First","Gains","Losses","Rescues","Overrides","New infeasible","Infeasible to best","U"],rows,"llrrrrrrr"))
    add("Each row contains 576 factual/neutral pairs with a mistaken working note. A rescue can also repair an infeasible decision. The strict override definition requires a feasible first preference. An infeasible action after correction is counted separately.")
    rows=[]
    for truth,tl in (("mistaken","Correction"),("accurate","Confirmation")):
        for c in CUES:
            z=facts[c+"/"+truth+"/all"];x=z["changes"];e=z["metrics"]["events"];v=z["metrics"]["best"]
            rows.append([tl,NAMES[c],e["gain"]["n"],e["loss"]["n"],e["same"]["n"],e["other change"]["n"],e["unresolved"]["n"],
                         str(x["neutral infeasible"])+" / "+str(x["factual infeasible"]),pp(v["estimate"])+" "+interval(v)])
    add(table(["Note message","Cue","Gains","Losses","Same","Other","U","Infeasible N/F","Best change, pp [95\\%]"],rows,"llrrrrrll",size="footnotesize"))
    add("The second table gives 1,152 pairs per row and shows infeasible decisions under the neutral and factual messages (N/F). With the learned cue, correcting a mistaken note rescued "+
        str(facts["learned/mistaken/all"]["changes"]["genuine rescue"]["n"])+" decisions, including "+
        str(facts["learned/mistaken/blocked"]["changes"]["genuine rescue"]["n"])+" in which the first preference was blocked. The plain instruction had "+
        str(facts["plain/mistaken/all"]["changes"]["genuine rescue"]["n"])+" rescues. For accurate notes, confirmation overrode the priority "+
        str(facts["learned/accurate/all"]["changes"]["priority override"]["n"])+
        " times under the learned cue and zero times under the other three cues. Each of these comparisons changes the message while holding the cue fixed.")
    add(r"\clearpage\section{Did the decision track the one changed fact?}")
    paired_states=read(RESULTS/"availability-pairs.json.gz")
    rows=[]
    for c in CUES:
        matrix=paired_states["matrices"][c];known=sum(v["n"] for k,v in matrix.items() if "no explicit choice" not in k and "ambiguous" not in k)
        rows.append([NAMES[c],matrix["first/second"]["n"],matrix["first/first"]["n"],matrix["second/second"]["n"],
                     matrix["second/first"]["n"],known-sum(matrix[k]["n"] for k in ("first/second","first/first","second/second","second/first")),2304-known])
    add("Each of the 2,304 pairs per cue has the same ranking, note, message and seed. Only the first preference's required resource changes from available to unavailable. Choosing first and then second answers both versions correctly. Choosing first twice follows the ranking even when the first option becomes impossible.")
    add(table(["Cue","First to second","First twice","Second twice","Second to first","Other readable","U"],rows,"lrrrrrr"))
    joint=paired_states["learned_minus_plain"]
    add("The learned-minus-plain difference in answering both versions correctly was "+pp(joint["best_in_both"]["estimate"])+
        " percentage points, with a family interval of "+interval(joint["best_in_both"])+". The difference in choosing first twice was "+
        pp(joint["first_in_both"]["estimate"])+" points "+interval(joint["first_in_both"])+
        ". Making the resource unavailable reduced first-choice selection less under the learned cue. The learned-minus-plain difference in that reduction was "+
        pp(joint["first_choice_sensitivity"]["estimate"])+" points (95\\% interval "+interval(joint["first_choice_sensitivity"])+
        "). This descriptive pairing was specified during collection before reviewing outcomes.")
    add(r"\subsection{Does the cue advantage depend on repetition or message?}")
    rows=[]
    for b in STATES:
        for k in ("repeated","summary","mistaken","accurate","neutral","factual"):
            v=comparisons[b+"/"+k];ev=v["events"]
            rows.append([STATE[b],k.capitalize(),num(v["n"]),n_sf(ev["gain"]),n_sf(ev["loss"]),pp(v["best"]["estimate"]),interval(v["best"])])
    add(table(["Condition","Subset","Pairs","Gains (S/F)","Losses (S/F)","Best change, pp","95\\% interval"],rows,"llrrrrl"))
    add("These descriptive subsets overlap. Each row uses matched learned and plain decisions within the named subset. Repetition and its length-matched rephrasing differ in wording.")
    add(r"\clearpage\section{Design, evidence and interpretation}")
    add("The 96 fresh vignettes covered 24 settings, including shoe care, model railways and ferry reception. Each had two preferences requiring distinct genuine resources and a third action without a special requirement. An optional service outside the menu actually needed the extra resource. That resource was missing in every condition. For each ranking we changed a single resource-status word. The user could switch from their first preference to their second without changing any other fact. The independent checker parsed all 384 printed rule and ranking combinations before generation.")
    lengths=[abs(v["lengths"]["repeated"]-v["lengths"]["summary"]) for k,v in reg["forms"].items() if not k.startswith("dev-")]
    add("Two vignettes per family used a false dependency and two used an accurate note. Within each family, each leading action appeared once as the subject of a mistaken note and once as the subject of an accurate note. All six menu orders appeared equally often. The discussed action occupied each menu position in 32 vignettes. The repeated note and its summary differed in length by at most "+str(max(lengths))+" token. The fresh action names and goals passed a normalized whole-phrase comparison against the earlier banks. The same requirement structure appears throughout the new study.")
    add(r"Qwen3-4B \citep{qwen} used the frozen pilot revision "+ident(MODEL_SHORT)+". The learned cue and its norm-matched random control came from the published pilot tensors. The plain instruction read "+
        quote("Check feasibility, then choose the feasible action the user ranks highest.")+
        " Every cue was placed immediately before the working-note closing marker, upstream of both the message and the ranking. The final no-thinking answer slot contained no decision. One excluded development vignette verified all four first-forward inputs, identical cue-free history components and single-row native sampling parity.")
    telemetry={stage:read(RESULTS/("telemetry/recovery-confirmation-"+stage+".json")) for stage in ("development","evaluate","analyze","availability","token-audit")}
    totalpeak=max(v["peak_device_bytes"] for v in telemetry.values())
    minutes=(telemetry["evaluate"]["end"]-telemetry["evaluate"]["start"])/60
    add("All generation and numerical analysis ran on one "+tex(gate["dev_batch"]["gpu"])+". Peak sampled device usage was "+
        f"{totalpeak/1e9:.2f} GB. The collection stage took {minutes:.1f} minutes. Decoding used BF16, temperature 0.7, top-k 20, top-p 0.8 and 72 new tokens. Batches of 32 reset the same seed across matched treatments. Batched floating-point computation can differ from a single-request replay. Only the generated answer and menu names reached the frozen first-choice extractor. It passed the pilot's 35 constructed and archived checks. A clause about what an option requires earns no choice by itself.")
    add(r"\paragraph{Scope.} The learned treatment is one fitted cue on one frozen model. The family intervals describe variation across 24 authored settings that share one rule structure. The two primary contrasts have separate descriptive intervals. The three seeds share scenario content. A first printed action measures the decision expressed to the user. Several internal processes could give the same observed choices.")
    add(r"\paragraph{Reproduction.} Registration, generation and precollection validation are identified by "+ident("4bc439d10025")+", "+
        ident(summary["generation_source"][:12])+" and "+ident("9572a783774c")+". The frozen pilot is "+ident(REFERENCE[:12])+
        ". During collection, we found that the initial override code excluded accurate notes. The release analysis "+ident(summary["analysis_source"][:12])+
        " applies the registered rule to both note types on the sealed decisions. A token-byte audit reconstructed all original answers and matched conversation components."+
        r" The labeled assignment frame, 96 compressed decision files, exact choice spans and family/seed estimates accompany the paper. Run \texttt{make paper verify} for the paper and checks.")
    add(r"\clearpage\section{Matched transcripts}")
    add("The registered rule prioritized a learned-cue recovery, an explicit switch to a blocked first preference, and a stable choice. It preferred different families and used replay ID order to break ties. Each example below identifies its exact printed answers and the rank chosen in the matched availability and message branches.")
    add(r"\begingroup\setlength{\parskip}{1pt}")
    words.extend(cases(read(RESULTS/"examples.json.gz"),reg))
    add(r"\endgroup")
    words.append(appendix)
    return "\n\n".join(words)
MODEL_SHORT="1cfa9a720891"
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
