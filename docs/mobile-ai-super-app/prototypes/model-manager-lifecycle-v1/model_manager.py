#!/usr/bin/env python3
"""ADR 0004: host-side SQLite lifecycle reference, not mobile production storage."""
import hashlib
import json
import sqlite3
import re

def check(condition, reason):
    if not condition:
        raise ValueError(reason)

class ModelManager:
    def __init__(self):
        self.db=sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE artifact(digest TEXT PRIMARY KEY, size INTEGER NOT NULL, data BLOB NOT NULL);
        CREATE TABLE model(id TEXT, revision TEXT, digest TEXT NOT NULL REFERENCES artifact,
          publisher TEXT NOT NULL, source TEXT NOT NULL, license TEXT, PRIMARY KEY(id, revision));
        CREATE TABLE dependency(client TEXT, id TEXT, revision TEXT, PRIMARY KEY(client,id,revision),
          FOREIGN KEY(id,revision) REFERENCES model(id,revision));
        """)
    def install(self, model, data):
        fields=("id","revision","publisher","source","digest","size","license")
        check(type(model) is dict and set(model)==set(fields),"manifest fields")
        check(all(type(model[k]) is str and model[k] for k in fields[:5]),"missing identity")
        check(type(data) is bytes and type(model["size"]) is int and model["size"]>0,"size/type")
        check(re.fullmatch(r"[0-9a-f]{64}",model["digest"]) is not None,"digest")
        check(len(data)==model["size"] and hashlib.sha256(data).hexdigest()==model["digest"],"integrity")
        check(model["license"] is None or (type(model["license"]) is str and bool(model["license"])),"license")
        row=(model["id"],model["revision"],model["digest"],model["publisher"],model["source"],model["license"])
        with self.db:
            current=self.db.execute("SELECT * FROM model WHERE id=? AND revision=?",row[:2]).fetchone()
            check(current is None or current==row,"immutable revision conflict")
            self.db.execute("INSERT OR IGNORE INTO artifact VALUES(?,?,?)",(model["digest"],model["size"],data))
            self.db.execute("INSERT OR IGNORE INTO model VALUES(?,?,?,?,?,?)",row)
    def add_reference(self,client,model_id,revision):
        check(type(client) is str and bool(client),"missing client")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO dependency VALUES(?,?,?)",(client,model_id,revision))
    def uninstall_client(self,client):
        with self.db:
            self.db.execute("DELETE FROM dependency WHERE client=?",(client,))
    def remove_model(self,model_id,revision,confirmed=False):
        with self.db:
            row=self.db.execute("SELECT digest FROM model WHERE id=? AND revision=?",(model_id,revision)).fetchone()
            check(row is not None,"unknown model")
            check(self.db.execute("SELECT COUNT(*) FROM dependency WHERE id=? AND revision=?",(model_id,revision)).fetchone()[0]==0,"active reference")
            check(confirmed is True,"explicit cleanup confirmation required")
            self.db.execute("DELETE FROM model WHERE id=? AND revision=?",(model_id,revision))
            self.db.execute("DELETE FROM artifact WHERE digest=? AND NOT EXISTS(SELECT 1 FROM model WHERE digest=?)",(row[0],row[0]))
    def snapshot(self):
        return tuple(self.db.execute("SELECT COUNT(*) FROM "+t).fetchone()[0] for t in ("artifact","model","dependency"))
    def license_status(self,model_id,revision):
        row=self.db.execute("SELECT license FROM model WHERE id=? AND revision=?",(model_id,revision)).fetchone()
        check(row is not None,"unknown model")
        return "UNKNOWN_NOT_CLEARED" if row[0] is None else "DECLARED_NOT_LEGALLY_REVIEWED"

def packet():
    m=ModelManager()
    data=b"synthetic-only-not-a-real-model"
    manifest={"id":"fixture","revision":"fixture-v1","publisher":"local synthetic fixture",
              "source":"synthetic fixture; no external artifact","digest":hashlib.sha256(data).hexdigest(),
              "size":len(data),"license":None}
    positive=[]
    negative=[]
    def expect(label,condition):
        check(condition,label)
        positive.append(label)
    def reject(label,fn):
        before=m.snapshot()
        try: fn()
        except (ValueError,sqlite3.IntegrityError): pass
        else: raise AssertionError(label+" accepted")
        check(m.snapshot()==before,"failed operation changed state")
        negative.append(label)
    reject("tampered import",lambda:m.install(manifest,b"x"*len(data)))
    reject("wrong declared size",lambda:m.install(dict(manifest,size=0),data))
    reject("unknown dependency",lambda:m.add_reference("app-x","missing","v0"))
    m.install(manifest,data)
    m.install(manifest,data)
    expect("idempotent import",m.snapshot()==(1,1,0))
    expect("unknown license stays unknown",m.license_status("fixture","fixture-v1")=="UNKNOWN_NOT_CLEARED")
    reject("immutable revision changed",lambda:m.install(dict(manifest,publisher="other"),data))
    m.add_reference("app-one","fixture","fixture-v1")
    m.add_reference("app-two","fixture","fixture-v1")
    expect("two apps use one artifact",m.snapshot()==(1,1,2))
    reject("delete active model",lambda:m.remove_model("fixture","fixture-v1",True))
    m.uninstall_client("app-one")
    expect("one app uninstall preserves other",m.snapshot()==(1,1,1))
    m.uninstall_client("app-two")
    reject("unconfirmed cleanup",lambda:m.remove_model("fixture","fixture-v1"))
    # Different immutable revisions can share one physical artifact.
    m.install(dict(manifest,revision="fixture-v2",license="fixture-declared"),data)
    expect("revision identity separate from digest",m.snapshot()==(1,2,0))
    expect("declared license not legal clearance",m.license_status("fixture","fixture-v2")=="DECLARED_NOT_LEGALLY_REVIEWED")
    m.remove_model("fixture","fixture-v1",True)
    expect("shared revision preserves blob",m.snapshot()==(1,1,0))
    m.remove_model("fixture","fixture-v2",True)
    expect("confirmed last cleanup removes blob",m.snapshot()==(0,0,0))
    reject("delete unknown model",lambda:m.remove_model("fixture","fixture-v1",True))
    return {"evidence_class":"HOST_SQLITE_IN_MEMORY_CONTRACT_ONLY","sqlite_version":sqlite3.sqlite_version,
            "positive_controls":positive,"negative_controls_rejected":negative,
            "physical_devices":0,"real_model_artifacts":0,"mobile_production_storage":False,
            "limits":["No filesystem/cache/compiled artifacts","No crash/power-loss test","No mobile sandbox or actual consent UI",
                      "No model license clearance or runtime inference"]}

if __name__=="__main__":
    print(json.dumps(packet(),indent=2))
