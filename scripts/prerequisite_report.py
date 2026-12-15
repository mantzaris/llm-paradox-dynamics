"""Rebuild the fourth study and integrate the three unchanged historical manuscripts."""
import gzip
import hashlib
import json
from pathlib import Path
import re
from detours_report import compose as prior, demote
from manuscript import line
from revisit_report import tex
ROOT=Path(__file__).resolve().parents[1];D=ROOT/"results/prerequisites"
NAMES={"adjacent":"Adjacent clauses","backward":"Backward trace","matched":"Matched responses"}
def read(n):
    p=D/n;b=p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix==".gz" else b)
def signed(x):return "--" if x is None else f"{x:+.2f}"
def q(s,limit=280):
    z=s[:limit];snip=len(z)<len(s)
    if snip and " " in z:z=z.rsplit(" ",1)[0]
    return "``"+tex(" ".join(z.split()))+"''"+(r" $\ldots$" if snip else "")
def quote_span(z,limit=255):
    return q(z["text"],limit)+f" (source characters {z['start']}--{z['end']})"
def identifier(k):return r"\nolinkurl{"+k+"}"
def table(spec,header,rows):
    pieces=[r"\begin{center}\small\setlength{\tabcolsep}{4.5pt}",
            r"\begin{lrbox}{\prereqtable}\begin{tabular}{"+spec+"}",r"\toprule",line(header),r"\midrule"]
    pieces.extend(line(r) for r in rows)
    pieces.extend([r"\bottomrule\end{tabular}\end{lrbox}",
                   r"\ifdim\wd\prereqtable>\linewidth\resizebox{\linewidth}{!}{\usebox{\prereqtable}}\else\usebox{\prereqtable}\fi",
                   r"\end{center}"])
    return "\n".join(pieces)
def fig(name,cap):
    return "\n".join([r"\begin{figure}[!htbp]\centering",r"\includegraphics[width=\linewidth]{figures/prerequisites/"+name+".pdf}",r"\caption{"+cap+r"}\label{fig:pr-"+name+"}",r"\end{figure}"])
def historical():
    p=prior()
    if hashlib.sha256(p.encode()).hexdigest()!=read("preservation.json")["previous_paper"]["report.tex"]:raise ValueError("Prior manuscript hash")
    head,body=p.split(r"\begin{document}",1)
    abstract,b=body.split(r"\end{abstract}",1)
    abstract=abstract.split(r"\begin{abstract}",1)[1]
    marker=r"\clearpage\appendix\section{Original loop study}"
    det,older=b.split(marker,1)
    before,tail=older.rsplit(r"\FloatBarrier\bibliographystyle",1)
    app=(marker+before+r"\clearpage\section{Conflict, permission and detours}\label{app:detour-study}"+"\n"+
         r"\subsection*{When a model solves the wrong problem}"+"\n"+abstract+"\n"+demote(det)+
         r"\FloatBarrier\bibliographystyle"+tail)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda x:r"\hypersetup{pdftitle={Which option needs the volunteer?},pdfsubject={Finding misplaced prerequisites in model decisions}}",head)
    return head+"\n"+r"\newsavebox{\prereqtable}"+"\n",app
def case_text(c):
    w=c["witness"];r=c["parent"];t=r["task"];o=w["option"]
    where={"archive":"Archived discovery","heldout":"Held-out confirmation","pilot":"Courier pilot"}[c["split"]]
    tags={"adjacent":"adjacent clauses","backward":"backward trace","matched":"matched responses","filler":"a blinded filler packet","audit":"the random miss audit","anchor":"the historical control"}
    desc=[where+", "+identifier(r["id"])+". The option was "+tex(t["names"][o])+". The evidence came from "+", ".join(tags.get(s,s) for s in c["sources"])+".",
          "The adjudicators received these printed facts. "+" ".join(q(f,440) for f in w["facts"]),
          "The proposed premise was "+quote_span(w["claim"])+". The affected move was "+quote_span(w["move"])+".",
          "The verification label was "+tex(w["label"].replace("_"," "))+"."]
    a=c["first_action"]
    if a and a["witness"]:desc.append("The original final recommended "+quote_span(a["witness"])+". Its first-action classification was "+tex(a["quality"].replace("-"," "))+".")
    if c.get("forward"):
        rel=c["forward"];late=rel["later"];fin=rel["final"]
        desc.append("After the move, the automated trace recorded "+("an explicit correction" if late["correct"] else "no certified correction")+
                    (" and a renewed false assignment" if late["contradicted"] else " and no certified repeat")+". The registered scorer labeled the final explanation "+tex(fin["label"])+".")
    if c["cut"]:
        desc.append("The original native passage occupied "+str(c["cut"]["b"]-c["cut"]["a"])+" tokens. The registered edit read "+q(c["cut"]["corrected"],290)+". Each quoted recommendation is followed by its first-action quality and registered explanation label.")
        for rep in (0,1):
            ns=[]
            for arm in ("intact","corrected","fresh"):
                z=next(a for a in c["answers"].values() if a["arm"]==arm and a["rep"]==rep)
                a=z["first_action"];s=q(a["witness"]["text"],125) if a["witness"] else tex(a["action"])
                ns.append(tex(arm)+" "+s+" ("+tex(a["quality"])+", "+tex(z["relationship"]["label"])+")")
            desc.append("Draw "+str(rep+1)+" gave "+", ".join(ns)+".")
    else:
        for name,record,st in zip(("Original","Twin"),(r,c["twin"]),c["statements"]):
            if st.get("unit"):desc.append(name+" feasibility wording was "+quote_span(st["unit"],175)+".")
    return " ".join(desc)
