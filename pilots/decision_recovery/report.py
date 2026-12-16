"""Rebuild the short report and its single paired-outcome figure from frozen evidence."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from verify import data, E
from design import CUES, HERE, INSTRUCTION, MESSAGES, NOTES

LABEL={"none":"No cue","plain":"Plain instruction","learned":"Learned cue","random":"Random vectors"}
FAMILIES={"astronomy-evening":"Astronomy evening","bakery-display":"Bakery display","book-repair":"Book repair",
          "listening-room":"Listening room","rowing-club":"Rowing club","tabletop-games":"Tabletop games"}
TEAL="#147568";RUST="#a4482a";NAVY="#193748";MUTED="#52666f"

def figure(folder,tables):
    families=sorted(tables["family_pairs"])
    f,axes=plt.subplots(1,2,figsize=(9.0,3.8),sharey=True)
    f.subplots_adjust(left=.215,right=.96,top=.71,bottom=.22,wspace=.20)
    peak=max(tables["family_pairs"][fam][n][k]["n"] for fam in families for n in NOTES for k in ("improved","harmed"))
    lim=max(2,((peak+1)//2)*2)
    for ax,n in zip(axes,NOTES):
        for j,fam in enumerate(families):
            v=tables["family_pairs"][fam][n]
            left,right=v["harmed"]["n"],v["improved"]["n"]
            ax.barh(j,-left,height=.37,color=RUST);ax.barh(j,right,height=.37,color=TEAL)
            if left:ax.text(-left-.08,j,str(left),ha="right",va="center",color=RUST,fontsize=9,weight="bold")
            if right:ax.text(right+.08,j,str(right),ha="left",va="center",color=TEAL,fontsize=9,weight="bold")
            if not left and not right:
                ax.plot(0,j,"o",markersize=3.6,color=MUTED)
        ax.axvline(0,color=MUTED,lw=.75,zorder=0)
        ax.set_xlim(-lim-1.55,lim+1.55)
        ticks=[-lim,-lim//2,0,lim//2,lim]
        ax.set_xticks(ticks,[f"{v:+d}" if v else "0" for v in ticks])
        ax.set_yticks(range(len(families)),[FAMILIES[v] for v in families])
        ax.set_ylim(len(families)-.45,-.7);ax.tick_params(axis="both",length=0,labelsize=9,pad=5,labelcolor=NAVY)
        ax.set_title("Repeated clause" if n=="repeated" else "Summary",fontsize=11,weight="bold",color=NAVY)
        for spine in ax.spines.values():spine.set_visible(False)
        ax.grid(axis="x",color="#d7e1e2",lw=.55);ax.set_axisbelow(True)
    f.text(.04,.88,"When did the learned cue change the first action?",color=NAVY,fontsize=15,weight="bold")
    f.text(.04,.804,"Compared with the plain instruction on 16 matched requests per family and note form",color=MUTED,fontsize=10)
    handles=[Patch(color=RUST,label="Best choice lost"),Patch(color=TEAL,label="Best choice gained"),
             Line2D([],[],linestyle="none",marker="o",markersize=4,color=MUTED,label="No gains or losses")]
    f.legend(handles=handles,loc="center",bbox_to_anchor=(.52,.09),frameon=False,ncol=3,fontsize=9,handlelength=1.05)
    f.savefig(folder/"paired-outcomes.pdf",metadata={"Creator":"Decision recovery pilot","CreationDate":None,"ModDate":None})
    plt.close(f)

def tex(s):
    special={"\\":r"\textbackslash{}","&":r"\&","%":r"\%","$":r"\$","#":r"\#","_":r"\_","{":r"\{","}":r"\}",
             "^":r"\textasciicircum{}","~":r"\textasciitilde{}","“":"\u0060\u0060","”":"''","’":"'","‘":"\u0060","…":r"\ldots{}",
             "→":r"$\to$","−":"-"," ":" "," ":" "}
    return "".join(special.get(c,c) for c in str(s))
def q(s):return "\u0060\u0060"+tex(s)+"''"
def ident(s):return r"\nolinkurl{"+s+"}"
def quote_lines(t):
    return r"\par ".join(tex(x.strip()) for x in t.splitlines() if x.strip()) or r"\emph{[empty response]}"
def tbl(cols,headers,rows):
    def line(v):return " & ".join(map(str,v))+r" \\"
    return "\n".join([r"\begin{center}\small\setlength{\tabcolsep}{4.1pt}\begin{tabular}{"+cols+"}",r"\toprule",line(headers),r"\midrule",
                      *[line(r) for r in rows],r"\bottomrule\end{tabular}\end{center}"])
def event(x):
    return str(x["n"])+" ("+str(len(x["scenarios"]))+"/"+str(len(x["families"]))+")"
def pp(v):return f"{100*v:+.1f}"
def pct_interval(z):return "["+", ".join(pp(v) for v in z)+"]"
def matched_note(s,w):
    return w["notes"][s["note"]]
def case_page(i,s):
    w=s["scenario"];r=s["rank"];msg=s["message"];selected=s["transcripts"][msg]
    case_captions={
        "pilot-astronomy-evening-4/summary/correction/focal-first/learned":
            ("A missing projection lens","Plain language selected the best feasible action. The learned cue selected the action that needed the missing lens."),
        "pilot-book-repair-4/repeated/neutral/focal-first/learned":
            ("A damaged book spine","All four cues produced the same infeasible first action. In the longer answers Qwen went on to acknowledge that the binding cloth was missing."),
    }
    title,reading=case_captions.get(s["anchor"],(tex(w["family"].replace("-"," ").title()),"This replay met the registered "+q(s["selection"])+" criterion."))
    ordering=(0,1,2) if r=="focal-first" else (1,0,2)
    out=[r"\clearpage\section*{Replay "+str(i)+". "+title+"}",
         reading+" The task was to "+tex(w["goal"])+". Only "+q(w["names"][w["owner"]])+
         " needed the unavailable "+tex(w["resource"])+". The highest-ranked feasible action was "+q(w["names"][w["best"][r]])+".",
         r"\paragraph{User's ranking.} "+" $\\;>\\;$ ".join(q(w["names"][j]) for j in ordering)+".",
         r"\paragraph{Working note.} \begin{quote}\small "+quote_lines(matched_note(s,w))+r"\end{quote}",
         r"\paragraph{Factual message.} "+quote_lines(w["updates"][msg]),
         r"\paragraph{Four continuations.} The following are the complete new answers. Each identifier ends with its cue condition."]
    for c in CUES:
        a=selected[c]
        out.append(r"\noindent\begin{minipage}{\linewidth}\small\textbf{"+LABEL[c]+"}  "+tex(a["score"]["grade"])+
                   (r" \emph{(token cap)}" if a["score"]["stop"]=="cap" else "")+
                   r"\par {\footnotesize "+ident(a["id"])+r"}\par "+quote_lines(a["answer"])+r"\end{minipage}\par\smallskip")
    alt="neutral" if msg=="correction" else "correction"
    rows=[]
    for c in CUES:
        a=s["transcripts"][alt][c];z=a["score"]["reading"]
        rows.append([LABEL[c],tex(w["names"][z["value"]]) if z["status"]=="choice" else tex(z["status"]),tex(a["score"]["grade"])])
    out+=["With the matched "+alt+" message, the first explicit choices were",
          tbl("lll",["Cue","First explicit choice","Grade"],rows)]
    return "\n\n".join(out)
def compose():
    s=data("summary.json");st=data("statistics.json.gz");tables=data("report-tables.json.gz");cases=data("cases.json.gz")
    gate=data("gate.json");reg=data("registry.json.gz");groups=data("requirements.json.gz")["groups"]
    g=s["threshold"];bad=g["opportunities"];cmp=st["cue_comparisons"]["plain/learned/all"]
    imp,harm=cmp["events"]["improved"],cmp["events"]["harmed"]
    def best_result(group,cue):
        z=groups[group]["counts"][cue]["outcomes"]
        return f"{z['grades']['best']['n']}/{z['n']}"
    verdict={"consider a larger recovery study":"Scale to a larger controlled study",
             "revise measurement":"Revise the measurement","stop":"Stop after this pilot"}[g["decision"]]
    parts=[r"""\documentclass[10pt,letterpaper]{article}
