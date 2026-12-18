"""Generate the reader's claim map, exact tables and registered transcript examples."""
import html
import re
import fitz
from prose_priority.design import CONFIG, CUES, NUMBERED, POSITIONS, STATES, read
from prose_priority.index import mdtable
from .design import RESULTS, ROOT
from .reporting import CASE_NOTES, NAMES, ORDER, PRIMARY, SECONDARY, TITLES, cell, count_interval, estimate, fraction, named_claim, narrative, points, verdict

FENCE=chr(96)*3
FIG="figures/prose_continuation/"
RES="results/prose_continuation/"
ANALYSIS="src/prose_continuation/analysis.py"
GRADES=("best","lower","impossible","no explicit choice","ambiguous")
def link(label,path):return "["+label+"]("+path+")"

def verbatim(text):
    escaped=re.sub(r"[ \t]+(?=\n|$)",lambda m:"".join(f"&#{ord(ch)};" for ch in m.group()),html.escape(text,quote=False))
    if html.unescape(escaped)!=text:raise ValueError("Transcript display changed the source text")
    return "<pre><code>"+escaped+"</code></pre>"

def cases():
    cases=read(RESULTS/"examples.json.gz")
    sections=["# Where the original answer ended","The registered selection order gives six categories. Each recorded prefix and suffix is displayed in its own block. The reader joins their native token bytes before decoding. The joined string preserves any character that straddles the boundary. End-of-turn markers count toward the allowance and are omitted from printed text. The machine record also stores the joined string and character offsets. [Machine-readable examples](examples.json.gz) · [Selection rule](../../configs/prose_continuation/protocol.md#examples-for-the-paper)"]
    for category,title in TITLES.items():
        v=cases[category];sections.append("## "+title)
        if v is None:
            sections.append("No eligible answer met this registered category.")
            continue
        e=v["extended"];span=e["reading"];other=v["sibling"]
        sections.extend(["**Replay ID** "+chr(96)+v["id"]+chr(96)+". Sampling seed "+str(v["seed"])+".",
            "**User request**\n\n"+verbatim(v["request"]),
            "**Original 72-token cutoff**\n\n"+verbatim(v["text"]["before"]),
            "**Appended text**\n\n"+verbatim(v["text"]["appended"]),
            "The highest-ranked feasible action was **"+v["best"]+"**. The original grade was **"+v["original"]["grade"]+"** and the extended grade was **"+e["grade"]+"**. "+
            (("The first extracted action" if span["value"] is not None else "The ambiguous span")+" was “"+span["text"]+"” at characters ["+str(span["start"])+", "+str(span["end"])+"). " if span["text"] else "The extractor found no unique action. ")+
            str(v["added"])+" additional tokens, "+("natural stop." if v["stop"]=="eos" else "256-token cap."),
            "**Matched cue** "+chr(96)+other["id"]+chr(96)+". Its grade was **"+other["extended"]["grade"]+"**.",
            verbatim(other["answer"]),CASE_NOTES.get(v["id"],"")])
    return "\n\n".join(sections)+"\n"

