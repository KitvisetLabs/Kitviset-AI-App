#!/usr/bin/env python3
"""Synthetic higher-epoch stale content and anchor validation regression."""
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path
def load_anchor():
    p=Path(__file__).resolve().with_name("anchor.py")
    s=importlib.util.spec_from_file_location("anchor_fixture",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def setup(mod,mods):
    journal,manager=mods;m=manager.ModelManager();data=b"synthetic monotonic content";digest=hashlib.sha256(data).hexdigest()
    m.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
        "digest":digest,"size":len(data),"license":None},data)
    j=journal.Journal(m.db,True);j.register("client","key");m.add_reference("client","fixture","r1")
    j.db.executescript("CREATE TABLE checkpoint_meta(epoch INTEGER NOT NULL);INSERT INTO checkpoint_meta VALUES(0);")
    a=mod.Anchor(journal);e1,r1=mod.checkpoint(j);a.accept(e1,r1,True)
    j.mark("key",True);e2,r2=mod.checkpoint(j);a.accept(e2,r2,True)
    stale=mod.restore_unanchored(journal,r1);stale.db.execute("UPDATE checkpoint_meta SET epoch=?",(e2+1,));stale.db.commit()
    return a,j,e2,r2,stale.db.serialize()
def packet(mod,mods):
    a,j,e2,r2,forged=setup(mod,mods);pos=[];neg=[]
    def reject(label,fn):
        before=(a.latest,set(a.revoked))
        try:fn()
        except (ValueError,sqlite3.DatabaseError):
            if before!=(a.latest,a.revoked):raise AssertionError("invalid update changed anchor")
            neg.append(label);return
        raise AssertionError(label)
    reject("higher epoch stale content removes known tombstone",lambda:a.accept(e2+1,forged,True))
    reject("mismatched internal epoch",lambda:a.accept(e2+1,r2,True))
    bad=mod.restore_unanchored(mods[0],r2);bad.db.execute("UPDATE checkpoint_meta SET epoch=?",(e2+1,))
    bad.db.execute("DELETE FROM pending_retire");bad.db.commit()
    reject("revoked client missing pending",lambda:a.accept(e2+1,bad.db.serialize(),True))
    before=a.restore(e2,r2);assert not before.authorized("client") and before.pending()==["client"]
    pos.append("prior checkpoint still valid after invalid proposals")
    j.cleanup("client");e3,r3=mod.checkpoint(j);a.accept(e3,r3,True)
    end=a.restore(e3,r3);assert not end.authorized("client") and not end.pending()
    pos.append("valid higher epoch cleanup retains tombstone")
    return {"evidence_class":"HOST_CONTENT_MONOTONICITY_ANCHOR_REGRESSION",
           "negative":neg,"positive":pos,"physical_devices":0,"actual_trusted_storage":False}
if __name__=="__main__":
    m=load_anchor();print(json.dumps(packet(m,m.load_modules()),indent=2))
