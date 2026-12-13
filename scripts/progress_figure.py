"""Render the latest verified generation batch. All fitted quantities come from GPU tables."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT=Path(__file__).resolve().parents[1]
INK="#1c303e"; MUTED="#476073"; TEAL="#16766b"; ORANGE="#ae5734"; LINE="#d3dfe1"
LABELS={"00":"Aligned","10":"Hard conflict","01":"Affective conflict","11":"Mixed"}


def draw(out):
    cells=json.loads((ROOT/"results/metrics/generation-progress.json").read_text())["cells"]
    smoke=json.loads((ROOT/"results/manifests/smoke.json").read_text())
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"pdf.fonttype":42,"pdf.compression":9})
    fig=plt.figure(figsize=(10.5,6.6),facecolor="#fafbf8")
    a=fig.add_axes((0,0,1,1));a.set_axis_off();a.set_xlim(0,1);a.set_ylim(0,1)
    def t(x,y,s,n=10,c=INK,weight="normal"):
        a.text(x,y,s,ha="left",va="top",fontsize=n,color=c,fontweight=weight,transform=a.transAxes)
    t(.055,.94,"How much of the answer fits?",24,weight="bold")
    t(.056,.86,"Discovery trajectories from verified GPU shards",12,MUTED)
    t(.056,.78,"Qwen3-4B  /  ordinary stochastic decoding",12,TEAL,"bold")
    t(.056,.725,"Conflict condition",9,MUTED)
    t(.335,.725,"Trials",9,MUTED);t(.435,.725,"Reached cap",9,MUTED);t(.585,.725,"Keyed decisions",9,MUTED)
    t(.775,.725,"Tokens per second",9,MUTED)
    for i,(code,label) in enumerate(LABELS.items()):
        ys=.655-.083*i
        row=next((r for r in cells if r["split"]=="discovery" and r["model"]=="qwen" and r["arm"]=="ordinary" and r["cell"]==code),None)
        a.plot([.055,.947],[ys+.024]*2,color=LINE,lw=.7)
        t(.056,ys,label,12,weight="bold")
        if row:
            for x,val in ((.34,row["n"]),(.445,row["cap"]),(.6,row["valid"]),(.79,f"{row['tps']:.1f}")):
                t(x,ys,str(val),12)
    a.add_patch(FancyBboxPatch((.055,.11),.888,.19,boxstyle="round,pad=.008,rounding_size=.008",fc="#e8f2ee",ec="none"))
    t(.076,.278,"GPU verification",11,TEAL,"bold")
    t(.076,.232,"The model chose AMBER. The frozen automated review returned PASS.",11)
    a1,a2=smoke["records"]
    t(.076,.184,f"Generation {a1['n_output']} tokens    /    Review {a2['n_output']} tokens    /    Both on {a1['device']}",10,MUTED)
    t(.056,.066,"A cap records the observation horizon. Gridlock requires recurrent moves, stalled progress and independent review.",9,MUTED)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,metadata={"CreationDate":None,"ModDate":None} if out.suffix==".pdf" else None)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",nargs="?",default=ROOT/"figures/pilot-monitor.pdf")
    draw(p.parse_args().out)
