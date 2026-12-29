#!/usr/bin/env python3
"""SQLite transaction-failure rollback fixture over prior ModelManager."""
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path
def load_manager():
    p=Path(__file__).resolve().parents[1]/"model-manager-lifecycle-v1/model_manager.py"
    s=importlib.util.spec_from_file_location("manager_fixture",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def state(m):
    # Fixed known tables, no untrusted SQL strings.
    return tuple(tuple(m.db.execute(q).fetchall()) for q in (
       "SELECT * FROM artifact ORDER BY digest","SELECT * FROM model ORDER BY id,revision",
       "SELECT * FROM dependency ORDER BY client,id,revision","PRAGMA foreign_key_check"))
def packet(module):
    m=module.ModelManager(); data=b"synthetic rollback fixture"
    digest=hashlib.sha256(data).hexdigest()
    manifest={"id":"fixture","revision":"v1","publisher":"fixture",
      "source":"local synthetic","digest":digest,"size":len(data),"license":None}
    rejected=[]; recovered=[]
    def fault(label,ddl,action,trigger):
        before=state(m);m.db.execute(ddl)
        try:action()
        except sqlite3.IntegrityError:
            if state(m)!=before or m.db.in_transaction:raise AssertionError("rollback mismatch")
            rejected.append(label)
        else:raise AssertionError("fault not propagated")
        finally:m.db.execute("DROP TRIGGER "+trigger)
    fault("model metadata insert abort after artifact insertion",
          "CREATE TRIGGER fail_model BEFORE INSERT ON model BEGIN SELECT RAISE(ABORT,'fixture'); END",
          lambda:m.install(manifest,data),"fail_model")
    m.install(manifest,data)
    assert m.snapshot()==(1,1,0) and not state(m)[3]
    recovered.append("retry after insert fault")
    m.add_reference("app","fixture","v1")
    fault("dependency uninstall abort after delete",
          "CREATE TRIGGER fail_dep AFTER DELETE ON dependency BEGIN SELECT RAISE(ABORT,'fixture'); END",
          lambda:m.uninstall_client("app"),"fail_dep")
    assert m.snapshot()==(1,1,1)
    m.uninstall_client("app")
    assert m.snapshot()==(1,1,0)
    recovered.append("retry after dependency fault")
    fault("artifact cleanup abort after model delete",
          "CREATE TRIGGER fail_blob BEFORE DELETE ON artifact BEGIN SELECT RAISE(ABORT,'fixture'); END",
          lambda:m.remove_model("fixture","v1",True),"fail_blob")
    assert m.snapshot()==(1,1,0)
    m.remove_model("fixture","v1",True)
    assert m.snapshot()==(0,0,0) and not state(m)[3]
    recovered.append("retry after cleanup fault")
    return {"evidence_class":"HOST_SQLITE_TRANSACTION_FAULT_FIXTURE_ONLY",
            "sqlite_version":sqlite3.sqlite_version,"faults_rolled_back":rejected,
            "successful_retries":recovered,"physical_devices":0,
            "filesystem_transaction":False,"process_restart":False,"concurrent_processes":False}
if __name__=="__main__":
    print(json.dumps(packet(load_manager()),indent=2))
