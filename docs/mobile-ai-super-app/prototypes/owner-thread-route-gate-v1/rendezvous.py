#!/usr/bin/env python3
"""Owner-thread authorization rendezvous fixture; no native runtime."""
import hashlib
import importlib.util
import json
import queue
import sqlite3
import threading
import time
from pathlib import Path
def load_modules():
    root=Path(__file__).resolve().parents[1];out=[]
    for name,p in (("controller","signed-revision-local-consent-v1/controller.py"),
                   ("worker","cooperative-worker-session-v1/worker.py")):
        s=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);out.append(m)
    return out
def require(ok,msg):
    if not ok:raise ValueError(msg)
class OwnerGate:
    def __init__(self,verify,timeout=.2):
        self.owner=threading.get_ident();self.verify=verify;self.timeout=timeout
        self.requests=queue.Queue(maxsize=1);self.verified=0;self.epoch=0;self.epoch_lock=threading.Lock()
    def check(self):
        self.verified+=1
        try:return self.verify() is True
        except Exception:return False
    def invalidate(self):
        require(threading.get_ident()==self.owner,"not owner")
        with self.epoch_lock:self.epoch+=1
    def __call__(self):
        if threading.get_ident()==self.owner:return self.check()
        done=threading.Event();abandoned=threading.Event();box=[]
        with self.epoch_lock:stamp=self.epoch
        try:self.requests.put_nowait((done,abandoned,box,stamp))
        except queue.Full:return False
        if not done.wait(self.timeout):abandoned.set();return False
        with self.epoch_lock:
            return bool(box and box[0]==(self.epoch,True) and stamp==self.epoch)
    def publish(self,request,allowed):
        require(threading.get_ident()==self.owner,"not owner")
        done,abandoned,box,stamp=request
        with self.epoch_lock:
            if not abandoned.is_set() and stamp==self.epoch:box.append((stamp,bool(allowed)))
        done.set()
    def service(self,timeout=.02):
        require(threading.get_ident()==self.owner,"not owner")
        try:request=self.requests.get(timeout=timeout)
        except queue.Empty:return
        done,abandoned,box,stamp=request
        with self.epoch_lock:current=stamp==self.epoch
        allowed=self.check() if current and not abandoned.is_set() else False
        self.publish(request,allowed)
def setup(controller,mods):
    c=controller.Controller(mods);i=c.insp;key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic owner-thread";digest=hashlib.sha256(data).hexdigest()
    c.models.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
        "digest":digest,"size":len(data),"license":None},data)
    payload=i.canonical({"kind":"text","text":"fixture"});pkg="fixture.chat"
    m={"schema":"fixture-1","package_id":pkg,"version":"1.0.0","publisher":"fixture publisher",
        "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
        "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    raw=i.canonical(m);ident=c.activate(raw,key.sign(raw),payload,True);c.approve_local(pkg,ident,"fixture","r1",True)
    def verify():return c.verify_route(pkg,ident,"fixture","r1")==digest
    return c,data,digest,verify
def pump(gate,predicate):
    end=time.monotonic()+5
    while not predicate():
        require(time.monotonic()<end,"fixture rendezvous timeout")
        gate.service()
def packet(controller,worker,mods):
    c,data,digest,verify=setup(controller,mods);errors=[]
    def direct():
        try:verify()
        except sqlite3.ProgrammingError:errors.append("SQLite owner-thread affinity")
    t=threading.Thread(target=direct);t.start();t.join(5)
    require(errors==["SQLite owner-thread affinity"],"baseline direct worker negative")
    gate=OwnerGate(verify);s=worker.WorkerSession(worker.ImmediateAdapter(),gate)
    s.load(data,digest,"fixture-local");s.start("fixture allowed",1);pump(gate,lambda:s.wait(0))
    require(len(s.history)==1,"allowed owner gate");pos=["owner verifies local route for worker"]
    neg=["direct cross-thread SQLite access rejected"]
    c,data,digest,verify=setup(controller,mods);gate=OwnerGate(verify);adapter=worker.BlockingAdapter()
    s=worker.WorkerSession(adapter,gate);s.load(data,digest,"fixture-local");s.start("fixture revoked",1)
    pump(gate,adapter.entered.is_set);gate.invalidate();c.revoke_key("one",True);adapter.release.set()
    pump(gate,lambda:s.wait(0));require(not s.history and s.state=="ready","revocation late history")
    neg.append("owner revocation blocks late worker fragment")
    c,data,digest,verify=setup(controller,mods);gate=OwnerGate(verify,.05);s=worker.WorkerSession(worker.ImmediateAdapter(),gate)
    s.load(data,digest,"fixture-local");s.start("fixture timeout",1)
    require(s.wait(5) and not s.history,"unserviced authorization fails closed")
    before=gate.verified;gate.service();require(gate.verified==before,"stale request verified")
    neg.append("timeout denies and stale request not evaluated")
    return {"evidence_class":"HOST_OWNER_THREAD_AUTHORIZATION_RENDEZVOUS_FIXTURE",
        "positive":pos,"negative":neg,"physical_devices":0,"actual_generated_tokens":0,
        "native_runtime":False,"threadsafe_database_claim":False}
if __name__=="__main__":
    c,w=load_modules();print(json.dumps(packet(c,w,c.load_modules()),indent=2))
