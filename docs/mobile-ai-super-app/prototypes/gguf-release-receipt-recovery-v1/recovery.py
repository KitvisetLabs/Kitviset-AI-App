#!/usr/bin/env python3
"""Actual child exits before or after SQLite atomic release commit, no ack."""
import json,sqlite3,subprocess,sys,tempfile
from pathlib import Path
CHILD="""import sqlite3,sys,os
p=sys.argv[1];mode=sys.argv[2]
with sqlite3.connect(p,isolation_level=None) as c:
    c.execute('BEGIN IMMEDIATE')
    assert c.execute('SELECT terminal,unknown,refs,released FROM work WHERE g=2').fetchone()==(1,0,0,0)
    assert c.execute('SELECT allowed,used FROM permits WHERE g=2').fetchone()==(1,0)
    c.execute('UPDATE work SET released=1 WHERE g=2')
    c.execute('UPDATE permits SET used=1 WHERE g=2')
    c.execute("INSERT INTO receipt VALUES(2,'release-current')")
    if mode=='after-commit':c.execute('COMMIT')
    os._exit(17)
"""
def packet():
    rows=[]
    for mode in ("before-commit","after-commit"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger"
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER,refs INTEGER,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,allowed INTEGER,used INTEGER)")
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,nonce TEXT)")
                c.execute("INSERT INTO work VALUES(2,1,0,0,0)")
                c.execute("INSERT INTO permits VALUES(2,1,0)")
            result=subprocess.run([sys.executable,"-c",CHILD,str(db),mode],capture_output=True,text=True,timeout=10)
            assert result.returncode==17 and result.stdout==""
            with sqlite3.connect(db) as c:
                released=c.execute("SELECT released FROM work WHERE g=2").fetchone()[0]
                used=c.execute("SELECT used FROM permits WHERE g=2").fetchone()[0]
                receipts=c.execute("SELECT nonce FROM receipt WHERE g=2").fetchall()
            expected=mode=="after-commit";assert released==used==int(expected) and receipts==([("release-current",)] if expected else [])
            rows.append(dict(mode=mode,child_exit=17,ack_received=False,release_visible=bool(released),permit_consumed=bool(used),receipt_visible=bool(receipts),reconciliation="committed" if expected else "rolled-back"))
    return dict(evidence_class="ACTUAL_HOST_RELEASE_RECEIPT_RECOVERY",rows=rows,production_permission=False,power_loss_tested=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
