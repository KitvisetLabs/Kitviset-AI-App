#!/usr/bin/env python3
"""Actual atomic retry versus concurrent revocation, controlled order."""
import json,sqlite3,tempfile,threading,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-release-retry-after-rollback-v1"))
from rollback import retry
def revoke(db):
    with sqlite3.connect(db,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        changed=c.execute("UPDATE permits SET allowed=0 WHERE g=2 AND used=0").rowcount
        c.execute("COMMIT");return "revoked" if changed else "already-consumed"
def packet():
    rows=[]
    for first in ("retry","revoke"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger"
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER,refs INTEGER,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,allowed INTEGER,used INTEGER)")
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,nonce TEXT)")
                c.execute("INSERT INTO work VALUES(2,1,0,0,0)");c.execute("INSERT INTO permits VALUES(2,'current',1,0)")
            barrier=threading.Barrier(2);done=threading.Event()
            def worker(name):
                barrier.wait(timeout=5)
                if name!=first:assert done.wait(5)
                result=retry(db,2,"current") if name=="retry" else revoke(db)
                if name==first:done.set()
                return result
            with ThreadPoolExecutor(max_workers=2) as ex:
                a=ex.submit(worker,"retry");b=ex.submit(worker,"revoke");rv=a.result(timeout=10);cv=b.result(timeout=10)
            if first=="retry":assert (rv,cv)==("new","already-consumed")
            else:assert (rv,cv)==("blocked","revoked")
            rows.append(dict(first=first,retry=rv,revoke=cv,subsequent_retry=retry(db,2,"current")))
    return dict(evidence_class="ACTUAL_HOST_REVOKE_RETRY_ORDER",rows=rows,production_permission=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
