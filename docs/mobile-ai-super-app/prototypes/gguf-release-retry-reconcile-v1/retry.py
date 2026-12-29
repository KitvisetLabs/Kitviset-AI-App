#!/usr/bin/env python3
"""Actual generation/request-scoped idempotent recovery after lost ack."""
import json,sqlite3,subprocess,sys,tempfile
from pathlib import Path
CHILD="""import sqlite3,sys,os
p=sys.argv[1]
with sqlite3.connect(p,isolation_level=None) as c:
    c.execute("BEGIN IMMEDIATE")
    c.execute("UPDATE work SET released=1 WHERE g=2")
    c.execute("UPDATE permits SET used=1 WHERE g=2")
    c.execute("INSERT INTO receipt VALUES(2,'release-current','complete')")
    c.execute("COMMIT")
    os._exit(17)
"""
def recover(db,g,nonce):
    with sqlite3.connect(db,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        state=c.execute("SELECT released FROM work WHERE g=?",(g,)).fetchone()
        token=c.execute("SELECT nonce,used FROM permits WHERE g=?",(g,)).fetchone()
        receipt=c.execute("SELECT nonce,status FROM receipt WHERE g=?",(g,)).fetchone()
        result="existing-committed" if state==(1,) and token==(nonce,1) and receipt==(nonce,"complete") else "blocked-unconfirmed"
        c.execute("COMMIT");return result
def packet():
    rows=[]
    for mode in ("same","wrong-nonce","stale","partial-receipt"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger"
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,used INTEGER)")
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,nonce TEXT,status TEXT)")
                c.execute("INSERT INTO work VALUES(2,0)")
                c.execute("INSERT INTO permits VALUES(2,'release-current',0)")
            result=subprocess.run([sys.executable,"-c",CHILD,str(db)],capture_output=True,text=True,timeout=10);assert result.returncode==17 and result.stdout==""
            if mode=="partial-receipt":
                with sqlite3.connect(db) as c:c.execute("DELETE FROM receipt WHERE g=2")
            g=1 if mode=="stale" else 2;nonce="wrong" if mode=="wrong-nonce" else "release-current"
            recovered=recover(db,g,nonce);again=recover(db,g,nonce);assert recovered==again
            assert recovered==("existing-committed" if mode=="same" else "blocked-unconfirmed")
            with sqlite3.connect(db) as c:assert c.execute("SELECT released FROM work WHERE g=2").fetchone()==(1,) and c.execute("SELECT used FROM permits WHERE g=2").fetchone()==(1,)
            rows.append(dict(mode=mode,child_exit=17,ack_received=False,recovery=recovered,repeated_same_result=True,new_release_performed=False))
    return dict(evidence_class="ACTUAL_HOST_RELEASE_RETRY_RECONCILE",rows=rows,power_loss_tested=False,production_permission=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
