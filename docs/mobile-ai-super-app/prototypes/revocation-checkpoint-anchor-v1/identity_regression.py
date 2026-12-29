#!/usr/bin/env python3
"""Synthetic client continuity/retired identity replay regression."""
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path
def load_anchor():
    p=Path(__file__).resolve().with_name("anchor.py");s=importlib.util.spec_from_file_location("anchor",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def setup(mod,mods):
    journal,manager=mods;m=manager.ModelManager();data=b"synthetic identity continuity";digest=hashlib.sha256(data).hexdigest()
    m.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
       "digest":digest,"size":len(data),"license":None},data)
    j=journal.Journal(m.db,True);j.register("client","key");m.add_reference("client","fixture","r1")
    j.db.executescript("CREATE TABLE checkpoint_meta(epoch INTEGER NOT NULL);INSERT INTO checkpoint_meta VALUES(0);")
    a=mod.Anchor(journal);e1,r1=mod.checkpoint(j);a.accept(e1,r1,True)
    j.mark("key",True);e2,r2=mod.checkpoint(j);a.accept(e2,r2,True)
    return a,j,e2,r2
def forged_rekey(mod,mods,e2,r2):
    bad=mod.restore_unanchored(mods[0],r2)
    with bad.db:
        bad.db.execute("DELETE FROM pending_retire")
        bad.db.execute("UPDATE client_key SET key_id='fresh' WHERE client='client'")
        bad.db.execute("UPDATE checkpoint_meta SET epoch=?",(e2+1,))
    return bad.db.serialize()
def packet(mod,mods):
    a,j,e2,r2=setup(mod,mods);neg=[];pos=[]
    def reject(label,fn):
        before=(a.latest,set(a.revoked),dict(a.known_keys),set(a.retired))
        try:fn()
        except (ValueError,sqlite3.DatabaseError):
            assert before==(a.latest,a.revoked,a.known_keys,a.retired);neg.append(label);return
        raise AssertionError(label)
    reject("rebind revoked client to fresh key",lambda:a.accept(e2+1,forged_rekey(mod,mods,e2,r2),True))
    bad=mod.restore_unanchored(mods[0],r2)
    with bad.db:
        bad.db.execute("DELETE FROM pending_retire");bad.db.execute("DELETE FROM client_key")
        bad.db.execute("UPDATE checkpoint_meta SET epoch=?",(e2+1,))
    reject("orphan dependency after client removal",lambda:a.accept(e2+1,bad.db.serialize(),True))
    j.cleanup("client");e3,r3=mod.checkpoint(j);a.accept(e3,r3,True)
    pos.append("approved cleanup retires client identity")
    stale=mod.restore_unanchored(mods[0],r3);stale.register("client","fresh")
    e4,r4=mod.checkpoint(stale)
    reject("retired identity reintroduced",lambda:a.accept(e4,r4,True))
    j.register("fresh-client","fresh");e4,r4=mod.checkpoint(j);a.accept(e4,r4,True)
    end=a.restore(e4,r4)
    assert not end.authorized("client") and end.authorized("fresh-client")
    pos.append("distinct fresh identity accepted in fixture")
    return {"evidence_class":"HOST_ANCHOR_CLIENT_KEY_CONTINUITY_REGRESSION",
       "negative":neg,"positive":pos,"actual_trusted_storage":False,"physical_devices":0}
if __name__=="__main__":
    a=load_anchor();print(json.dumps(packet(a,a.load_modules()),indent=2))
