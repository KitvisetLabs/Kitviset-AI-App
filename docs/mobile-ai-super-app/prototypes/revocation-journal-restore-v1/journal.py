#!/usr/bin/env python3
"""In-memory serialized SQLite revocation journal restore; no file restart."""
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path
def load_manager():
    p=Path(__file__).resolve().parents[1]/"model-manager-lifecycle-v1/model_manager.py"
    s=importlib.util.spec_from_file_location("manager",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Journal:
    def __init__(self,db,initialize=False):
        self.db=db;self.db.execute("PRAGMA foreign_keys=ON")
        if initialize:
            self.db.executescript("""CREATE TABLE key_revoked(key_id TEXT PRIMARY KEY);
                CREATE TABLE client_key(client TEXT PRIMARY KEY,key_id TEXT NOT NULL);
                CREATE TABLE pending_retire(client TEXT PRIMARY KEY REFERENCES client_key);""")
    def register(self,client,key):
        if self.db.execute("SELECT 1 FROM key_revoked WHERE key_id=?",(key,)).fetchone():raise ValueError("revoked key")
        with self.db:self.db.execute("INSERT INTO client_key VALUES(?,?)",(client,key))
    def mark(self,key,approved=False):
        if approved is not True:raise ValueError("approval required")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO key_revoked VALUES(?)",(key,))
            self.db.execute("INSERT OR IGNORE INTO pending_retire SELECT client FROM client_key WHERE key_id=?",(key,))
    def authorized(self,client):
        q="""SELECT 1 FROM client_key k WHERE k.client=? AND NOT EXISTS
              (SELECT 1 FROM key_revoked WHERE key_id=k.key_id) AND NOT EXISTS
              (SELECT 1 FROM pending_retire WHERE client=k.client)"""
        return self.db.execute(q,(client,)).fetchone() is not None
    def cleanup(self,client):
        with self.db:
            if not self.db.execute("SELECT 1 FROM pending_retire WHERE client=?",(client,)).fetchone():raise ValueError("not pending")
            self.db.execute("DELETE FROM dependency WHERE client=?",(client,))
            self.db.execute("DELETE FROM pending_retire WHERE client=?",(client,))
            self.db.execute("DELETE FROM client_key WHERE client=?",(client,))
    def restore(self):
        image=self.db.serialize();conn=sqlite3.connect(":memory:");conn.deserialize(image)
        return Journal(conn)
    def pending(self):
        return [r[0] for r in self.db.execute("SELECT client FROM pending_retire ORDER BY client")]
def packet(module):
    m=module.ModelManager();data=b"synthetic journal";digest=hashlib.sha256(data).hexdigest()
    m.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
               "digest":digest,"size":len(data),"license":None},data)
    j=Journal(m.db,True)
    for client,key in (("one","bad"),("two","bad"),("other","good")):
        j.register(client,key);m.add_reference(client,"fixture","r1")
    pos=[];neg=[]
    try:j.mark("bad")
    except ValueError:neg.append("unapproved revocation")
    assert j.authorized("one")
    j.mark("bad",True)
    assert not j.authorized("one") and not j.authorized("two") and j.authorized("other")
    pos.append("key tombstone and all pending committed together")
    j.db.execute("CREATE TRIGGER fail_delete BEFORE DELETE ON dependency BEGIN SELECT RAISE(ABORT,'fixture'); END")
    j=j.restore()
    assert j.pending()==["one","two"] and not j.authorized("one") and not j.authorized("two")
    pos.append("serialized image restore preserves denial and pending")
    for client in j.pending():
        try:j.cleanup(client)
        except sqlite3.IntegrityError:neg.append("aborted cleanup "+client)
    assert j.pending()==["one","two"]
    j.db.execute("DROP TRIGGER fail_delete")
    for client in j.pending():j.cleanup(client)
    j=j.restore()
    assert not j.pending() and not j.authorized("one") and not j.authorized("two") and j.authorized("other")
    assert j.db.execute("SELECT COUNT(*) FROM artifact").fetchone()[0]==1
    assert j.db.execute("SELECT COUNT(*) FROM dependency").fetchone()[0]==1
    pos.append("restored completed cleanup retains shared artifact and unrelated client")
    try:j.register("stale","bad")
    except ValueError:neg.append("revoked key cannot register after restore")
    else:raise AssertionError("stale registration accepted")
    assert j.db.execute("PRAGMA foreign_key_check").fetchall()==[]
    return {"evidence_class":"HOST_SQLITE_SERIALIZED_IMAGE_REVOCATION_JOURNAL_FIXTURE",
            "sqlite_version":sqlite3.sqlite_version,"positive":pos,"negative":neg,
            "physical_devices":0,"actual_filesystem_restart":False,"concurrent_processes":False}
if __name__=="__main__":print(json.dumps(packet(load_manager()),indent=2))
