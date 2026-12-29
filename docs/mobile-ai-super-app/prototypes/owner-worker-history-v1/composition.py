#!/usr/bin/env python3
"""Compose actual worker lifecycle with owner-side history acceptance."""
import hashlib
import importlib.util
import json
import threading
from pathlib import Path

def load(path,name):
    p=Path(__file__).resolve().parents[1]/path
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def packet():
    commit=load("owner-history-commit-v1/commit_gate.py","commit")
    coord,gate_mod,controller=commit.load_modules()
    worker=load("cooperative-worker-session-v1/worker.py","worker")
    data=b"synthetic route mutation";digest=hashlib.sha256(data).hexdigest()
    def setup():
        c,_,_,verify=coord.setup(controller,controller.load_modules())
        gate=gate_mod.OwnerGate(verify,1);co=coord.Coordinator();co.register(gate)
        return c,verify,gate,co
    # Actual prior WorkerSession uses three background checks for one bounded fragment.
    c,verify,gate,co=setup();checked=threading.Event();release=threading.Event();calls=0
    def pause_last():
        nonlocal calls
        allowed=gate()
        if threading.get_ident()!=gate.owner:
            calls+=1
            if calls==3:
                checked.set()
                if not release.wait(5):raise RuntimeError("fixture deadline")
        return allowed
    s=worker.WorkerSession(worker.ImmediateAdapter(),pause_last)
    s.load(data,digest,"fixture-local");s.start("synthetic",1)
    gate_mod.pump(gate,checked.is_set);co.apply(lambda:c.revoke_key("one",True))
    release.set();assert s.wait(5) and len(s.history)==1
    baseline={"actual_prior_worker_commits_after_final_permission_then_revocation":True}
    class OwnerSession(worker.WorkerSession):
        def __init__(self,adapter,permission,sink,timeout):
            super().__init__(adapter,permission);self.sink=sink;self.timeout=timeout
        def run(self,prompt,limit,cancelled):
            partial=[];reason=None;fault=False;iterator=None
            try:
                iterator=self.adapter.stream()
                while not cancelled.is_set() and self.allowed():
                    try:v=next(iterator)
                    except StopIteration:reason="completed";break
                    if cancelled.is_set() or not self.allowed():break
                    partial.append(v)
                    if len(partial)==limit:reason="bounded";break
            except Exception:fault=True
            finally:
                if iterator is not None:
                    try:iterator.close()
                    except Exception:fault=True
                # No session lock while waiting for the owner; cancellation remains available.
                if not fault and reason is not None and not cancelled.is_set():
                    self.sink.propose({"prompt":prompt,"fragments":partial,"status":reason},cancelled,self.timeout)
                with self.lock:self.state="faulted" if fault else "ready"
    result=[]
    for mode in ("allowed","revoked","cancelled","timeout"):
        c,verify,gate,co=setup();sink=commit.OwnerCommit(verify)
        s=OwnerSession(worker.ImmediateAdapter(),gate,sink,.05 if mode=="timeout" else 1)
        s.load(data,digest,"fixture-local");s.start("synthetic",1)
        gate_mod.pump(gate,lambda:not sink.requests.empty())
        if mode=="revoked":co.apply(lambda:c.revoke_key("one",True))
        if mode=="cancelled":s.cancel()
        if mode=="timeout":assert s.wait(5)
        sink.service();assert s.wait(5) and s.state=="ready" and not s.history
        assert len(sink.history)==int(mode=="allowed")
        result.append({"mode":mode,"owner_history_entries":len(sink.history),"worker_history_entries":len(s.history)})
    return {"evidence_class":"HOST_WORKER_OWNER_HISTORY_COMPOSITION","baseline":baseline,"rows":result,
        "physical_devices":0,"actual_generated_tokens":0,"durable_history":False,"native_thread_guarantee":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
