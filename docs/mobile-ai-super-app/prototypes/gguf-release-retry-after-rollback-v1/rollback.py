#!/usr/bin/env python3
"""Actual precommit exit then exact retry commits once and returns same receipt."""
import json,sqlite3,subprocess,sys,tempfile
from pathlib import Path
CHILD="""import sqlite3,sys,os
with sqlite3.connect(sys.argv[1],isolation_level=None) as c:
    c.execute("BEGIN IMMEDIATE")
    c.execute("UPDATE work SET released=1 WHERE g=2")
    c.execute("UPDATE permits SET used=1 WHERE g=2")
    c.execute("INSERT INTO receipt VALUES(2,'current')")
    os._exit(17)
"""
def retry(db,g,nonce):
    with sqlite3.connect(db,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        state=c.execute("SELECT terminal,unknown,refs,released FROM work WHERE g=?",(g,)).fetchone()
        token=c.execute("SELECT nonce,allowed,used FROM permits WHERE g=?",(g,)).fetchone()
        receipt=c.execute("SELECT nonce FROM receipt WHERE g=?",(g,)).fetchone()
        if state==(1,0,0,1) and token==(nonce,1,1) and receipt==(nonce,):
            c.execute("COMMIT");return "existing"
        if state!=(1,0,0,0) or token!=(nonce,1,0) or receipt is not None:
            c.execute("ROLLBACK");return "blocked"
        c.execute("UPDATE work SET released=1 WHERE g=?",(g,));c.execute("UPDATE permits SET used=1 WHERE g=?",(g,))
        c.execute("INSERT INTO receipt VALUES(?,?)",(g,nonce));c.execute("COMMIT");return "new"
def packet():
    rows=[]
    for mode in ("current","revoked-after-exit","wrong-nonce","stale"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger"
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER,refs INTEGER,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,allowed INTEGER,used INTEGER)")
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,nonce TEXT)")
                c.execute("INSERT INTO work VALUES(2,1,0,0,0)");c.execute("INSERT INTO permits VALUES(2,'current',1,0)")
            result=subprocess.run([sys.executable,"-c",CHILD,str(db)],capture_output=True,text=True,timeout=10);assert result.returncode==17 and result.stdout==""
            with sqlite3.connect(db) as c:
                assert c.execute("SELECT released FROM work").fetchone()==(0,) and c.execute("SELECT COUNT(*) FROM receipt").fetchone()==(0,)
                if mode=="revoked-after-exit":c.execute("UPDATE permits SET allowed=0")
            g=1 if mode=="stale" else 2;nonce="wrong" if mode=="wrong-nonce" else "current"
            one=retry(db,g,nonce);two=retry(db,g,nonce)
            assert (one,two)==(("new","existing") if mode=="current" else ("blocked","blocked"))
            with sqlite3.connect(db) as c:n=c.execute("SELECT COUNT(*) FROM receipt").fetchone()[0];assert n==int(mode=="current")
            rows.append(dict(mode=mode,precommit_exit=17,initial_rollback=True,first_retry=one,second_retry=two,receipt_count=n))
    return dict(evidence_class="ACTUAL_HOST_RELEASE_RETRY_AFTER_ROLLBACK",rows=rows,production_permission=False,power_loss_tested=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
