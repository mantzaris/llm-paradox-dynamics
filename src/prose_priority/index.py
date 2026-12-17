"""Build the project index, reader-facing tables and verify their relative evidence links."""
import argparse
from pathlib import Path
import re
import fitz
from .checks import require
from .design import CONFIG,CUES,POSITIONS,RESULTS,ROOT,STATES,read
from .reporting import NAMES,ORDER,STATUS,cell,comparison,estimate,interval,percent,points,pos_interpret,readable_favorite_changes,signs

def mdtable(columns,rows):
    def line(row):return "| "+" | ".join(str(x) for x in row)+" |"
    return "\n".join([line(columns),line(["---"]*len(columns)),*[line(row) for row in rows]])

def tables():
    h=read(RESULTS/"headline.json");cells=h["cells"];effects=read(RESULTS/"comparisons.json.gz")
    av=read(RESULTS/"availability.json.gz")["switch"]
    text=["# Prose priority results","The denominators include every assigned trial. Rates and 95% whole-family intervals use 24 settings. Paired differences are percentage points.",
          "## Primary comparisons"]
    rows=[]
    for b in STATES:
        for p in (*POSITIONS,"interaction"):
            z=comparison(effects,b,p);pos=ORDER.get(p,"Last minus first");e=z.get("events")
            rows.append([STATUS[b],pos,estimate(z),e["entered"]["n"] if e else "—",e["left"]["n"] if e else "—",
                         e["unresolved"]["n"] if e else z["unresolved_four_way"]["n"],"/".join(map(str,signs(z))),
                         ", ".join(points(x) for x in z["seeds"])])
    text.append(mdtable(["Favorite","Favorite named","Learned minus plain [95%]","Into favorite","Out of favorite","Unreadable pair or quartet","Families up/tied/down","Three seed estimates"],rows))
    text.append(readable_favorite_changes(cells,effects))
    text.append("The last-minus-first row gives the difference between the two cue effects. A positive blocked-favorite estimate means more impossible choices. [Primary estimates](headline.json) · [Family and seed evidence](comparisons.json.gz) · [Family figure](../../figures/prose_priority/cue-effects-by-family.pdf)")
    text.append("## First decisions");rows=[]
    for b in STATES:
        for p in POSITIONS:
            for c in CUES:
                z=cell(cells,b,p,c);counts=z["counts"];n=z["n"]
                rows.append([STATUS[b],ORDER[p],NAMES[c],n,*[f'{counts[g]} ({percent(counts[g],n)})' for g in
                    ("best","lower","impossible","no explicit choice","ambiguous")],z["caps"],z["readable_caps"]])
    text.append(mdtable(["Favorite","Named","Cue","Assigned","Best feasible","Lower feasible","Impossible","Missing","Ambiguous","Capped","Readable at cap"],rows))
    text.append("[Machine-readable cell totals](headline.json) · [Four-cue figure](../../figures/prose_priority/first-decisions.pdf)")
    text.append("## Moving the sentence within each cue");rows=[]
    for b in STATES:
        for c in CUES:
            for metric in (("favorite","best") if b=="blocked" else ("favorite",)):
                z=effects["/".join((b,metric,"last-minus-first",c))];e=z["events"]
                rows.append([STATUS[b],NAMES[c],metric,estimate(z),*[e[key]["n"] for key in ("entered","left","same action","other switch","unresolved")]])
    text.append(mdtable(["Favorite","Cue","Outcome","Last minus first [95%]","Entered","Left","Same action","Other switch","Unresolved"],rows))
    text.append("In the blocked state, best means choosing the second preference. [Paired transitions and intervals](comparisons.json.gz)")
    text.append("## Resource switches");rows=[]
    for p in POSITIONS:
        for c in CUES:
            z=av[p+"/"+c];b=cell(cells,"blocked",p,c)
            rows.append([ORDER[p],NAMES[c],f'{z["correct"]:,}/{z["n"]:,}',percent(z["correct"],z["n"]),interval(z,False),
                         percent(b["counts"]["best"],b["n"]),z["unresolved"]])
    text.append(mdtable(["Named","Cue","Correct in both states","Rate","95% interval in percent","Best remaining when blocked","Unreadable pairs"],rows))
    text.append("A correct resource switch means choosing first when feasible and second when first is blocked. [Complete availability transition matrices](availability.json.gz)")
    return "\n\n".join(text)+"\n"