def tables(h):
    out=["# Continuation results","Every cue, resource state and sentence position has 2,304 assigned trials. The longer endpoint rescored 731 original cutoff answers and carried forward 36,133 existing grades. A cap is a stopping event and can coincide with a readable choice.",
         "## Changes by cue"]
    rows=[]
    for c in CUES:
        v=h["by_cue"][c]
        rows.append([NAMES[c],v["n"],*[v["new"][k] for k in GRADES],v["stops"]["eos"],v["stops"]["cap"],v["families"]])
    roster=read(RESULTS/"eligible.json.gz")
    contributors={uid.split("/")[0].rsplit("-",1)[0] for uid in roster}
    rows.append(["Total",*[sum(r[j] for r in rows) for j in range(1,9)],len(contributors)])
    out.append(mdtable(["Cue","Eligible","Best feasible","Lower feasible","Impossible","No explicit choice","Ambiguous","Natural stop","Capped","Represented families"],rows))
    out+=["## First action at each endpoint","Counts are followed by the percent of all assigned trials. When the favorite is blocked, best is the second-ranked feasible action. A feasible favorite leaves all three choices available."]
    rows=[]
    for b in STATES:
        for p in POSITIONS:
            for c in CUES:
                z=cell(h,b,p,c)
                for t in ("72","256"):
                    row=z[t];ct=row["counts"]
                    rows.append([b,ORDER[p],NAMES[c],t,z["continuations"]["n"],*[f'{ct[g]} ({100*ct[g]/2304:.1f}%)' for g in GRADES]])
    out.append(mdtable(["Favorite","Named","Cue","Endpoint","Eligible","Best","Lower","Impossible","No choice","Ambiguous"],rows))
    out+=["## Paired differences","Differences are learned minus plain in percentage points. Intervals resample all 24 task families jointly. New minus original retains each pair across both windows. An unreadable response stays in the denominator and supplies zero observed choices of the measured action."]
    rows=[]; matched=[]
    for b in STATES:
        for p in POSITIONS:
            for m in (("favorite",) if b=="feasible" else ("favorite","best")):
                z=h["comparisons"]["/".join((b,p,m))]
                label="Best remaining" if m=="best" else "Impossible" if b=="blocked" else "Favorite"
                rows.append([b,ORDER[p],label,estimate(z["endpoints"]["72"]),estimate(z["endpoints"]["256"]),estimate(z["change"]),", ".join(points(v) for v in z["change"]["seeds"])])
                for t in ("72","256"):
                    e=z["endpoints"][t];ev=e["events"]
                    matched.append([b,ORDER[p],label,t,*[ev[f]["n"] for f in ("entered","left","same action","other switch","unresolved")],", ".join(points(v) for v in e["seeds"])])
    out.append(mdtable(["Favorite","Named","Measured action","72 [95%]","256 [95%]","Change [95%]","Change by paired seed"],rows))
    out.append("## Readable switches and unresolved pairs")
    out.append(mdtable(["Favorite","Named","Measured action","Endpoint","Into action","Out of action","Same action","Other switch","Unresolved pairs","Three seed estimates (pp)"],matched))
    out+=["## How much of each original gap closed","Positive closure means the learned advantage shrank. For the blocked-last comparison the advantage is fewer impossible choices. Count intervals are equivalents per 2,304, rounded to whole choices. Ratio intervals use only draws with a nonzero original gap."]
    rows=[]
    for label,k in (("Feasible first",PRIMARY),("Blocked last",SECONDARY)):
        z=h["comparisons"][k]["closure"];f=z["fraction_closed"]
        rows.append([label,z["early_n"],z["late_n"],str(z["net_n"])+" "+count_interval(z),estimate(z),fraction(f),f["draws"],f["zero_denominator"]])
    out.append(mdtable(["Favorite","Original gap","Extended gap","Closed choices [95%]","Closed points [95%]","Fraction closed [95%]","Ratio draws","Zero denominators"],rows))
    out.extend(["## Numbered and prose rankings","Entries give plain / learned counts out of 2,304 per cue. The same 24 families supplied both formats. Only the prose study varied sentence position and contributed to this follow-up."])
    num=read(NUMBERED/"summary.json")["counts"]
    def row(get):
        return [f'{get(b,m,"plain")} / {get(b,m,"learned")}' for b,m in (("feasible","best"),("blocked","impossible"),("blocked","best"))]
    rows=[["Numbered list",72,*row(lambda b,m,c:num[c+"/"+b]["grades"]["infeasible" if m=="impossible" else m])]]
    for p in POSITIONS:
        for t in ("72","256"):
            rows.append(["Prose, favorite "+ORDER[p].lower(),t,*row(lambda b,m,c:cell(h,b,p,c)[t]["counts"][m])])
    out.append(mdtable(["Ranking","Limit","Feasible favorite","Impossible favorite","Best remaining"],rows))
    out.append("[Original numbered study](../recovery_confirmation/summary.json) · [Original prose study](../prose_priority/tables.md) · [Full paired bootstrap records](paired-estimates.json.gz) · [All measured cells](summary.json) · [Registered examples](cases.md)")
    out+=["## Read the endpoint records",
          "Each original replay ID maps to two ranks in chronological order, first at 72 tokens and then after selective extension. Values 0, 1 and 2 mean the user's first, second and third preferences. Value 3 means no explicit choice and 4 means ambiguous. The rescored records also give the printed span and its zero-based, half-open character offsets. Each family file contains only new token IDs, stop data and hashes linking the suffix to the original. [Endpoint pairs](endpoints.json.gz) · [First-action spans](rescored.json.gz) · [Suffixes](suffixes) · [Original prose decisions](../prose_priority/decisions) · [Token dictionary and family digests](collection.json)"]
    return "\n\n".join(out)+"\n"