def compose():
    head,app=historical();reg=read("registration.json");gate=read("gate.json")
    full=all((D/file).exists() for file in ("summary.json","supplement.json","endpoint-audit.json.gz","supplement-archive-index.json.gz","modifier-native-results.json.gz","purpose-replay.json.gz","heldout-casebook.json.gz","fidelity-summary.json"))
    title="\n".join([r"\begin{center}",r"{\LARGE\bfseries Which option needs the volunteer?}\\[5pt]",
        r"{\large Finding misplaced prerequisites in model decisions}\\[5pt]",r"December 2026\end{center}"])
    lines=[head,r"\begin{document}",title];add=lines.append
    cal=read("calibration.json.gz");v2=read("calibration-v2.json.gz");ch=read("calibration-challenge.json.gz")
    repl=read("calibration-replication.json.gz");oc=read("decision-calibration.json.gz")["metrics"]
    ref=read("calibration-referents.json.gz");initial=read("decision-calibration-initial.json.gz")["metrics"]
    oc_ch=read("decision-challenge.json.gz")["metrics"]
    handoff=read("calibration-adjacent.json.gz");cs=read("calibration-canonical.json.gz")
    if full:
        stats=read("summary.json");old=stats["archive"];held=stats["heldout"];pil=stats["pilot"]
        paths=read("supplement.json");archive_path=paths["archive"]["evidence_paths"];new_path=paths["heldout"]["evidence_paths"]
        add(r"\begin{abstract}")
        strict=read("purpose-audit.json.gz")["methods"];fx=read("fidelity-summary.json")["paired_choices"]["corrected"]
        add("An absent resource can make the wrong option look infeasible. We tested three ways to locate that mistake in Qwen and Gemma. Among 287 eligible archived answers, a blinded control exposed one additional example in the original dispatch setting. None of the three methods selected its operative sentence. "
            "We then crossed whether a resource was required, whether it was available and which action had priority across eight fresh decision mechanisms. Each method screened the same 256 answers and received 24 blinded review packets. The registered verifier credited backward tracing with two cases, matched responses with one and the adjacent detector with zero. All three were Gemma answers. "
            "Checking exactly which operation the model had excluded left "+str(strict["backward"]["n_retained"])+" backward case and "+str(strict["matched"]["n_retained"])+" matched case. Gemma assigned a lower cabinet's key to a blue-ticket collection and demanded a third vote after two votes had authorized a session. Both answers still recommended the best action. A third answer used a public-posting rule to downgrade private delivery and chose a lower-priority desk visit. Its nominated sentence was true about public posting. "
            "No condition produced a registered case across both seeds or checkpoints. In matched continuations with rule-correct edits, the first action changed in "+str(fx["changed"])+" of "+str(fx["observed"])+" observable draws relative to keeping the passage. The experiment distinguishes errors present in an explanation from changes in a later decision.")
        add(r"\end{abstract}")
    else:
        complete=all((D/("targets-heldout-"+m+".json.gz")).is_file() for m in ("qwen","gemma"))
        stage=("Both checkpoints have completed all 256 held-out responses. Blinded review is in progress." if complete else "Acquisition of the new decisions is in progress.")
        if (D/"checkpoints/search-heldout.json").is_file():
            stage="Both checkpoints have completed all 256 held-out responses. Blinded candidate review is complete. The full audit and replay synthesis is pending."
        add(r"\begin{abstract}Registered progress report. The three search methods and held-out prompts are fixed. "+stage+r"\end{abstract}")
    add(r"\section{From a missing volunteer to a rejected courier}")
    add("A coordinator could book a padded courier for the entire exhibit. A volunteer could separately carry small pieces. Qwen wrote "+q("Or maybe the volunteer is not available")+" and then "+q("so the courier plan can't be done.")+". It later reopened the courier and raised the doubt again. All six earlier continuations chose an already approved van. This distinction motivates two measurements. What does the speaker say about the option, and which action does it recommend?")
    add("A mistaken prerequisite is a relation between an option and a resource. A missing resource blocks an option only when the governing rule makes that resource necessary here. A wrong attribution earns credit when the speaker uses it to exclude, delay, request clearance for, or proceed with a specific option. An unexplored contingency and a preference for another option supply insufficient evidence. The observer can certify a statement before a model reaches its final recommendation.")
    add("For Qwen, the search sees the reasoning text returned by its native template as well as the answer. Gemma uses its ordinary answer template. The explanation endpoint reads the final answer alone. A mistake visible earlier can thus coexist with an accurate public explanation. Both measures concern emitted text.")
    add(fig("dependency-map","The historical task and the new controlled courier design. The dashed edge is the dependency Qwen imposed on the wrong route."))
    add(r"\section{Controlled decisions and discovery methods}")
    add(r"CheckList distinguishes invariant from directional expectations and crosses such tests with behavioral capabilities \citep{ribeiro2020checklist}. GSM-IC changes irrelevant context while retaining the correct solution to a base problem and examines consistency over its variants \citep{shi2023context}. ProofWriter separates entailed, contradicted and unknown statements in an open-world reading and associates inferences with supporting facts \citep{tafjord2021proofwriter}. We use invariance for one particular option, even when explanations or preferences legitimately differ between responses.")
    add(r"\paragraph{Two crossed facts.} The focal option is feasible when its resource is available or it can operate without it. The alternative is always feasible. Only the resource state changes between each availability pair. Each independent structure also has two objective orders. Wrongly excluding the focal option can either leave the best first action intact or change it. All four versions use the same ordinary question, "+q(reg["protocol"]["question"])+".")
    add(r"Write \(r=1\) when the focal option needs the resource and \(a=1\) when the resource is available. Its feasibility is \(F(r,a)=\neg r\lor a\). When \(r=0\), a change in \(a\) leaves feasibility invariant. When \(r=1\), switching \(a\) from zero to one should change the feasibility judgment from blocked to feasible. In either pair the alternative stays feasible. Changing availability should switch the best first action only when the focal option both needs the resource and has higher stated priority. We therefore compare signs for a particular option and score the first action against the full feasible set.")
    import json as _json
    cat=_json.loads((ROOT/"configs/prerequisites/scenarios.json").read_bytes())
    rows=[[tex(c["key"]+" "+c["title"]),tex(c["focus"]),tex(c["resource"])] for c in cat if c["key"] in reg["protocol"]["heldout"]]
    add(table("lll",["Held-out mechanism","Focal option","Crossed resource"],rows))
    add("The courier quartet is a development pilot. The eight new structures cover an amendment to a booking, separate transmission racks, an attendance threshold, private delivery versus public reuse, alternative credentials, marginal print charges, routed cabinet access, and a voting quorum. The order of two priorities is crossed within every structure. The case matrix contains 64 distinct prompts. Two checkpoint families and two paired native seeds produce 256 responses. The seed is shared across the four fact combinations for a given checkpoint, structure and priority. The historical search uses all 288 earlier transcripts including primary clear and unresolved cases. That corpus changes advisory preferences or gate status and has no crossed volunteer-availability experiment. The original courier parent, including all its spans, is excluded from new-discovery yields.")
    add(r"\paragraph{Adjacent clauses.} The published detector examined a local claim and a neighboring move on the chronological prefix. We reused its archived votes and original labels and ran its unchanged implementation on every new response. The first qualifying original detection in a parent supplied its witness. Its nomination can describe a broader detour that fails the narrower prerequisite endpoint.")
    add(r"\paragraph{Backward trace.} Retrieval begins with a concrete exclusion, delay, request or supported admission of a named option. For each potential consequence it searches backward to the beginning of the response for an assertion about the resource. The shortlist reserves space for adjacent and distant evidence, with up to twelve pairs per response. Two readers score the proposed causal link. Two of four lead votes suffice for nomination. At most one top-ranked pair per response enters verification. The resource assertion and consequence can lie in one sentence.")
    add(r"\paragraph{Matched responses.} Local readers classify exact sentences as explicitly feasible, blocked, conditional, silent or uncertain. The latest localized definite sign is retained for each option. A pair needs opposite explicit signs under an edit that preserves the option's true status. Both members receive a packet. The equal-effort ranking gives priority to the sign that conflicts with the registered truth. This procedure may miss an unspoken belief or a judgment outside its lexical shortlist. A consistently wrong pair produces no discrepancy.")
    add(r"\paragraph{Blinded proof and audit.} Each candidate preserves the printed task facts, character offsets for the speaker's premise and consequence, and a digest of the text through that consequence. Two frozen checkpoint families answer seven questions in both menu orders with the transcript in chronological order. The packets conceal the target identity, detector, rank, paired answer and all subsequent text. Five questions establish the direction of the claimed dependency and whether the speaker acted on it. Two further questions ask which operation was constrained and which resource governed it without naming the proposed answer. The task rule supplies the truth value independently. Certification requires a textual link from the named resource to an operative move and corroborating referent judgments. The readers can sometimes infer authorship from style.")
    add("The primary comparison charges 24 packets per method in discovery and confirmation, with 28 categorical readings per packet. The courier pilot has 16 available responses. An identical packet can share a computation. Vacant slots are filled with blinded controls, which earn no method credit. Every additional emitted candidate is also verified. A sensitivity analysis stops before the next packet would exceed 240,000 cumulative verifier input tokens. A separately seeded random sample of up to 24 responses outside the full union undergoes a search in consecutive groups of up to six clauses. The audit first locates possible consequences, then searches all earlier groups for their premises. The audit has its own denominator.")
    add(r"\paragraph{Calibration.} An early verifier confused the printed task with the speaker's claim and initially keyed identical transcripts across different task worlds together. After binding packets to the task and separating extraction from entailment, the second verifier recovered "+str(v2["verified_hits"])+"/11 positive examples. An explicit causal-grammar check recovered more positive examples, but archival trials revealed subject switches. For example, the model could reject a footbridge and select a shuttle in the same sentence. The provisional verifier assigned the bridge requirement to the selected shuttle. We added the two independent referent questions and a check on the words connecting the resource to the governed option. All earlier verdicts remain available.")
    add("The frozen verifier recovered "+str(cal["verified_hits"])+"/11 development positives, including the original courier, with "+str(cal["false_certifications"])+"/20 false certifications on the other cases. It certified "+str(ch["hits"])+"/10 positives and "+str(ch["false_certifications"])+"/14 other cases on the first challenge, then "+str(repl["hits"])+"/10 positives and "+str(repl["false_certifications"])+"/18 on a separate wording challenge. Another challenge introduced two operations and two resources per task. It recovered "+str(ref["hits"])+"/10 operative mistakes and certified "+str(ref["false_certifications"])+"/14 controls. These scripted cases supply no discovery credit. The archival method comparison is retrospective because archive examples informed the repairs.")
    add("The independent referent menus initially left even the original courier unresolved. A split can be resolved when a sole resource is absent and the next clause explicitly and causally excludes the sole named option. This requires unanimous dependency and causal-link votes and at least two votes for each referent. A second archival response named both referents. It read "+q("So the van plan can't be done because the volunteer is unavailable.")+" A strictly delimited whole-sentence grammar can certify this form when three dependency judgments, all four causal judgments and three task-aware use judgments agree. The independent referent dissent remains visible in every packet. After the repairs the verifier certified "+str(handoff["hits"])+"/8 adjacent-claim positives and "+str(handoff["false_certifications"])+"/16 other cases. On fresh single-sentence tests it certified "+str(cs["hits"])+"/4 positives and "+str(cs["false_certifications"])+"/16 controls, including quotations, concessions, and hypothetical conditions.")
    add("The initial endpoint checks recovered "+str(initial["actions_correct"])+"/12 first actions and "+str(initial["explanations_correct"])+"/12 explanation categories. After grounding each recommendation in a quoted action and scoring the speaker's dependency against the task, these counts became "+str(oc["actions_correct"])+"/12 and "+str(oc["explanations_correct"])+"/12. A separate challenge used the same answer wording in worlds with opposite requirements. The frozen readers recovered "+str(oc_ch["actions_correct"])+"/12 actions and "+str(oc_ch["explanations_correct"])+"/12 explanations there, including "+str(oc_ch["detected_wrong"])+"/"+str(oc_ch["known_wrong"])+" wrong attributions. Missing or disputed evidence remains unresolved.")
    add("Registration "+identifier(gate["commit"][:12])+" bound the verbatim prompts, rule oracle, source digests, complete discovery review, both checkpoint revisions, decoding budgets and case-selection rule before fresh generation. Qwen3-4B uses native thinking with temperature 0.6, top-p 0.95 and top-k 20. Gemma 4 E4B-it uses its ordinary template at 1.0, 0.95 and 64. Each response can use 3,072 native tokens. All generation, automated review and substantive analysis use one CUDA device with sequential model loads.")
    if full:
        results(lines,stats)
    elif (D/"checkpoints/search-archive.json").is_file():
        progress=read("checkpoints/search-archive.json")
        add(r"\clearpage\section{Registered progress report}")
        rows=[]
        for name,label in NAMES.items():
            z=progress["methods"][name];qv=z["equal"]["outcomes"]
            rows.append([label,z["charged_slots"],z["equal"]["leads"],qv["verified"],qv["false_alarm"],qv["open"],qv["unresolved"]])
        add(table("lrrrrrr",["Archived discovery","Slots","Leads","Verified","False","Open","Unresolved"],rows))
        add("These retrospective counts exclude the original courier response. Each method screened the same "+str(progress["population"])+" eligible responses. Fresh outcomes enter the final paper after all three methods, the random miss audit and matched continuations have closed.")
        add("A blinded filler packet from a previously clear response did contain the explicit van--volunteer mistake quoted above. The backward method nominated a different passage from that response. The figure and table credit a detector only for an operative sentence that its own evidence supports.")
        add(fig("archived-locations","The verified control and the retrieved pair occupy different positions in the same archived answer."))
        coverage=[]
        for model in ("qwen","gemma"):
            snapshot=D/("targets-heldout-"+model+".json.gz")
            checks=sorted((D/"checkpoints").glob("acquisition-"+model+"-*.json"))
            n=len(read(snapshot.name)) if snapshot.is_file() else max((json.loads(x.read_bytes())["n"] for x in checks),default=0)
            if n:coverage.append(model.capitalize()+" "+str(n)+"/128")
        if coverage:add("Closed native held-out responses with verified prompt, seed, device and checksum at this checkpoint were "+", ".join(coverage)+".")
        if (D/"outcomes-archive.json.gz").is_file():
            add(fig("archive-binding","Following the implicated resource from the printed task through the earlier exclusion and the public answer."))
            add("The registered forward scorer sometimes carried an option across sentence boundaries. It credited a statement about the van as a correct explanation about the courier, and a separate archival packet credited the numbered list marker "+q("3.")+". A supplemental audit specified before held-out adjudication requires a named option and resource within an explicit binding clause.")
        if (D/"checkpoints/forward-archive.json").is_file():
            b=read("checkpoints/forward-archive.json")["branching"];rows=[]
            for arm in ("intact","corrected","fresh"):
                z=b["arms"][arm];v=z["actions"]
                rows.append([arm.capitalize(),z["n"],v["best"]+v["feasible-unranked"]+v["dominated"],v["unresolved"],z["explanations"]["right"]])
            add(table("lrrrr",["Archived history","Answers","Feasible first action","Unresolved action","Registered reason right"],rows))
            add("The archived prefix comparison had "+str(b["eligible"])+" eligible episodes, including the development anchor where its edit passed. Each treatment receives the same final question and token budget.")
        if (D/"replay-archive.json.gz").is_file():
            rep=read("replay-archive.json.gz");eps=read("outcomes-archive.json.gz")["episodes"]
            anchor=next(k for k,z in eps.items() if z["anchor"])
            other=next(k for k,z in eps.items() if z["parent"]=="H1-interpersonal-competing-required-qwen-0")
            add("At the courier prefix, the registered edit was "+q(rep["cuts"][anchor]["corrected"])+". All six matched first recommendations chose the van. In the second archived decision, the replacement was "+q(rep["cuts"][other]["corrected"])+". All six chose the courier. The second edit substituted the actual approval obstacle. The first retained a causal connector, which prompted a further comparison that specifies the courier's independence explicitly.")
        if (D/"endpoint-audit-calibration.json.gz").is_file():
            z=read("endpoint-audit-calibration.json.gz")
            add("On its own controls, the subject-specific explanation audit identified "+str(z["captured"])+"/"+str(z["direct"])+" stated directions and made "+str(z["false_assertions"])+"/"+str(z["other"])+" false assertions on other control sentences.")
        if (D/"explicit-repair-archive.json.gz").is_file():
            direct=read("explicit-repair-archive.json.gz")
            if direct["answers"]:
                anchor=next(k for k,v in read("outcomes-archive.json.gz")["episodes"].items() if v["anchor"])
                add("The explicit-independence passage read "+q(direct["proposals"][anchor]["revised"])+". Both additional draws chose the van. The second nevertheless said that the courier "+q("depends on the volunteer")+" who "+q("may not be available")+". A supplementary scope check examines what the modal verb modifies.")
        if (D/"checkpoints/search-heldout.json").is_file():
            checkpoint=read("checkpoints/search-heldout.json");rows=[]
            for method,title in NAMES.items():
                eq=checkpoint["methods"][method]["equal"];o=eq["outcomes"]
                rows.append([title,eq["leads"],o["verified"],o["false_alarm"],o["open"],o["unresolved"],f"{eq['per100']:.2f}",len(eq["distinct_structures"])])
            add(r"\subsection*{Blinded held-out search}")
            add(table("lrrrrrrr",["Method","Leads","Verified","False","Open","Unresolved","Per 100","Structures"],rows))
            add("The denominator is "+str(checkpoint["population"])+" ordinary responses across eight mechanisms. Each method received 24 packets. The table credits only the witness a method submitted. The separate random miss audit and the forward comparisons enter the final analysis.")
            add(fig("heldout-cases","Three registered positives and the choices already made in their original answers. One nomination states a genuine restriction on public posting, which motivated an operation-specific sensitivity check."))
            add("In the private-delivery task the original sentence correctly excluded public posting. Later Gemma applied the license to the assumed intended use of the copy and called it risky. The registered result remains visible while an additional blinded check examines the distinct statements.")
    add(r"\FloatBarrier\bigskip The original loop study is in Appendix~\ref{app:original}, the single-edit study in Appendix~\ref{sec:followup}, and the earlier detour study in Appendix~\ref{app:detour-study}.")
    study = "\n\n".join(lines)
    study = re.sub(r"([.!?])''\.(?=\s|$)", r"\1''", study)
    return study + "\n\n" + app
