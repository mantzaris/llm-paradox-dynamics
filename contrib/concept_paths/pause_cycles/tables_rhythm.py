"""Create the data tables included in RESULTS.md from the frozen summary files."""
from pathlib import Path
import json
import design_rhythm as cfg
from metrics_rhythm import KEYS

labels = dict(plain="Instruction alone",p6="Paradox 6+2",p8="Paradox 8+2",r6="Risk 6+2",r8="Risk 8+2",
              t6="Temperature 6+2",t8="Temperature 8+2")
P = cfg.DATA
read = lambda name: json.loads((P/(name+".json")).read_text())
study = read("summary")
g = study["pooled"]
t = g["totals"]
ol = read("overlap")["pooled"]
sensitivity = read("sensitivity")["pooled"]


def fmt(x,d=3):
    return f"{x:+.{d}f}".replace("-","−")


def estimate(x,j=1,d=3):
    return f"{fmt(x[0],d)} [{fmt(x[j],d)}, {fmt(x[j+1],d)}]"


def pct(x,y):
    return f"{100*x/y:.1f}%"


def table(labels,rows,left=1):
    def row(cells):
        assert len(cells)==len(labels)
        return "| "+" | ".join(map(str,cells))+" |"
    return "\n".join([row(labels), row([":---"]*left+["---:"]*(len(labels)-left)),
                      *(row(r) for r in rows)])


def main_totals():
    return table(["Schedule","1–10","11–20","21–30","All 30","Any late","At least two late","All three blocks"],
                 [[labels[a],*[u[k] for k in ("early","middle","late","full","any_late","twice_late","all_blocks")]]
                  for a,u in t.items()])


def effects(win):
    out=[]
    for a,b in KEYS:
        k=a+"-"+b
        v=g["comparisons"][win][k]
        d=g["details"][k]
        out.append([labels[a]+" minus "+labels[b],fmt(t[a][win]-t[b][win],0),estimate(v),
                    estimate(v,3)," / ".join(map(str,d["questions"][win]))])
    return table(["Schedule difference","Count change","Per path, 95%","Simultaneous 95%","Questions + / = / −"],out)


def cutoffs():
    return table(["Schedule","Through 16","Through 20","Through 24","Through 28","21–28","29–30","All 30"],
                 [[labels[a],*[u[k] for k in ("to16","to20","to24","to28","late8","last2","full")]]
                  for a,u in t.items()])


def by_pause():
    out=[]
    for key,v in g["forks"].items():
        a,i=key.split("_")
        j=cfg.cut(a,int(i))
        def pair(m):
            return str(v["continued"][m])+" → "+str(v["paused"][m])
        out.append([labels[a],i,f"{j+1}–{j+2}",pair("first"),pair("second"),pair("new"),
                    fmt(v["paused"]["new"]-v["continued"]["new"],0),
                    estimate(g["breaks"][key],3),pair("valid")])
    return table(["Schedule","Break","Rounds","First","Second","Both","Change","Per path, simultaneous 95%","Sensible"],out)


def later():
    out=[]
    for a in cfg.CYCLING:
        u=g["later"][a]
        v=[g["forks"][a+"_"+str(i)] for i in (2,3)]
        y,x=[sum(q[side]["new"] for q in v) for side in ("paused","continued")]
        out.append([labels[a],x,y,fmt(y-x,0),estimate(u),estimate(u,3),estimate(g["attenuation"][a],3)])
    return table(["Schedule","Continue","Pause","Change","Per later pause, 95%","Simultaneous 95%","Later minus first, simultaneous"],out)


def pause_repetition():
    rows=[]
    for a in cfg.CYCLING:
        later=[g["forks"][a+"_"+str(i)] for i in (2,3)]
        def pair(k):
            def render(side):
                v=sum(b[side][k] for b in later)
                return f"{v/384:.3f}" if k in ("entropy","final","distance") else str(v)
            return render("continued")+" → "+render("paused")
        rows.append([labels[a],*[pair(k) for k in ("new","known","weak","copy","entropy","final","distance")]])
    return table(["Schedule","New","Known","Weak","Exact repeats","Intermediate bits","Final bits","Distance"],rows)


