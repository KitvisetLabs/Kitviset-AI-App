#!/usr/bin/env python3
"""Deterministic host worker-ownership and cooperative cancellation fixture."""
import hashlib
import importlib.util
import json
from pathlib import Path
import threading
def load_prior():
    p=Path(__file__).resolve().parents[1]/"local-session-lifecycle-v1/session.py"
    s=importlib.util.spec_from_file_location("prior",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def require(ok,msg):
    if not ok:raise ValueError(msg)
class BlockingAdapter:
    backend="fixture-local"
    def __init__(self):
        self.entered=threading.Event();self.release=threading.Event()
    def stream(self):
        self.entered.set()
        if not self.release.wait(5):raise RuntimeError("fixture timeout")
        yield "synthetic fragment"
class ImmediateAdapter:
    backend="fixture-local"
    def stream(self):yield "synthetic fragment"
class WorkerSession:
    def __init__(self,adapter,permission):
        self.adapter=adapter;self.permission=permission;self.lock=threading.Lock()
        self.state="empty";self.history=[];self.worker=None;self.cancelled=None
    def allowed(self):
        try:return self.permission() is True
        except Exception:return False
    def load(self,data,digest,backend):
        with self.lock:
            require(self.state=="empty" and backend==self.adapter.backend and self.allowed(),"unsupported/denied")
            require(hashlib.sha256(data).hexdigest()==digest,"digest")
            self.state="ready"
    def start(self,prompt,limit):
        with self.lock:
            require(self.state=="ready" and type(limit) is int and 1<=limit<=64 and self.allowed(),"not ready")
            self.cancelled=threading.Event();self.state="running"
            self.worker=threading.Thread(target=self.run,args=(prompt,limit,self.cancelled),daemon=True)
            self.worker.start()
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
            with self.lock:
                if not fault and reason is not None and not cancelled.is_set() and self.allowed():
                    self.history.append({"prompt":prompt,"fragments":partial,"status":reason})
                self.state="faulted" if fault else "ready"
    def cancel(self):
        with self.lock:
            require(self.state=="running","not running")
            self.cancelled.set();self.state="cancelling"
    def wait(self,timeout):
        worker=self.worker
        if worker is None:return True
        worker.join(timeout);return not worker.is_alive()
    def unload(self):
        with self.lock:
            require(self.state=="ready","not ready");self.state="empty"
def packet(prior):
    data=b"synthetic worker";digest=hashlib.sha256(data).hexdigest()
    old_adapter=BlockingAdapter();old=prior.Session(old_adapter,lambda:True)
    old.load(data,digest,"fixture-local");old.start("fixture",1);errors=[]
    def old_tick():
        try:old.tick()
        except Exception as e:errors.append(type(e).__name__)
    t=threading.Thread(target=old_tick,daemon=True);t.start();require(old_adapter.entered.wait(5),"old start")
    try:old.cancel()
    except Exception as e:errors.append(type(e).__name__)
    finally:old_adapter.release.set();t.join(5)
    require(not t.is_alive() and "ValueError" in errors,"baseline concurrent close failure")
    baseline={"concurrent_close_errors":errors,"state_after":old.state,"partial_after":len(old.partial),"history_after":len(old.history)}
    consent=threading.Event();consent.set();ad=BlockingAdapter();s=WorkerSession(ad,consent.is_set)
    s.load(data,digest,"fixture-local");s.start("fixture cancel",1);require(ad.entered.wait(5),"worker start")
    s.cancel();neg=[];pos=[]
    require(not s.wait(0),"cancel cannot instantly stop blocked adapter")
    for label,fn in (("restart while cancel pending",lambda:s.start("fixture",1)),("unload while cancel pending",s.unload)):
        try:fn()
        except ValueError:neg.append(label)
        else:raise AssertionError(label)
    ad.release.set();require(s.wait(5) and s.state=="ready" and not s.history,"cancel completion")
    pos.append("worker owns cleanup and discards late fragment")
    ad=BlockingAdapter();s=WorkerSession(ad,consent.is_set);s.load(data,digest,"fixture-local");s.start("fixture revoke",1)
    require(ad.entered.wait(5),"worker start");consent.clear();ad.release.set()
    require(s.wait(5) and s.state=="ready" and not s.history,"revoked late fragment")
    neg.append("revocation during blocked next rejects late history")
    consent.set();s=WorkerSession(ImmediateAdapter(),consent.is_set);s.load(data,digest,"fixture-local");s.start("fixture allowed",1)
    require(s.wait(5) and s.state=="ready" and len(s.history)==1,"completed")
    pos.append("normal worker bounded completion");s.unload()
    return {"evidence_class":"HOST_DETERMINISTIC_THREAD_CANCELLATION_FIXTURE_ONLY","baseline":baseline,
            "positive":pos,"negative":neg,"actual_generated_tokens":0,
            "physical_devices":0,"native_runtime_cancel_guarantee":False}
if __name__=="__main__":print(json.dumps(packet(load_prior()),indent=2))