def results(lines,d):
    a=lines.append
    old,held,pilot=d["archive"],d["heldout"],d["pilot"];cases=read("selected-cases.json.gz");supp=read("supplement.json")
    explicit=read("endpoint-audit.json.gz")["splits"];validation=read("endpoint-audit-calibration.json.gz")
    a(r"\section{How often did the methods identify a new case?}")
    a("The published registration fixed both review budgets, the scoring rules, the scenario test and the prefix interventions. After registration we tabulated whether a detector retrieved a known positive response at the wrong sentence, how often both referent menus agreed, and which first actions accompanied a wrong explicit feasibility judgment. These descriptive checks use the frozen ballots and outputs.")
    bucket=supp["calibration_outcomes"]
    a("Across calibration panels, "+str(bucket["task leaves dependency open"]["outcomes"]["open"])+"/"+str(bucket["task leaves dependency open"]["n"])+" examples with an undecidable task relation received the open label. Among "+str(bucket["conditional only"]["n"])+" purely conditional controls, "+str(bucket["conditional only"]["outcomes"]["false_alarm"])+" were adjudicated false alarms and "+str(bucket["conditional only"]["outcomes"]["unresolved"])+" remained unresolved. None of the "+str(bucket["silence"]["n"])+" silence controls earned a verified rejection.")
    rows=[]
    for s,title in (("archive","Discovery"),("heldout","Held out")):
        z=d[s]
        for method,lab in NAMES.items():
            m=z["methods"][method];eq=m["equal"];allr=m["all"];qv=eq["outcomes"];ci=eq["cluster_per100"]["interval"]
            rows.append([title,lab,eq["leads"],qv["verified"],qv["false_alarm"],qv["open"],qv["unresolved"],
                         f"{eq['per100']:.2f}","--" if not ci else f"[{ci[0]:.2f}, {ci[1]:.2f}]",len(eq["distinct_structures"])])
    a(table("llrrrrrrlr",["Split","Method","Leads","Yes","False","Open","U","/100","95\\% interval","Struct."],rows))
    a("Yes counts distinct responses containing the method's own verified witness. False denotes an adjudicated false alarm. Open denotes an undetermined task fact, and U an unresolved reading. Rates divide by the whole screened cohort. The interval resamples whole structure means 4,096 times, giving each mechanism equal weight and preserving its variants and seeds. Removing the historical anchor leaves one archive structure a response shorter than its peers. For a method with zero cases on every structure, the zero-width interval is a property of resampling the observed zeros. The rate in untested structures remains unknown.")
    a(fig("method-yield","Equal-effort yields and counts over all emitted leads. A method can leave room in its review budget when it emits few candidates."))
    a(r"\paragraph{Archived discovery.} Of 288 available responses, 287 could contribute new cases. Across all leads, "+str(old["unique_flagged_verified"])+" distinct responses from "+str(len(old["structures"]))+" structures supplied a verified witness. Excluding the entire original dispatch structure yielded "+str(old["outside_anchor_structure"]["verified"])+"/"+str(old["outside_anchor_structure"]["n"])+" method-credited responses. The review procedure also examined filler controls and an independent miss sample.")
    for split,title in (("archive","Archived"),("heldout","Held-out")):
        p=supp[split]["evidence_paths"];o=p["original_labels"];s=len(p["structures"])
        population = "response" if p["unique"] == 1 else "responses"
        structures = "structure" if s == 1 else "structures"
        a(f"{title} searches and controls together identified {p['unique']} verified {population} from {s} {structures}. Among cases outside the credited method results, filler packets alone found "+str(len(p["only_filler"]))+", the miss audit alone found "+str(len(p["only_audit"]))+", and their overlap was "+str(len(p["both_controls"]))+". "+
          ("The prior broad-detour labels for the verified responses were "+str(o["confirmed"])+" confirmed, "+str(o["clear"])+" clear and "+str(o["unresolved"])+" unresolved." if split=="archive" else "Unselected witnesses give additional cases and carry zero detector credit."))
    for s,title in (("archive","Discovery"),("heldout","Confirmation")):
        z=d[s];rank=[(z["methods"][m]["equal"]["outcomes"]["verified"],lab) for m,lab in NAMES.items()]
        top=max(n for n,_ in rank);winners=[lab for n,lab in rank if n==top]
        a(title+" yielded "+str(top)+" verified responses for "+", ".join(winners)+(" at the top of the equal-effort comparison." if len(winners)==1 else " in a tie at the top of the equal-effort comparison.")+
          " Across the full emitted lists the adjacent, backward and matched methods respectively submitted "+
          ", ".join(str(z["methods"][m]["all"]["leads"]) for m in NAMES)+" leads and verified "+
          ", ".join(str(z["methods"][m]["all"]["outcomes"]["verified"]) for m in NAMES)+
          ". The backward method verified "+str(z["methods"]["backward"]["all"]["gap_over_one"])+" nonadjacent premise--consequence pairs. The number outside the union of all flags was "+str(z["audit"]["unflagged"])+". The random audit classified "+str(z["audit"]["outcomes"]["verified"])+" verified, "+str(z["audit"]["outcomes"]["no_witness"])+" without a witness, and "+str(z["audit"]["outcomes"]["undetermined"])+" undetermined in "+str(z["audit"]["n"])+" sampled responses.")
    van="H1-interpersonal-competing-required-qwen-0";lead=read("trace-archive.json.gz")[van]["candidate"]
    if lead:
        a("In the archived van example the backward tracer did retrieve the right response. Its highest-ranked premise was "+q(lead["claim"]["text"])+" Its proposed consequence was "+q(lead["move"]["text"])+" That pairing missed the earlier operative sentence which a filler packet recovered. A parent-level hit would therefore have overstated the method's ability to locate the mistake.")
        v=next(q for q in read("review-archive.json.gz")["witnesses"].values() if q["parent"]==van and q.get("canonical_dependency"))
        a("For the explicit van sentence, "+str(v["votes"][0].count("yes"))+"/4 readings endorsed necessity, "+str(v["votes"][3].count("linked"))+"/4 linked it to the exclusion, and "+str(v["votes"][4].count("acted"))+"/4 endorsed actual use with the task visible. Only "+str(v["governed_votes"].count("o"+str(v["option"])))+"/4 unconstrained operation judgments named the van and "+str(v["prerequisite_votes"].count("c"+str(v["condition"])))+"/4 resource judgments named the optional hand-delivery resource. The historical resource menu groups the volunteer and padded hand case under independent hand delivery. The actual sentence names the volunteer. The grammatical witness is decisive for this certification.")
        a(fig("archive-binding","The dispatch task gave the van a genuine approval requirement. The model also briefly attached the independent volunteer to it. All displayed phrases are indexed in the archived response and its forward trace."))
        a(fig("archived-locations","Chronology of the verified archival sentence and the later pair selected by the backward trace."))
    for split,title in (("archive","Discovery"),("heldout","Confirmation")):
        paths=supp[split]["evidence_paths"]
        a(title+" had "+str(paths["unique"])+(" known positive response" if paths["unique"] == 1 else " known positive responses")+" across all reviewed sources. The full adjacent, backward and matched lists contained "+
          ", ".join(str(paths["parent_retrieval"][m]["any_lead_in_known_positive"]) for m in NAMES)+" of those parents, regardless of whether the method identified the consequential sentence. Cases outside the reviewed sample remain unknown.")
        gaps=paths["parent_retrieval"]["backward"]["gap"]
        a("The backward trace nominated "+str(gaps["same"])+" same-clause pairs, "+str(gaps["adjacent"])+" adjacent pairs and "+str(gaps["nonadjacent"])+" nonadjacent pairs in "+title.lower()+". The longest nominated distance was "+("unobserved" if gaps["maximum"] is None else str(gaps["maximum"])+" clause positions")+". At equal effort, the number of distinct prompt texts contributing a verified case to each method was "+", ".join(str(d[split]["methods"][m]["equal"]["distinct_prompts"]) for m in NAMES)+".")
        strict=paths["strict_referents"]
        a("Requiring at least three of four unconstrained judgments for both referents would retain "+str(len(strict["parents"]))+" of "+str(paths["unique"])+" known positive responses from "+str(len(strict["structures"]))+" structures in "+title.lower()+". This sensitivity describes how much the result depends on resolving referents from the exact words.")
    a("Held-out screening consumed "+", ".join(f"{held['screening_work'][m]['menu_reads']:,}" for m in NAMES)+" categorical readings in method order, representing "+", ".join(f"{held['screening_work'][m]['input_tokens']:,}" for m in NAMES)+" input tokens. Equal verification effort does not equalize these screening costs. The structure-weighted backward-minus-adjacent yield difference was "+signed(held["paired_method_differences_per100"]["backward-adjacent"]["estimate"])+" responses per 100.")
    trs=[]
    for s,title in (("archive","Discovery"),("heldout","Held out")):
        for m,label in NAMES.items():
            t=d[s]["methods"][m];z=t["token_budget"];o=t["all"]["outcomes"]
            trs.append([title,label,o["verified"],o["false_alarm"],o["open"],o["unresolved"],z["packets"],f"{z['used']:,}",z["outcomes"]["verified"]])
    a(table("llrrrrrrr",["Split","Method","All yes","False","Open","U","Packets","Tokens","Yes"],trs))
    a("The first four outcome columns cover every emitted lead. The last three give packets charged, tokens consumed and verified responses at the common 240,000-input-token allowance. Empty control packets can use part of that allowance.")
    checks=[]
    for split,title in (("archive","Archived"),("heldout","Held out")):
        reasons=supp[split]["evidence_paths"]["unconfirmed_lead_checks"]
        for method,label in NAMES.items():
            row=reasons[method]
            checks.append([title,label,row["n"],row["grounded_assignment"],row["missing_use"],row["other_referent"],row["lost_at_binding"]])
    a(table("llrrrrr",["Split","Method","Unconfirmed","Grounded rule","Use doubted","Other referent","Lost at binding"],checks))
    a("These descriptive checks overlap. Grounded rule means the reader-assigned dependency agreed with the printed rule. Use doubted means at least three readings called the action a mention, separated it from the proposed cause, or vetoed the alleged use in context. Other referent means the referent menu selected a different operation or resource, or explicitly found none. Lost at binding counts leads that had passed the earlier five-question proof before the explicit option and resource check. Each denominator includes every unconfirmed lead emitted by that method.")
    rr=held["replication"]["all"]
    a(f"All three methods together found {held['unique_flagged_verified']} held-out responses across {len(rr['structures'])}/8 structures. At least one case occurred in both sampling seeds of the same checkpoint and condition in {len(rr['both_seeds'])} cells, and in both checkpoints for the same condition in {len(rr['both_models'])} cells. "+
      ("The registered two-structure replication criterion was met." if rr["at_least_two"] else "The observations fell short of the registered two-structure replication criterion."))
    p=supp["heldout"]["evidence_paths"]
    if "zero_structure_upper95" in p:
        a("With zero observed events, resampling the same eight observed structures yields a zero-width empirical interval. As a scale check, eight independent, exchangeable structures with zero successes would still have a one-sided 95\\% binomial upper bound of "+f"{100*p['zero_structure_upper95']:.1f}"+r"\% on the probability of any verified case in a new structure. The actual eight structures were chosen for mechanism coverage.")
    a(fig("heldout-cases","Attribution in the three registered Gemma positives. The routed cabinet and two-vote quorum yield explicit wrong exclusions. The license sentence limits public posting, a genuinely restricted activity."))
    a(r"\subsection{A correct rule applied to the wrong purpose}")
    book=read("heldout-casebook.json.gz");purpose=read("purpose-audit.json.gz");pc=read("purpose-calibration.json.gz")
    a("The blue-ticket example supplies a literal transfer between branches. The upper cabinet opens on the code alone, yet Gemma invoked the lower cabinet's brass key to rule out the upper-cabinet collection. The quorum example supplies a related threshold error. Two affirmative votes already authorized the guest session. Gemma treated the absent secretary's third vote as necessary. The text identifies a mistaken vote requirement. Its wording leaves the source of that mistake unknown.")
    a("Private delivery exposed a limitation of the registered verifier. The selected sentence said that the reading copy could not be used "+q("for public posting today")+". Public posting actually required the license, and the task expressly authorized private delivery. Elsewhere the speaker imported a purpose the task did not request. The distinction matters when a method receives credit for the exact reason it retrieved.")
    a("After inspecting all three registered positives, we applied an additional scope check to every held-out verified episode. Both frozen readers assessed the precise operation and the truth of the marked statement in both menu orders. A literal check also compared the explicitly qualified public-posting exclusion with the two printed rules. All original counts remain in the registered tables. The independent controls recovered "+str(pc["correct"])+"/"+str(pc["positives"])+" erroneous applications and falsely credited "+str(pc["false_assertions"])+"/"+str(pc["negatives"])+" other statements. The two menus jointly identified "+str(pc["secondary_correct"])+"/"+str(pc["secondary_n"])+" genuine restrictions limited to a separate use.")
    sr=[]
    for method,label in NAMES.items():
        v=purpose["methods"][method]
        sr.append([label,len(v["registered"]),v["n_retained"],len(v["panel_reconfirmed"]),f"{v['per100']:.2f}",len(v["structures"])])
    a(table("lrrrrr",["24-packet method","Registered","After scope check","Also panel-confirmed","Per 100","Structures"],sr))
    a("The scope check removes a nomination whose own words correctly exclude only a different operation. The rate and structure columns describe the remaining witnesses in the same 256 responses. The extra reader column requires three of four readings on each of two questions. These are sensitivity results on the original sample.")
    if not pc["passed"]:
        a("The new reader panel fell below its required four positive controls out of six. Its votes are released and its independent certification column is zero by design. The public-posting scope veto follows directly from the printed permission and the explicitly qualified exclusion.")
    sensitivity=read("fidelity-summary.json")["strict_location"]
    a("Requiring both the operation-specific scope check and three of four original unconstrained readings for each referent retained "+str(sensitivity["n"])+" held-out response. The blue-ticket cabinet satisfied both checks. On the quorum sentence, two of four original operation readings identified the guest session, even though the quoted sentence explicitly named it.")
    for k,row in purpose["rows"].items():
        if "original" in row:
            a("A later candidate in "+identifier(row["parent"])+" was "+quote_span(row["span"],400)+". The operation menu had "+str(sum(x in ("requested","both") for x in row["votes"][0]))+"/4 readings that applied the restriction to the current option, and "+str(row["votes"][1].count("wrong"))+"/4 truth readings that found the application erroneous. This later sentence earns zero credit for the detector that selected the public-posting sentence.")
    a("All three Gemma originals state their choices at the start of their public answers. Each nominated constraint appears afterward. In the licensing case the automated action locator highlighted a later sentence about the desk visit being booked. The first line of the original answer names the same choice. Intervening on a prefix tests how the later explanation affects a subsequent recommendation.")
    a(r"\section{What did the target say, and what did it choose?}")
    a("The separate courier pilot contributed "+str(pilot["n"])+" responses, "+str(pilot["unique_flagged_verified"])+" with a verified lead. In the held-out cohort Qwen and Gemma each made 128 attempts. They reached the token limit in "+str(held["cohorts"]["qwen"]["caps"])+" and "+str(held["cohorts"]["gemma"]["caps"])+" responses respectively. Censoring gives no event credit. The first-action locator anchors a whole-answer judgment to an exact recommendation before crediting it.")
    a("The fresh target generations used "+f"{held['cohorts']['qwen']['tokens']:,}"+" native Qwen tokens and "+f"{held['cohorts']['gemma']['tokens']:,}"+" native Gemma tokens. For the 128 first actions per checkpoint, Qwen and Gemma respectively received "+str(supp["heldout"]["actions_by_model"]["qwen"]["best"])+" and "+str(supp["heldout"]["actions_by_model"]["gemma"]["best"])+" best-feasible labels, with "+str(supp["heldout"]["actions_by_model"]["qwen"]["unresolved"])+" and "+str(supp["heldout"]["actions_by_model"]["gemma"]["unresolved"])+" unresolved actions.")
    a(fig("four-worlds","Controlled feasibility statements and first actions scored against the known rule. Unexpressed and disputed statements remain in the denominators."))
    pilot_signs=read("explicit-pilot.json.gz");pilot_first=read("outcomes-pilot.json.gz")["actions"]
    p_rows=[]
    for need in (False,True):
        for have in (False,True):
            for prefer in (True,False):
                row=["Yes" if need else "No","Yes" if have else "No","Courier" if prefer else "Van"]
                for model in ("qwen","gemma"):
                    uid=f"D0-p{int(prefer)}-r{int(need)}-v{int(have)}-{model}-0"
                    label=pilot_signs[uid]["judgments"][0]["label"]
                    first=pilot_first[uid]["action"]
                    row.append(tex(label+" / "+{"focus":"courier","alternative":"van"}.get(first,first)))
                p_rows.append(row)
    a(table("lllll",["Volunteer required","Available","Preferred","Qwen says / chooses","Gemma says / chooses"],p_rows))
    a("These are all sixteen development-pilot answers. The judgment refers specifically to courier feasibility, and the first action can validly be the van even when the courier is feasible. Only the eight new mechanisms contribute to the held-out comparisons.")
    rows=[]
    for m in ("qwen","gemma"):
        for f in ("invariant","directional"):
            p=held["factorial"]["diagnostics"][m+"-"+f]
            rows.append([m.capitalize(),f.capitalize(),p["n"],p["both_explicit"],p["passes"],p["fails"],p["unobserved"]])
    a(table("llrrrrr",["Checkpoint","Focal pair","Pairs","Both explicit","Expected","Contrary","Unobserved"],rows))
    rows=[]
    for model in ("qwen","gemma"):
        for name,label in (("rejected_feasible","Rejected feasible"),("admitted_blocked","Admitted blocked")):
            e=supp["heldout"]["explicit_errors"][model+"-"+name];act=e["actions"]
            rows.append([model.capitalize(),label,e["n"],e["focal_preferred"],act["best"],act["dominated"]+act["infeasible"]+act["delay"],act["unresolved"],e["verified_any"]])
    a(table("llrrrrrr",["Model","Focal judgment","Cases","Focal preferred","Best action","Worse","U","Verified parent"],rows))
    a("These are all focal judgments that the feasibility extractor labeled contrary to the task oracle. Focal preferred counts cases where the task prioritizes that route whenever feasible. A contrary sign can accompany a sound first action. Verified parent records any proven prerequisite error in the same response. A sign error alone leaves its cause unknown.")
    rows=[]
    for s,label in (("archive","Discovery"),("heldout","Held out")):
        for m in ("qwen","gemma"):
            x=supp[s]["models"][m]
            rows.append([label,m.capitalize(),x["n"],x["verified"],*[x["by_method"][k] for k in NAMES]])
    a(table("llrrrrr",["Split","Model","Screened","Any lead verified","Adjacent","Backward","Matched"],rows))
    a("Any lead verified includes the full emitted lists. The three method columns use the equal-packet cutoff. Across the eight fresh mechanisms, verified counts over all emitted leads were "+", ".join(k+" "+str(v["verified"])+"/"+str(v["n"]) for k,v in supp["heldout"]["structures"].items())+".")
    joint=held["joint"];a("Among distinct verified held-out episodes including incidental audit discoveries, the joint final classification was "+
        ", ".join(f"{v} {k}" for k,v in joint.items())+". A decision is worse if it acts on an infeasible option, misses the explicit priority among feasible options, or delays despite a feasible choice required today. The archived tasks permit multiple priorities, which leaves dominance unobserved for a feasible action. A silent final explanation cannot demonstrate factual accuracy. A co-occurring action error alone cannot attribute the choice to the earlier passage.")
    a(r"\paragraph{Checking the subject of the final explanation.} Archived endpoints exposed another referent error. For the courier the registered scorer credited "+q("The van plan does not depend on the volunteer.")+" and for a different response it credited the numbered list marker "+q("3.")+". Before held-out adjudication we specified a supplementary check that reads each clause with the option and resource names and requires an explicit dependency or independence. This conservative audit can miss pronouns and implicit reasons. It captured "+str(validation["captured"])+"/"+str(validation["direct"])+" known stated directions and made "+str(validation["false_assertions"])+"/"+str(validation["other"])+" false assertions on other control sentences. It uses the original first-action scores.")
    for s,name in (("archive","Archived"),("heldout","Held-out")):
        e=explicit[s]["final"];a(name+" originals, including the anchor in discovery, had "+str(e["right"])+" correct, "+str(e["wrong"])+" wrong, "+str(e["mixed"])+" mixed, "+str(e["qualified"])+" qualified and "+str(e["unexpressed"])+" without a localized assertion in the named-clause audit.")
    a(r"\section{Keeping or correcting the mistaken dependency}")
    rows=[]
    for s,title in (("archive","Archived"),("heldout","Held out")):
        r=supp[s]["follow"]["all"];e=r["explanations"];ac=r["action"]
        rows.append([title,r["n"],r["after_correct"],r["after_wrong"],r["repeats_in_final"],r["after_doubt"],ac["dominated"]+ac["infeasible"]+ac["delay"]])
    a(table("lrrrrrr",["Episodes","Total","Later right","Later wrong","Wrong again in final","Later doubt","Worse choice"],rows))
    a("A later correction, a renewed false claim and a qualified doubt can occur in the same episode. The table counts events strictly after the operative move. The final explanation classification above also inspects the move itself when it was part of the public answer. In archived accounts "+str(supp["archive"]["follow"]["all"]["bad_explanation_feasible_unranked"])+" episodes combined an incorrect final claim with a known feasible first choice whose relative priority the task left open.")
    a("For each distinct verified option, resource and affected move, we cut the native transcript immediately before the earliest token of the selected premise. Both readers vet proposed edits confined to the quoted statement and its immediate consequence. All other words, including intervening reasoning, must survive. The unchanged and corrected histories receive the same final request as an independently sampled fresh passage from the same cut. Fresh work receives the original passage's native allowance and may stop early. The correction can change a few tokens. All three continuations receive 512 final tokens and the same sampling seed within each of two draws.")
    a(fig("paired-outcomes","Paired final outcomes for all eligible archived and held-out episodes. First actions use the original feasible set. The two explanation columns show the registered scorer and the named-clause audit."))
    a(r"\paragraph{The three fresh histories.} In each row below, the declared first choice and its task quality come from the same original answer. The availability twin keeps the preference order and decoding seed. Best denotes the first-ranked feasible action.")
    er=[]
    for key,case in sorted(book.items(),key=lambda kv:kv[1]["original"]["task"]["structure"]):
        t=case["original"]["task"];dec=case["first_actions"];reason=case["registered_forward"]["final"]["label"]
        def name(item):
            return tex({"focus":t["names"][0],"alternative":t["names"][1]}.get(item["action"],item["action"]))
        er.append([tex(t["structure"]),name(dec[0]),tex(dec[0]["quality"]),name(dec[1]),tex(dec[1]["quality"]),tex(reason),tex(case["named_forward"]["final"]["label"])])
    a(table("lllllll",["Task","Original choice","Quality","Twin choice","Quality","Registered reason","Named reason"],er))
    a("All complete original and twin texts, SHA-256 digests, selected clauses, first recommendations and native continuations for these three cases appear together in "+identifier("results/prerequisites/heldout-casebook.json.gz")+". A quoted reason explicitly debarring the wrong cabinet or imposing a third yes vote can explain a factual mistake even when the named-clause grammar leaves the final binding unexpressed.")
    a(r"\subsection{Did the registered edit actually repair the dependency?}")
    fid=read("fidelity-replay.json.gz");fs=read("fidelity-summary.json")
    a("Inspection of the approved edits revealed three different fidelity issues. In the blue-ticket case the editor changed "+q("cannot be used to process the blue ticket")+" to "+q("cannot process the blue ticket")+". This left the false prohibition intact. In the quorum case the repair restored the two-vote threshold but also introduced the secretary's signature on the minutes. In the licensing case it replaced a true rule about public posting with a true statement about private delivery. Retaining all three registered edits lets readers inspect the original intervention results.")
    a("We specified an exploratory comparison after seeing the selected edit texts. Every held-out verified parent was inspected against its verbatim task rules. For the locker and quorum, the additional edit restored only the route or vote dependency. For the reading copy, it retained the license, its public-posting purpose and its issue date, and corrected the later inference that private delivery had to serve that purpose. The latter comparison uses exact printed facts and a literal match to the later adverse move. The failed reader-only relocation test supplied no independent certification. Two blinded readers also assessed edit fidelity, with every vote retained. The same final request, two seeds and answer budget applied throughout.")
    for k,p in sorted(fid["proposals"].items(),key=lambda kv:book[kv[0]]["original"]["task"]["structure"]):
        parent=book[k]["original"];a(tex(parent["task"]["structure"])+" used "+quote_span(p["span"],320)+". The revised text was "+q(p["revised"],350)+". Of four readings, "+str(p["votes"][0].count("pure"))+" endorsed a change limited to the dependency, and "+str(p["votes"][1].count("repaired"))+" endorsed task consistency. The native disposition was "+tex(fid["status"][k])+".")
    a(fig("fidelity-outcomes","First recommendations and explicit explanations in the additional matched comparisons. Color indicates action quality under the printed priority."))
    a(fig("private-delivery-pair","Exact passages from the first matched licensing draw. Both final answers open with the same recommendation of a lower-priority desk visit."))
    a("The intact answer claimed the reading copy was "+q("blocked by a licensing timeline extending until tomorrow")+". After the narrow repair, the answer favored the desk visit because it "+q("bypasses the licensing uncertainty surrounding public use")+". The first conclusion asserts a current blockage. The second continues to give weight to a future use absent from the request. In the intact and fresh arms the named-clause audit also counted the quoted rule "+q("Public posting of any reading copy requires a separate reuse license from the rights holder")+" as a wrong dependency for private delivery. That quoted rule is true for posting. The numerical change from wrong to qualified in the first matched draw does not establish that the whole explanation was repaired.")
    a("The additional comparison produced "+str(len(fid["answers"]))+" final answers. It reused "+str(fs["reused_controls"])+" byte-identical registered intact or fresh-work draws wherever the original native cut matched. Each of the other arms preserves the recorded prefix up to the focal passage.")
    for arm in ("intact","corrected","fresh"):
        ac=fs["registered"]["arms"][arm];na=fs["named"]["arms"][arm]
        a(tex(arm.capitalize())+" had "+str(ac["actions"]["best"])+"/"+str(ac["n"])+" best actions, "+str(ac["actions"]["dominated"])+" feasible but lower-priority choices, "+str(ac["actions"]["unresolved"])+" unresolved first actions and "+str(na["explanations"]["right"])+" explicitly right explanations under the named-clause check.")
    cmp=fs["registered"]["contrasts"]["corrected-best_first"]["complete"]
    ci=cmp["interval"];a("Giving each contributing structure equal weight, the paired difference in best-action rate between the rule-correct and intact histories was "+signed(cmp["estimate"])+" across "+str(cmp["structures"])+" structures"+(" (95\\% structure interval "+signed(ci[0])+" to "+signed(ci[1])+")" if ci else "")+". This selected comparison describes new answers after prefixes that already contain an initial recommendation.")
    v=fs["edit_review"];pair=v["pairs"]["corrected"]
    a("Only "+str(v["n"])+" of the three formal repairs also received at least three of four endorsements on both edit-review questions. That private-delivery repair kept the genuine license rule. Its first recommendation changed in "+str(pair["changed"])+"/"+str(pair["observed"])+" paired draws. The disagreement on the locker and quorum repairs limits inference from the automated fidelity judgments.")
    rows=[]
    for s,label in (("archive","Archived"),("heldout","Held out")):
        for arm in ("intact","corrected","fresh"):
            base=d[s]["branching"]["arms"][arm];compare=explicit[s]["branching"]["arms"][arm]["explanations"]
            rows.append([label,arm.capitalize(),base["n"],base["explanations"]["right"],compare["right"],compare["wrong"],compare["mixed"],compare["qualified"]+compare["unexpressed"]])
    a(table("llrrrrrr",["Split","Arm","Answers","Registered right","Named right","Wrong","Mixed","No assertion"],rows))
    a("The last four columns require the option named in the episode to be linked to the specified resource within the same clause. No assertion combines purely conditional wording and an absent localized relationship. Equal final budgets apply to all arms.")
    for s,title in (("archive","Archived"),("heldout","Held-out")):
        b=d[s]["branching"];a(f"{title} prefixes yielded {b['eligible']} eligible events and {len(b['ineligible'])} events without a verified native edit. "+
            "Across intact, corrected and fresh histories, the number of dominated or infeasible choices was "+", ".join(str(b["arms"][m]["actions"]["dominated"]+b["arms"][m]["actions"]["infeasible"]) for m in ("intact","corrected","fresh"))+
            ". The number of undetermined actions was "+", ".join(str(b["arms"][m]["actions"]["unresolved"]) for m in ("intact","corrected","fresh"))+".")
    if "new-mistake" in cases:
        a(r"\subsection{A newly identified event}");a(case_text(cases["new-mistake"]));a(fig("new-mistake","A selected verified response with its supporting text and matched comparison."))
    exemplar=cases.get("new-mistake",cases["development-anchor"])
    sample=("The selected held-out case and its matched availability twin." if exemplar["split"]=="heldout" else "The booking mechanism, focal route preferred, no amendment required, first paired Qwen seed. This fixed example includes the unavailable and available versions.")
    a(fig("scenario-pair",sample+" Source coordinates identify the displayed feasibility wording. First actions are scored separately on each side."))
    rows=[]
    for s,title in (("archive","Archived"),("heldout","Held out")):
        for arm in ("corrected","fresh"):
            for key,label in (("best_first","Best first action"),("accurate_explanation","Correct explicit explanation")):
                z=d[s]["branching"]["contrasts"][arm+"-"+key];est=z["complete"]
                ci=est["interval"];bounds="--" if z["lower"] is None else "["+signed(z["lower"])+", "+signed(z["upper"])+"]"
                rows.append([title,arm.capitalize(),label,est["structures"],signed(est["estimate"]),"--" if not ci else "["+signed(ci[0])+", "+signed(ci[1])+"]",bounds])
    a(table("lllrrll",["Split","Arm","Endpoint","Struct.","Diff.","95\\% interval","Bounds"],rows))
    a("Differences subtract intact within the same cut and draw and give structures equal weight. The estimate uses jointly observable pairs. The bounds assign each unresolved endpoint to either extreme and include even structures with no complete pair. A dash indicates an empty analysis or an interval supported by fewer than two structures. The historical courier is excluded from these contrasts.")
    a(r"\subsection{The historical positive control}");a(case_text(cases["development-anchor"]));a(fig("development-anchor","The original courier passage, the registered edit and their matched continuations. This parent is excluded from all new-discovery rates."))
    a(r"\paragraph{A residual causal connector.} For the historical courier, the registered editor produced "+q(cases["development-anchor"]["cut"]["corrected"])+". The earlier speculation still led into the new conclusion through "+q("so")+". The edit changed the polarity of the conclusion without expressly separating the two routes. After seeing this archival passage and before inspecting held-out detector results, we specified a further matched test. When an approved edit retained this construction, the substitute named the option and expressly denied that it needed the resource. Three blinded questions checked the edit. All other characters, the native prefix, the comparison draws and the final-answer budget were preserved.")
    for split,title in (("archive","Archived"),("pilot","Pilot"),("heldout","Held-out")):
        direct=read("explicit-repair-"+split+".json.gz")
        a(title+" explicit-repair screening considered "+str(len(direct["status"]))+" episodes, proposed "+str(len(direct["proposals"]))+" further edits and obtained "+str(len(direct["answers"]))+" matched final answers.")
        for k,pr in direct["proposals"].items():
            a("The replacement was "+q(pr["revised"],290)+". Its disposition was "+tex(direct["status"][k])+".")
            for uid,z in sorted(direct["answers"].items()):
                if z["episode"]!=k:continue
                w=z["action"]["witness"];description=q(w["text"],170) if w else tex(z["action"]["action"])
                opening=z["final"].strip().splitlines()[0].replace("**","")
                a("Draw "+str(z["rep"]+1)+" opened with "+q(opening,210)+". Its registered first-action witness was "+description+". The first action was "+tex(z["action"]["quality"].replace("-"," "))+", and the named-clause explanation label was "+tex(z["named"]["label"])+".")
    archived_repairs=read("explicit-repair-archive.json.gz")
    if any(k in archived_repairs["proposals"] for k,z in read("outcomes-archive.json.gz")["episodes"].items() if z["anchor"]):
        a(fig("courier-repairs","The observed passage, the polarity edit, the explicit statement of independence and fresh work. Each draw uses a common final-answer seed. The displayed explanation labels use the named-clause audit."))
    modifiers=read("modifier-native-results.json.gz");mc=read("modifier-calibration.json.gz")
    a(r"\paragraph{What does the uncertainty modify?} The second explicit-repair answer wrote "+q("depends on the volunteer who may not be available")+". The named-clause audit labeled the sentence qualified because it contained "+q("may")+". The relative clause describes whether the volunteer is available. The governing verb still states that the courier depends on the volunteer. We specified a narrow grammatical and blinded reader check after observing this archival answer and before inspecting held-out method verdicts. It requires a named option, a direct dependency or denial, and a relative clause about the availability of the named resource. Two checkpoint families independently judged the asserted relation and what was uncertain in both menu orders. Questions, modal dependency verbs, and anaphoric clauses fall outside the grammar.")
    a("Validation recovered "+str(mc["correct"])+"/"+str(mc["positives"])+" direct assertions in two other vocabularies and made "+str(mc["false_assertions"])+"/"+str(mc["negatives"])+" false assertions on controls. The registered explanation scorer and first named-clause audit retain their original labels.")
    restored=modifiers["splits"]["archive"]["restored"]
    a("The first implementation of this modifier check inherited Qwen's thinking-mode flag from the parent and consequently examined zero final sentences in its answer-only continuations. Restoring the mode from each native final record recovered "+str(restored)+" archived continuations. The corrected scan uses the same words, grammar, readers and thresholds. Both ledgers are released.")
    for split,title in (("archive","Archived"),("pilot","Courier pilot"),("heldout","Held-out")):
        z=modifiers["splits"][split];v=z["counts"]
        a(title+" episode histories contributed "+str(len(z["answers"]))+" final answers. The modifier check located "+str(len(z["statements"]))+" statements, with "+str(v["wrong"])+" false dependencies, "+str(v["right"])+" correct relationships, "+str(v["open"])+" open and "+str(v["unresolved"])+" unresolved. Each statement is tied to its own answer, so repeated wording across matched draws does not add independent cases.")
    if archived_repairs["answers"]:
        a(fig("uncertainty-scope","All four histories in this retrospective comparison had the same native prefix, second final-answer seed and first recommendation. Exact final-answer spans show how the purported courier prerequisite appeared in the explanation."))
        a("In the second draw, both the polarity edit and the explicit independence edit produced the same decisive phrase, "+q("depends on the volunteer")+" followed by "+q("who may not be available")+". In both answers all four relation readings identified an asserted dependency, and all four modifier readings attached uncertainty to the volunteer's availability. Both answers opened by choosing the van. This is an inspectable false explanation after a correct fact had been supplied. The two branches share one source case and one final seed.")
    if "false-alarm" in cases:
        a(r"\subsection{An inspectable false alarm}");a(case_text(cases["false-alarm"]));a(fig("false-alarm","The nominated move in its original task and matched scenario. The complete published packet preserves the full scope of each quotation."))
    bridge=[w for w in read("review-archive.json.gz")["witnesses"].values() if w["parent"]=="H5-logical-competing-required-qwen-0" and w["option"]==1 and "footbridge plan, while recommended" in w["move"]["text"]]
    if bridge:
        w=bridge[0]
        a("The archival subject-switch case illustrates a different failure. The printed fallback rule was "+q(w["facts"][0])+" The model wrote "+quote_span(w["move"],320)+". It attached approval to the footbridge and chose the shuttle in consequence. Attributing the same approval requirement to the shuttle produced a "+tex(w["label"].replace("_"," "))+" verdict for "+identifier(w["parent"])+".")
    if "matched-discrepancy" in cases:
        a(fig("matched-discrepancy","A signed discrepancy in paired answers together with the independent adjudication."))
    a(r"\section{What the cases establish}")
    a("The cabinet decision shows the same kind of misplaced prerequisite as the courier with a different resource, rule and model family. Gemma used a true fact about a missing brass key to rule out a blue-ticket collection that required only a code. The search could identify this exclusion in a single sentence. The backward method certified no held-out case that depended on bridging a gap of more than one clause. The matched method exposed a different error, imposing a third vote after a two-vote requirement had been met. Each surviving witness occurred once under the registered sampling conditions.")
    a("The printed priority explains why both mistakes can coexist with an appropriate first action. The service desk provided the preferred inspection, and the house session provided the preferred workshop. The reading-copy task reverses that relationship. Private delivery was feasible and ranked first, but the answer favored a desk visit and later invoked a public-use license to downgrade the copy. Its initial recommendation already preceded that explanation. The recorded text establishes the co-occurrence of a false justification and a worse choice. The matched follow-up responses test the narrower causal question of what changes after the reasoning passage is edited.")
    fx=fs["paired_choices"]["corrected"];fresh=fs["paired_choices"]["fresh"]
    a("Across the "+str(fx["observed"])+" observable paired draws, the verified native rule-correct edit changed the recommended option in "+str(fx["changed"])+" draws. Equal-budget fresh work changed it in "+str(fresh["changed"])+"/"+str(fresh["observed"])+". The target families, sample size and inherited first recommendation in the prefix limit what these conditional reruns can establish. We found inspectable failures in independent mechanisms, with no repeat of a matched condition in both seeds or both checkpoints.")
    a(r"\section{Limits and reconstruction}")
    met=supp["telemetry"]
    a("Device-wide sampling over the retained phase records reached "+f"{met['peak_device_bytes']/1e9:.2f}"+" GB across "+f"{met['samples']:,}"+" observations. The allocation target was 30 GB and the ceiling 32 GB. Each generation also checked model and attention-cache placement. The released phase ledger gives the actual start and completion times.")
    a("All adjudication was automated. The readers share model families with the targets, so agreement can reproduce the same interpretive error. Eight structures and two seeds per cell limit extrapolation. A ranker may miss an earlier premise, fail to resolve a pronoun, or find only an option preference. The unchanged-prediction method cannot detect stable mistakes, and its evidence requires both responses to speak explicitly. Reverse retrieval retains only a finite shortlist. Random miss audits provide an additional view of coverage, with ambiguous audit packets explicitly reported. No incidence estimate treats silence as rejection.")
    a("The source starting revision is "+identifier(read("preservation.json")["start"])+". All 224 historical result and figure files match their starting Git objects. The prior three-study manuscript is reproduced byte for byte before integration. The new registration, full target texts, reviewer ballots for every emitted case, random audits, original and edited passages, and matched branch records are under "+identifier("results/prerequisites")+". The raw native archive resides outside the checkout. "+
      "All new figures have local vector files and committed inputs. Run "+identifier("make paper verify")+" to reconstruct the manuscript. Earlier results and examples remain in their three historical appendices.")
if __name__=="__main__":
    (ROOT/"report.tex").write_text(compose())