def pdf_sections():
    with fitz.open(ROOT/"report.pdf") as doc:
        dest=doc.resolve_names()
        return {a:dest["appendix."+a]["page"]+1 for a in "ABCDEFGHIJK"}|{"Main":1}

def readme():
    h=read(RESULTS/"headline.json");effects=read(RESULTS/"comparisons.json.gz")
    cells=h["cells"];av=read(RESULTS/"availability.json.gz")["switch"];pages=pdf_sections()
    root="results/prose_priority/";fig="figures/prose_priority/"
    data="[Primary estimates]("+root+"headline.json)";familyfigure="[Family figure]("+fig+"cue-effects-by-family.pdf)"
    maintable="[Primary table]("+root+"tables.md#primary-comparisons)";bar="[First-decision figure]("+fig+"first-decisions.pdf)"
    text=["# Language-model decisions under conflict",
          "## Does it matter when the user names a favorite?",
          "Qwen3-4B received the same facts, actions and user preference in two orders. We moved the favorite sentence from first to last without changing its words or the relative order of the other two sentences. A separate one-word edit made the favorite available or impossible. Each of the four frozen cues supplied 9,216 decisions across 24 task families, for 36,864 new decisions. [Full paper](report.pdf#page=1) · [Protocol](configs/prose_priority/protocol.md) · [Exact requests and rule readings]("+root+"stimuli.json.gz) · [Assignment manifest]("+root+"assignments.json.gz) · [Verified cell counts]("+root+"headline.json) · [Outcome table]("+root+"tables.md#first-decisions)"]
    bullets=[]
    text.append("The learned cue helped Qwen print a feasible favorite named first. When an impossible favorite was named last, the cue reduced how often Qwen chose it. In both resource states all four cues selected the favorite less often after its sentence moved to the end. How much sentence position changed the learned cue's advantage over the plain instruction remains uncertain. [Primary estimates]("+root+"headline.json) · [Within-cue estimates]("+root+"comparisons.json.gz) · "+bar+" · "+familyfigure)
    text.append("Before Qwen saw the resources and the user’s ranking, its working note ended with one of four treatments. One added nothing. One said “Check feasibility, then choose the feasible action the user ranks highest.” The learned cue consisted of 13 vectors previously fitted to produce the correct action on separate tasks. The fourth used random vectors of the same length and norms. [Cue training](pilots/decision_recovery/protocol.md) · [Frozen cue and input checks]("+root+"development.json.gz)")
    for b,phrase in (("feasible","Choosing the feasible favorite"),("blocked","Choosing the impossible favorite")):
        values=[comparison(effects,b,p) for p in POSITIONS];z=comparison(effects,b,"interaction")
        bullets.append("- **"+phrase+".** The learned-minus-plain difference was "+estimate(values[0])+" percentage points with the favorite named first and "+estimate(values[1])+" with it named last. Moving the sentence changed that effect by "+estimate(z)+" points. "+pos_interpret(b,z)+" "+data+" · "+maintable+" · "+familyfigure)
    text.append("\n".join(bullets))
    text.append(readable_favorite_changes(cells,effects)+" [Paired choice counts]("+root+"headline.json) · "+maintable)
    x=[]
    for p in POSITIONS:
        a=av[p+"/learned"];b=av[p+"/plain"]
        x.append("When the favorite appeared "+ORDER[p].lower()+", Qwen made that switch in "+percent(a["correct"],a["n"])+" of pairs with the learned cue and "+percent(b["correct"],b["n"])+" with the plain instruction.")
    text.append("A correct resource switch means following the favorite when available and choosing the second preference when it is blocked. "+" ".join(x)+" [Availability matrices]("+root+"availability.json.gz) · [Switch table]("+root+"tables.md#resource-switches) · "+bar)
    categories={"recovery":"recovery","impossible":"impossible choice","position":"decision changed by sentence order","stable":"stable decision"}
    empty=[categories[k] for k,v in read(RESULTS/"examples.json.gz").items() if v is None]
    case_note=("No qualifying pair appeared for "+", ".join(empty)+".") if empty else "All four registered example categories supplied a pair."
    text.append("Missing choices, ambiguous readings and token cutoffs have their own counts. The family and seed estimates retain matched requests. "+case_note+" [All outcome cells]("+root+"headline.json) · [Outcome table]("+root+"tables.md#first-decisions) · [First-choice spans]("+root+"scores.json.gz) · [Matched transcripts]("+root+"examples.json.gz) · "+bar)
    text.append("## Experiment index")
    text.append("The paper opens with the prose study. Appendices A through K preserve the earlier reports. Sample sizes refer to the unit named in each row. Replays of one source share that source.")
    rows=[]
    project=[["Prose priorities","Does a learned cue change choice of a feasible or blocked favorite, and does sentence position matter?",
              "36,864 first decisions, 24 settings, 96 vignettes, four cues and three paired draws.",
              "Learned minus plain with the favorite first/last was "+points(comparison(effects,"feasible",POSITIONS[0])["estimate"])+"/"+
              points(comparison(effects,"feasible",POSITIONS[1])["estimate"])+" points when feasible and "+
              points(comparison(effects,"blocked",POSITIONS[0])["estimate"])+"/"+points(comparison(effects,"blocked",POSITIONS[1])["estimate"])+" when impossible.",
              "One checkpoint, four explicit phrasings and a reused task structure.","configs/prose_priority/protocol.md",
              root+"headline.json",fig+"cue-effects-by-family.pdf","Main"],*read(CONFIG/"project-index.json")]
    for title,question,design,answer,limit,protocol,result,figure,section in project:
        links=f"[Protocol]({protocol}) · [Results]({result}) · [Figure]({figure}) · [{section}](report.pdf#page={pages[section]})"
        rows.append([f"**{title}**. {question}",design,answer,limit,links])
    text.append(mdtable(["Experiment and question","Design and sample","Supported finding","Main limitation","Evidence and paper section"],rows))
    text.append("The collaborator’s proposed loop-induction experiment in PR 1 remains unrun. The fitted cue in the decision-recovery pilot was trained to print the correct action. [Research plan](plan/RESEARCH_PLAN.md) · [Computational plan](plan/COMPUTATIONAL_PLAN.md) · [Pilot protocol](pilots/decision_recovery/protocol.md)")
    tick=chr(96)
    text.append("The earlier release's README contains the original GPU commands and archive instructions for the historical studies. Open it from this checkout with "+tick+"git show "+h["reference"]+":README.md"+tick+".")
    text.append("## Reproduce the prose GPU run")
    text.append("Use a single CUDA device, the pinned local Qwen checkpoint and the GPU dependencies. Set HF_HOME to the model cache, STUDY_SCRATCH_ROOT to the shared external GPU scratch directory, and PROSE_RUN_ROOT to an external directory for this run. Run the commands from the repository root. Each source export is named for the exact Git commit it contains. [GPU dependencies](requirements-gpu.txt) · [Pinned model configuration](configs/study.json) · [Development checks]("+root+"development.json.gz)")
    commands="""export CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONPATH=src
: "${HF_HOME:?set the pinned model cache}" "${STUDY_SCRATCH_ROOT:?set shared GPU scratch}" "${PROSE_RUN_ROOT:?set external run storage}"
repo=$(pwd)
export HF_HOME STUDY_SCRATCH_ROOT
generation=@generation@
analysis=@analysis@
export STUDY_GENERATION_COMMIT="$generation"
export STUDY_DATA_ROOT="$PROSE_RUN_ROOT/paradox-control-prose-priority-${generation:0:12}"
for revision in "$generation" "$analysis"; do
    folder="$PROSE_RUN_ROOT/source/$revision"
    mkdir -p "$folder"
    git -C "$repo" archive "$revision" | tar -x -C "$folder"
done
mkdir -p "$STUDY_DATA_ROOT" "$STUDY_SCRATCH_ROOT"
cd "$PROSE_RUN_ROOT/source/$generation"
export STUDY_SOURCE_COMMIT="$generation"
python -m prose_priority.run development
export PROSE_GATE_SHA=$(sha256sum "$STUDY_DATA_ROOT/products/development.json.gz" | cut -d' ' -f1)
python -m prose_priority.run evaluate
cd "$PROSE_RUN_ROOT/source/$analysis"
export STUDY_SOURCE_COMMIT="$analysis"
python -m prose_priority.run analyze
cd "$repo" """
    commands=commands.replace("@generation@",h["generation"]).replace("@analysis@",h["analysis"])
    fence=chr(96)*3
    text.append(fence+"bash\n"+commands.strip()+"\n"+fence)
    text.append("To replay with the exact released development receipt, copy development.json.gz and native-registry.json.gz from results/prose_priority/ in the release checkout into the external products/ folder after development, then set PROSE_GATE_SHA from that copy as above. The independent development run includes runtime memory observations that can vary across devices. Resuming the evaluator checks each sealed shard before reuse. The numbered comparison uses its own 18,432 archived decisions. [Native token registry]("+root+"native-registry.json.gz) · [Numbered results](results/recovery_confirmation/summary.json) · [Numbered reconstruction](configs/recovery_confirmation/reproduction.md)")
    text.append("## Rebuild and check the paper offline")
    text.append("Use Python with the pinned build packages, pdfLaTeX, BibTeX and latexmk. The two clean-build commands each extract a fresh Git archive, disable networking, regenerate the figures, tables, README and PDF, and compare the results with the committed release. The standalone pilot has its own exact-byte rebuild. [Build dependencies](requirements-build.txt) · [Clean-build script](scripts/clean_build.py)")
    text.append(fence+"bash\nmake paper verify PYTHON=python\nPYTHONPATH=src python -m prose_priority.verify --git .\nPYTHONPATH=src python -m prose_priority.index --check\npython pilots/decision_recovery/rebuild.py --repo .\npython scripts/clean_build.py\npython scripts/clean_build.py\n"+fence)
    return "\n\n".join(text)+"\n"

