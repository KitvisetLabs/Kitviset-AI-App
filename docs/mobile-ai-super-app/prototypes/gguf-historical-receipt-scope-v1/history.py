#!/usr/bin/env python3
"""Actual historical receipt review separated from current generation eligibility."""
import json,sqlite3,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-release-receipt-content-binding-v1"))
from binding import canon,digest,recover
def packet():
    rows=[]
    for current in (2,3):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger";req=canon(dict(generation=2,nonce="current",task="release"));rp=digest(req);body=canon(dict(generation=2,nonce="current",request_digest=rp,status="complete"));pin=digest(body)
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE selector(current INTEGER)");c.execute("INSERT INTO selector VALUES(?)",(current,))
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,released INTEGER)")
                c.executemany("INSERT INTO work VALUES(?,?)",[(2,1),(3,0)])
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,used INTEGER)")
                c.executemany("INSERT INTO permits VALUES(?,?,?)",[(2,"current",1),(3,"new",0)])
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,request_digest TEXT,body BLOB)")
                c.execute("INSERT INTO receipt VALUES(2,?,?)",(rp,body))
            history=recover(db,2,"current",rp,pin);assert history=="existing"
            with sqlite3.connect(db) as c:active=c.execute("SELECT current FROM selector").fetchone()[0]
            candidate=(active==2 and history=="existing")
            assert candidate==(current==2)
            assert recover(db,3,"new",rp,pin)=="blocked"
            rows.append(dict(current_generation=current,historical_review=history,current_receipt_candidate=candidate,new_generation_unconfirmed=True,new_release=False))
    return dict(evidence_class="ACTUAL_HOST_HISTORICAL_RECEIPT_SCOPE",rows=rows,selector_protected=False,external_authority=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
