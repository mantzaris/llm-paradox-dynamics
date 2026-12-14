"""Measure device-wide memory throughout each registered GPU phase."""
import os
import subprocess
import threading
import time
from contextlib import contextmanager
from .runtime import SPEC,write

@contextmanager
def watch(stage):
    stop=threading.Event()
    sample={"stage":stage,"start_unix":time.time(),"samples":0,"max_device_bytes":0,"device":"cuda:0"}
    def read():
        value=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],timeout=10)
        n=int(value.decode().strip())*2**20
        sample["samples"]+=1
        sample["max_device_bytes"]=max(n,sample["max_device_bytes"])
        if n>SPEC["ceiling_bytes"]:raise RuntimeError("Device-wide memory ceiling exceeded")
    def monitor():
        while not stop.wait(.8):
            try:read()
            except Exception as exc:
                sample.update(status="aborted",reason=str(exc),end_unix=time.time())
                write("telemetry/"+stage+".json",sample)
                os._exit(71)
    read();thread=threading.Thread(target=monitor,daemon=True);thread.start()
    ok=False
    try:
        yield
        ok=True
    finally:
        stop.set();thread.join()
        read()
        sample.update(status="completed" if ok else "failed",end_unix=time.time())
        write("telemetry/"+stage+".json",sample)
