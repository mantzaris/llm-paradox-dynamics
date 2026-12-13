"""Run a resumable stage using only the single assigned GPU. The coordinator publishes each milestone."""
import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    stages=("download","smoke","discovery","device-profile","calibration","entry","forks","mine","recover","test","regularization","analysis")
    parser.add_argument("stage",choices=stages)
    args=parser.parse_args()
    data=Path(os.environ["STUDY_DATA_ROOT"]).resolve()
    scratch=Path(os.environ["STUDY_SCRATCH_ROOT"]).resolve()
    for p in (data,scratch):
        if p==ROOT or ROOT in p.parents:raise SystemExit("Archive and scratch belong outside the checkout")
        p.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,CUDA_VISIBLE_DEVICES="0",HF_HOME=str(scratch/"hf"),PYTHONPATH=str(ROOT/"src"),
             HF_HUB_DISABLE_PROGRESS_BARS="1",TRANSFORMERS_VERBOSITY="error",TOKENIZERS_PARALLELISM="false")
    if args.stage=="download":
        os.environ.update(env)
        from huggingface_hub import snapshot_download
        cfg=json.loads((ROOT/"configs/study.json").read_text())
        det=json.loads((ROOT/"configs/detector.json").read_text())
        models=list(cfg["models"].values())+[{"repo":det["encoder"],"revision":det["revision"]}]
        for spec in models:
            snapshot_download(spec["repo"],revision=spec["revision"],allow_patterns=["*.json","*.safetensors","*.model","*.txt","*.jinja"],
                              ignore_patterns=["onnx/*","openvino/*","original/*"],max_workers=3)
        return
    env["HF_HUB_OFFLINE"]="1"
    ledger=data/"workloads";ledger.mkdir(exist_ok=True)
    def command(name,cmd,overrides=None):
        print("BEGIN",name,flush=True);t=time.time()
        status=subprocess.run(cmd,cwd=ROOT,env=env|(overrides or {})).returncode
        event={"stage":args.stage,"workload":name,"start_unix":t,"end_unix":time.time(),"exit_code":status,"command":cmd,
               "overrides":overrides or {},"device":"cuda:0"}
        dst=ledger/f"{int(t*1000)}-{name}.json";dst.write_text(json.dumps(event,sort_keys=True)+"\n")
        if status:raise SystemExit(status)
        print("END",name,flush=True)
    def run(phase,**kwargs):
        command(phase,[sys.executable,"-m","paradox_study","--phase",phase,"--config","configs/study.json","--device","cuda:0","--resume"],kwargs)
    with (scratch/"research-gpu.lock").open("w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        s=args.stage
        if s=="smoke":
            run("smoke");command("tests",[sys.executable,"-m","unittest","discover","-s","tests"])
        elif s=="discovery":run("pilot",STUDY_SPLIT="discovery")
        elif s=="device-profile":run("profile");run("progress")
        elif s=="calibration":
            run("pilot",STUDY_SPLIT="calibration")
            run("detect",STUDY_DETECT_SPLITS="discovery,calibration")
            run("review",STUDY_REVIEW_SPLITS="discovery,calibration")
            run("cues");run("freeze")
        elif s=="entry":
            run("pilot",STUDY_SPLIT="confirmation")
            run("detect",STUDY_DETECT_SPLITS="confirmation")
            run("review",STUDY_REVIEW_SPLITS="confirmation")
            run("analysis",STUDY_ANALYSIS="incidence")
        elif s=="forks":
            run("fork");run("branchscore",STUDY_SCORE_GROUP="forks")
            run("analysis",STUDY_ANALYSIS="forks");run("casebook")
        elif s=="mine":
            run("pilot",STUDY_SPLIT="train",STUDY_MODELS="qwen")
            run("detect",STUDY_DETECT_SPLITS="train")
            run("review",STUDY_REVIEW_SPLITS="train");run("mining")
        elif s=="recover":run("fit",STUDY_FIT_ARMS="placebo,onset,supervised,combined")
        elif s=="test":
            run("pilot",STUDY_SPLIT="posttraining_test")
            run("detect",STUDY_DETECT_SPLITS="posttraining_test")
            run("review",STUDY_REVIEW_SPLITS="posttraining_test")
            run("evaluation");run("branchscore",STUDY_SCORE_GROUP="evaluation")
            run("analysis",STUDY_ANALYSIS="training")
        elif s=="regularization":
            run("fit",STUDY_FIT_ARMS="task-clean,task-dropout,task-loop")
            run("evaluation");run("branchscore",STUDY_SCORE_GROUP="evaluation")
            run("representation");run("analysis",STUDY_ANALYSIS="training")
        elif s=="analysis":
            run("progress");run("analysis");run("casebook");run("release")


if __name__=="__main__":
    main()
