#!/usr/bin/env python3
"""Actual worker lifecycle composed with owner transactional queue; synthetic only."""
import hashlib,importlib.util,json,threading
from pathlib import Path
def load(path,name):
    p=Path(__file__).resolve().parents[1]/path
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def packet():
    worker=load("cooperative-worker-session-v1/worker.py","worker")
    qmod=load("owner-transaction-queue-v1/queue_contract.py","qmod")
    tx=load("owner-history-transaction-v1/transaction.py","tx")
    commit=load("owner-history-commit-v1/commit_gate.py","commit")
    coord,gate_mod,controller=commit.load_modules()
    data=b"synthetic route mutation";digest=hashlib.sha256(data).hexdigest()
    class FaultAdapter:
        backend="fixture-local"
        def stream(self):
            try:yield "synthetic fragment"
            finally:raise RuntimeError("injected cleanup failure")
    class Session(worker.WorkerSession):
        def __init__(self,adapter,permission,queue,request_id,timeout):
            super().__init__(adapter,permission);self.queue=queue;self.request_id=request_id;self.timeout=timeout;self.outcome=None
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
                if not fault and reason is not None and not cancelled.is_set():
                    payload=json.dumps({"prompt":prompt,"fragments":partial,"status":reason},sort_keys=True).encode()
                    self.outcome=self.queue.submit(self.request_id,payload,cancelled,self.timeout)
                else:self.outcome="not-proposed"
                partial.clear()
                with self.lock:self.state="faulted" if fault else "ready"
    rows=[]
    for mode in ("allowed","revoked","cancelled","drop-ack","no-service","rollback","cleanup-fault"):
        c,_,_,verify=coord.setup(controller,controller.load_modules())
        gate=gate_mod.OwnerGate(verify,1);co=coord.Coordinator();co.register(gate)
        st=tx.Store(verify);q=qmod.OwnerQueue(st);ad=FaultAdapter() if mode=="cleanup-fault" else worker.ImmediateAdapter()
        s=Session(ad,gate,q,"synthetic-"+mode,.2 if mode in ("drop-ack","no-service") else 1)
        s.load(data,digest,"fixture-local");s.start("fixture",1)
        gate_mod.pump(gate,lambda:not q.requests.empty() or s.wait(0))
        if mode=="cleanup-fault":assert s.wait(5) and q.requests.empty() and s.state=="faulted"
        else:
            if mode=="revoked":co.apply(lambda:c.revoke_key("one",True))
            if mode=="cancelled":s.cancel()
            if mode=="no-service":assert s.wait(5)
            q.service(drop_reply=mode=="drop-ack",fault=mode=="rollback")
            assert s.wait(5) and s.state=="ready"
        expected={"allowed":"accepted","revoked":"denied-by-transaction","cancelled":"denied-before-transaction",
                  "drop-ack":"unknown","no-service":"unknown","rollback":"denied-by-transaction","cleanup-fault":"not-proposed"}[mode]
        counts=[1,1] if mode in ("allowed","drop-ack") else [0,0]
        assert s.outcome==expected and st.count()==counts and not s.history,(mode,s.outcome,st.count())
        rows.append({"mode":mode,"worker_outcome":s.outcome,"owner_history_receipts":counts,"worker_history":len(s.history),"worker_state":s.state})
    return {"evidence_class":"HOST_WORKER_OWNER_TRANSACTION_QUEUE_COMPOSITION","rows":rows,"physical_devices":0,
        "actual_generated_tokens":0,"durable_storage":False,"native_worker_claim":False,
        "automatic_retry_after_unknown":False,"atomic_cancel_inside_sql":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
