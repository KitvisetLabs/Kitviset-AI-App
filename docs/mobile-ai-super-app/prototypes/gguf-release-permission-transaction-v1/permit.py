#!/usr/bin/env python3
"""Actual SQLite release requires separate current generation permit."""
import json,sqlite3,tempfile
from pathlib import Path
def try_release(db,g,permission):
    with sqlite3.connect(db,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        state=c.execute("SELECT terminal,unknown,refs,released FROM work WHERE g=?",(g,)).fetchone()
        token=c.execute("SELECT nonce,allowed,used FROM permits WHERE g=?",(g,)).fetchone()
        if state!=(1,0,0,0) or token!=(permission,1,0):
            c.execute("ROLLBACK");return False
        c.execute("UPDATE permits SET used=1 WHERE g=?",(g,))
        c.execute("UPDATE work SET released=1 WHERE g=?",(g,));c.execute("COMMIT");return True
def packet():
    rows=[]
    for mode in ("good","revoked","wrong-token","unknown","live","stale"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger"
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER,refs INTEGER,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,allowed INTEGER,used INTEGER)")
                c.execute("INSERT INTO work VALUES(2,1,?,?,0)",(mode=="unknown",mode=="live"))
                c.execute("INSERT INTO permits VALUES(2,'current',?,0)",(mode!="revoked",))
            result=try_release(db,1 if mode=="stale" else 2,"wrong" if mode=="wrong-token" else "current")
            assert result==(mode=="good")
            assert not try_release(db,1 if mode=="stale" else 2,"wrong" if mode=="wrong-token" else "current")
            with sqlite3.connect(db) as c:state=c.execute("SELECT released FROM work").fetchone()[0];used=c.execute("SELECT used FROM permits").fetchone()[0]
            assert state==used==int(result)
            rows.append(dict(mode=mode,released=result,token_consumed=bool(used),replay_denied=True))
    return dict(evidence_class="ACTUAL_HOST_RELEASE_PERMISSION_TRANSACTION",rows=rows,production_permission=False,physical_reference_completeness_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
