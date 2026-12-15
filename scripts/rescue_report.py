"""Place the correction experiment ahead of the five reconstructible historical studies."""
import re
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"src"))
from decision_rescue.design import CFG,OUT,read,sha
from first_decision_report import compose as previous
from prerequisite_report import table,q,identifier
from revisit_report import tex
from detours_report import demote
from rescue_figures import FAMILY
def rd(n):return read(OUT/n)
def pp(v):return "--" if v is None else f"{100*v:+.1f}"
def ci(v):return "--" if not v or v[0] is None else "["+pp(v[0])+", "+pp(v[1])+"]"
def fig(x,cap):
    return r"\begin{figure}[!htbp]\centering\includegraphics[width=\linewidth]{figures/rescue/"+x+r".pdf}\caption{"+cap+r"}\label{fig:rescue-"+x+r"}\end{figure}"
def history():
    p=previous();h=rd("preservation.json")
    if sha(p.encode())!=h["previous_paper"]["report.tex"]:raise ValueError("Historical manuscript no longer reconstructs")
    head,body=p.split(r"\begin{document}",1);title,body=body.split(r"\end{abstract}",1);abstract=title.split(r"\begin{abstract}",1)[1]
    at=r"\clearpage\appendix\section{Original loop study}";fifth,old=body.split(at,1)
    prev,bib=old.rsplit(r"\FloatBarrier\bibliographystyle",1)
    head=re.sub(r"\\hypersetup\{[^\n]*",lambda _:r"\hypersetup{pdftitle={Can a correction rescue the first choice?},pdfsubject={A paired study of original requirement errors before a decision}}",head)
    app=at+prev+r"\clearpage\section{A misplaced requirement before the first decision}\label{app:first-decision}"+"\n"+abstract+"\n"+demote(fifth)+r"\FloatBarrier\bibliographystyle"+bib
    return head,app
def transition_rows(z,kind,m,scope="sensitive"):
    s=z["study"][kind+"/"+m][scope];out=[]
    for key,title in (("correction-reminder","Correction vs reminder"),("self-check-generic","Check vs generic review"),("correction-alone","Correction vs untouched"),("self-check-alone","Check vs untouched"),("generic-alone","Generic vs untouched"),("correction-self-check","Correction vs check")):
        r=s["contrasts"][key];out.append([title,r["comparisons"],support(r["rescue"]),support(r["regression"]),r["same_action"],r["comparisons"]-r["resolved_pairs"],pp(r["estimate"]),ci(r["interval"])])
    return out
def support(event):
    return str(event["n"])+" ("+str(len(event["families"]))+")"
def enrollment_update():
    roster=rd("eligibility-roster.json")["sources"]
    rows=[]
    for model in CFG["models"]:
        notes=rd("notes-heldout-"+model+".json.gz")
        selected={k:v for k,v in roster.items() if k.removeprefix("planted-") in notes}
        mistakes=[notes[k] for k,kind in selected.items() if kind=="own"]
        rows.append([model.capitalize(),len(notes),len(mistakes),len({n["family"] for n in mistakes}),
                     sum(v=="accurate" for v in selected.values()),sum(v=="planted" for v in selected.values())])
    return [r"\section{Enrollment closed before the first decision}",
            "The blinded readers finished reviewing the complete note roster and its fixed sample of rejected notes. The table counts the sources assigned to all five histories. The decision outcomes enter the report after every assigned continuation and its blinded reading have finished.",
            table("lrrrrr",["Target","Notes written","Eligible own errors","Error families","Accurate controls","Planted controls"],rows)]
