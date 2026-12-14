"""Run a resumable stage using only the single assigned GPU. The coordinator publishes each milestone."""
import argparse
import fcntl
import hashlib
import gzip
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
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
        tag=f"{int(t*1000)}-{name}"
        log=ledger/(tag+".log.gz")
        temporary=log.with_suffix(".partial")
        proc=subprocess.Popen(cmd,cwd=ROOT,env=env|(overrides or {}),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        def copy_log():
            with gzip.open(temporary,"wb") as f:
                for line in proc.stdout:
                    f.write(line)
                    sys.stdout.buffer.write(line);sys.stdout.buffer.flush()
        reader=threading.Thread(target=copy_log)
        reader.start()
        beats=0;max_used=0;failure=None
        while True:
            output=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"])
            used=int(output.strip())*2**20
            max_used=max(max_used,used);beats+=1
            heartbeat=dict(stage=args.stage,workload=name,pid=proc.pid,unix=time.time(),device_bytes=used)
            hb=scratch/"heartbeat.partial";hb.write_text(json.dumps(heartbeat));hb.replace(scratch/"heartbeat.json")
            if used>json.loads((ROOT/"configs/study.json").read_bytes())["ceiling_bytes"]:
                proc.terminate();failure="device-wide memory ceiling exceeded"
            try:
                status=proc.wait(timeout=25);break
            except subprocess.TimeoutExpired:continue
        reader.join();temporary.replace(log)
        event={"stage":args.stage,"workload":name,"start_unix":t,"end_unix":time.time(),"exit_code":status,"command":cmd,
               "overrides":overrides or {},"device":"cuda:0","heartbeats":beats,"observed_device_peak_bytes":max_used,
               "source_base":env.get("STUDY_SOURCE_COMMIT"),"runner_sha256":runner_sha256,
               "log_path":"workloads/"+log.name,"log_sha256":hashlib.sha256(log.read_bytes()).hexdigest(),
               "failure":failure if failure else ("worker exited with error; see recorded log" if status else None)}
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
        elif s=="device-profile":
            run("profile");run("progress")
            command("tests",[sys.executable,"-m","unittest","discover","-s","tests"])
        elif s=="calibration":
            run("pilot",STUDY_SPLIT="calibration")
            run("detect",STUDY_DETECT_SPLITS="discovery,calibration")
            run("review",STUDY_REVIEW_SPLITS="discovery,calibration")
            run("cues");run("freeze");run("readiness")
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
            run("branchscore",STUDY_SCORE_GROUP="train-tails");run("mining",STUDY_MINING_ACTION="pairs")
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
            run("progress");run("analysis");run("casebook")
            command("tests",[sys.executable,"-m","unittest","discover","-s","tests"])
            run("release")
            # The release process cannot index its own closed log until it has exited.
            sys.path.insert(0,str(ROOT/"src"))
            from paradox_study.core import as_json,save_json
            workloads=[as_json(p) for p in sorted(ledger.glob("*.json"))]
            result=ROOT/"results"
            closing=workloads[-1]
            if closing["stage"]!="analysis" or closing["workload"]!="release" or closing["exit_code"]:
                raise RuntimeError("Final inventory workload did not close")
            if hashlib.sha256((data/closing["log_path"]).read_bytes()).hexdigest()!=closing["log_sha256"]:
                raise RuntimeError("Final inventory log integrity")
            save_json(result/"manifests/workload-times.json",workloads)
            metrics=result/"metrics/cost-and-coverage.json"
            cost=as_json(metrics)
            cost["workload_seconds"]=[dict(phase=r["workload"],stage=r["stage"],seconds=r["end_unix"]-r["start_unix"],
                                            exit_code=r["exit_code"]) for r in workloads]
            cost["archive_bytes"]=sum(p.stat().st_size for p in data.rglob("*") if p.is_file())
            first=min(p.stat().st_mtime for p in (data/"smoke").glob("*.json.sha256"))
            cost["elapsed_from_first_shard_hours"]=(closing["end_unix"]-first)/3600
            save_json(metrics,cost)
        if s in ("calibration","entry","forks","test","regularization"):
            run("panels")
        if s!="analysis":run("checkpoint",STUDY_CHECKPOINT=s)


if __name__=="__main__":
    main()