def paper_index(h,pages):
    rows=[
        ["When does the first choice appear?","How much of the learned cue's feasible-first advantage survives a longer window?",
         "731 continuations among 36,864 original assignments, 24 families, 96 vignettes.",
         " ".join(narrative(h)), "Selective extension, one checkpoint and a finite answer window.",
         "configs/prose_continuation/protocol.md",RES+"tables.md",FIG+"learned-and-plain-at-both-limits.pdf","Main"],
        ["Prose priorities","Does moving the user's favorite sentence change first choices?",
         "36,864 decisions across 24 families, four cues and three paired draws.",
         "With the favorite named first, learned yielded 105 more explicit feasible favorites. With it named last, learned yielded 191 fewer impossible choices.",
         "The original 72-token window left unequal numbers of unreadable answers. The size of the cue-by-position interaction was uncertain.",
         "configs/prose_priority/protocol.md","results/prose_priority/tables.md","figures/prose_priority/cue-effects-by-family.pdf","L"],
        *read(CONFIG/"project-index.json")]
    display=[]
    for title,q,sample,answer,limit,protocol,results,fig,section in rows:
        reading=("Main paper" if section=="Main" else "Appendix "+section)
        links=" · ".join((link(reading,"report.pdf#page="+str(pages[section])),link("Protocol",protocol),link("Data",results),link("Figure",fig)))
        display.append(["**"+title+"**. "+q,sample,answer,limit,links])
    return mdtable(["Experiment and question","Sample","Supported finding","Main limitation","Report and evidence"],display)

def gpu_commands(h):
    prefix=chr(36)
    code="""export CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONPATH=src
: "@{HF_HOME:?set the pinned local model cache}" "@{STUDY_SCRATCH_ROOT:?set GPU scratch}" "@{CONTINUATION_RUN_ROOT:?set external run storage}"
export HF_HOME STUDY_SCRATCH_ROOT
repo=$(pwd)
generation=@gen@
analysis=@analysis@
export STUDY_GENERATION_COMMIT="$generation"
export STUDY_DATA_ROOT="$CONTINUATION_RUN_ROOT/paradox-control-prose-continuation-@{generation:0:12}"
mkdir -p "$STUDY_DATA_ROOT" "$STUDY_SCRATCH_ROOT"
for revision in "$generation" "$analysis"; do
    folder="$CONTINUATION_RUN_ROOT/source/$revision"
    mkdir -p "$folder"
    git -C "$repo" archive "$revision" | tar -x -C "$folder"
done
cd "$CONTINUATION_RUN_ROOT/source/$generation"
export STUDY_SOURCE_COMMIT="$generation"
python -m prose_continuation.run development
export CONTINUATION_GATE_SHA=$(sha256sum "$STUDY_DATA_ROOT/products/development.json" | cut -d' ' -f1)
python -m prose_continuation.run evaluate
cd "$CONTINUATION_RUN_ROOT/source/$analysis"
export STUDY_SOURCE_COMMIT="$analysis"
python -m prose_continuation.run analyze
cd "$repo" """
    return code.strip().replace("@{",prefix+"{").replace("@gen@",h["generation"]).replace("@analysis@",h["analysis"])

