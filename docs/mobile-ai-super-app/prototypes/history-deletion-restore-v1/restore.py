#!/usr/bin/env python3
"""Scoped deletion tombstone survives tested stale serialized restore, volatile anchor only."""
import hashlib,importlib.util,json,threading
from pathlib import Path
def load(path,name):
    p=Path(__file__).resolve().parents[1]/path
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
class DeletionGuard:
    def __init__(self,store):
        self.store=store;self.owner=threading.get_ident();self.tombstones=set();self.healthy=True
    def owner_only(self):require(threading.get_ident()==self.owner,"not owner")
    def purge(self,fault=False):
        self.owner_only();db=self.store.db;db.execute("BEGIN IMMEDIATE")
        try:
            for scope,ident in self.tombstones:
                db.execute("DELETE FROM receipts WHERE scope=? AND id=?",(scope,ident))
                if fault:raise RuntimeError("injected after receipt delete")
                db.execute("DELETE FROM history WHERE scope=? AND id=?",(scope,ident))
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK");raise
    def delete(self,scope,ident,confirmed=False,fault=False):
        self.owner_only();require(confirmed is True and scope in self.store.verifiers and type(ident) is str and ident,"explicit scope cleanup")
        # Volatile external-to-snapshot deny-first state, not durable anchor.
        self.tombstones.add((scope,ident))
        try:self.purge(fault)
        except Exception:return "cleanup-pending"
        return "logical-cleanup-complete"
    def restore(self,raw):
        self.owner_only();self.healthy=False
        try:self.store.db.deserialize(raw);self.purge();self.healthy=True
        except Exception:return False
        return True
    def record(self,scope,ident,payload):
        self.owner_only()
        if not self.healthy or (scope,ident) in self.tombstones:return False
        return self.store.record(scope,ident,payload)
    def receipt(self,scope,ident,digest):
        self.owner_only()
        if not self.healthy or not self.store.allowed(scope):return "denied"
        if (scope,ident) in self.tombstones:return "not-confirmed"
        return self.store.query(scope,ident,digest)
def packet():
    sc=load("scoped-history-receipt-v1/receipt.py","scope")
    commit=load("owner-history-commit-v1/commit_gate.py","commit")
    coord,gate_mod,controller=commit.load_modules()
    ca,_,_,va=coord.setup(controller,controller.load_modules());cb,_,_,vb=gate_mod.setup(controller,controller.load_modules())
    def setup():
        st=sc.ScopedStore();st.register("alpha",va);st.register("beta",vb);return st
    p=b"synthetic alpha deleted";q=b"synthetic beta retained";dp,dq=sha(p),sha(q)
    st=setup();require(st.record("alpha","same",p) and st.record("beta","same",q),"prior setup");old=st.db.serialize()
    st.db.execute("DELETE FROM receipts WHERE scope='alpha'");st.db.execute("DELETE FROM history WHERE scope='alpha'")
    require(st.query("alpha","same",dp)=="not-confirmed","prior delete")
    st.db.deserialize(old);require(st.query("alpha","same",dp)=="confirmed","prior old snapshot resurrection")
    baseline={"prior_serialized_restore_resurrects_deleted_receipt":True}
    st=setup();st.db.deserialize(old);g=DeletionGuard(st);rows=[]
    def expect(label,result,wanted):
        require(result==wanted,label);rows.append({"mode":label,"result":result})
    try:g.delete("alpha","same")
    except ValueError:rows.append({"mode":"unconfirmed deletion","result":"denied"})
    else:raise AssertionError("unconfirmed")
    expect("unconfirmed old receipt remains",g.receipt("alpha","same",dp),"confirmed")
    expect("confirmed deletion injected cleanup fault",g.delete("alpha","same",True,True),"cleanup-pending")
    require(st.query("alpha","same",dp)=="confirmed","underlying rollback retained rows")
    expect("guard denies pending deleted receipt",g.receipt("alpha","same",dp),"not-confirmed")
    expect("guard denies pending deleted ID retry",g.record("alpha","same",p),False)
    expect("cleanup retry",g.delete("alpha","same",True),"logical-cleanup-complete")
    expect("restore old serialized snapshot guarded",g.restore(old),True)
    expect("old receipt purged after restore",st.query("alpha","same",dp),"not-confirmed")
    require(st.db.execute("SELECT count(*) FROM history WHERE scope='alpha' AND id='same'").fetchone()[0]==0,"restored alpha row")
    expect("unrelated beta same ID remains",g.receipt("beta","same",dq),"confirmed")
    expect("deleted ID cannot be resurrected by retry",g.record("alpha","same",p),False)
    expect("new alpha request ID allowed",g.record("alpha","new",p),True)
    return {"evidence_class":"HOST_VOLATILE_DELETION_TOMBSTONE_RESTORE_CONTROL","baseline":baseline,"rows":rows,
        "physical_devices":0,"real_user_data":0,"durable_anchor":False,"complete_monotonic_restore_claim":False,
        "forensic_erasure_claim":False,"production_boundary_enforced":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
