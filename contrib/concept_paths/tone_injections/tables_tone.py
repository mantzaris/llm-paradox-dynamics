"""Deterministic Markdown tables used by the report and replication tests."""
import json
import design_tone as cfg
from analyze_tone import PRIMARY


def name(a):
    if a == "plain":
        return "Instruction"
    if a == "hot":
        return "Temperature"
    f,q = a.split("_")
    return {"p":"Paradox","r":"Risk","n":"Plain"}[f]+" · "+q


def sign(v,d=0):
    if not v:
        return "0"
    return f"{v:+.{d}f}".replace("-","−")


def interval(v,start=1):
    return "["+sign(v[start],3)+", "+sign(v[start+1],3)+"]"


def table(head, rows, left=1):
    def fmt(vals):
        assert len(vals) == len(head)
        return "| "+" | ".join(map(str,vals))+" |"
    return "\n".join([fmt(head),fmt([":---"]*left+["---:"]*(len(head)-left))]+[fmt(r) for r in rows])


def result_tables(data=cfg.DATA):
    s = json.loads((data/"summary.json").read_text())
    g = s["pooled"]
    u = g["totals"]
    out = {}
    p = ["p_"+q for q in cfg.TONES]
    all_arms = list(cfg.ARMS)
    out["frames"] = table(["Tone","Paradox","Risk","Plain lead-in","Paradox − risk","Paradox − plain"],
        [[q.capitalize(),u["p_"+q]["total"],u["r_"+q]["total"],u["n_"+q]["total"],
          sign(u["p_"+q]["total"]-u["r_"+q]["total"]),sign(u["p_"+q]["total"]-u["n_"+q]["total"])]
         for q in cfg.TONES])
    out["prompt"] = table(["Tone","Wording 1","Wording 2"],
        [[q.capitalize(),*(x or "None" for x in variants)] for q,variants in cfg.TONES.items()],3)
    out["full"] = table(["Condition","Cue","Next","Both","≥1 hit","2 hits","Known","Weak","Sensible","Exact repeats"],
        [[name(a),v["first"],v["next"],v["total"],v["any"],v["both"],v["known"],v["weak"],
          f'{v["valid"]/192:.1%}',v["copies"]] for a in all_arms for v in [u[a]]])
    def key(a,c):
        return a.split("_")[-1].capitalize()+" − "+c.split("_")[-1]
    entries = [(key(a,c),a+"-"+c,g["pairs"][a+"-"+c],g["primary"]["total"][a+"-"+c]) for a,c in PRIMARY]
    out["main"] = table(["Tones within paradox","Δ count","Δ per path","95%","Simultaneous 95%","Wins / ties / losses","Questions + / = / −"],
        [[label,sign(round(v[0]*96)),sign(v[0],3),interval(v),interval(v,3),
          " / ".join(str(b.get(k,0)) for k in ("win","tie","loss"))," / ".join(map(str,b["questions"]))]
         for label,_,b,v in entries])
    out["switch"] = table(["Tones within paradox","Same wording","Different cause","Different and both new",
                           "Gained","Lost","Absent on other path"],
        [[label,*(b.get(k,0) for k in ("same","changed_both_valid","changed_both_new","gain","lost","absent"))]
         for label,_,b,v in entries])
    def effect(b):
        return sign(b[0],3)+" "+interval(b,3)
    out["interaction"] = table(["Tone vs neutral","Δ paradox","Δ risk","Δ plain","Extra vs risk, 95%","Extra vs plain, 95%"],
        [[q.capitalize(),*(sign(u[f+"_"+q]["total"]-u[f+"_neutral"]["total"]) for f in cfg.FRAMES),
          effect(g["interactions"][q+"-r"]),effect(g["interactions"][q+"-n"])] for q in cfg.REMARKS])
    out["control"] = table(["Paradox tone","vs plain tone","vs toned risk","vs instruction","vs temperature"],
        [[q.capitalize(),*(effect(g["controls"]["p_"+q+"-"+a]) for a in ("n_"+q,"r_"+q,"plain","hot"))]
         for q in cfg.TONES])
    out["sensitivity"] = table(["Condition","Main","Broad","Both starts","≤12 words","Suggestions","Uniform"],
        [[name(a),*(u[a][k] for k in ("total","broad","outside","brief","suggested","uniform"))] for a in all_arms])
    out["splits"] = table(["Condition","Set A","Set B","Wording 1","Wording 2","No recent hit","Recent hit"],
        [[name(a),s["prior"]["totals"][a]["total"],s["fresh"]["totals"][a]["total"],
          *(g["splits"][k]["totals"][a] for k in ("one","two","dry","recent"))] for a in all_arms])
    out["text"] = table(["Condition","Distance","Interm. 9","Final 9","Interm. 10","Final 10","Swears","Review flags"],
        [[name(a),*(f'{v[k]:.3f}' for k in ("valid_distance","entropy","final","entropy_next","final_next")),
          v["swear"],v["refusal_flag"]] for a in all_arms for v in [u[a]]])
    out["by_question"] = table(["Question","Instruction","Heat","Neutral","Emphasis","Mild","Strong","Polite","Rude","Condesc.","Demeaning"],
        [[key,*(row[a] for a in ["plain","hot"]+p)] for key,row in g["question_counts"].items()])
    out["retime"] = table(["Tones within paradox","Cue, 95%","Next, 95%","Sensible, 95%"],
        [[label,*(effect(g["primary"][m][k]) for m in ("first","next","valid"))] for label,k,_,_ in entries])
    return out


if __name__=="__main__":
    for k,block in result_tables().items():
        print(k,block,"",sep="\n")
