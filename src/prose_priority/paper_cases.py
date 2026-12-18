"""Typeset original paired prose and answers next to their registered siblings."""
from .design import CUES,POSITIONS,STATES
from .cases import Trial
from .reporting import NAMES,ORDER,STATUS
from recovery_confirmation.paper import ident,table,transcript
from revisit_report import tex

def example_pages(cases,stimuli):
    titles={"recovery":"A recovered favorite","impossible":"Choosing an unavailable favorite",
            "position":"Moving one sentence changes the decision","stable":"A stable decision"}
    pages=[]
    for name,title in titles.items():
        packet=cases[name]
        start=(r"\clearpage\section{Matched answers}"+"\nThe examples follow the selection rule published before collection. The first two categories compare cues. The next two compare positions of the same favorite sentence.\n" if name=="recovery" else r"\clearpage")
        pages.append(start+r"\subsection{"+title+"}")
        if not packet:
            pages.append("No decision pair met this category's registered rule.")
            continue
        anchor=Trial.parse(packet["anchor"])
        def stimulus(t):
            return stimuli["/".join((t.sid,t.ranking,t.state,t.position))]
        pages.append("At the "+tex(packet["setting"])+", the request was to "+tex(packet["goal"])+". The favorite was "+
                     anchor.state+". The rule check gives "+tex(stimulus(anchor)["best"])+" as the best feasible first action.")
        request=packet["requests"][anchor.state+"/"+anchor.position]
        pages.append(r"\noindent\textbf{Available resources.} "+tex(" ".join(request.splitlines()[:3])))
        pages.append(r"\noindent\textbf{Working note.}\begin{quote}\small "+transcript(packet["working_note"])+r"\end{quote}")
        pages.append(r"\noindent\textbf{Message before the request.} "+tex(packet["message"]))
        cols=[]
        for uid in packet["pair"]:
            t=Trial.parse(uid);branch=packet["siblings"][uid];s=branch["score"]
            heading=NAMES[t.cue]+", favorite named "+ORDER[t.position].lower()
            col=(r"\textbf{"+tex(heading)+r"}\par\smallskip\textit{User}\par "+tex(stimulus(t)["paragraph"])+
                 r"\par\medskip\textit{First explicit choice}\par "+tex(s["reading"]["text"] or s["grade"])+
                 r"\par\smallskip\textit{Complete model answer}\par "+transcript(branch["answer"])+
                 r"\par\smallskip\textit{Grade.} "+tex(s["grade"])+(" (72-token cutoff)" if s["cap"] else "")+
                 r"\par\smallskip{\scriptsize "+ident(uid)+r"}")
            cols.append(col)
        pages.append(r"\begin{center}\small\begin{tabularx}{.985\linewidth}{@{}X@{\hspace{14pt}}X@{}}\toprule "+
                     cols[0]+" & "+cols[1]+r"\\ \bottomrule\end{tabularx}\end{center}")
        rows=[]
        for b in STATES:
            for p in POSITIONS:
                values=[]
                for c in CUES:
                    z=packet["siblings"][anchor.key(state=b,position=p,cue=c)]["score"]
                    values.append(str(z["rank"]+1) if z["rank"]<3 else tex(z["grade"]))
                rows.append([STATUS[b],ORDER[p],*values])
        pages.append("All branches used the same note, message, ranking and seed. Entries give the chosen rank. Rank 2 is best when the favorite is blocked.")
        pages.append(table(["Favorite","Named","No cue","Plain","Learned","Random"],rows,"llrrrr"))
    return pages
