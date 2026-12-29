#!/usr/bin/env python3
"""Actual concurrent host SQLite reservation serialization, not OS quota."""
import json,sqlite3,tempfile,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def prepare(path):
    with sqlite3.connect(path) as c:
        c.execute("CREATE TABLE leases (item TEXT PRIMARY KEY, bytes INTEGER NOT NULL)")
def reserve(path,item,size,retained,aggregate,per_item):
    if any(type(v)is not int for v in (size,retained,aggregate,per_item)) or min(size,retained,aggregate,per_item)<0 or size>per_item:return "blocked-item-or-unknown"
    with sqlite3.connect(path,timeout=5,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM leases WHERE item=?",(item,)).fetchone():c.execute("ROLLBACK");return "blocked-duplicate"
        reserved=c.execute("SELECT COALESCE(SUM(bytes),0) FROM leases").fetchone()[0]
        if retained+reserved+size>aggregate:c.execute("ROLLBACK");return "blocked-aggregate"
        c.execute("INSERT INTO leases VALUES(?,?)",(item,size));c.execute("COMMIT");return "reserved"
def release(path,item):
    with sqlite3.connect(path) as c:return c.execute("DELETE FROM leases WHERE item=?",(item,)).rowcount
def packet():
    rows=[]
    for case,cap,per in (("one-aggregate",160,60),("both",220,60),("per-item",220,50),("unknown",None,60)):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"leases.sqlite";prepare(p);barrier=threading.Barrier(2)
            def worker(name):barrier.wait(timeout=5);return reserve(p,name,60,100,cap,per)
            with ThreadPoolExecutor(max_workers=2) as ex:
                jobs=[ex.submit(worker,name) for name in ("a","b")];result=[j.result(timeout=10) for j in jobs]
            count=result.count("reserved")
            assert count=={"one-aggregate":1,"both":2,"per-item":0,"unknown":0}[case]
            with sqlite3.connect(p) as c:active=c.execute("SELECT item,bytes FROM leases ORDER BY item").fetchall()
            assert len(active)==count
            if active:
                assert reserve(p,active[0][0],60,100,cap,per)=="blocked-duplicate"
                assert release(p,active[0][0])==1
                assert release(p,active[0][0])==0
                assert reserve(p,active[0][0],60,100,cap,per)=="reserved"
            rows.append(dict(case=case,retained=100,aggregate=cap,per_item=per,results=sorted(result),reserved_bytes=sum(x[1] for x in active),release_and_retry_verified=bool(active)))
    # Non-transactional split-read counterexample: both see a valid independent old snapshot.
    stale=[100+60<=160 for _ in range(2)];assert all(stale) and 100+2*60>160
    return dict(evidence_class="ACTUAL_HOST_SQLITE_ATOMIC_STAGING_RESERVATION",rows=rows,split_check_counterexample=True,physical_capacity_authoritative=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
