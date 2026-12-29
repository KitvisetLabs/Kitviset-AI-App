#!/usr/bin/env python3
"""Scoped transaction and receipt-status rendezvous with epoch invalidation."""
import hashlib,importlib.util,json,queue,threading,time
from pathlib import Path
from typing import NamedTuple
def load(path,name):
    p=Path(__file__).resolve().parents[1]/path
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class ScopeChannel(NamedTuple):
    store:object
    scope:str
    def record(self,ident,payload,fault=False):return self.store.record(self.scope,ident,payload,fault)
    def receipt(self,ident,digest):return self.store.query(self.scope,ident,digest)
class ReceiptGate:
    def __init__(self,channel):
        self.owner=threading.get_ident();self.channel=channel;self.requests=queue.Queue(maxsize=1)
        self.epoch=0;self.lock=threading.Lock()
    def invalidate(self):
        if threading.get_ident()!=self.owner:raise ValueError("not owner")
        with self.lock:self.epoch+=1
    def ask(self,ident,digest,timeout=1):
        done=threading.Event();box=[];deadline=time.monotonic()+timeout
        with self.lock:stamp=self.epoch
        try:self.requests.put_nowait((ident,digest,done,box,stamp,deadline))
        except queue.Full:return "unknown"
        if not done.wait(timeout):return "unknown"
        with self.lock:return box[0] if box and stamp==self.epoch else "unknown"
    def take(self):
        if threading.get_ident()!=self.owner:raise ValueError("not owner")
        request=self.requests.get(timeout=2)
        ident,digest,done,box,stamp,deadline=request
        with self.lock:valid=stamp==self.epoch and time.monotonic()<deadline
        return request,self.channel.receipt(ident,digest) if valid else "unknown"
    def publish(self,pending):
        if threading.get_ident()!=self.owner:raise ValueError("not owner")
        request,status=pending;ident,digest,done,box,stamp,deadline=request
        with self.lock:
            if stamp==self.epoch and time.monotonic()<deadline:box.append(status)
        done.set()
def packet():
    sc=load("scoped-history-receipt-v1/receipt.py","scope")
    qmod=load("owner-transaction-queue-v1/queue_contract.py","qmod")
    commit=load("owner-history-commit-v1/commit_gate.py","commit")
    coord,gate_mod,controller=commit.load_modules()
    ca,_,_,va=coord.setup(controller,controller.load_modules());cb,_,_,vb=gate_mod.setup(controller,controller.load_modules())
    st=sc.ScopedStore();st.register("alpha",va);st.register("beta",vb)
    a=ScopeChannel(st,"alpha");b=ScopeChannel(st,"beta");aq=qmod.OwnerQueue(a);bq=qmod.OwnerQueue(b)
    ag=ReceiptGate(a);bg=ReceiptGate(b);co=coord.Coordinator();co.register(ag)
    rows=[]
    def start(fn,requests):
        ans=[];t=threading.Thread(target=lambda:ans.append(fn()),daemon=True);t.start()
        end=time.monotonic()+5
        while requests.empty():
            assert time.monotonic()<end;time.sleep(.001)
        return t,ans
    def finish(label,p,wanted):
        t,ans=p;t.join(5);assert not t.is_alive() and ans==[wanted],(label,ans)
        rows.append({"mode":label,"status":wanted})
    def ask(g,ident,digest,timeout=1):return start(lambda:g.ask(ident,digest,timeout),g.requests)
    def submit(q,ident,payload,timeout=1):return start(lambda:q.submit(ident,payload,threading.Event(),timeout),q.requests)
    p=b"synthetic alpha";q=b"synthetic beta";dp=hashlib.sha256(p).hexdigest();dq=hashlib.sha256(q).hexdigest()
    try:a.scope="beta"
    except AttributeError:rows.append({"mode":"channel scope mutation","status":"denied"})
    else:raise AssertionError("mutable scope")
    x=submit(aq,"same",p,.2);assert aq.service(drop_reply=True)=="accepted";finish("alpha committed lost ack",x,"unknown")
    x=ask(ag,"same",dp);ag.publish(ag.take());finish("alpha status without payload replay",x,"confirmed")
    x=submit(bq,"same",q);assert bq.service()=="accepted";finish("beta same ID independent",x,"accepted")
    x=ask(bg,"same",dp);bg.publish(bg.take());finish("beta cross-scope digest",x,"not-confirmed")
    x=ask(ag,"missing",dp,.05);finish("unserviced status query",x,"unknown");ag.publish(ag.take())
    x=ask(ag,"same",dp);pending=ag.take();assert pending[1]=="confirmed"
    co.apply(lambda:ca.revoke_key("one",True));ag.publish(pending);finish("delayed status epoch invalidation",x,"unknown")
    x=ask(ag,"same",dp);ag.publish(ag.take());finish("fresh revoked alpha",x,"denied")
    x=ask(bg,"same",dq);bg.publish(bg.take());finish("beta independently confirmed",x,"confirmed")
    return {"evidence_class":"HOST_SCOPED_RECEIPT_RENDEZVOUS_FIXTURE","rows":rows,"physical_devices":0,
        "actual_generated_tokens":0,"durable_storage":False,"native_scope_authentication":False,
        "receipt_confers_new_authorization":False,"status_returns_payload_or_digest":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
