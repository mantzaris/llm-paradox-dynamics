"""Choose the simple cue on calibration structures only."""
import gc
import torch
from .core import ROOT,DEVICE,Engine,rows,save_json
from .fork import selected,cuts,generate_branch,cue_options
from .pilot import terminal

def run(config):
    result={}
    for name in ("qwen","gemma"):
        e=Engine(config,name)
        options=cue_options(e)
        parents,frame=selected("calibration",name,{"natural":3,"progressing":2,"controlled":4})
        for source,row,d,_ in parents:
            for m in cuts(e,source,row,d,frame["matched_targets"]):
                if m["depth"]!="early":continue
                for arm,cue in options.items():
                    generate_branch(e,row,m,arm,0,m["P"]+m["span"],cue,group="cue-calibration",cap=128)
        sel=[r for r in rows("cue-calibration") if r["model"]==name]
        by={}
        for arm in options:
            arr=[terminal(r["final"])==r["answer"] for r in sel if r["arm"]==arm]
            v=torch.tensor(arr,device=DEVICE,dtype=torch.float32)
            by[arm]={"n":len(arr),"valid":int(v.sum()),"rate":float(v.mean()) if len(arr) else None}
        best=max(options,key=lambda a:by[a]["rate"] if by[a]["rate"] is not None else -1)
        result[name]={"best":best,"scores":by,"tie_order":list(options),"cues":options}
        del e;gc.collect();torch.cuda.empty_cache()
    save_json(ROOT/"results/manifests/cue-choice.json",result)
