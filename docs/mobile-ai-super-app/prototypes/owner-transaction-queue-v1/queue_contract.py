#!/usr/bin/env python3
"""Bounded owner transaction queue, distinguish unknown acknowledgement from denial."""
import importlib.util
import json
import queue
import threading
import time
from pathlib import Path
def load(path,name):
    p=Path(__file__).resolve().parents[1]/path
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class OwnerQueue:
    def __init__(self,store):
        self.owner=threading.get_ident();self.store=store;self.requests=queue.Queue(maxsize=1)
    def submit(self,ident,payload,cancelled,timeout=1):
        done=threading.Event();answer=[];deadline=time.monotonic()+timeout
        try:self.requests.put_nowait((ident,payload,cancelled,deadline,done,answer))
        except queue.Full:return "not-submitted"
        if not done.wait(timeout):return "unknown"
        return answer[0]
    def service(self,drop_reply=False,fault=False):
        if threading.get_ident()!=self.owner:raise ValueError("not owner")
        ident,payload,cancelled,deadline,done,answer=self.requests.get(timeout=2)
        if cancelled.is_set() or time.monotonic()>=deadline:status="denied-before-transaction"
        else:status="accepted" if self.store.record(ident,payload,fault) else "denied-by-transaction"
        if not drop_reply:answer.append(status);done.set()
        return status
def packet():
    tx=load("owner-history-transaction-v1/transaction.py","tx")
    commit=load("owner-history-commit-v1/commit_gate.py","commit")
    coord,_,controller=commit.load_modules()
    c,_,_,verify=coord.setup(controller,controller.load_modules());st=tx.Store(verify);q=OwnerQueue(st)
    rows=[]
    def start(ident,payload=b"synthetic",timeout=1):
        cancel=threading.Event();result=[]
        t=threading.Thread(target=lambda:result.append(q.submit(ident,payload,cancel,timeout)),daemon=True);t.start()
        end=time.monotonic()+5
        while q.requests.empty():
            assert time.monotonic()<end;time.sleep(.001)
        return t,cancel,result
    def finish(label,pending,wanted,counts):
        t,_,answer=pending;t.join(5);assert not t.is_alive() and answer==[wanted] and st.count()==counts,(label,answer,st.count())
        rows.append({"mode":label,"worker_status":wanted,"history_receipts":counts})
    p=start("a");assert q.service()=="accepted";finish("normal",p,"accepted",[1,1])
    p=start("b",timeout=.2);assert q.service(drop_reply=True)=="accepted"
    finish("committed but reply lost",p,"unknown",[2,2])
    p=start("b");assert q.service()=="accepted";finish("idempotent reconciliation",p,"accepted",[2,2])
    p=start("b",b"changed");assert q.service()=="denied-by-transaction";finish("changed payload retry",p,"denied-by-transaction",[2,2])
    p=start("c",timeout=.05);finish("unserviced timeout unknown",p,"unknown",[2,2]);assert q.service()=="denied-before-transaction"
    p=start("c");p[1].set();assert q.service()=="denied-before-transaction";finish("cancel before service",p,"denied-before-transaction",[2,2])
    p=start("c");assert q.service(fault=True)=="denied-by-transaction";finish("injected rollback",p,"denied-by-transaction",[2,2])
    p=start("c");assert q.service()=="accepted";finish("retry after rollback",p,"accepted",[3,3])
    p=start("d");assert q.submit("e",b"other",threading.Event(),.05)=="not-submitted"
    assert st.count()==[3,3];rows.append({"mode":"queue full","worker_status":"not-submitted","history_receipts":[3,3]})
    c.revoke_key("one",True);assert q.service()=="denied-by-transaction";finish("revoked before service",p,"denied-by-transaction",[3,3])
    p=start("b");assert q.service()=="denied-by-transaction";finish("revoked reconciliation",p,"denied-by-transaction",[3,3])
    return {"evidence_class":"HOST_OWNER_TRANSACTION_QUEUE_ACK_RECONCILIATION","rows":rows,
        "actual_generated_tokens":0,"physical_devices":0,"durable_filesystem":False,
        "atomic_concurrent_cancel_after_service_start":False,"full_worker_session_integrated":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