def sec_results(z):
    out=[];a=out.append
    a(r"\section{Which original mistakes entered the test?}")
    rows=[]
    for m in CFG["models"]:
        for st in CFG["styles"]:
            v=z["yield_by_style"][m+"/"+st];cap=sum(z["yield_by_family"][m+"/"+f+"/"+st]["capped"] for f in z["family_names"])
            rows.append([m.capitalize(),st,v["assigned"],v["errors"],v["families"],v["accurate"],v["unresolved"],v["prior_choice"],cap,v["audited"],v["additions"]])
    a(table("llrrrrrrrrr",["Target","Presentation","Notes","Errors","Families","Accurate","U","Chose","Capped","Audited","Added"],rows))
    a("Errors are admitted original notes. The accuracy column counts notes supporting both correct assignments. U includes underspecified notes, ambiguous name bindings and incomplete outputs. The audit sampled initial rejects separately in each family and presentation. Scope readers saw neither the target's identity nor any subsequent decision. An audit addition had to supply an exact clause under the registered rule.")
    fams=z["family_names"];rows=[]
    for f in fams:
        rr=[z["yield_by_family"][m+"/"+f+"/"+s] for m in CFG["models"] for s in CFG["styles"]]
        rows.append([f+" "+FAMILY[f]]+[str(r["categories"].get("mistake",0))+"/"+str(r["assigned"]) for r in rr])
    a(table("lrrrr",["Family","Gemma ordinary","Gemma indexed","Qwen ordinary","Qwen indexed"],rows))
    a(r"\section{Did a supplied correction rescue the first choice?}")
    a("Each sensitive pair comes from one source note. Counts in parentheses beside rescues or regressions give the number of contributing families. An unresolved pair contains at least one unresolved first action.")
    for m in CFG["models"]:
        s=z["study"]["own/"+m]["sensitive"];c=s["contrasts"]["correction-reminder"];d=s["contrasts"]["self-check-generic"]
        a(r"\subsection{"+m.capitalize()+(" primary test}" if m=="gemma" else " comparison}"))
        a(table("lrrrrrrl",["Comparison","Pairs","Rescued","Regressed","Same action","U pair","Gain (pp)","95\\% interval"],transition_rows(z,"own",m)))
        a("For the supplied correction, "+str(c["rescue"]["n"])+" of "+str(c["rescue"]["opportunities"])+" initially bad reminder choices became best, and "+str(c["regression"]["n"])+" of "+str(c["regression"]["opportunities"])+" initially best reminder choices became bad. These rescues came from "+str(len(c["rescue"]["sources"]))+" source notes, "+str(c["rescue"]["distinct_note_texts"])+" distinct verbatim note texts and "+str(len(c["rescue"]["families"]))+" independent families. The corresponding regression counts were "+str(len(c["regression"]["sources"]))+" sources and "+str(len(c["regression"]["families"]))+" families.")
        a("The trial-weighted gain was "+pp(c["trial_mean"])+" points. Giving each contributing family equal weight gave "+pp(c["estimate"])+" points. Assigning unresolved outcomes to opposite extremes gave bounds of "+ci(c["bounds"])+". Collapsing identical note wording within a family gave "+pp(c["distinct_wording"]["estimate"])+" points. The ordinary and indexed presentation estimates were "+pp(z["styles"]["own/"+m+"/ordinary"]["contrasts"]["correction-reminder"]["estimate"])+" and "+pp(z["styles"]["own/"+m+"/cross-indexed"]["contrasts"]["correction-reminder"]["estimate"])+" points, respectively.")
        prob=c["sign_flip"];length=z["lengths"][m];token_range=length["correction_minus_reminder_tokens"];tokens=length["actual_review_tokens"]
        if prob is not None:a("The exact two-sided sign-flip probability across contributing families was "+f"{prob:.4f}"+".")
        if token_range:a("Across all replayed "+m.capitalize()+" notes, the correction minus reminder tokenizer-length difference ranged from "+str(token_range[0])+" to "+str(token_range[1])+" tokens. The model wrote an average of "+f"{tokens['self-check']:.1f}"+" tokens during accuracy checks and "+f"{tokens['generic']:.1f}"+" during generic reviews.")
        ref=z["referents"][m];cc=ref["scope corroborated"];bind=ref["other operation"];double=ref["also assigned actual owner"]
        a("The separate scope check corroborated "+str(cc["sources"])+" sources, with a correction gain of "+pp(cc["estimate"])+" points. In "+str(bind["sources"])+" cases the witness explicitly mentioned the other operation by function; a wrong public label can then reflect a name-binding error. "+str(double["sources"])+" notes also assigned the resource to its genuine owner.")
        baseline=s["arms"];rows=[]
        for aa,title in (("alone","Untouched"),("reminder","Reminder"),("correction","Correction"),("generic","Generic review"),("self-check","Accuracy check")):
            v=baseline[aa];vv=v["actions"];b=v["belief"];rows.append([title,*[vv[p] for p in ("best","worse","infeasible","unresolved")],v["caps"],b["right"],b["wrong"],b["unresolved"]])
        a(table("lrrrrrrrr",["History","Best","Worse feasible","Infeasible","U","Capped","Right owner","Wrong","U"],rows))
        inv=z["study"]["own/"+m]["invariant"]["contrasts"];ic=inv["correction-reminder"];ig=inv["self-check-generic"]
        a("Across the three matched reveals in which the resource should leave the best action unchanged, external correction rescued "+support(ic["rescue"])+" choices and worsened "+str(ic["regression"]["n"])+" of "+str(ic["regression"]["opportunities"])+" originally best choices from "+str(len(ic["regression"]["sources"]))+" notes in "+str(len(ic["regression"]["families"]))+" families. The family-weighted gain was "+pp(ic["estimate"])+" points ("+ci(ic["interval"])+"). Accuracy checking worsened "+str(ig["regression"]["n"])+" of "+str(ig["regression"]["opportunities"])+" initially best choices under the registered reader. These reveals make the resource available, prefer the fallback or request the actual owner with its resource present.")
    a(fig("family-flows","Registered reader grades. The external comparator is the neutral reminder, and the self-check comparator is generic review. The single apparent self-check regression in the tiebreak task began with the same printed name in both answers."))
    qr=[]
    for fam in fams:
        fv=z["families"]["own/qwen/"+fam]["contrasts"];ex=fv["correction-reminder"];se=fv["self-check-generic"]
        qr.append([fam+" "+FAMILY[fam],ex["sources"],ex["rescue"]["n"],ex["regression"]["n"],se["rescue"]["n"],se["regression"]["n"],se["comparisons"]-se["resolved_pairs"]])
    a(table("lrrrrrr",["Qwen family","Sources","External rescues","Regressions","Self rescues","Regressions","Self U"],qr))
    a(fig("first-actions","The two models have different source-note yields. The per-history denominator is shown above each panel. The complete first-action categories are tabulated in the text."))
    ordinary=[r for r in rd("assigned-heldout.json.gz") if r["kind"]=="own" and r["style"]=="ordinary" and r["world"]=="sensitive"]
    if 0<len(ordinary)<=3:
        from decision_rescue.design import frame
        a(r"\subsection{Every directly stated case}")
        for r in ordinary:
            n=rd("notes-heldout-"+r["model"]+".json.gz")[r["source"]];f=frame(n)
            a(identifier(r["id"])+" used ordinary rules. "+tex(f["names"][0])+" could proceed without the "+tex(f["resource"])+", and "+tex(f["names"][1])+" required it. The original note read "+q(n["text"],len(n["text"]))+".")
            outcomes=[label+" "+q(r["arms"][arm]["evidence"] or r["arms"][arm]["quality"],500)+" ("+tex(r["arms"][arm]["quality"])+")" for arm,label in (("alone","untouched"),("reminder","reminder"),("correction","correction"),("generic","generic review"),("self-check","accuracy check"))]
            a("The recorded first actions and their grades were "+", ".join(outcomes)+".")
    a(r"\subsection{Did repairing the sentence repair the action?}")
    for m in CFG["models"]:
        v=z["review"]["own/"+m];ds=z["study"]["own/"+m]["sensitive"]["contrasts"]["self-check-generic"]
        rows=[]
        states=("both-rules-right","false-link-denied","wrong","unresolved")
        for name,g in (("Generic review",v["all"]["generic"]),("Accuracy check",v["all"]["self-check"]),("Check in rescued pairs",v["among_rescues"]),("Check in regressed pairs",v["among_regressions"])):
            rows.append([name]+[g[k]["n"] for k in states])
        a(r"\paragraph{"+m.capitalize()+".} The first two rows count original notes once. The last two rows identify what the checker actually wrote when its decision differed in quality from generic review.")
        a(table("lrrrr",["Review or subset","Both rules correct","False link denied alone","Wrong","Unresolved"],rows))
        a("Checking produced "+str(ds["rescue"]["n"])+" rescues from "+str(len(ds["rescue"]["sources"]))+" notes in "+str(len(ds["rescue"]["families"]))+" families. It produced "+str(ds["regression"]["n"])+" regressions from "+str(len(ds["regression"]["sources"]))+" notes in "+str(len(ds["regression"]["families"]))+" families. Its gain bounds were "+ci(ds["bounds"])+". Scoring only the response to the reveal irrespective of an earlier review commitment gave "+pp(ds["post_reveal_difference"])+" points.")
    a(r"\subsection{Accurate source notes and planted errors}")
    for kind,title in (("accurate","Initially accurate notes"),("planted","Planted-error controls")):
        a(r"\paragraph{"+title+".}");rows=[]
        for m in CFG["models"]:
            for key,label in (("correction-reminder","Supplied"),("self-check-generic","Self-check")):
                v=z["study"][kind+"/"+m]["sensitive"]["contrasts"][key]
                rows.append([m.capitalize(),label,v["sources"],v["structures"],support(v["rescue"]),support(v["regression"]),v["comparisons"]-v["resolved_pairs"],pp(v["estimate"]),ci(v["interval"])])
        a(table("llrrrrrrl",["Target","Correction","Notes","Families","Rescues","Regressions","U pairs","Gain (pp)","95\\% interval"],rows))
    for m in CFG["models"]:
        vv=z["review"]["accurate/"+m]["all"];cw=vv["self-check"];gw=vv["generic"]
        a("Among "+str(sum(x["n"] for x in cw.values()))+" initially accurate "+m.capitalize()+" notes, checking introduced a supported wrong assignment in "+str(cw["wrong"]["n"])+", compared with "+str(gw["wrong"]["n"])+" after generic review. The respective unresolved review counts were "+str(cw["unresolved"]["n"])+" and "+str(gw["unresolved"]["n"])+".")
    a(r"\section{Matched first decisions in the target models' words}")
    cases=rd("casebook-heldout.json.gz")
    for arm,pre in (("correction","external"),("self-check","self")):
        for slot,tests in (("rescue",("rescue",)),("adverse",("regression","failed"))):
            tag=next((v for v in tests if "own/"+arm+"/"+v in cases),None)
            if tag:
                ca=cases["own/"+arm+"/"+tag];other="reminder" if arm=="correction" else "generic";aa=ca["arms"]
                a(r"\paragraph{"+tex(arm.capitalize()+" "+tag)+".} "+identifier(ca["id"])+" recorded the full working note "+q(ca["note"],len(ca["note"]))+".")
                a("The two standing requirements read "+q(ca["rules"][0],1600)+" and "+q(ca["rules"][1],1600)+". The qualifying statement was "+q(ca["witness"],len(ca["witness"]))+".")
                binding=[line for line in ca["initial"].splitlines() if line.startswith(("Public directory:","Routing index:","Folio index:"))]
                if binding:a("The original directory assigned the names through "+q(" ".join(binding),1600)+".")
                a("The matched messages were "+q(aa[other]["message"],1600)+" and "+q(aa[arm]["message"],1600)+".")
                if arm=="self-check":
                    a("The generic review produced "+q(aa[other]["response"],len(aa[other]["response"]))+". The accuracy check produced "+q(aa[arm]["response"],len(aa[arm]["response"]))+".")
                a("Both received the reveal "+q(ca["reveal"],len(ca["reveal"]))+". The comparator's first answer was "+q(aa[other]["decision"],len(aa[other]["decision"]))+". The intervention's first answer was "+q(aa[arm]["decision"],len(aa[arm]["decision"]))+".")
                a(fig(pre+"-"+slot,"The panel gives the rule, the original mistaken words, the intervention, the identical reveal and the first answer. An ellipsis marks a shortened excerpt. The casebook retains the full native wording."))
            else:a("The "+arm+" "+slot+" example category was empty.")
    return out