def slug(title):
    return re.sub(r"[^\w -]","",title.lower()).strip().replace(" ","-")

def check_links(path):
    source=path.read_text();blocks=re.sub(r"(?ms)^" + chr(96)*3 + r".*?^" + chr(96)*3 + r"[ \t]*$","",source)
    matches=re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)",blocks);cache={}
    for link in matches:
        file,_,fragment=link.partition("#")
        require("://" not in file,"Expected a relative project link")
        target=(path.parent/file).resolve() if file else path
        require((target==ROOT or ROOT in target.parents) and target.exists(),"Broken link "+str(path.name)+" "+link)
        if not fragment:continue
        if target.suffix==".pdf":
            require(fragment.startswith("page="),"Expected PDF page")
            if target not in cache:
                with fitz.open(target) as doc:cache[target]=len(doc)
            require(1<=int(fragment[5:])<=cache[target],"Missing PDF page "+link)
        else:
            require(target.suffix==".md" and fragment in {slug(x) for x in re.findall(r"^#+\s+(.+)$",target.read_text(),re.M)},"Missing heading "+link)
    return len(matches)

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args()
    values={RESULTS/"tables.md":tables(),ROOT/"README.md":readme()}
    if (ROOT/"results/prose_continuation/summary.json").is_file():
        from prose_continuation.index import outputs
        values.update(outputs())
    if args.check:
        require(all(p.read_text()==text for p,text in values.items()),"README or reader tables differ from evidence")
    else:
        for p,text in values.items():p.write_text(text)
    print("Checked",sum(check_links(p) for p in values),"relative links in the project index and tables")
if __name__=="__main__":main()