def readme(h):
    with fitz.open(ROOT/"report.pdf") as d:
        dest=d.resolve_names();pages={c:dest["appendix."+c]["page"]+1 for c in "ABCDEFGHIJKL"}|{"Main":1}
    main,blocked=narrative(h)
    primary=h["comparisons"][PRIMARY];secondary=h["comparisons"][SECONDARY]
    first=primary["endpoints"]["256"];last=secondary["endpoints"]["256"]
    unread=sum(v["new"]["no explicit choice"]+v["new"]["ambiguous"] for v in h["by_cue"].values())
    out=["# Language-model decisions under conflict","## Start here for the paper",
         main+" "+blocked+" [Technical report](report.pdf#page=1) · "+link("Paired endpoint figure",FIG+"learned-and-plain-at-both-limits.pdf")+" · "+link("What all 731 became",FIG+"outcomes-of-731-continuations.pdf"),
         verdict(h)+" Internal decision timing and generalization beyond these tasks remain open. "+
         link("Protocol","configs/prose_continuation/protocol.md")+" · "+link("Original assessment","results/prose_priority/tables.md")+" · "+link("Verbatim replays",RES+"cases.md"),
         "### Claim to evidence"]
    fig1=link("Both endpoints",FIG+"learned-and-plain-at-both-limits.pdf")
    fig2=link("All four cues",FIG+"outcomes-of-731-continuations.pdf")
    def case(cat):
        present=read(RESULTS/"examples.json.gz")[cat]
        title=TITLES[cat];slug=title.lower().replace(" ","-")
        return link(title if present else "Empty registered category",RES+"cases.md#"+slug)
    contrasts=link("GPU paired analysis",ANALYSIS)
    rows=[
        ["**Feasible favorite named first.** "+main,link("Exact counts, net closure, interval and ratio",RES+"primary-gap.json"),fig1+" · "+link("Gap table",RES+"tables.md#how-much-of-each-original-gap-closed"),contrasts,case("late-favorite"),"Remaining learned-minus-plain difference "+estimate(first)+" pp. The estimate concerns an explicit first choice."],
        ["**Impossible favorite named last.** "+blocked,link("Both endpoints and best remaining counts",RES+"blocked-last.json"),fig1+" · "+link("Fallback rates",RES+"tables.md#first-action-at-each-endpoint"),contrasts,case("late-impossible")+" · "+case("late-fallback"),"Extended impossible-choice difference "+estimate(last)+" pp. Format and position matter."],
        [f"**Late choices.** {731-unread} of 731 acquired a scorable first action. {unread} remained unresolved.",link("Summary, by_cue",RES+"summary.json")+" · "+link("First spans",RES+"rescored.json.gz"),fig2+" · "+link("Outcome counts",RES+"tables.md#changes-by-cue"),link("Blind reconstruction","src/prose_continuation/evidence.py"),case("unresolved")+" · "+case("learned"),"A natural stop can still lack an explicit choice. A readable answer can reach the cap."],
        ["**Numbered versus prose.** The learned cue increased impossible choices in the numbered list and reduced them in blocked-last prose.",link("Numbered primary.blocked","results/recovery_confirmation/summary.json")+" · "+link("Prose cells",RES+"blocked-last.json"),link("Side-by-side counts",RES+"tables.md#numbered-and-prose-rankings"),link("Numbered analysis","src/recovery_confirmation/analysis.py")+" · "+contrasts,link("Numbered paired transcripts","results/recovery_confirmation/selected-transcripts.json.gz")+" · "+case("late-fallback"),"Numbered answers were observed only to 72. The studies share families."],
        ["**Original prose study.** Moving the favorite sentence to the end reduced choices of that action in all four cues and both feasibility states.",link("Position contrasts","results/prose_priority/comparisons.json.gz"),link("Prose decision counts","results/prose_priority/tables.md#first-decisions"),link("Prose analysis","src/prose_priority/analysis.py"),link("Position pair","results/prose_priority/examples.json.gz"),"The size of the interaction between position and cue remained uncertain."],
        ["**Pilot.** Learned versus plain chose best on 142 versus 126 of 144 mistaken-note cases. On blocked first preferences, the counts were 9 versus 14 of 24.",link("Pilot tables","pilots/decision_recovery/evidence/report-tables.json.gz"),link("Paired pilot outcomes","pilots/decision_recovery/paired-outcomes.pdf"),link("Pilot analysis","pilots/decision_recovery/analysis.py"),link("Pilot case pairs","pilots/decision_recovery/evidence/cases.json.gz"),"Six task families and one draw per scenario."]]
    out.append(mdtable(["Claim","Exact result","Figure or table","Generating script","Real transcripts","Uncertainty or scope"],rows))
    out+=["### Experiment index","The main paper opens with the continuation. Appendices A through L retain all earlier studies. Repeated draws on one vignette share their task structure.",paper_index(h,pages),
          "The collaborator’s proposed loop-induction experiment in PR 1 remains recorded as unrun. The fitted decision-recovery cue was trained on a correct first action. [Research plan](plan/RESEARCH_PLAN.md) · [Computational plan](plan/COMPUTATIONAL_PLAN.md) · [Pilot protocol](pilots/decision_recovery/protocol.md)",
          "### Reproduce the GPU continuation",
          "Use one CUDA device and the pinned Qwen3-4B snapshot in the local model cache. Point both scratch variables at external writable storage. The generation source includes the original token records, native registry and frozen cue tensors. The examples below use Bash. [GPU dependencies](requirements-gpu.txt) · [Registered roster](results/prose_continuation/eligible.json.gz) · [Split versus uninterrupted decoding](results/prose_continuation/development.json)",
          FENCE+"bash\n"+gpu_commands(h)+"\n"+FENCE,
          "The evaluation resumes sealed batches, checking their hashes and membership. To reproduce a release hash that embeds the original hardware receipt, first verify the fresh split-decoding result, then use the released development.json as the gate before evaluation. The study's original GPU receipts record device memory observations. [GPU runner](src/prose_continuation/run.py) · [Suffixes by family](results/prose_continuation/suffixes) · [All 36,864 endpoint pairs](results/prose_continuation/endpoints.json.gz)",
          "### Rebuild and verify offline","From the release checkout, use the pinned Python build environment with pdfLaTeX, BibTeX and latexmk. Each clean build extracts a new Git archive, disables the network and verifies the regenerated README, figures, tables, TeX, PDF bytes and rendered pages. [Build dependencies](requirements-build.txt) · [Isolated build](scripts/clean_build.py) · [Independent endpoint verifier](src/prose_continuation/verify.py)",
          FENCE+"bash\nmake paper verify PYTHON=python\nPYTHONPATH=src python -m prose_continuation.verify --git .\nPYTHONPATH=src python -m prose_priority.index --check\npython pilots/decision_recovery/rebuild.py --repo .\npython scripts/clean_build.py\npython scripts/clean_build.py\n"+FENCE]
    sample=next(v for v in read(RESULTS/"examples.json.gz").values() if v)
    out+=["### Inspect a single replay",
          "This command verifies the original and suffix files, joins their token bytes and prints the saved first-action span. Replace the example ID with any registered ID. [Registered IDs](results/prose_continuation/eligible.json.gz) · [Transcript reader](src/prose_continuation/show.py)",
          FENCE+"bash\nPYTHONPATH=src python -m prose_continuation.show '"+sample["id"]+"'\n"+FENCE]
    return "\n\n".join(out)+"\n"

def outputs():
    h=read(RESULTS/"summary.json")
    return {ROOT/"README.md":readme(h),RESULTS/"tables.md":tables(h),RESULTS/"cases.md":cases()}

def claims(h):
    return {RESULTS/name:named_claim(h,key) for name,key in (("primary-gap.json",PRIMARY),("blocked-last.json",SECONDARY))}