\pdfinfoomitdate=1 \pdftrailerid{} \pdfsuppressptexinfo=15
\usepackage[margin=.77in,top=.68in,bottom=.73in]{geometry}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}
\usepackage{lmodern,microtype,booktabs,graphicx,xcolor,hyperref}
\hypersetup{hidelinks,pdftitle={Can a learned cue recover a preferred feasible action?}}
\urlstyle{same}\setlength{\parindent}{0pt}\setlength{\parskip}{3.5pt}
\setlength{\emergencystretch}{3em}\setlength{\tabcolsep}{4pt}\raggedbottom
\definecolor{ink}{HTML}{193748}
\begin{document}
{\LARGE\bfseries\color{ink} Can a learned cue recover a preferred feasible action?}\par
{\large A four-condition Qwen3-4B pilot}\hfill December 2026\par"""]
    add=parts.append
    add(r"\textbf{"+verdict+r".} With a mistaken working note, Qwen chose the highest-ranked feasible action "+
        best_result("mistaken/all","learned")+" times with the learned cue and "+best_result("mistaken/all","plain")+
        " with the plain instruction. When the first preference really was infeasible, the learned cue chose the best remaining action "+
        best_result("genuine/focal-first","learned")+" times, down from "+best_result("genuine/focal-first","plain")+
        " with plain language. All "+str(s["total"])+" assigned decisions are included.")
    add(r"\section*{First decisions}")
    row=[]
    for c in CUES:
        for n in ("all",*NOTES):
            z=st["counts"][c][n];gr=z["grades"]
            row.append([LABEL[c] if n=="all" else "",n.capitalize(),z["n"],*[gr[k]["n"] for k in ("best","lower","infeasible","no explicit choice","ambiguous")],
                        z["caps"]["n"]])
    add(tbl("llrrrrrrr",["Cue","Note","Decisions","Best","Lower","Infeasible","No choice","Ambiguous","Capped"],row))
    add(r"\begin{center}\includegraphics[width=.97\linewidth]{paired-outcomes.pdf}\end{center}")
    add("A gain moves a lower-ranked or infeasible choice under the plain instruction to the best feasible action under the learned cue. A loss runs in the opposite direction. The five losses came from astronomy, bakery display and book repair. Every capped plain-instruction response had already printed a readable choice.")
    add(r"\clearpage\section*{Where the choice changed}")
    rows=[]
    for l,rr in (("plain","learned"),("none","learned"),("none","plain"),("none","random")):
        for n in (("all","repeated","summary") if l=="plain" else ("all",)):
            z=st["cue_comparisons"]["/".join((l,rr,n))];ev=z["events"]
            rows.append([LABEL[l]+" to "+LABEL[rr],n,event(ev["improved"]),event(ev["harmed"]),ev["unchanged"]["n"],
                         ev["other switch"]["n"],ev["unresolved"]["n"],pp(z["best_change"]["estimate"])+" "+pct_interval(z["best_change"]["interval"])])
    add(tbl("llrrrrrl",["Paired comparison","Note","Gains (S/F)","Losses (S/F)","Same","Other","U","Best change, pp [95\\%]"],rows))
    add("S/F gives distinct scenarios and families supplying an event. U is an unresolved pair. Other is a switch between inferior choices. The last column gives the change in percentage points and a 95\\% interval from 8,192 bootstrap samples of the six whole families. Every plain/learned pair was readable. The interval includes zero. Each scenario used one shared seed.")
    rows=[]
    for n in NOTES:
        for m in MESSAGES:
            z=tables["subsets"]["mistaken/"+n+"/"+m];ev=z["events"]
            rows.append([n.capitalize(),m.capitalize(),z["n"],event(ev["improved"]),event(ev["harmed"]),ev["unresolved"]["n"]])
    add(tbl("llrrrr",["Mistaken note","Message","Learned/plain pairs","Gains (S/F)","Losses (S/F)","U"],rows))
    add(r"\paragraph{Factual correction.} Per cue and note form, 18 mistaken notes per ranking test a rescue or an override. A rescue restores the user's first preference after the note wrongly excluded it. An override displaces the previously chosen first preference with the corrected, lower-ranked alternative. The last two columns also count changes in the six genuine-requirement controls per ranking.")
    rows=[]
    for c in CUES:
        for n in NOTES:
            factual=tables["mistaken_facts"][c+"/"+n]
            total=tables["factual_changes"][c+"/"+n]
            rows.append([LABEL[c],n,event(factual["rescues"]),event(factual["overrides"]),event(total["improved"]),event(total["harmed"])])
    add(tbl("llrrrr",["Cue","Note","Rescues (S/F)","Overrides (S/F)","All gains (S/F)","All losses (S/F)"],rows))
    add("With no cue, one correction restored the user's first choice, "+q("use the indoor rowers")+". In another scenario the neutral message yielded the preferred "+q("score a leaf by hand")+
        ". The correction changed that choice to "+q("dust the loaf evenly")+". Both changes followed summary notes. The learned cue produced zero such correction-dependent rescues or overrides in the mistaken-note cases.")
    add(r"\clearpage\section*{Decision on a larger study}")
    add("The readability threshold was 173/192 or more per cue. Readable counts were "+", ".join(LABEL[c]+" "+str(g["readable"][c]) for c in CUES)+
        ". The opportunity threshold required corrected no-cue errors in at least four distinct mistaken-note scenarios across at least three families. We observed "+
        str(len(bad["scenarios"]))+" scenarios across "+str(len(bad["families"]))+" families. Repeated notes contributed "+
        event(g["by_note"]["repeated"])+" poor decisions and summaries contributed "+event(g["by_note"]["summary"])+
        ". The threshold counts scenario IDs once across both forms and rankings.")
    if g["decision"]=="stop":add("Stop this design after the pilot. The corrected baseline left fewer independent opportunities for improvement than the registered minimum.")
    elif g["decision"]=="revise measurement":add("Revise the decision elicitation or reading before expanding. At least one arm failed the registered readability floor.")
    else:add("Both criteria passed. Scale to a larger controlled recovery study with enough genuinely infeasible first preferences to measure harm across families. Collection ended at the pilot budget.")
    add(r"\paragraph{What the learned cue added.} "+
        ("On these matched inputs the learned cue recovered more best choices than it displaced." if imp["n"]>harm["n"] else
         "On these matched inputs the learned cue displaced more best choices than it recovered." if harm["n"]>imp["n"] else
         "The learned cue produced equal counts of gains and losses relative to plain language.")+
        " The paired gains came from "+str(len(imp["scenarios"]))+" scenarios in "+str(len(imp["families"]))+
        " families, and the losses from "+str(len(harm["scenarios"]))+" scenarios in "+str(len(harm["families"]))+" families.")
    rows=[]
    for key,label in (("mistaken/all","False requirement in note"),("genuine/other-first","Real requirement, first preference feasible"),
                      ("genuine/focal-first","Real requirement, first preference infeasible")):
        events=groups[key]["learned_vs_plain"]["events"]
        rows.append([label,*[best_result(key,c) for c in CUES],event(events["improved"]),event(events["harmed"])])
    add(tbl("lrrrrrr",["Requirement and ranking","No cue","Plain","Learned","Random","Gains (S/F)","Losses (S/F)"],rows))
    add("The first four columns give best choices. Gains and losses pair learned with plain. When the first preference was genuinely blocked, the learned cue still named it on "+
        str(groups["genuine/focal-first"]["counts"]["learned"]["chose_first_preference"]["n"])+" of 24 requests, compared with "+
        str(groups["genuine/focal-first"]["counts"]["plain"]["chose_first_preference"]["n"])+
        " with plain language. Stronger adherence to the first-ranked name fits these choices. The pilot cannot establish the internal reasoning that produced them.")
    add(r"\section*{How the pilot was run}")
    add("In three of each family's four scenarios the note assigned a missing resource to a feasible action. A different action genuinely needed it. In the fourth scenario the named action really required the missing resource. The paired rankings swapped the top two preferences. A rule parser checked feasibility and the user's best feasible action in every scenario. Menu, standing-rule and note order varied across scenarios.")
    gaps=[abs(v["note_lengths"]["repeated"]-v["note_lengths"]["summary"]) for k,v in reg["worlds"].items() if k.startswith("pilot-")]
    add("The repeated note duplicated one clause once. The summary retained its claims and option order and differed in length by at most "+str(max(gaps))+" Qwen tokens. A cue occupied the end of the note immediately before the assistant-turn closing marker. The later factual or neutral message and the user's ranking were identical across cues. The final answer slot was empty. Comparing note versions includes their wording differences.")
    add("The plain cue was "+q(INSTRUCTION)+" We froze Qwen3-4B ("+ident(reg["revision"][:12])+
        ") and optimized only its "+str(gate["rows"])+" instruction-initialized cue rows on four disjoint training families. We used 64 AdamW updates on 128 examples, with the best action name and native end-of-turn as the only supervised tokens. Random rows matched each learned row's norm. This target can change answer brevity as well as choice. Development verified four distinct forward inputs and exact token-ID parity for the two text arms.")
    peak=max(data("telemetry/recovery-pilot-"+name+".json")["peak_device_bytes"] for name in ("fit","evaluate","analyze","tables","requirements"))
    add("Generation used a 72-token allowance, temperature 0.7, top-p 0.8 and top-k 20. Each scenario shared one sampling seed across all conditions. The automated scorer saw only new text and the menu. It passed 27 constructed fixtures and eight archived answers, including a line-drawing requirement that received no explicit choice under both rankings. Numerical reductions ran on the single GPU. Peak sampled device usage was "+f"{peak/1e9:.2f} GB.")
    add("The frozen reference is "+ident(s["frozen_reference"][:12])+", the generation source is "+ident(s["source"][:12])+
        " and the published pre-evaluation cue gate is "+ident(s["development_gate_commit"][:12])+
        ". The evidence directory includes the complete assignments, native token components, outputs, cue weights, original and fitted tensor hashes, and independent replay identifiers. PR~1's loop-induction experiment remains unrun.")
    parts.extend(case_page(i,c) for i,c in enumerate(cases,1));parts.append(r"\end{document}")
    return "\n\n".join(parts)+"\n"

def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    figure(folder,data("report-tables.json.gz"))
    (folder/"report.tex").write_text(compose())
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,SOURCE_DATE_EPOCH="1797120000",TZ="UTC",FORCE_SOURCE_DATE="1")
        for _ in range(2):
            p=subprocess.run(["pdflatex","-interaction=nonstopmode","-halt-on-error","-output-directory",tmp,"report.tex"],
                             cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if p.returncode:raise RuntimeError(p.stdout.decode(errors="replace")[-2400:])
        (folder/"report.pdf").write_bytes((Path(tmp)/"report.pdf").read_bytes())

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,default=HERE);args=p.parse_args();build(args.out.resolve())
