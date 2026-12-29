#!/usr/bin/env python3
"""Actual SQLite atomic release versus late reference registration."""
import json,sqlite3,tempfile,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def init(db,unknown):
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE work(generation INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER,released INTEGER)")
        c.execute("CREATE TABLE refs(generation INTEGER,id TEXT,closed INTEGER,PRIMARY KEY(generation,id))")
        c.execute("INSERT INTO work VALUES(2,1,?,0)",(unknown,))
def act(db,which,g=2):
    with sqlite3.connect(db,timeout=5,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        state=c.execute("SELECT terminal,unknown,released FROM work WHERE generation=?",(g,)).fetchone()
        if state is None or state[2]:c.execute("ROLLBACK");return "blocked-state"
        if which=="register":
            c.execute("INSERT INTO refs VALUES(?, 'new',0)",(g,));c.execute("COMMIT");return "registered"
        if state!=(1,0,0) or c.execute("SELECT COUNT(*) FROM refs WHERE generation=? AND closed=0",(g,)).fetchone()[0]:
            c.execute("ROLLBACK");return "blocked-live-or-unknown"
        c.execute("UPDATE work SET released=1 WHERE generation=?",(g,));c.execute("COMMIT");return "released"
def packet():
    rows=[]
    for first in ("release","register","unknown"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger";init(db,first=="unknown")
            barrier=threading.Barrier(2);done=threading.Event()
            def worker(which):
                barrier.wait(timeout=5)
                if first!="unknown" and which!=first:assert done.wait(5)
                result=act(db,which)
                if which==first:done.set()
                return result
            with ThreadPoolExecutor(max_workers=2) as ex:
                a=ex.submit(worker,"release");b=ex.submit(worker,"register");rel=a.result(timeout=10);reg=b.result(timeout=10)
            if first=="release":assert (rel,reg)==("released","blocked-state")
            else:assert (rel,reg)==("blocked-live-or-unknown","registered")
            assert act(db,"release",1)=="blocked-state"
            rows.append(dict(first=first,release=rel,register=reg,stale_generation_denied=True))
    return dict(evidence_class="ACTUAL_HOST_ATOMIC_RELEASE_REGISTER",rows=rows,physical_reference_completeness_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
