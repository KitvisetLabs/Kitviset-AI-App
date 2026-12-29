#!/usr/bin/env python3
"""Owner-only SQLite history transaction fixture, not durable mobile storage."""
import hashlib
import importlib.util
import json
import sqlite3
import threading
from pathlib import Path
class Store:
    def __init__(self,verify):
        self.owner=threading.get_ident();self.verify=verify
        self.db=sqlite3.connect(":memory:",isolation_level=None)
        self.db.executescript("CREATE TABLE history(id TEXT PRIMARY KEY, payload BLOB NOT NULL);"
                              "CREATE TABLE receipts(id TEXT PRIMARY KEY, digest TEXT NOT NULL);")
    def allowed(self):
        try:return self.verify() is True
        except Exception:return False
    def record(self,ident,payload,fault=False):
        if threading.get_ident()!=self.owner or not self.allowed():return False
        if type(ident) is not str or not ident or type(payload) is not bytes:return False
        digest=hashlib.sha256(payload).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old=self.db.execute("SELECT digest FROM receipts WHERE id=?",(ident,)).fetchone()
            if old is not None:
                stored=self.db.execute("SELECT payload FROM history WHERE id=?",(ident,)).fetchone()
                if old!=(digest,) or stored!=(payload,) or not self.allowed():raise ValueError("invalid retry")
            else:
                self.db.execute("INSERT INTO history VALUES(?,?)",(ident,payload))
                if fault:raise RuntimeError("injected between history and receipt")
                self.db.execute("INSERT INTO receipts VALUES(?,?)",(ident,digest))
                if not self.allowed():raise ValueError("route changed")
            self.db.execute("COMMIT");return True
        except Exception:
            self.db.execute("ROLLBACK");return False
    def count(self):
        return [self.db.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("history","receipts")]
def packet():
    p=Path(__file__).resolve().parents[1]/"owner-history-commit-v1/commit_gate.py"
    s=importlib.util.spec_from_file_location("commit",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    coord,_,controller=m.load_modules();c,_,_,verify=coord.setup(controller,controller.load_modules())
    st=Store(verify);rows=[]
    def expect(label,result,wanted,counts):
        assert result is wanted and st.count()==counts,(label,result,st.count())
        rows.append({"mode":label,"accepted":result,"history_receipts":counts})
    expect("normal",st.record("one",b"synthetic one"),True,[1,1])
    expect("identical retry",st.record("one",b"synthetic one"),True,[1,1])
    expect("same ID changed payload",st.record("one",b"changed"),False,[1,1])
    expect("fault after history insert",st.record("two",b"synthetic two",True),False,[1,1])
    expect("retry after rollback",st.record("two",b"synthetic two"),True,[2,2])
    raw=st.db.serialize();restored=Store(verify);restored.db.deserialize(raw);st=restored
    expect("serialized in-memory restore retry",st.record("two",b"synthetic two"),True,[2,2])
    # Explicit worker direct write negative: owner is the only allowed caller.
    answer=[];t=threading.Thread(target=lambda:answer.append(st.record("three",b"synthetic three")))
    t.start();t.join(5);assert not t.is_alive()
    expect("nonowner direct write",answer[0],False,[2,2])
    c.revoke_key("one",True)
    expect("revoked retry (no new receipt)",st.record("one",b"synthetic one"),False,[2,2])
    expect("revoked new ID",st.record("three",b"synthetic three"),False,[2,2])
    return {"evidence_class":"HOST_OWNER_SQLITE_ATOMIC_HISTORY_RECEIPT_FIXTURE","sqlite_version":sqlite3.sqlite_version,
        "rows":rows,"physical_devices":0,"actual_generated_tokens":0,"durable_filesystem":False,
        "secure_restore":False,"existing_history_erased_on_revocation":False,"worker_queue_integrated":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
