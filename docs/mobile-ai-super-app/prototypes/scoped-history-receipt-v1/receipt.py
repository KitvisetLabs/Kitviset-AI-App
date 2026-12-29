#!/usr/bin/env python3
"""Scope-bound owner receipts, status only, no caller prompt replay."""
import hashlib,importlib.util,json,sqlite3,threading
from pathlib import Path
def load(path,name):
    p=Path(__file__).resolve().parents[1]/path
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(payload):return hashlib.sha256(payload).hexdigest()
class ScopedStore:
    def __init__(self):
        self.owner=threading.get_ident();self.verifiers={}
        self.db=sqlite3.connect(":memory:",isolation_level=None)
        self.db.executescript("CREATE TABLE history(scope TEXT,id TEXT,payload BLOB NOT NULL,PRIMARY KEY(scope,id));"
                              "CREATE TABLE receipts(scope TEXT,id TEXT,digest TEXT NOT NULL,PRIMARY KEY(scope,id));")
    def register(self,scope,verify):
        if threading.get_ident()!=self.owner or scope in self.verifiers:raise ValueError("scope registration")
        self.verifiers[scope]=verify
        return Route(self,scope)
    def allowed(self,scope):
        if threading.get_ident()!=self.owner:return False
        try:return self.verifiers[scope]() is True
        except Exception:return False
    def query(self,scope,ident,digest):
        if not self.allowed(scope):return "denied"
        if type(ident) is not str or type(digest) is not str or len(digest)!=64:return "not-confirmed"
        row=self.db.execute("SELECT h.payload,r.digest FROM history h JOIN receipts r ON h.scope=r.scope AND h.id=r.id "
                            "WHERE h.scope=? AND h.id=?",(scope,ident)).fetchone()
        return "confirmed" if row and row[1]==digest==sha(row[0]) and self.allowed(scope) else "not-confirmed"
    def record(self,scope,ident,payload,fault=False):
        if not self.allowed(scope) or type(ident) is not str or not ident or type(payload) is not bytes:return False
        digest=sha(payload);self.db.execute("BEGIN IMMEDIATE")
        try:
            existing=self.db.execute("SELECT digest FROM receipts WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if existing is not None:
                if self.query(scope,ident,digest)!="confirmed":raise ValueError("retry")
            else:
                self.db.execute("INSERT INTO history VALUES(?,?,?)",(scope,ident,payload))
                if fault:raise RuntimeError("injected fault")
                self.db.execute("INSERT INTO receipts VALUES(?,?,?)",(scope,ident,digest))
            if not self.allowed(scope):raise ValueError("revoked")
            self.db.execute("COMMIT");return True
        except Exception:
            self.db.execute("ROLLBACK");return False
class Route:
    def __init__(self,store,scope):self.store=store;self.scope=scope
    def record(self,ident,payload,fault=False):return self.store.record(self.scope,ident,payload,fault)
    def receipt(self,ident,digest):return self.store.query(self.scope,ident,digest)
def packet():
    commit=load("owner-history-commit-v1/commit_gate.py","commit")
    prev=load("owner-history-transaction-v1/transaction.py","prior")
    coord,gate_mod,controller=commit.load_modules()
    ca,_,_,va=coord.setup(controller,controller.load_modules());cb,_,_,vb=gate_mod.setup(controller,controller.load_modules())
    p=b"synthetic alpha";q=b"synthetic beta"
    prior=prev.Store(va);assert prior.record("same",p)
    prior.verify=vb
    assert prior.record("same",p) and prior.count()==[1,1]
    baseline={"prior_store_rebound_to_another_current_verifier_accepts_old_receipt_retry":True}
    st=ScopedStore();a=st.register("alpha",va);b=st.register("beta",vb);rows=[]
    def expect(label,result,wanted):
        assert result==wanted,(label,result,wanted);rows.append({"mode":label,"status":result})
    expect("alpha write",a.record("same",p),True);expect("beta same ID different content",b.record("same",q),True)
    expect("alpha status without payload",a.receipt("same",sha(p)),"confirmed")
    expect("beta status without payload",b.receipt("same",sha(q)),"confirmed")
    expect("cross-scope digest",a.receipt("same",sha(q)),"not-confirmed")
    expect("missing receipt",a.receipt("absent",sha(p)),"not-confirmed")
    expect("wrong digest",a.receipt("same","0"*64),"not-confirmed")
    expect("injected insert rollback",a.record("fault",p,True),False)
    expect("no receipt after rollback",a.receipt("fault",sha(p)),"not-confirmed")
    try:st.register("alpha",vb)
    except ValueError:rows.append({"mode":"scope rebinding","status":"denied"})
    else:raise AssertionError("rebind")
    result=[];t=threading.Thread(target=lambda:result.append(a.receipt("same",sha(p))));t.start();t.join(5);assert not t.is_alive()
    expect("nonowner query",result[0],"denied")
    st.db.execute("UPDATE receipts SET digest=? WHERE scope='beta' AND id='same'",(sha(p),))
    expect("tampered receipt digest",b.receipt("same",sha(p)),"not-confirmed")
    ca.revoke_key("one",True);expect("revoked alpha status",a.receipt("same",sha(p)),"denied")
    # Beta remains independently allowed; the tampered row must still fail.
    expect("beta independent current consent",b.record("new",q),True)
    expect("beta new confirmed status",b.receipt("new",sha(q)),"confirmed")
    return {"evidence_class":"HOST_SCOPED_RECEIPT_STATUS_FIXTURE","baseline":baseline,"rows":rows,
        "actual_generated_tokens":0,"physical_devices":0,"durable_storage":False,
        "production_scope_authentication":False,"status_returns_payload_or_digest":False,"queue_integration":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