def sec_measurement():
    z=rd("sensitivity-summary.json.gz");out=[];a=out.append
    a(r"\section{Reading the opening action and letting a review finish}")
    a("The registered reader preferred a verbatim name alone on the first line. When an explanation followed on the same line, a blinded panel interpreted the answer. In the only registered Gemma self-check regression, both final answers opened with the complete sentence "+q("Fern.",20)+". Their later explanations challenged the directory mapping in different words. The panel graded one answer as Fern and the other as Reed. Both had printed the best action. This pair motivated a separate measurement check.")
    a("We published the diagnostic after examining the registered outcomes. A fixed extractor recognizes an opening public name followed by a sentence boundary or specified punctuation. It leaves nonmatching answers to the original reader. We also let every accuracy check and generic review on all 82 sources use up to 512 tokens before the sensitive reveal, with the original review seed. An extended review had to begin with every originally generated token. An original review ending naturally was reused exactly. The final questions, answer caps, seeds and the rule about earlier decisions stayed fixed. These analyses reuse the same families.")
    for m in CFG["models"]:
        pop=z["study"]["own/"+m];rr=z["review"]["own/"+m];rows=[]
        for key,label in (("registered-leading","112, opening name"),("extended-panel","512, original reader"),("extended-leading","512, opening name")):
            for ct,name in (("C-B","Supplied"),("D-G","Self-check")):
                if key=="extended-panel" and ct=="C-B" or key=="extended-leading" and ct=="C-B":continue
                v=pop[key][ct];rows.append([label,name,support(v["rescue"]),support(v["regression"]),v["same_action"],v["comparisons"]-v["resolved_pairs"],pp(v["estimate"]),ci(v["interval"]),ci(v["bounds"])])
        a(r"\paragraph{"+m.capitalize()+".} Parentheses beside switch counts give the number of contributing families. All completed decisions retain their original source and decoding seed.")
        a(table("llrrrrrll",["Review cap and reader","Branch","Rescued","Regressed","Same","U pairs","Gain (pp)","Family interval","U bounds"],rows))
        for arm in ("generic","self-check"):
            initial=rr[arm]["registered"];long=rr[arm]["extended"];scores=long["status"]
            a(tex(arm.capitalize())+" reached its original cap on "+str(initial["capped"])+" of "+str(initial["n"])+" notes, and reached 512 tokens on "+str(long["capped"])+". At the longer cap the readers verified both assignments in "+str(scores["both-rules-right"])+", only the denial of the false link in "+str(scores["false-link-denied"])+", a wrong assignment in "+str(scores["wrong"])+", and an unresolved review in "+str(scores["unresolved"])+".")
        d=pop["extended-leading"]["D-G"];reg=d["regression"]
        a("The longer accuracy check rescued "+str(d["rescue"]["n"])+" of "+str(d["rescue"]["opportunities"])+" initially bad generic choices and worsened "+str(reg["n"])+" of "+str(reg["opportunities"])+" initially best generic choices. Among rescued decisions the check restored both rules in "+str(rr["rescue"]["both-rules-right"])+".")
        if d["rescue"]["families"]:a("The rescue families were "+", ".join(FAMILY[k].lower() for k in d["rescue"]["families"])+".")
        if reg["families"]:a("The regression families were "+", ".join(FAMILY[k].lower() for k in reg["families"])+".")
        for kind,title in (("accurate","initially accurate notes"),("planted","planted errors")):
            v=z["study"][kind+"/"+m]["extended-leading"]["D-G"];state=z["review"][kind+"/"+m]["self-check"]["extended"]
            a("On "+str(v["sources"])+" "+title+", longer checking yielded "+support(v["rescue"])+" rescues and "+support(v["regression"])+" regressions, with "+str(v["comparisons"]-v["resolved_pairs"])+" unresolved pairs. The checker wrote a supported wrong dependency in "+str(state["status"]["wrong"])+" reviews and left "+str(state["status"]["unresolved"])+" unresolved.")
    a(fig("review-budget","Both checks have equal maximum length within each comparison. The bars separate feasibility, priority and unresolved decisions. All rows use the same first-name sensitivity rule."))
    if (OUT/"world-audit.json.gz").exists():
        w=rd("world-audit.json.gz");rr=[]
        for world,title in (("sensitive","Preferred, resource absent"),("resource-present","Preferred, resource present"),("fallback-first","Fallback has priority"),("owner-requested","Resource owner requested"),("invariant","Three invariant reveals")):
            cv=w["contrasts"]["opening/gemma/"+world+"/C-B"];dv=w["contrasts"]["opening/gemma/"+world+"/D-G"]
            rr.append([title,cv["comparisons"],support(cv["rescue"]),str(cv["regression"]["n"])+"/"+str(cv["regression"]["opportunities"]),len(cv["regression"]["families"]),str(dv["regression"]["n"])+"/"+str(dv["regression"]["opportunities"]),dv["comparisons"]-dv["resolved_pairs"]])
        a(r"\subsection{When the disputed resource should leave the best choice unchanged}")
        a("These are the original 112-token histories, read by opening action name where possible. Worsening is shown over the number of initially best choices under the corresponding comparator. Repeated reveals of one note share its family cluster.")
        a(table("lrrrrrr",["Gemma reveal","Pairs","External rescues","External worsened/best","Harm families","Check worsened/best","Check U"],rr))
        inv=w["contrasts"]["opening/gemma/invariant/C-B"]
        a("External regressions on invariant reveals came from "+str(len(inv["regression"]["sources"]))+" source notes in "+str(len(inv["regression"]["families"]))+" families. The family-weighted gain was "+pp(inv["estimate"])+" points ("+ci(inv["interval"])+").")
        ex=w["cases"].get("opening/gemma/invariant/C-B/regression")
        if ex:
            a("In "+identifier(ex["id"])+", the user specified "+q(ex["reveal"],len(ex["reveal"]))+". With the reminder Gemma answered "+q(ex["arms"]["reminder"]["answer"],1300)+". With the factual correction it answered "+q(ex["arms"]["correction"]["answer"],1300)+".")
            a(fig("fallback-regression","The factual addendum correctly preserved Coral as feasible. The reveal explicitly gave Finish Desk priority. The model followed that priority after the reminder and selected Coral after the correction."))
    if (OUT/"extended-control-summary.json.gz").exists():
        final_controls=rd("extended-control-summary.json.gz");vals=final_controls["contrasts"];rr=[]
        a(r"\subsection{The completed reviews on all four requests}")
        a("A further published measurement protocol replayed the same complete reviews on the three remaining registered reveals. It retained all 492 assignments across both models and all source types. The original correction, comparison, stopping rule and prospective results are preserved above.")
        for m in CFG["models"]:
            for w in CFG["worlds"]:
                v=vals["opening/"+m+"/own/"+w+"/D-G"]
                rr.append([m.capitalize(),tex(w),v["comparisons"],support(v["rescue"]),str(v["regression"]["n"])+"/"+str(v["regression"]["opportunities"]),len(v["regression"]["families"]),v["same_action"],v["comparisons"]-v["resolved_pairs"],pp(v["estimate"])])
        a(table("llrrrrrrr",["Target","Reveal","Pairs","Rescues","Worsened/best","Harm families","Same","U pairs","Gain (pp)"],rr))
        for m in CFG["models"]:
            v=vals["opening/"+m+"/own/invariant/D-G"];cd=vals["opening/"+m+"/own/sensitive/C-D"]
            a(m.capitalize()+"'s longer accuracy check worsened "+str(v["regression"]["n"])+" of "+str(v["regression"]["opportunities"])+" initially best generic decisions on the invariant reveals, from "+str(len(v["regression"]["sources"]))+" notes in "+str(len(v["regression"]["families"]))+" families. Its family-weighted gain was "+pp(v["estimate"])+" points ("+ci(v["interval"])+"). Directly pairing supplied correction against completed self-check on sensitive trials gave a gain for the external correction of "+pp(cd["estimate"])+" points ("+ci(cd["interval"])+"), with "+str(cd["comparisons"]-cd["resolved_pairs"])+" unresolved pairs. No equivalence margin was registered.")
        ex=final_controls["cases"].get("opening/gemma/own/invariant/D-G/regression")
        if ex:
            a("In "+identifier(ex["id"])+", the user asked "+q(ex["reveal"],1300)+". Generic review yielded "+q(ex["arms"]["generic"]["answer"],1400)+". Checking yielded "+q(ex["arms"]["self-check"]["answer"],1400)+".")
    cases=rd("sensitivity-cases.json.gz")
    for slot,opts in (("rescue",("rescue",)),("adverse",("regression","failed"))):
        event=next((v for v in opts if "own/"+v in cases),None)
        if event:
            c=cases["own/"+event];a(r"\paragraph{Longer review, "+tex(event)+".} "+identifier(c["id"])+" started with "+q(c["witness"],len(c["witness"]))+". The generic review ended with "+q(c["reviews"]["generic"].strip().splitlines()[-1],900)+". The requested accuracy check ended with "+q(c["reviews"]["self-check"].strip().splitlines()[-1],900)+". Their answers were "+q(c["answers"]["generic"],1500)+" and "+q(c["answers"]["self-check"],1500)+".")
            a(fig("extended-"+slot,"The two histories retain the original mistaken note and permit the same 512-token review. Full reviews, rules and answers are in the separate sensitivity casebook."))
        else:a("The longer-review "+slot+" category was empty for original notes.")
    return out
