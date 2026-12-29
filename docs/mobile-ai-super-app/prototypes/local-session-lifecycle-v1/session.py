#!/usr/bin/env python3
"""Cancellation/load/unload/history host fixture; no real model/tokens."""
import hashlib
import json
def require(ok,msg):
    if not ok:raise ValueError(msg)
class AdapterFixture:
    backend="fixture-local"
    def __init__(self):self.calls=0;self.fail=False
    def stream(self):
        for text in ("alpha","beta","gamma"):
            self.calls+=1
            if self.fail:raise RuntimeError("fixture backend fault")
            yield text
class Session:
    def __init__(self,adapter,permission):
        self.adapter=adapter;self.permission=permission;self.history=[];self.state="empty"
        self.partial=[];self.iterator=None
    def load(self,data,expected,backend,remote=None):
        require(self.state=="empty" and backend==self.adapter.backend and remote is None,"unsupported/remote/state")
        require(self.permission() is True,"no current consent")
        require(hashlib.sha256(data).hexdigest()==expected,"model digest")
        self.state="ready"
    def start(self,prompt,limit):
        require(self.state=="ready" and type(limit) is int and 1<=limit<=64,"busy/unloaded/limit")
        require(self.permission() is True,"no current consent")
        self.prompt=prompt;self.limit=limit;self.partial=[];self.iterator=self.adapter.stream();self.state="running"
    def cancel(self):
        require(self.state=="running","not running")
        next_state="ready"
        try:self.iterator.close()
        except Exception:
            next_state="faulted";raise
        finally:
            self.iterator=None;self.partial=[];self.prompt=None;self.state=next_state
    def check_running_consent(self):
        try:permitted=self.permission() is True
        except Exception:permitted=False
        if not permitted:
            self.cancel()
            raise ValueError("revoked during running operation")
    def finish(self,reason):
        self.check_running_consent()
        entry={"prompt":self.prompt,"fixture_fragments":list(self.partial),"status":reason}
        self.cancel()
        require(self.permission() is True,"revoked before history commit")
        self.history.append(entry);return reason
    def tick(self):
        require(self.state=="running","not running")
        self.check_running_consent()
        try:value=next(self.iterator)
        except StopIteration:return self.finish("completed")
        except Exception:self.cancel();raise
        self.check_running_consent()
        self.partial.append(value)
        if len(self.partial)>=self.limit:return self.finish("bounded")
        return "fixture_fragment"
    def unload(self):
        require(self.state=="ready","not ready")
        self.state="empty"
    def delete_history(self):
        require(self.state!="running","running")
        self.history.clear()
def packet():
    data=b"synthetic non-model";digest=hashlib.sha256(data).hexdigest();consent=[True]
    adapter=AdapterFixture();s=Session(adapter,lambda:consent[0])
    pos=[];neg=[]
    def reject(label,fn):
        try:fn()
        except (ValueError,RuntimeError):neg.append(label);return
        raise AssertionError(label)
    reject("unsupported backend",lambda:s.load(data,digest,"gpu-unknown"))
    reject("remote route",lambda:s.load(data,digest,"fixture-local","endpoint"))
    reject("tampered model",lambda:s.load(data,"bad","fixture-local"))
    s.load(data,digest,"fixture-local");pos.append("digest-verified local fixture load")
    reject("invalid limit",lambda:s.start("synthetic",0))
    s.start("synthetic cancelled",3);s.tick()
    reject("unload during generation",s.unload)
    s.cancel();require(s.state=="ready" and not s.history and not s.partial,"cancel")
    pos.append("cancel discards partial")
    s.start("synthetic revoke",3);s.tick();hits=adapter.calls;consent[0]=False
    reject("revoked before next fragment",s.tick)
    require(adapter.calls==hits and not s.history and s.state=="ready","revocation side effect")
    consent[0]=True;s.start("synthetic failure",3);adapter.fail=True
    reject("backend error fails closed",s.tick)
    require(not s.history and s.state=="ready","backend failure state")
    adapter.fail=False;s.start("synthetic bounded",2);s.tick()
    require(s.tick()=="bounded" and len(s.history)==1 and len(s.history[0]["fixture_fragments"])==2,"bound")
    pos.append("bounded fixture completion")
    s.delete_history();s.unload();require(not s.history and s.state=="empty","delete/unload")
    pos.append("delete local history and unload")
    return {"evidence_class":"HOST_LOCAL_SESSION_LIFECYCLE_FIXTURE_ONLY","positive":pos,"negative":neg,
        "fixture_fragment_attempts":adapter.calls,"actual_generated_tokens":0,"physical_devices":0,
        "network_capture":False,"durable_local_history":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
