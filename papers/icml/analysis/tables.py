"""Regenerate every quantitative table in the manuscript from the companion results."""
from pathlib import Path
import json
from reproduce import CUTS, SCHEDULES, TONES

def write_tables(out):
    out = Path(out)
    out.mkdir(parents=True,exist_ok=True)
    data = json.loads(Path(__file__).with_name("results.json").read_text())
    topic = data["topics"]
    timing = data["timing"]
    cycles = data["cycles"]
    tone = data["tone"]

    def table(key,cols,head,lines):
        rows = ["\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}"+cols+"@{}}",
                "\\toprule",head+r" \\",r"\midrule"]
        for line in lines:
            if line is None:
                rows.append(r"\midrule")
                continue
            assert len(line)==len(cols), (key,line)
            rows.append(" & ".join(map(str,line))+r" \\")
        rows += [r"\bottomrule",r"\end{tabular*}"]
        (out/(key+".tex")).write_text("\n".join(rows)+"\n")

    def ci(x,adj=False):
        i=3 if adj else 1
        return f"$[{x[i]:.3f},{x[i+1]:.3f}]$"

    aliases = {"base":"Ordinary", "hot":"Higher temp.", "match":"Matched temp.",
               "cue":"Matched cue", "once":"Reversal once", "p":"Reversal", "r":"Risk, while",
               "rb":"Risk, because", "ask":"Request", "both":"Request + reversal"}
    order = list(aliases)
    lines = []
    robust = []
    for a in order:
        v=topic["arms"][a]
        if a in ("once","ask"):
            lines.append(None)
        lines.append([aliases[a],f'{v["H"]:.3f}',f'{v["final"]:.3f}',v["total"],
                      sum(v["counts"][4:]),v["valid"]])
        robust.append([aliases[a],*v["counts"],v["total"],v["broad"],v["far"]])
    table("topics","lrrrrr",r"Method & $H_B$ & $H_Y$ & New & Late & Valid",lines)
    table("rounds","l"+"r"*11,r"Topic task & 1 & 2 & 3 & 4 & 5 & 6 & 7 & 8 & All & Broad & Far",robust)
    finals=topic["next"]
    table("replay","lrr",r"Intervention & Sampled & Greedy",
          [[aliases[a],finals["fifth"][a],finals["greedy"].get(a,"--")] for a in order if a!="once"])
    lines=[]
    for n in CUTS:
        row=[n]
        for f in "prt":
            v=timing["items"][f+"_"+str(n)]
            row += [v["go"],v["stop"],f'${v["stop"]-v["go"]:+d}$']
        lines.append(row)
    table("breaks","r"+"r"*9,
          r"$k$ & P+ & P0 & $\Delta$ & R+ & R0 & $\Delta$ & T+ & T0 & $\Delta$",lines)
    lines=[]
    for f,label in zip("prt",("Reversal","Risk","Temperature")):
        if lines:
            lines.append(None)
        for n in CUTS:
            k=f+"_"+str(n)
            v=timing["items"][k]
            x=timing["intervals"][k]
            lines.append([label,n,*v["lags"],f"${x[0]:+.3f}$",ci(x),ci(x,True)])
    table("lags","lr"+"r"*9,r"Guidance & $k$ & 1 & 2 & 3 & 4 & 5 & 6 & $\Delta_4$ & Pointwise & Simultaneous",lines)
    names={"plain":"Instruction","p6":"Reversal 6+2","p8":"Reversal 8+2","r6":"Risk 6+2","r8":"Risk 8+2",
           "t6":"Temp. 6+2","t8":"Temp. 8+2"}
    lines,robust,local=[],[],[]
    for a in SCHEDULES:
        v=cycles["arms"][a]
        x=v["curve"]
        lines.append([names[a],sum(x[:10]),sum(x[10:20]),v["last"],v["total"],v["late_paths"]])
        robust.append([names[a],v["last"],v["broad"],v["outside"],v["brief"]])
        if a!="plain":
            local.append([names[a],*[f"{j}/{k}" for j,k in zip(v["go"],v["stop"])],
                          v["repeat"],f'${cycles["later"][a][0]:+.3f}$',ci(cycles["later"][a],True)])
    table("cycles","lrrrrr",r"Schedule & 1--10 & 11--20 & 21--30 & Total & Paths",lines)
    table("robust","lrrrr",r"Schedule & Main & Broad & Excl. & Short",robust)
    table("local","lrrrrrr",r"Schedule & First & Second & Third & Both later & Mean gain & Simultaneous 95\%",local)
    lines=[]
    for a in ("plain","p_all","p_8","r_all","r_8","t_all","t_8"):
        label={"plain":"Instruction","p_all":"Reversal","p_8":"Reversal, stop","r_all":"Risk",
               "r_8":"Risk, stop","t_all":"Higher temp.","t_8":"Temp., stop"}[a]
        v=timing["add"]
        x=v["change"].get(a+"-plain")
        lines.append([label,f'{v["added"][a]:.3f}',f'${x[0]:+.3f}$' if x else "--",ci(x,True) if x else "--"])
    table("coverage","lrrr",r"Second run & Added & Diff. & Joint 95\%",lines)
    lines=[]
    for q in TONES:
        label={"neutral":"No remark","emphatic":"Exclamation","mild":"Mild profanity",
               "strong":"Strong profanity"}.get(q,q.capitalize())
        v=tone["arms"]["p_"+q]
        lines.append([label, *v["phases"],v["total"],tone["arms"]["r_"+q]["total"],
                      tone["arms"]["n_"+q]["total"],v["valid"],
                      f'{v["different"]}/{v["both"]}' if q!="neutral" else "--"])
    table("tone","lrrrrrrr",r"Remark & P9 & P10 & P total & Risk & Plain & Valid P & Changed",lines)


if __name__=="__main__":
    import sys
    write_tables(sys.argv[1] if len(sys.argv)>1 else "tables")