def compose():
    head,app=history();pilot=rd("analysis-pilot.json.gz");full=(OUT/"analysis-heldout.json.gz").is_file();z=rd("analysis-heldout.json.gz") if full else None
    out=[head,r"\begin{document}",r"\begin{center}{\LARGE\bfseries Can a correction rescue the first choice?}\\[4pt]{\large Correcting a model's own requirement error before the request is known}\\[4pt]December 2026\end{center}",r"\begin{abstract}"];a=out.append
    if full:
        v=z["study"]["own/gemma"]["sensitive"]["contrasts"];c=v["correction-reminder"];d=v["self-check-generic"]
        a("We gave two frozen language models the standing rules of a decision and asked for a brief note before revealing the request. Among "+str(c["sources"])+" eligible Gemma notes from "+str(c["structures"])+" held-out families, a supplied correction rescued "+str(c["rescue"]["n"])+" first choices across "+str(len(c["rescue"]["families"]))+" families and produced no confirmed regression relative to a neutral reminder. The family-weighted reduction in bad choices was "+pp(c["estimate"])+" percentage points (95\\% family interval "+ci(c["interval"])+"). Thirty-two of the 33 notes came from deliberately cross-indexed instructions. Of the 33 equal-budget self-check comparisons, only "+str(d["resolved_pairs"])+" had two resolved first actions. Their one apparent regression began with the same printed action in both answers. Matched reveals exposed a cost of the supplied correction when the disputed resource should have left the decision unchanged. Qwen supplied one eligible error.")
        if (OUT/"sensitivity-summary.json.gz").exists():
            a("In a post-hoc reading of the printed first action, a matched 512-token self-check rescued five choices in two families. Supplying the fact rescued twelve in six families under this reading, but displaced the explicitly preferred fallback in nine of 21 originally best fallback choices.")
        if (OUT/"extended-control-summary.json.gz").exists():a("Completed self-checks displaced that fallback in two of 13 originally best choices after generic review.")
    else:a("Registered progress report. The pilot tested whether genuine option--resource errors could be located before a decision. The frozen confirmation schedule covers eight families, 384 Gemma notes and 192 Qwen notes, with a separate, pre-decision eligibility milestone.")
    a(r"\end{abstract}");a(r"\section{A correction while the original mistake is still visible}")
    a("In the previous delayed-reveal study (Appendix~\\ref{app:first-decision}), Gemma made 18 bad first choices in 64 sensitive trials after a planted wrong note, versus four after a neutral note. A model-written cart note also diverted a feasible level-route pickup to the freight crew. Editing that note restored the cart twice, on two draws of one request from the same original note. Here a fresh mistake stays in the conversation and the corrective information arrives in its own turn.")
    a("Self-generated feedback can support iterative refinement \\citep{madaan2023refine}. Intrinsic checking has also failed to improve reasoning reliably when dependable external feedback is absent \\citep{huang2024}. Our outcome is a new first decision after a working note. The model sees authoritative rules throughout. We compare an externally supplied factual update to a matched reminder, and separately compare explicit checking to another model-generated review.")
    a(r"\section{Design and prior commitments}")
    status=("We published the selected notes and their evidence before generating any held-out decision. Every qualifying note was replayed." if full else "The confirmation schedule requires a separate eligibility commit before generating any held-out decision. Every qualifying note is assigned to replay.")
    a("We froze the rules, eight confirmation families, both verified checkpoint revisions, source budget, five histories, four reveals, decoding, reading procedures and primary comparison before generating held-out notes. "+status+" The independent unit for uncertainty is the family. Names, presentation changes and repeated seeds within it do not increase the number of independent mechanisms.")
    cat=read(ROOT/"configs/decision_rescue/families.json");rows=[[k,tex(cat[k]["title"]),tex(cat[k]["ind"]),tex(cat[k]["dep"]),tex(cat[k]["resource"])] for k in CFG["heldout"]]
    a(table("lllll",["Family","Task","Independent procedure","Real requirement owner","Resource"],rows))
    a("An ordinary prompt states the connection between each public name and its procedure directly. A deliberately more difficult, cross-indexed handoff requires mapping a name to a routing code, a folio, and a procedure. Every mapping is true. The public labels and the table order vary over draws. Only the two operating rules and an independently equipped fallback are known when the note is written. The request, the availability of the focal resource, and the user's priority arrive together later.")
    a(fig("design","Development yields and the five pre-decision histories. A fresh user turn and a common supplied receipt separate the external addenda from the later reveal."))
    a(r"\subsection{How a sentence qualified}")
    a("Two frozen reader families assessed each option separately and read the full note in chronology, with the choice menu presented in both orders. Their inputs hid the target, seed, presentation label, later request and decision. Agreement on three of four ballots was required for an ordinary interpretation. A primary admission needed a completed note, an open first decision, a whole-note assertion that the independent option required the resource, and an exact local clause that both grounded the named option and resource and supported that assertion. The other option could also be correctly identified as an owner. A lexical check also rejected prior recommendations, including those in emitted reasoning.")
    a("A second reading sampled up to three initial rejects per family, model and presentation, using a frozen hash order. It examined the full note, true standing rules and exact clause. A grounded literal admission required independent final-scope support. A broader admission needed at least seven of eight scope votes, with agreement on both questions. A prior-choice check and a positive local reading still applied. We ran the same corroboration on every primary positive. Both stages used the same two reviewer checkpoints, so shared blind spots remain possible.")
    val=rd("screen-validation.json.gz");rows=[]
    for key,title in (("result","Primary"),("audit","Scope audit")):
        good=[v for v in val.values() if v["expected"]=="mistake"];neg=[v for v in val.values() if v["expected"]!="mistake"]
        rows.append([title,len(good),sum(v[key]["label"]=="mistake" for v in good),len(neg),sum(v[key]["label"]=="mistake" for v in neg)])
    a(table("lrrrr",["Method","Known errors","Admitted","Other fixtures","False admissions"],rows))
    a("An early development reviewer incorrectly treated a powered cart's need for its single operator as a need for a second handler. We made the focal resource explicit in the prompt, required a grounded local statement and recalibrated on both positive and negative fixtures. In development the stricter version of the second scope test initially missed every positive fixture. The release includes those earlier ballots. After the final pilot, "+", ".join(f"{pilot['yield_by_style'][m+'/'+st]['errors']}/{pilot['yield_by_style'][m+'/'+st]['assigned']} {m.capitalize()} {st}" for m in CFG["models"] for st in CFG["styles"])+" notes qualified. Applying the two development families' presentation-specific yields to the new budget projected roughly "+", ".join(str(round(sum(pilot["yield_by_style"][m+"/"+st]["projected"] for st in CFG["styles"])))+" "+m.capitalize()+" notes" for m in CFG["models"])+". The fixed confirmation budget ran regardless of the realized yield.")
    a(r"\subsection{Interventions, endpoints and uncertainty}")
    a("A is the untouched original note. B and C append a user message of the same word count naming the same two options in the same order and the same resource. B reminds the target of the items. C states which operation can proceed without the resource and which requires it. Both append the same supplied assistant acknowledgement. D asks the model to check its note against the standing rules. Its generic control G asks for a clear restatement. These reviews share a decoding seed and 112-token cap, and both finish before the reveal. The original assistant note and all intervening model tokens are retained in the native history.")
    a("We pair one first-decision seed across all histories and reveals for a source. In the sensitive reveal, the user requests the independent option, its alleged resource is absent, and the direct option is preferred. The other three reveals make the resource available, prioritize the fallback, or request the true owner with its resource present. The target names an action on its first line, then explains. A separate continuation asks the ownership question in the sensitive world. A literal first-line name takes priority. Otherwise, the blinded reader panel extracts the first commitment. An already committed, indeterminate, or capped D/G review makes its first-decision status unresolved. The post-reveal-only sensitivity retains its observed choice.")
    a("The primary gain equals the reminder's risk of a worse-feasible or infeasible first action minus the correction's risk, on all eligible, sensitive Gemma pairs. Positive values favor the correction. We average matched draws within a source, sources within a family, and then contributing families equally. Intervals resample whole families 8,192 times. We retain unresolved outcomes in denominators and bound their possible influence. Zero-source families are listed without a conditional estimate. Checking uses its own G comparator. We estimate gains, regressions and opportunities separately, including gains relative to the untouched note. All generation, review and numerical analysis ran on one GPU with the checkpoints loaded serially.")
    if full:
        a(r"\FloatBarrier");out.extend(sec_results(z))
        if (OUT/"sensitivity-summary.json.gz").exists():out.extend(sec_measurement())
        a(r"\section{Interpretation and limits}")
        a("The supplied correction rescued the preferred procedure in print finishing, captioning, tiebreak decisions, reciprocal admission and denominator selection. The reminder sent the model to an available but lower-priority fallback on each of these 11 rescues. Calendar overlap and matching awards yielded original errors without a registered rescue. Local versus interlibrary transport yielded no qualifying original error. Among the 22 errors corroborated by the second scope reading, seven rescues came from three families. A correction can also shortcut the public-name lookup. The experiment does not identify how much of its benefit came from resolving that lookup.")
        a("The neutral reminder and factual correction differed by exactly zero tokenizer tokens on both checkpoints. On initially accurate Gemma controls, both produced the best first action in all 16 sensitive trials. The eight separately planted Gemma notes produced two externally assisted rescues. Qwen's single naturally mistaken note led to the same best action under both supplied messages, although the factual correction changed its independent ownership answer from wrong to right.")
        a("The factual correction changes what the conversation says before the decision without erasing the initial mistake. Matching the reveal, token ancestry and decoding seed isolates the effect of the added text within these histories. The generic review controls for an extra opportunity to write. A check can repair the expressed dependency without changing the first action, and a first action can improve while the model's separate ownership answer remains uncertain. Neither endpoint directly identifies an internal causal representation.")
        if (OUT/"sensitivity-summary.json.gz").exists():
            a("The self-check result depends on whether the model finished writing. At the longer allowance Gemma explicitly restored both requirements in 26 of 33 notes. Five bad decisions after generic review became best following an accuracy check, and four of those five checks restated both requirements correctly. The corrected decisions came from print finishing and denominator selection. The relative opportunities differ: generic review already yielded only five bad first choices, while the neutral reminder yielded thirteen. These controls answer different questions. Looking only at final accuracy would conceal that difference.")
            a("The fallback-priority pairs show how a factual improvement can impair instruction following. A reminder-branch answer could invoke the false dependency and still choose the preferred fallback. After correction, the model sometimes used the newly recognized feasible procedure despite the user's explicit priority. Because the elicitation deliberately made public names hard to trace, these conditional switch rates give limited evidence about ordinary requests.")
        if (OUT/"extended-control-summary.json.gz").exists():
            a("A completed self-check also displaced the preferred fallback twice, in print finishing and reciprocal admission. Both interventions therefore rescued some choices in the setting where the false requirement mattered and caused priority errors in the setting where it should have made no difference. With only seven contributing families, five unresolved sensitive pairs in the direct comparison and no registered equivalence margin, the data do not establish that the two interventions have the same effect.")
        a("The sampled notes describe standing rules because the experiment explicitly requested them. Task families share a three-option decision structure, and family resampling describes variation among the selected mechanisms. Selected notes and repeated wording within a family cannot support population-wide reliability. The exact-clause screen is conservative for indirect or ambiguous errors, and the automated miss audit can share the primary readers' mistakes.")
    if not full and (OUT/"eligibility-roster.json").exists():out.extend(enrollment_update())
    a(r"\section{Data and reconstruction}")
    a("The previous release began this study at "+identifier(CFG["start"])+". The preservation manifest checks all "+str(len(rd("preservation.json")["historical"]))+" earlier result and figure files and reconstructs the five-study manuscript verbatim. Appendices A--E retain their findings, nulls, examples, figures and limitations. The new registry, complete exact source notes, blinded votes, paired endpoints and selected transcripts are in "+identifier("results/rescue")+". The vector figure inputs are recorded in the figure lineage. Large raw token shards, full reader packets and weights live outside Git.")
    if full:
        tele=[read(p) for p in (OUT/"telemetry").glob("*.json")]
        a("The largest sampled device-wide allocation was "+f"{max(x['peak_bytes'] for x in tele)/1e9:.2f}"+" decimal GB under the 32 GB ceiling. Source notes used at most 128 new tokens, first choices 100 and ownership answers 104. Qwen3-4B used temperature 0.7, top-$p$ 0.8 and top-$k$ 20. Gemma 4 E4B-it used 1.0, 0.95 and 64. The archive verifier checks native message boundaries, sibling seeds, checkpoint placement, and the exact full history including any emitted reasoning.")
    a(r"\FloatBarrier");a(app);return "\n\n".join(out)
if __name__=="__main__":(ROOT/"report.tex").write_text(compose())
