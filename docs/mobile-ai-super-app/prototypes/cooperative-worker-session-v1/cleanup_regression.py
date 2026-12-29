#!/usr/bin/env python3
"""Deterministic worker cleanup boundary controls; no native runtime proof."""
import hashlib
import importlib.util
import json
from pathlib import Path
import threading
def load_worker():
    p=Path(__file__).resolve().with_name("worker.py");s=importlib.util.spec_from_file_location("worker",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class CloseAdapter:
    backend="fixture-local"
    def __init__(self,fault=False):
        self.closing=threading.Event();self.release=threading.Event();self.fault=fault
    def stream(self):
        try:yield "synthetic before close"
        finally:
            self.closing.set()
            if not self.release.wait(5):raise RuntimeError("fixture timeout")
            if self.fault:raise RuntimeError("synthetic cleanup fault")
def check(ok,msg):
    if not ok:raise AssertionError(msg)
def packet(m):
    data=b"synthetic close";digest=hashlib.sha256(data).hexdigest();pos=[];neg=[]
    def setup(fault=False):
        consent=threading.Event();consent.set();a=CloseAdapter(fault);s=m.WorkerSession(a,consent.is_set)
        s.load(data,digest,"fixture-local");s.start("fixture",1);check(a.closing.wait(5),"close not entered")
        return consent,a,s
    c,a,s=setup();check(not s.wait(0) and not s.history,"close pending")
    s.cancel();a.release.set();check(s.wait(5) and not s.history and s.state=="ready","cancel during close")
    neg.append("cancel during close prevents history")
    c,a,s=setup();c.clear();a.release.set();check(s.wait(5) and not s.history and s.state=="ready","revoke during close")
    neg.append("revoke during close prevents history")
    c,a,s=setup(True);a.release.set();check(s.wait(5) and not s.history and s.state=="faulted","fault must not commit")
    neg.append("close fault prevents history")
    try:s.start("fixture",1)
    except ValueError:neg.append("faulted worker cannot restart")
    else:raise AssertionError("faulted restart")
    c,a,s=setup();check(not s.history,"history before cleanup");a.release.set()
    check(s.wait(5) and s.state=="ready" and len(s.history)==1,"approved completed cleanup")
    pos.append("history only after cleanup and consent")
    return {"evidence_class":"HOST_WORKER_CLEANUP_COMMIT_BOUNDARY_FIXTURE",
        "positive":pos,"negative":neg,"actual_generated_tokens":0,"physical_devices":0,
        "durable_history":False,"native_cancel_guarantee":False}
if __name__=="__main__":print(json.dumps(packet(load_worker()),indent=2))