def cycles():
    out=[]
    for n in ("6","8"):
        for a in ("plain","p"+n,"r"+n,"t"+n):
            u=t[a]
            def cell(i):
                m=n+"_"+str(i)
                return str(u["on"+m])+" + "+str(u["at"+m])+" = "+str(u["cycle"+m])
            out.append([n+"+2",labels[a],*[cell(i) for i in (1,2,3)],
                        u["cycle_all"+n],u["multi"+n],u["both_late"+n],u["all"+n]])
    return table(["Calendar","Schedule","Cycle 1","Cycle 2","Cycle 3","All cycles","≥2 breaks","Breaks 2 and 3","All breaks"],out,2)


def phase():
    rows=[]
    for n in ("6","8"):
        p=ol[n]["counts"]["plain"]
        for a,d in ol[n]["counts"].items():
            v=[n+"+2",labels[a]]
            for k in ("full_on","full_off","late_on","late_off"):
                v.append(str(d[k])+(" ("+fmt(d[k]-p[k],0)+")" if a!="plain" else ""))
            rows.append([*v,d["full_absent"],d["late_absent"],d["late_absent_pause"]])
    return table(["Calendar","Schedule","Guided slots","Pause slots","Late guided","Late pause","Absent elsewhere","Late absent","From last pause"],rows,2)


def stall():
    out=[]
    for a in cfg.CYCLING:
        u=ol[a[1]]["counts"][a]
        def two(m,l,r):
            return str(u[m+"_"+l])+" → "+str(u[m+"_"+r])
        row=[labels[a]]
        for k in ("dry","recent"):
            row.extend([u[k+"_pairs"],two(k,"continued","paused"),two(k,"ctrl_any","any")])
        out.append(row)
    return table(["Schedule","No recent hit","Discoveries","Any hit","Recent hit","Discoveries","Any hit"],out)


def quality():
    out=[]
    for a,v in t.items():
        y=v["valid_late"]
        out.append([labels[a],v["late"],v["known_late"],v["weak_late"],pct(y,960),v["copy_late"],
                    f'{v["valid_distance_late"]/y:.3f}',f'{v["entropy_late"]/960:.3f}',f'{v["final_late"]/960:.3f}'])
    return table(["Schedule","New","Known","Weak","Sensible","Exact repeats","Distance","Intermediate bits","Final bits"],out)


def checks():
    return table(["Schedule","Main","Broader","Both starts excluded","≤12 words","Unflagged","Suggestions","Uniform"],
        [[labels[a],*[t[a][k] for k in ("late","broad_late","outside_late","brief_late")],
          *[sensitivity[m]["totals"][a]["late"] for m in ("unflagged","suggested","uniform")]]
          for a in cfg.MAIN])


def graded_later():
    return table(["Schedule","Main","Unflagged","Suggestions","Uniform"],[[labels[a],
        *[estimate(sensitivity[m]["later"][a]) for m in ("main","unflagged","suggested","uniform")]]
        for a in cfg.CYCLING])


def by_set():
    return table(["Schedule","A, late","B, late","A, all","B, all","A, later breaks Δ","B, later breaks Δ"],
        [[labels[a],*[study[s]["totals"][a][k] for k in ("late","full") for s in ("prior","fresh")],
          *[fmt(round(study[s]["later"][a][0]*96),0) if a!="plain" else "—" for s in ("prior","fresh")]]
         for a in cfg.MAIN])


def question_table():
    return table(["Set","Question",*[labels[a] for a in cfg.MAIN]],[[("B" if j<12 else "A"),k,
        *[g["by_question"][a]["late"][j] for a in cfg.MAIN]] for j,k in enumerate(g["questions"])],2)


def rounds():
    return table(["Round",*[labels[a] for a in cfg.MAIN]], [[i+1,*[g["rounds"][a]["new"][i]
        for a in cfg.MAIN]] for i in range(30)])


def result_tables():
    return dict(MAIN=main_totals(),LATE=effects("late"),FULL=effects("full"),CUTOFF=cutoffs(),
                PAUSES=by_pause(),LATER=later(),REPEATS=pause_repetition(),CYCLES=cycles(),PHASE=phase(),STALL=stall(),
                QUALITY=quality(),CHECKS=checks(),GRADED=graded_later(),SETS=by_set(),
                QUESTIONS=question_table(),ROUNDS=rounds())


if __name__=="__main__":
    for k,v in result_tables().items():
        print("##",k)
        print(v,end="\n\n")
