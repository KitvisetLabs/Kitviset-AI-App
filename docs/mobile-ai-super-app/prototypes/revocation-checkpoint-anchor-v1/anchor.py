#!/usr/bin/env python3
"""Synthetic external checkpoint anchor, not trusted hardware persistence."""
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path
def load_modules():
    root=Path(__file__).resolve().parents[1];out=[]
    for name,p in (("journal","revocation-journal-restore-v1/journal.py"),
                   ("manager","model-manager-lifecycle-v1/model_manager.py")):
        s=importlib.util.spec_from_file_location(name,root/p)
        m=importlib.util.module_from_spec(s);s.loader.exec_module(m);out.append(m)
    return out
def require(ok,msg):
    if not ok:raise ValueError(msg)
def checkpoint(j):
    with j.db:j.db.execute("UPDATE checkpoint_meta SET epoch=epoch+1")
    epoch=j.db.execute("SELECT epoch FROM checkpoint_meta").fetchone()[0]
    return epoch,j.db.serialize()
def restore_unanchored(journal,raw):
    db=sqlite3.connect(":memory:");db.deserialize(raw);return journal.Journal(db)
class Anchor:
    def __init__(self,journal):self.latest=None;self.journal=journal;self.revoked=set();self.known_keys={};self.retired=set()
    def accept(self,epoch,raw,approved=False):
        require(approved is True and type(epoch) is int and epoch>0,"checkpoint approval")
        require(self.latest is None or epoch>self.latest[0],"anchor rollback/equivocation")
        j,revoked,clients=self.inspect(epoch,raw)
        j.db.close()
        self.retired.update(set(self.known_keys)-set(clients))
        self.known_keys.update(clients)
        self.latest=(epoch,hashlib.sha256(raw).hexdigest());self.revoked=revoked
    def inspect(self,epoch,raw):
        # Bounded fixture image only; production needs authenticated storage.
        require(type(raw) is bytes and len(raw)<=1048576,"image bounds")
        j=restore_unanchored(self.journal,raw)
        try:
            require(j.db.execute("SELECT epoch FROM checkpoint_meta").fetchall()==[(epoch,)],"internal epoch mismatch")
            require(j.db.execute("PRAGMA integrity_check").fetchone()[0]=="ok","integrity")
            require(j.db.execute("PRAGMA foreign_key_check").fetchall()==[],"foreign keys")
            revoked={r[0] for r in j.db.execute("SELECT key_id FROM key_revoked")}
            require(self.revoked<=revoked,"known tombstone removed")
            inconsistent=j.db.execute("""SELECT client FROM client_key WHERE key_id IN (SELECT key_id FROM key_revoked)
                EXCEPT SELECT client FROM pending_retire""").fetchall()
            require(not inconsistent,"revoked client missing retirement")
            clients=dict(j.db.execute("SELECT client,key_id FROM client_key"))
            require(not (set(clients)&self.retired),"retired identity reintroduced")
            require(all(self.known_keys.get(c,k)==k for c,k in clients.items()),"client key rebinding")
            orphan=j.db.execute("SELECT client FROM dependency EXCEPT SELECT client FROM client_key").fetchall()
            require(not orphan,"unregistered dependency")
            invalid_pending=j.db.execute("""SELECT client FROM pending_retire
                EXCEPT SELECT client FROM client_key WHERE key_id IN (SELECT key_id FROM key_revoked)""").fetchall()
            require(not invalid_pending,"pending client key not revoked")
            return j,revoked,clients
        except Exception:
            j.db.close();raise
    def restore(self,epoch,raw):
        require(self.latest==(epoch,hashlib.sha256(raw).hexdigest()),"checkpoint stale or modified")
        j,revoked,clients=self.inspect(epoch,raw)
        require(revoked==self.revoked,"checkpoint tombstone mismatch")
        require(clients=={c:k for c,k in self.known_keys.items() if c not in self.retired},"checkpoint client continuity")
        return j
def packet(mods):
    journal,manager=mods;m=manager.ModelManager();data=b"synthetic checkpoint";digest=hashlib.sha256(data).hexdigest()
    m.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
        "digest":digest,"size":len(data),"license":None},data)
    j=journal.Journal(m.db,True);j.register("client","key");m.add_reference("client","fixture","r1")
    j.db.executescript("CREATE TABLE checkpoint_meta(epoch INTEGER NOT NULL);INSERT INTO checkpoint_meta VALUES(0);")
    anchor=Anchor(journal);e1,r1=checkpoint(j);anchor.accept(e1,r1,True)
    j.mark("key",True);e2,r2=checkpoint(j);anchor.accept(e2,r2,True)
    require(restore_unanchored(journal,r1).authorized("client"),"baseline stale-image falsifier")
    pos=[];neg=[]
    def reject(label,fn):
        before=anchor.latest
        try:fn()
        except ValueError:require(anchor.latest==before,"anchor changed");neg.append(label);return
        raise AssertionError(label)
    reject("stale pre-revocation image",lambda:anchor.restore(e1,r1))
    reject("tampered latest image",lambda:anchor.restore(e2,r2+b"x"))
    reject("unapproved anchor update",lambda:anchor.accept(e2+1,r2))
    reject("same epoch substitution",lambda:anchor.accept(e2,r1,True))
    restored=anchor.restore(e2,r2)
    require(not restored.authorized("client") and restored.pending()==["client"],"latest revocation restore")
    pos.append("latest checkpoint preserves revocation and pending")
    restored.cleanup("client");e3,r3=checkpoint(restored);anchor.accept(e3,r3,True)
    reject("previous revoked but stale pending image",lambda:anchor.restore(e2,r2))
    end=anchor.restore(e3,r3)
    require(not end.authorized("client") and not end.pending(),"latest cleanup restore")
    require(end.db.execute("SELECT COUNT(*) FROM artifact").fetchone()[0]==1,"shared blob")
    pos.append("latest cleanup checkpoint preserves tombstone")
    return {"evidence_class":"HOST_EXTERNAL_ANCHOR_REPLAY_COUNTEREXAMPLE_AND_FIXTURE",
      "baseline_unanchored_stale_image_authorized":True,"positive":pos,"negative":neg,
      "actual_trusted_storage":False,"physical_devices":0,"actual_process_restart":False}
if __name__=="__main__":print(json.dumps(packet(load_modules()),indent=2))
