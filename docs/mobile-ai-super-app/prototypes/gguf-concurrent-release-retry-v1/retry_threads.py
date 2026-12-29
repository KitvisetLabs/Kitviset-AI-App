#!/usr/bin/env python3
"""Actual concurrent exact retries after rollback: one new, one existing."""
import json,sqlite3,subprocess,sys,tempfile,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-release-retry-after-rollback-v1"))
from rollback import CHILD,retry
def packet():
    rows=[]
    for revoked in (False,True):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger"
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER,refs INTEGER,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,allowed INTEGER,used INTEGER)")
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,nonce TEXT)")
                c.execute("INSERT INTO work VALUES(2,1,0,0,0)");c.execute("INSERT INTO permits VALUES(2,'current',1,0)")
            result=subprocess.run([sys.executable,"-c",CHILD,str(db)],capture_output=True,text=True,timeout=10);assert result.returncode==17
            with sqlite3.connect(db) as c:
                assert c.execute("SELECT released FROM work").fetchone()==(0,)
                if revoked:c.execute("UPDATE permits SET allowed=0")
            barrier=threading.Barrier(2)
            def worker():barrier.wait(timeout=5);return retry(db,2,"current")
            with ThreadPoolExecutor(max_workers=2) as ex:
                jobs=[ex.submit(worker) for _ in range(2)];out=sorted(x.result(timeout=10) for x in jobs)
            assert out==(["blocked","blocked"] if revoked else ["existing","new"])
            with sqlite3.connect(db) as c:n=c.execute("SELECT COUNT(*) FROM receipt").fetchone()[0];assert n==int(not revoked)
            rows.append(dict(revoked=revoked,precommit_exit=17,concurrent_results=out,receipt_count=n,stale_retry=retry(db,1,"current")))
    return dict(evidence_class="ACTUAL_HOST_CONCURRENT_RELEASE_RETRY",rows=rows,power_loss_tested=False,production_permission=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
