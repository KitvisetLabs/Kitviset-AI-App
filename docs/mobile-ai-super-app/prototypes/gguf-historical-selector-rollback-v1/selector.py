#!/usr/bin/env python3
"""Actual ordinary selector rollback can mis-scope historical review."""
import json,sqlite3,tempfile,sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-release-receipt-content-binding-v1"))
from binding import canon,digest,recover
def packet():
    rows=[]
    for mode in ("current3","selector-rollback","co-rollback"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"ledger";sel=p/"selector";req=canon(dict(generation=2,nonce="current",task="release"));rp=digest(req);body=canon(dict(generation=2,nonce="current",request_digest=rp,status="complete"));pin=digest(body)
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,released INTEGER)");c.executemany("INSERT INTO work VALUES(?,?)",[(2,1),(3,0)])
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,used INTEGER)");c.executemany("INSERT INTO permits VALUES(?,?,?)",[(2,"current",1),(3,"new",0)])
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,request_digest TEXT,body BLOB)");c.execute("INSERT INTO receipt VALUES(2,?,?)",(rp,body))
            with sqlite3.connect(sel) as c:c.execute("CREATE TABLE selector(current INTEGER)");c.execute("INSERT INTO selector VALUES(3)")
            # Restore old ordinary selector; separate expected pin may or may not roll back.
            if mode!="current3":
                with sqlite3.connect(sel) as c:c.execute("UPDATE selector SET current=2")
            expected=2 if mode=="co-rollback" else 3
            with sqlite3.connect(sel) as c:observed=c.execute("SELECT current FROM selector").fetchone()[0]
            history=recover(db,2,"current",rp,pin);assert history=="existing"
            naive=observed==2 and history=="existing";guarded=naive and expected==observed
            assert naive==(mode!="current3") and guarded==(mode=="co-rollback")
            rows.append(dict(mode=mode,selector=observed,independent_expected_fixture=expected,historical_review=history,naive_current_candidate=naive,guarded_candidate=guarded,new_release=False))
    return dict(evidence_class="ACTUAL_HOST_HISTORICAL_SELECTOR_ROLLBACK",rows=rows,selector_protected=False,external_authority=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
