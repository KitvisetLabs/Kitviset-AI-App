#!/usr/bin/env python3
"""Owner-serialized history commit fixture; not actual durable history."""
import importlib.util
import json
import queue
import threading
import time
from pathlib import Path
def load_modules():
    root=Path(__file__).resolve().parents[1];out=[]
    for name,p in (("coord","owner-mutation-epoch-v1/coordinator.py"),("gate","owner-thread-route-gate-v1/rendezvous.py"),
                   ("controller","signed-revision-local-consent-v1/controller.py")):
        s=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);out.append(m)
    return out
class OwnerCommit:
    def __init__(self,verify):
        self.owner=threading.get_ident();self.verify=verify;self.requests=queue.Queue();self.history=[]
    def propose(self,entry,cancelled,timeout=1):
        done=threading.Event();lock=threading.Lock();box={"abandoned":False,"accepted":False}
        deadline=time.monotonic()+timeout
        self.requests.put((entry,cancelled,done,lock,box,deadline))
        if not done.wait(timeout):
            with lock:box["abandoned"]=True
            return False
        return box["accepted"]
    def service(self):
        if threading.get_ident()!=self.owner:raise ValueError("not owner")
        entry,cancelled,done,lock,box,deadline=self.requests.get(timeout=2)
        with lock:
            if not box["abandoned"] and not cancelled.is_set() and time.monotonic()<deadline:
                try:allowed=self.verify() is True
                except Exception:allowed=False
                if allowed and not cancelled.is_set() and time.monotonic()<deadline:
                    self.history.append(entry);box["accepted"]=True
        done.set()
def packet(mods,controller_mods):
    coord,gate_mod,controller=mods
    c,ident,activate,verify=coord.setup(controller,controller_mods);gate=gate_mod.OwnerGate(verify,1)
    co=coord.Coordinator();co.register(gate);checked=threading.Event();release=threading.Event();history=[]
    def prior_pattern():
        allowed=gate();checked.set()
        if release.wait(5) and allowed:history.append("synthetic")
    t=threading.Thread(target=prior_pattern);t.start();gate_mod.pump(gate,checked.is_set)
    co.apply(lambda:c.revoke_key("one",True));release.set();t.join(5)
    assert not t.is_alive() and len(history)==1
    baseline={"check_then_append_pattern_commits_after_revocation":True}
    pos=[];neg=[]
    for mode in ("revoke","cancel","timeout","allowed"):
        c,ident,activate,verify=coord.setup(controller,controller_mods)
        gate=gate_mod.OwnerGate(verify,1);co=coord.Coordinator();co.register(gate)
        sink=OwnerCommit(verify);cancelled=threading.Event();answer=[]
        def worker():
            if gate():answer.append(sink.propose("synthetic",cancelled,.05 if mode=="timeout" else 1))
        t=threading.Thread(target=worker);t.start();gate_mod.pump(gate,lambda:not sink.requests.empty())
        if mode=="revoke":co.apply(lambda:c.revoke_key("one",True))
        if mode=="cancel":cancelled.set()
        if mode=="timeout":t.join(5);assert not t.is_alive()
        sink.service();t.join(5);assert not t.is_alive()
        if mode=="allowed":assert answer==[True] and sink.history==["synthetic"];pos.append("owner commits current route")
        else:assert answer==[False] and not sink.history;neg.append(mode+" before owner commit denies history")
    return {"evidence_class":"HOST_OWNER_HISTORY_COMMIT_FIXTURE","baseline":baseline,
        "positive":pos,"negative":neg,"physical_devices":0,"actual_generated_tokens":0,
        "durable_history":False,"all_production_mutations_serialized":False}
if __name__=="__main__":
    mods=load_modules();print(json.dumps(packet(mods,mods[2].load_modules()),indent=2))
